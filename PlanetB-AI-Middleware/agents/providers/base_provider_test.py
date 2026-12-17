from agents.providers.base_provider import BaseProvider


class TestProvider(BaseProvider):

    def get_provider_name(self):

        return "TestProvider"

    def analyze_image(self, image, prompt):

        return {
            "success": True,
            "analysis": "Simulated image analysis"
        }

    def decide_action(
        self,
        image,
        objective,
        tools,
        history=None
    ):

        return {
            "name": "wait",
            "arguments": {
                "seconds": 2
            }
        }


def main():

    print("\n========== PROVIDER INITIALIZATION ==========")

    provider = TestProvider("test-model")

    print(provider.get_info())

    print("\n========== IMAGE ANALYSIS ==========")

    result = provider.analyze_image(
        image=None,
        prompt="Describe the game."
    )

    print(result)

    print("\n========== ACTION DECISION ==========")

    decision = provider.decide_action(
        image=None,
        objective="Inspect the planet.",
        tools=[]
    )

    print(decision)

    print("\n========== ABSTRACT CLASS TEST ==========")

    try:

        BaseProvider("test-model")

    except TypeError:

        print("Abstract class protection: PASS")

    else:

        raise RuntimeError(
            "Abstract class protection failed!"
        )

    print("\n========== INVALID MODEL TEST ==========")

    try:

        TestProvider("")

    except ValueError as error:

        print(f"Correctly rejected: {error}")

    else:

        raise RuntimeError(
            "Invalid model was not rejected!"
        )

    print("\nBaseProvider test successful!")


if __name__ == "__main__":

    main()