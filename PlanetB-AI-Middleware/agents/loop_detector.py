class LoopDetector:

    def __init__(
        self,
        max_repetitions=2,
        position_tolerance=10
    ):

        if type(max_repetitions) is not int or max_repetitions < 1:
            raise ValueError("Invalid repetition limit!")

        if type(position_tolerance) is not int or position_tolerance < 0:
            raise ValueError("Invalid position tolerance!")

        self.max_repetitions = max_repetitions
        self.position_tolerance = position_tolerance

    def is_similar(self, first, second):

        if first["name"] != second["name"]:
            return False

        if first["name"] != "move_mouse":
            return False

        a = first["arguments"]
        b = second["arguments"]

        distance_squared = (
            (a["x"] - b["x"]) ** 2
            + (a["y"] - b["y"]) ** 2
        )

        return distance_squared <= self.position_tolerance ** 2

    def count_repetitions(self, decision, history):

        if decision["name"] != "move_mouse":
            return 0

        repetitions = 0

        for entry in reversed(history):

            # Rejected actions did not change the game.
            if entry.get("status") == "REJECTED":
                continue

            if entry.get("executed") is not True:
                break

            previous = entry["decision"]

            if not self.is_similar(decision, previous):
                break

            repetitions += 1

        return repetitions

    def validate(self, decision, history):

        repetitions = self.count_repetitions(
            decision,
            history
        )

        if repetitions >= self.max_repetitions:

            raise ValueError(
                "Loop detected: repeated mouse movement "
                "to approximately the same position. "
                "Inspect the current observation, use "
                "information already discovered, and "
                "choose a different productive action."
            )

        return True