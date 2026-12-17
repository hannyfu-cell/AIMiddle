from copy import deepcopy


class TaskCompletion:

    DEFINITION = {
        "name": "finish_task",
        "description": (
            "Finish the current task only when all "
            "objective requirements have been completed. "
            "Use the observation and action history "
            "as evidence. Do not claim success if "
            "the outcome is uncertain."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "summary": {
                    "type": "string",
                    "description": (
                        "Summary of the completed task."
                    )
                },
                "evidence": {
                    "type": "string",
                    "description": (
                        "Observable evidence that the "
                        "objective has been completed."
                    )
                }
            },
            "required": [
                "summary",
                "evidence"
            ],
            "additionalProperties": False
        }
    }

    @classmethod
    def get_definition(cls):

        return deepcopy(cls.DEFINITION)

    @staticmethod
    def validate(arguments):

        if not isinstance(arguments, dict):
            raise ValueError("Invalid completion arguments!")

        if set(arguments) != {"summary", "evidence"}:
            raise ValueError("Invalid completion structure!")

        for field in ("summary", "evidence"):

            value = arguments[field]

            if not isinstance(value, str):
                raise ValueError(
                    f"{field} must be a string!"
                )

            if not value.strip():
                raise ValueError(
                    f"{field} must not be empty!"
                )

        return True

    @classmethod
    def execute(cls, arguments):

        cls.validate(arguments)

        return {
            "success": True,
            "tool": "finish_task",
            "terminate": True,
            "status": "OBJECTIVE_REPORTED_COMPLETE",
            "summary": arguments["summary"].strip(),
            "evidence": arguments["evidence"].strip(),
            "verified": False
        }