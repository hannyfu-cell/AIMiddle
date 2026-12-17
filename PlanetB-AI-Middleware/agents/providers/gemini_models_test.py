from agents.providers.gemini_provider import GeminiProvider


def main():

    provider = GeminiProvider()

    try:

        print("\n========== GEMINI MODEL LIST ==========")

        print("Requesting available models...", flush=True)

        models = provider.client.models.list()

        count = 0

        for model in models:

            print(model.name, flush=True)

            count += 1

        print(f"\nAvailable models: {count}")

        print("\nGemini model list test successful!")

    except KeyboardInterrupt:

        print("\nTest interrupted!")

    except Exception as error:

        print(f"\nERROR: {error}")

    finally:

        provider.close()


if __name__ == "__main__":

    main()