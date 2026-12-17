
import json
import time

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from agents.task_completion import TaskCompletion
from agents.loop_detector import LoopDetector
from agents.working_memory import WorkingMemory
from agents.memory_tools import MemoryTools
from agents.api_recovery import APIRecovery


class AgentLoop:

    def __init__(
        self,
        provider,
        registry,
        tools,
        max_steps=5,
        action_delay=2,
        request_delay=5,
        allow_completion=False,
        max_consecutive_rejections=3,
        max_mouse_repetitions=2,
        mouse_position_tolerance=10,
        allow_memory=False,
        api_recovery=None
    ):

        if type(max_steps) is not int or max_steps <= 0:
            raise ValueError("Invalid maximum step count!")

        if type(max_consecutive_rejections) is not int or max_consecutive_rejections <= 0:
            raise ValueError("Invalid rejection limit!")

        self.max_consecutive_rejections = max_consecutive_rejections
        self.loop_detector = LoopDetector(
            max_repetitions=max_mouse_repetitions,
            position_tolerance=mouse_position_tolerance
        )
        self.api_recovery = api_recovery if api_recovery is not None else APIRecovery()
        if not isinstance(self.api_recovery, APIRecovery):
            raise ValueError("Invalid API recovery configuration!")
        self.api_attempts = []
        self.provider = provider
        self.registry = registry
        self.tools = deepcopy(tools)

        self.max_steps = max_steps
        self.action_delay = action_delay
        self.request_delay = request_delay
        self.allow_completion = allow_completion

        self.history = []
        self.completion = None

        self.allow_memory = allow_memory
        self.working_memory = WorkingMemory(max_total_bytes=8192)
        self.memory_tools = MemoryTools(self.working_memory)
        if self.allow_memory:
            self.tools.extend(MemoryTools.get_definitions())

        # Add agent-level completion tool.

        if self.allow_completion:

            self.tools.append(
                TaskCompletion.get_definition()
            )

        self.output_directory = Path(
            "agent_debug/agent_runs"
        )

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

    # ==========================================
    # CREATE RUN DIRECTORY
    # ==========================================

    def create_run_directory(self):

        timestamp = datetime.now(timezone.utc).strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        directory = self.output_directory / timestamp

        directory.mkdir(
            parents=True,
            exist_ok=False
        )

        return directory

    # ==========================================
    # VALIDATE DECISION
    # ==========================================

    def validate_decision(self, decision, image):

        if not isinstance(decision, dict):
            raise ValueError("Invalid decision!")

        if set(decision) != {"name", "arguments"}:
            raise ValueError("Invalid decision structure!")

        name = decision["name"]
        arguments = decision["arguments"]

        allowed_names = {
            tool["name"]
            for tool in self.tools
        }

        if name not in allowed_names:
            raise ValueError(f"Tool not allowed: {name}")

        if not isinstance(arguments, dict):
            raise ValueError("Invalid arguments!")

        if MemoryTools.is_memory_tool(name):
            if not self.allow_memory:
                raise ValueError("Memory not allowed!")
            self.memory_tools.validate(name, arguments)
            return True

        # Validate agent completion separately.

        if name == "finish_task":

            if not self.allow_completion:
                raise ValueError("Completion not allowed!")

            TaskCompletion.validate(arguments)

            return True

        # Validate screen coordinates.

        if name in {"move_mouse", "click"}:

            x = arguments.get("x")
            y = arguments.get("y")

            if type(x) is not int or type(y) is not int:
                raise ValueError("Invalid coordinates!")

            if not (
                0 <= x < image.width
                and 0 <= y < image.height
            ):
                raise ValueError(
                    "Coordinates outside screenshot!"
                )

        return True

    # ==========================================
    # EXECUTE SINGLE STEP
    # ==========================================

    def request_decision(self, objective, step, directory):
        retries_used = 0

        while True:
            observation = self.registry.execute("observe")
            image = observation["image"]
            attempt = retries_used + 1
            image.save(directory / f"step_{step:03d}_attempt_{attempt:02d}.png")
            image.save(directory / f"step_{step:03d}_before.png")

            context = {}
            if self.allow_memory:
                context["memory"] = self.working_memory.list_memories()

            tools = deepcopy(self.tools)
            history = deepcopy(self.history)
            print(f"Waiting for AI decision (attempt {attempt})...", flush=True)

            record = {
                "step": step,
                "attempt": attempt,
                "status": "UNCONFIRMED",
                "usage": None,
                "recovery": None,
                "wait_seconds": 0.0
            }
            self.api_attempts.append(record)
            start = time.perf_counter()

            try:
                decision = self.provider.decide_action(
                    image=image,
                    objective=objective,
                    tools=tools,
                    history=history,
                    **context
                )
            except Exception as error:
                record["duration_seconds"] = round(time.perf_counter() - start, 3)
                record["status"] = "FAILED"
                recovery = self.api_recovery.evaluate(error, retries_used)
                record["recovery"] = recovery
                print(f"API attempt failed: {recovery['reason']}")
                if not recovery["should_retry"]:
                    raise

                wait_start = time.perf_counter()
                try:
                    self.api_recovery.wait(recovery)
                finally:
                    record["wait_seconds"] = round(time.perf_counter() - wait_start, 3)
                retries_used += 1
                continue

            record["duration_seconds"] = round(time.perf_counter() - start, 3)
            record["status"] = "SUCCESS"
            record["usage"] = deepcopy(getattr(self.provider, "last_usage", None))
            return image, decision

    def execute_step(self, objective, step, directory):

        print(f"\n========== STEP {step} ==========")

        image, decision = self.request_decision(objective, step, directory)

        usage = deepcopy(
            getattr(self.provider, "last_usage", None)
        )

        raw_decision = deepcopy(
            getattr(
                self.provider,
                "last_raw_decision",
                None
            )
        )

        print(json.dumps(decision, indent=4))

        # 3. Validate

        try:
            self.validate_decision(decision, image)
            # Internal memory actions do not interrupt a mouse sequence.
            game_history = [entry for entry in self.history
                            if entry.get("status") != "MEMORY_EXECUTED"]
            self.loop_detector.validate(decision, game_history)
            if MemoryTools.is_memory_tool(decision["name"]):
                result = self.memory_tools.execute(
                    decision["name"], decision["arguments"]
                )
        except ValueError as error:
            entry = {
                "step": step,
                "decision": decision,
                "raw_decision": raw_decision,
                "status": "REJECTED",
                "executed": False,
                "error": str(error),
                "result": {"success": False, "error": str(error)},
                "usage": usage
            }
            self.history.append(entry)
            print(f"Decision rejected: {error}")
            return entry

        print("Decision validation: PASS")

        if MemoryTools.is_memory_tool(decision["name"]):
            entry = {
                "step": step,
                "decision": decision,
                "raw_decision": raw_decision,
                "status": "MEMORY_EXECUTED",
                "executed": False,
                "result": result,
                "usage": usage
            }
            self.history.append(entry)
            print("Memory action: PASS")
            return entry

        # ======================================
        # AGENT COMPLETION
        # ======================================

        if decision["name"] == "finish_task":

            result = TaskCompletion.execute(
                decision["arguments"]
            )

            self.completion = deepcopy(result)

            entry = {
                "step": step,
                "decision": decision,
                "raw_decision": raw_decision,
                "status": "COMPLETION_REPORTED",
                "executed": False,
                "result": result,
                "usage": usage
            }

            self.history.append(entry)

            print("\n========== TASK COMPLETION ==========")

            print(f"Summary: {result['summary']}")
            print(f"Evidence: {result['evidence']}")
            print(f"Verified: {result['verified']}")

            return entry

        # ======================================
        # NORMAL GAME ACTION
        # ======================================

        current_observation = self.registry.execute(
            "observe"
        )

        if current_observation["image"].size != image.size:
            raise RuntimeError(
                "Window size changed during decision!"
            )

        print("Window size check: PASS")

        # 4. Execute

        entry = {
            "step": step,
            "decision": decision,
            "raw_decision": raw_decision,
            "status": "EXECUTION_UNCONFIRMED",
            "executed": None,
            "result": {},
            "usage": usage
        }
        self.history.append(entry)
        try:
            result = self.registry.execute(
                decision["name"], decision["arguments"]
            )
            if not result.get("success"):
                raise RuntimeError("Action execution failed!")
        except Exception as error:
            entry["error"] = str(error)
            raise

        entry.update(
            status="EXECUTED",
            executed=True,
            result={key: value for key, value in result.items() if key != "image"}
        )

        print("Action execution: PASS")

        time.sleep(self.action_delay)

        # 5. Observe result

        after_observation = self.registry.execute(
            "observe"
        )

        after_observation["image"].save(
            directory / f"step_{step:03d}_after.png"
        )

        return entry

    # ==========================================
    # SAVE REPORT
    # ==========================================

    def save_report(
        self,
        directory,
        objective,
        status,
        duration,
        error=None
    ):

        total_tokens = sum(
            (entry.get("usage") or {}).get(
                "total_tokens"
            ) or 0
            for entry in self.history
        )

        game_actions = sum(
            entry.get("executed") is True
            for entry in self.history
        )

        report = {
            "provider": self.provider.get_info(),
            "objective": objective,
            "status": status,
            "max_steps": self.max_steps,
            "completed_steps": len(self.history),
            "game_actions": game_actions,
            "memory_actions": sum(entry.get("status") == "MEMORY_EXECUTED"
                                  for entry in self.history),
            "memory_entry_count": self.working_memory.get_status()["entry_count"],
            "working_memory": self.working_memory.export(),
            "rejected_decisions": sum(entry.get("status") == "REJECTED" for entry in self.history),
            "total_tokens": total_tokens,
            "api_recovery_config": self.api_recovery.get_config(),
            "api_request_attempts": len(self.api_attempts),
            "api_successful_requests": sum(a["status"] == "SUCCESS" for a in self.api_attempts),
            "api_errors": sum(a["status"] == "FAILED" for a in self.api_attempts),
            "api_retries": sum(a["attempt"] > 1 for a in self.api_attempts),
            "api_recovery_wait_seconds": round(sum(a["wait_seconds"] for a in self.api_attempts), 3),
            "api_attempts": deepcopy(self.api_attempts),
            "api_failed_attempt_usage_unknown": sum(a["status"] != "SUCCESS" for a in self.api_attempts),
            "duration_seconds": round(duration, 3),
            "completion": self.completion,
            "error": error,
            "history": self.history
        }

        with open(
            directory / "report.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False
            )

        return report

    # ==========================================
    # MAIN AGENT LOOP
    # ==========================================

    def run(self, objective):

        self.working_memory.clear()
        self.api_attempts = []
        self.history = []
        self.completion = None

        directory = self.create_run_directory()

        start = time.perf_counter()

        status = "STEP_LIMIT_REACHED"
        error_message = None
        consecutive_rejections = 0

        print("\n========== AGENT START ==========")

        print(self.provider.get_info())
        print(f"Objective: {objective}")
        print(f"Maximum steps: {self.max_steps}")
        print(f"Automatic completion: {self.allow_completion}")

        try:

            for step in range(1, self.max_steps + 1):

                entry = self.execute_step(
                    objective,
                    step,
                    directory
                )

                if entry.get("status") == "REJECTED":
                    consecutive_rejections += 1
                    if consecutive_rejections >= self.max_consecutive_rejections:
                        status = "REJECTION_LIMIT_REACHED"
                        error_message = entry["error"]
                        break
                    if step < self.max_steps:
                        time.sleep(self.request_delay)
                    continue

                consecutive_rejections = 0

                # Stop immediately on finish_task.

                if (
                    entry["decision"]["name"] == "finish_task"
                    and entry["result"].get("terminate") is True
                ):

                    status = entry["result"]["status"]

                    print("\nAgent requested termination.")

                    break

                if step < self.max_steps:

                    time.sleep(self.request_delay)

        except KeyboardInterrupt:

            status = "INTERRUPTED"

            print("\nAgent interrupted!")

        except Exception as error:

            status = "FAILED"
            error_message = str(error)

            print(f"\nERROR: {error}")

        duration = time.perf_counter() - start

        report = self.save_report(
            directory,
            objective,
            status,
            duration,
            error_message
        )

        print("\n========== AGENT SUMMARY ==========")

        print(f"Status: {status}")
        print(f"Completed steps: {len(self.history)}")
        print(f"Game actions: {report['game_actions']}")
        print(f"Memory actions: {report['memory_actions']}")
        print(f"Rejected decisions: {report['rejected_decisions']}")
        print(f"API attempts: {report['api_request_attempts']}")
        print(f"API errors: {report['api_errors']}")
        print(f"API retries: {report['api_retries']}")
        print(f"Total tokens: {report['total_tokens']}")
        print(f"Duration: {duration:.3f}s")
        print(f"Report directory: {directory}")

        return report
