import json

from copy import deepcopy

class ToolDefinitions:

    DEFINITIONS = [
        {
            "name": "observe",
            "description": (
                "Capture the current game screenshot. "
                "Use this tool to inspect the game world, "
                "buildings, menus and user interface. "
                "All screen coordinates are relative "
                "to the game window."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False
            }
        },
        {
            "name": "move_mouse",
            "description": (
                "Move the mouse to a position inside "
                "the game window without clicking. "
                "Use this to inspect tiles, buildings "
                "and tooltips."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {
                        "type": "integer",
                        "minimum": 0,
                        "description": (
                            "Horizontal pixel coordinate."
                        )
                    },
                    "y": {
                        "type": "integer",
                        "minimum": 0,
                        "description": (
                            "Vertical pixel coordinate."
                        )
                    }
                },
                "required": ["x", "y"],
                "additionalProperties": False
            }
        },
        {
            "name": "click",
            "description": (
                "Click a position inside the game window. "
                "Use this to select buildings, interact "
                "with menus or place buildings on hex tiles. "
                "Inspect the current screenshot before "
                "choosing a position."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {
                        "type": "integer",
                        "minimum": 0,
                        "description": (
                            "Horizontal pixel coordinate."
                        )
                    },
                    "y": {
                        "type": "integer",
                        "minimum": 0,
                        "description": (
                            "Vertical pixel coordinate."
                        )
                    },
                    "button": {
                        "type": "string",
                        "enum": ["left", "right"],
                        "description": (
                            "Mouse button to click."
                        )
                    }
                },
                "required": ["x", "y", "button"],
                "additionalProperties": False
            }
        },
        {
            "name": "press_key",
            "description": (
                "Press an allowed keyboard key. "
                "W moves the camera up, "
                "A moves it left, "
                "S moves it down, "
                "D moves it right. "
                "Escape may close menus or cancel "
                "the current selection."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {
                        "type": "string",
                        "enum": [
                            "w",
                            "a",
                            "s",
                            "d",
                            "esc"
                        ]
                    }
                },
                "required": ["key"],
                "additionalProperties": False
            }
        },
        {
            "name": "wait",
            "description": (
                "Wait while the game continues running. "
                "Use this to allow production, transport "
                "or other game processes to progress."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "seconds": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 30
                    }
                },
                "required": ["seconds"],
                "additionalProperties": False
            }
        }
    ]

    @classmethod
    def get_definitions(cls):

        return deepcopy(cls.DEFINITIONS)

    @classmethod
    def get_tool_names(cls):

        return [
            tool["name"]
            for tool in cls.DEFINITIONS
        ]

    @classmethod
    def get_definition(cls, name):

        for tool in cls.DEFINITIONS:

            if tool["name"] == name:

                return deepcopy(tool)

        raise ValueError(
            f"Unknown tool definition: {name}"
        )

    @classmethod
    def to_json(cls):

        return json.dumps(
            cls.get_definitions(),
            indent=4,
            ensure_ascii=False
        )

if __name__ == "__main__":

    from agents.tool_registry import ToolRegistry

    definitions = ToolDefinitions()

    print("\n========== TOOL DEFINITIONS ==========")

    for name in definitions.get_tool_names():

        print(f"Tool: {name}")

    print("\n========== REGISTRY COMPATIBILITY ==========")

    registry = ToolRegistry(client=None)

    registered_tools = set(
        registry.get_available_tools()
    )

    defined_tools = set(
        definitions.get_tool_names()
    )

    print(f"Registered tools: {len(registered_tools)}")
    print(f"Defined tools: {len(defined_tools)}")

    if registered_tools != defined_tools:

        raise RuntimeError(
            "Tool definitions do not match registry!"
        )

    print("Registry compatibility: PASS")

    print("\n========== EXAMPLE TOOL DEFINITION ==========")

    print(
        json.dumps(
            definitions.get_definition("click"),
            indent=4
        )
    )

    print("\n========== JSON EXPORT ==========")

    with open(
        "agent_tools.json",
        "w",
        encoding="utf-8"
    ) as file:

        file.write(definitions.to_json())

    print("Exported: agent_tools.json")

    print("\nTool definitions test successful!")