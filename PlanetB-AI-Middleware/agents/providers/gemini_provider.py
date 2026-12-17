import os
import json
import time

import httpx2

from copy import deepcopy
from io import BytesIO
from pathlib import Path

from PIL import Image
from dotenv import load_dotenv

from google import genai
from google.genai import types

from agents.providers.base_provider import BaseProvider


class GeminiProvider(BaseProvider):

    COORDINATE_TOOLS = {
        "move_mouse",
        "click"
    }

    COORDINATE_SCALE = 1000

    def __init__(self, model=None):

        project_root = Path(__file__).resolve().parents[2]

        load_dotenv(project_root / ".env")

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not configured!"
            )

        if model is None:
            model = os.getenv("GEMINI_MODEL")

        super().__init__(model)

        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=120000,
                retry_options=types.HttpRetryOptions(attempts=1)
            )
        )

        self.last_usage = None
        self.last_raw_decision = None

    # ==========================================
    # PROVIDER INFORMATION
    # ==========================================

    def generate_content(self, **kwargs):
        """One SDK attempt; normalize transient transport errors."""
        try:
            return self.client.models.generate_content(**kwargs)
        except httpx2.TimeoutException as error:
            raise TimeoutError("Gemini request timed out!") from error
        except httpx2.NetworkError as error:
            raise ConnectionError("Gemini network request failed!") from error

    def get_provider_name(self):

        return "Google Gemini"

    # ==========================================
    # IMAGE ENCODING
    # ==========================================

    def encode_image(self, image):

        if not isinstance(image, Image.Image):
            raise ValueError("Expected a PIL image!")

        buffer = BytesIO()

        image.convert("RGB").save(
            buffer,
            format="PNG"
        )

        return types.Part.from_bytes(
            data=buffer.getvalue(),
            mime_type="image/png"
        )

    # ==========================================
    # TOKEN USAGE
    # ==========================================

    def record_usage(self, response, duration):

        usage = response.usage_metadata

        self.last_usage = {
            "input_tokens": (
                usage.prompt_token_count
                if usage else None
            ),
            "output_tokens": (
                usage.candidates_token_count
                if usage else None
            ),
            "thinking_tokens": (
                getattr(usage, "thoughts_token_count", None)
                if usage else None
            ),
            "total_tokens": (
                usage.total_token_count
                if usage else None
            ),
            "duration_seconds": round(duration, 3)
        }

        return self.last_usage

    # ==========================================
    # RESPONSE VALIDATION
    # ==========================================

    def validate_response(self, response):

        if not response.candidates:
            raise RuntimeError(
                "Gemini returned no response candidates!"
            )

        candidate = response.candidates[0]

        if candidate.finish_reason != types.FinishReason.STOP:
            raise RuntimeError(
                f"Unexpected finish reason: "
                f"{candidate.finish_reason}"
            )

    # ==========================================
    # IMAGE ANALYSIS
    # ==========================================

    def analyze_image(self, image, prompt):

        self.last_usage = None

        start = time.perf_counter()

        response = self.generate_content(
            model=self.model,
            contents=[
                prompt,
                self.encode_image(image)
            ],
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are an AI agent analyzing "
                    "Plan B: Terraform. "
                    "Describe only what can reasonably "
                    "be identified from the screenshot. "
                    "Clearly indicate uncertainty. "
                    "Do not invent resources, buildings "
                    "or game statistics."
                ),
                max_output_tokens=1500
            )
        )

        duration = time.perf_counter() - start

        usage = self.record_usage(
            response,
            duration
        )

        self.validate_response(response)

        analysis = response.text

        if not analysis or not analysis.strip():
            raise RuntimeError(
                "Gemini returned no image analysis!"
            )

        return {
            "success": True,
            "provider": self.get_provider_name(),
            "model": (
                getattr(response, "model_version", None)
                or self.model
            ),
            "analysis": analysis,
            "usage": usage
        }

    # ==========================================
    # NORMALIZED COORDINATE CONVERSION
    # ==========================================

    @classmethod
    def normalized_to_pixel(
        cls,
        nx,
        ny,
        width,
        height
    ):

        if type(nx) is not int or type(ny) is not int:
            raise ValueError(
                "Normalized coordinates must be integers!"
            )

        if type(width) is not int or type(height) is not int:
            raise ValueError(
                "Image dimensions must be integers!"
            )

        if width <= 0 or height <= 0:
            raise ValueError(
                "Invalid image dimensions!"
            )

        if not (
            0 <= nx <= cls.COORDINATE_SCALE
            and 0 <= ny <= cls.COORDINATE_SCALE
        ):
            raise ValueError(
                "Normalized coordinates outside range!"
            )

        x = round(
            nx / cls.COORDINATE_SCALE * (width - 1)
        )

        y = round(
            ny / cls.COORDINATE_SCALE * (height - 1)
        )

        return x, y

    # ==========================================
    # NORMALIZED TOOL DEFINITIONS
    # ==========================================

    @classmethod
    def prepare_tools(cls, tools):

        prepared = deepcopy(tools)

        for tool in prepared:

            if tool["name"] not in cls.COORDINATE_TOOLS:
                continue

            properties = tool["parameters"]["properties"]

            properties["x"] = {
                "type": "integer",
                "minimum": 0,
                "maximum": cls.COORDINATE_SCALE,
                "description": (
                    "Normalized horizontal coordinate. "
                    "0 is the left edge, "
                    "1000 is the right edge."
                )
            }

            properties["y"] = {
                "type": "integer",
                "minimum": 0,
                "maximum": cls.COORDINATE_SCALE,
                "description": (
                    "Normalized vertical coordinate. "
                    "0 is the top edge, "
                    "1000 is the bottom edge."
                )
            }

        return prepared

    # ==========================================
    # GEMINI TOOL CONVERSION
    # ==========================================

    def convert_tools(self, tools):

        declarations = []

        prepared = self.prepare_tools(tools)

        for tool in prepared:

            declaration = types.FunctionDeclaration(
                name=tool["name"],
                description=tool["description"],
                parameters_json_schema=tool["parameters"]
            )

            declarations.append(declaration)

        return [
            types.Tool(
                function_declarations=declarations
            )
        ]

    # ==========================================
    # ACTION ARGUMENT CONVERSION
    # ==========================================

    @classmethod
    def convert_action_arguments(
        cls,
        tool_name,
        arguments,
        width,
        height
    ):

        if not isinstance(arguments, dict):
            raise ValueError(
                "Tool arguments must be a dictionary!"
            )

        converted = deepcopy(arguments)

        if tool_name not in cls.COORDINATE_TOOLS:
            return converted

        if "x" not in converted or "y" not in converted:
            raise ValueError(
                "Missing coordinate arguments!"
            )

        x, y = cls.normalized_to_pixel(
            converted["x"],
            converted["y"],
            width,
            height
        )

        converted["x"] = x
        converted["y"] = y

        return converted

    # ==========================================
    # ACTION DECISION
    # ==========================================

    def decide_action(
        self,
        image,
        objective,
        tools,
        history=None,
        memory=None
    ):

        self.last_usage = None
        self.last_raw_decision = None

        if not tools:
            raise ValueError("No tools available!")

        if not isinstance(image, Image.Image):
            raise ValueError("Expected a PIL image!")

        if history is None:
            history = []

        memory_context = ""
        if memory is not None:
            # Keep recent decisions and omit duplicated memory payloads.
            recent = []
            for entry in history[-10:]:
                item = {key: deepcopy(entry[key]) for key in
                        ("step", "decision", "status", "error") if key in entry}
                if item.get("status") == "MEMORY_EXECUTED":
                    decision = item.get("decision", {})
                    decision.get("arguments", {}).pop("value", None)
                recent.append(item)
            history = recent
            memory_context = (
                "Current working memory (agent-reported, not verified):\n"
                + json.dumps(memory, ensure_ascii=False) + "\n\n"
                "Store useful new observations with remember. "
                "Use stored findings instead of repeating inspections. "
                "Treat changing game values as historical observations.\n\n"
            )

        prompt = (
            f"{memory_context}"
            f"Current objective:\n{objective}\n\n"
            f"Previous actions "
            f"(coordinates in pixels):\n"
            f"{json.dumps(history, ensure_ascii=False)}\n\n"
            "Inspect the screenshot and choose exactly "
            "one appropriate tool action.\n\n"
            "For move_mouse and click, always return "
            "NORMALIZED coordinates, NOT pixels.\n"
            "Top-left: (0, 0)\n"
            "Bottom-right: (1000, 1000)\n"
            "Screen center: (500, 500)\n"
            "Normalize both axes independently."
        )

        start = time.perf_counter()

        response = self.generate_content(
            model=self.model,
            contents=[
                prompt,
                self.encode_image(image)
            ],
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are an AI agent playing "
                    "Plan B: Terraform. "
                    "Use only the provided tools. "
                    "All mouse coordinates must be "
                    "normalized integers from 0 to 1000. "
                    "Never return pixel coordinates. "
                    "Avoid destructive actions unless "
                    "explicitly required by the objective. "
                    "If uncertain, observe instead "
                    "of guessing."
                ),
                tools=self.convert_tools(tools),
                tool_config=types.ToolConfig(
                    function_calling_config=(
                        types.FunctionCallingConfig(
                            mode="ANY"
                        )
                    )
                ),
                automatic_function_calling=(
                    types.AutomaticFunctionCallingConfig(
                        disable=True
                    )
                ),
                max_output_tokens=1500
            )
        )

        duration = time.perf_counter() - start

        self.record_usage(
            response,
            duration
        )

        self.validate_response(response)

        calls = response.function_calls or []

        if len(calls) != 1:
            raise RuntimeError(
                f"Expected exactly one tool call, "
                f"received {len(calls)}!"
            )

        call = calls[0]

        allowed_names = {
            tool["name"]
            for tool in tools
        }

        if call.name not in allowed_names:
            raise RuntimeError(
                f"Unknown tool returned: {call.name}"
            )

        arguments = dict(call.args or {})

        self.last_raw_decision = {
            "name": call.name,
            "arguments": deepcopy(arguments)
        }

        converted_arguments = self.convert_action_arguments(
            call.name,
            arguments,
            image.width,
            image.height
        )

        return {
            "name": call.name,
            "arguments": converted_arguments
        }

    # ==========================================
    # CONNECTION CLEANUP
    # ==========================================

    def close(self):

        self.client.close()