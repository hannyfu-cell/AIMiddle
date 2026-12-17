import time

from google.genai import types

from agents.providers.gemini_provider import GeminiProvider


def main():

    provider = GeminiProvider()

    try:

        print("\n========== PROVIDER INFORMATION ==========")

        print(provider.get_info())

        print("\n========== GEMINI API CONNECTION ==========")

        print("Sending test request...")

        start = time.perf_counter()

        response = provider.client.models.generate_content(
            model=provider.get_model_name(),
            contents=(
                "Reply with exactly this text: "
                "PlanetB AI connection successful!"
            ),
            config=types.GenerateContentConfig(
                max_output_tokens=512
            )
        )

        duration = time.perf_counter() - start

        usage = provider.record_usage(
            response,
            duration
        )

        provider.validate_response(response)

        print("\n========== MODEL RESPONSE ==========")

        print(response.text)

        print(
            f"Actual model: "
            f"{getattr(response, 'model_version', None)}"
        )

        print("\n========== TOKEN USAGE ==========")

        for key, value in usage.items():

            print(f"{key}: {value}")

        if not response.text or not response.text.strip():

            raise RuntimeError(
                "Model returned an empty response!"
            )

        print("\nGemini connection test successful!")

    except Exception as error:

        print(f"\nERROR: {error}")

        raise SystemExit(1)

    finally:

        provider.close()


if __name__ == "__main__":

    main()