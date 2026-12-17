
from copy import deepcopy

from agents.working_memory import WorkingMemory


class MemoryTools:

    DEFINITIONS = [
        {
            "name": "remember",
            "description": (
                "Store or update information discovered "
                "during the current task. Store factual "
                "observations, useful findings and plans. "
                "Do not invent missing information."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {
                        "type": "string",
                        "description": "Unique memory key.",
                        "minLength": 1,
                        "maxLength": 128
                    },
                    "value": {
                        "type": "string",
                        "description": (
                            "Information to store as "
                            "a JSON-encoded string."
                        )
                    }
                },
                "required": ["key", "value"],
                "additionalProperties": False
            }
        },
        {
            "name": "recall",
            "description": (
                "Retrieve previously stored information "
                "using its memory key."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 128
                    }
                },
                "required": ["key"],
                "additionalProperties": False
            }
        },
        {
            "name": "list_memories",
            "description": (
                "List all information currently stored "
                "in working memory."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False
            }
        },
        {
            "name": "forget",
            "description": (
                "Remove incorrect, outdated or "
                "unnecessary information from memory."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 128
                    }
                },
                "required": ["key"],
                "additionalProperties": False
            }
        }
    ]

    def __init__(self, memory):

        if not isinstance(memory, WorkingMemory):

            raise ValueError(
                "Invalid working memory instance!"
            )

        self.memory = memory

    # ======================================
    # TOOL DEFINITIONS
    # ======================================

    @classmethod
    def get_definitions(cls):

        return deepcopy(cls.DEFINITIONS)

    @classmethod
    def get_tool_names(cls):

        return [
            definition["name"]
            for definition in cls.DEFINITIONS
        ]

    @classmethod
    def is_memory_tool(cls, name):

        return name in cls.get_tool_names()

    @classmethod
    def get_definition(cls, name):

        for definition in cls.DEFINITIONS:

            if definition["name"] == name:

                return deepcopy(definition)

        raise ValueError(
            f"Unknown memory tool: {name}"
        )

    # ======================================
    # ARGUMENT VALIDATION
    # ======================================

    @classmethod
    def validate(cls, name, arguments):

        if not cls.is_memory_tool(name):

            raise ValueError(
                f"Unknown memory tool: {name}"
            )

        if not isinstance(arguments, dict):

            raise ValueError(
                "Memory arguments must be a dictionary!"
            )

        definition = cls.get_definition(name)

        required = set(
            definition["parameters"]["required"]
        )

        if set(arguments) != required:

            raise ValueError(
                f"Invalid arguments for memory tool: {name}"
            )

        if "key" in arguments:

            WorkingMemory.validate_key(
                arguments["key"]
            )

        if name == "remember":

            cls.parse_value(arguments["value"])

        return True

    @staticmethod
    def parse_value(value):

        import json

        if not isinstance(value, str):

            raise ValueError(
                "Memory value must be a JSON string!"
            )

        try:

            parsed = json.loads(value)

            WorkingMemory.serialize(parsed)

            return parsed

        except (ValueError, RecursionError) as error:

            raise ValueError(
                "Invalid JSON memory value!"
            ) from error

    # ======================================
    # EXECUTION
    # ======================================

    def execute(self, name, arguments=None):

        if arguments is None:

            arguments = {}

        self.validate(name, arguments)

        try:

            if name == "remember":

                result = self.memory.remember(
                    arguments["key"],
                    self.parse_value(arguments["value"])
                )

            elif name == "recall":

                result = {
                    "success": True,
                    "entry": self.memory.recall(
                        arguments["key"]
                    )
                }

            elif name == "list_memories":

                result = {
                    "success": True,
                    "entries": self.memory.list_memories(),
                    "status": self.memory.get_status()
                }

            elif name == "forget":

                result = self.memory.forget(
                    arguments["key"]
                )

        except KeyError as error:

            raise ValueError(
                str(error.args[0])
            ) from error

        return {
            **result,
            "tool": name,
            "memory_action": True,
            "game_action": False
        }


# ==========================================
# MANUAL TEST
# ==========================================

if __name__ == "__main__":

    import json

    memory = WorkingMemory()

    tools = MemoryTools(memory)

    print("\n========== MEMORY TOOLS TEST ==========")

    print("\nAvailable tools:")
    print(tools.get_tool_names())

    print("\nRemember:")

    result = tools.execute(
        "remember",
        {
            "key": "test.object",
            "value": json.dumps({
                "name": "Example",
                "quantity": 6
            })
        }
    )

    print(result)

    assert result["success"]
    assert result["memory_action"]
    assert not result["game_action"]

    print("\nRecall:")

    result = tools.execute(
        "recall",
        {"key": "test.object"}
    )

    print(result)

    assert result["entry"]["value"]["quantity"] == 6

    print("\nList memories:")

    result = tools.execute(
        "list_memories"
    )

    print(result)

    assert result["status"]["entry_count"] == 1

    print("\nForget:")

    result = tools.execute(
        "forget",
        {"key": "test.object"}
    )

    print(result)

    assert result["deleted"]

    print("\nTesting missing memory rejection:")

    try:

        tools.execute(
            "recall",
            {"key": "test.object"}
        )

    except ValueError as error:

        print(f"Correctly rejected: {error}")

    else:

        raise AssertionError(
            "Missing memory was not rejected!"
        )

    assert memory.get_status()["entry_count"] == 0

    print("\nMemory Tools test successful!")
