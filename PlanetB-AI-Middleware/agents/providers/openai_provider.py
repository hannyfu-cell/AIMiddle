import os
import json
import base64
import time

from io import BytesIO
from pathlib import Path

from PIL import Image
from dotenv import load_dotenv
from openai import OpenAI

from agents.providers.base_provider import BaseProvider


class OpenAIProvider(BaseProvider):

    def __init__(self, model=None):

        project_root = Path(__file__).resolve().parents[2]

        load_dotenv(project_root / ".env")

        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:

            raise RuntimeError(
                "OPENAI_API_KEY is not configured!"
            )

        if model is None:

            model = os.getenv("OPENAI_MODEL")

        super().__init__(model)

        self.client = OpenAI(
            api_key=api_key,
            timeout=120.0,
            max_retries=0
        )

        self.last_usage = None

    # ==========================================
    # PROVIDER INFORMATION
    # ==========================================

    def get_provider_name(self):

        return "OpenAI"

    # ==========================================
    # IMAGE ENCODING
    # ==========================================

    def encode_image(self, image):

        if not isinstance(image, Image.Image):

            raise ValueError(
                "Expected a PIL image!"
            )

        buffer = BytesIO()

        image.convert("RGB").save(
            buffer,
            format="PNG"
        )

        encoded = base64.b64encode(
            buffer.getvalue()
        ).decode("utf-8")

        return f"data:image/png;base64,{encoded}"

    # ==========================================
    # IMAGE INPUT
    # ==========================================

    def create_image_input(self, image, prompt):

        return [
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": prompt
                    },
                    {
                        "type": "input_image",
                        "image_url": self.encode_image(image),
                        "detail": "high"
                    }
                ]
            }
        ]

    # ==========================================
    # TOKEN USAGE
    # ==========================================

    def record_usage(self, response, duration):

        usage = response.usage

        self.last_usage = {
            "input_tokens": (
                usage.input_tokens if usage else None
            ),
            "output_tokens": (
                usage.output_tokens if usage else None
            ),
            "total_tokens": (
                usage.total_tokens if usage else None
            ),
            "duration_seconds": round(duration, 3)
        }

        return self.last_usage

    # ==========================================
    # API RESPONSE VALIDATION
    # ==========================================

    def validate_response(self, response):

        if response.status != "completed":

            raise RuntimeError(
                f"API response not completed: "
                f"{response.status}"
            )

    # ==========================================
    # IMAGE ANALYSIS
    # ==========================================

    def analyze_image(self, image, prompt):

        self.last_usage = None

        start = time.perf_counter()

        response = self.client.responses.create(
            model=self.model,
            instructions=(
                "You are an AI agent analyzing the game "
                "Plan B: Terraform. "
                "Describe only what can reasonably be "
                "identified from the screenshot. "
                "Clearly indicate uncertainty. "
                "Do not invent resources, buildings "
                "or game statistics."
            ),
            input=self.create_image_input(
                image,
                prompt
            ),
            max_output_tokens=1500,
            store=False
        )

        duration = time.perf_counter() - start

        usage = self.record_usage(
            response,
            duration
        )

        self.validate_response(response)

        analysis = response.output_text

        if not analysis.strip():

            raise RuntimeError(
                "Model returned no image analysis!"
            )

        return {
            "success": True,
            "provider": self.get_provider_name(),
            "model": response.model,
            "analysis": analysis,
            "usage": usage
        }

    # ==========================================
    # TOOL CONVERSION
    # ==========================================

    def convert_tools(self, tools):

        return [
            {
                "type": "function",
                "name": tool["name"],
                "description": tool["description"],
                "parameters": tool["parameters"],
                "strict": True
            }
            for tool in tools
        ]

    # ==========================================
    # ACTION DECISION
    # ==========================================

    def decide_action(
        self,
        image,
        objective,
        tools,
        history=None
    ):

        if not tools:

            raise ValueError(
                "No tools available!"
            )

        self.last_usage = None

        if history is None:

            history = []

        prompt = (
            f"Current objective:\n{objective}\n\n"
            f"Screenshot dimensions:\n"
            f"{image.width} x {image.height}\n\n"
            f"Previous actions:\n"
            f"{json.dumps(history, ensure_ascii=False)}\n\n"
            "Inspect the screenshot and choose exactly "
            "one appropriate tool action."
        )

        start = time.perf_counter()

        response = self.client.responses.create(
            model=self.model,
            instructions=(
                "You are an AI agent playing "
                "Plan B: Terraform. "
                "Use only the provided tools. "
                "Coordinates are relative to the original "
                "game screenshot. "
                "The top-left corner is (0, 0). "
                "Do not click outside the screenshot. "
                "Avoid destructive actions unless "
                "explicitly required by the objective. "
                "If uncertain, observe instead of guessing."
            ),
            input=self.create_image_input(
                image,
                prompt
            ),
            tools=self.convert_tools(tools),
            tool_choice="required",
            parallel_tool_calls=False,
            max_output_tokens=1500,
            store=False
        )

        duration = time.perf_counter() - start

        self.record_usage(
            response,
            duration
        )

        self.validate_response(response)

        calls = [
            item
            for item in response.output
            if item.type == "function_call"
        ]

        if len(calls) != 1:

            raise RuntimeError(
                "Expected exactly one tool call!"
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

        arguments = json.loads(call.arguments)

        if not isinstance(arguments, dict):

            raise RuntimeError(
                "Invalid tool arguments!"
            )

        return {
            "name": call.name,
            "arguments": arguments
        }

    # ==========================================
    # CONNECTION CLEANUP
    # ==========================================

    def close(self):

        self.client.close()