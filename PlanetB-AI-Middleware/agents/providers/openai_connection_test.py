import time

from agents.providers.openai_provider import OpenAIProvider


def main():

    provider = OpenAIProvider()

    try:

        print("\n========== PROVIDER INFORMATION ==========")

        print(provider.get_info())

        print("\n========== OPENAI API CONNECTION ==========")

        print("Sending test request...")

        start = time.perf_counter()

        response = provider.client.responses.create(
            model=provider.get_model_name(),
            input=(
                "Reply with exactly this text: "
                "PlanetB AI connection successful!"
            ),
            max_output_tokens=256,
            store=False
        )

        duration = time.perf_counter() - start

        provider.validate_response(response)

        print("\n========== MODEL RESPONSE ==========")

        print(response.output_text)

        print(f"Actual model: {response.model}")

        print("\n========== TOKEN USAGE ==========")

        usage = provider.record_usage(
            response,
            duration
        )

        for key, value in usage.items():

            print(f"{key}: {value}")

        if not response.output_text.strip():

            raise RuntimeError(
                "Model returned an empty response!"
            )

        print("\nOpenAI connection test successful!")

    except Exception as error:

        print(f"\nERROR: {error}")

        raise SystemExit(1)

    finally:

        provider.close()


if __name__ == "__main__":

    main()