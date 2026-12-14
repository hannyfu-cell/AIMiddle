from game.tile_boundary import TileBoundary


class MultiDirectionBoundary:
    DIRECTIONS = {
        "TOP": (0, -1),
        "TOP_RIGHT": (1, -1),
        "RIGHT": (1, 0),
        "BOTTOM_RIGHT": (1, 1),
        "BOTTOM": (0, 1),
        "BOTTOM_LEFT": (-1, 1),
        "LEFT": (-1, 0),
        "TOP_LEFT": (-1, -1)
    }

    def __init__(self):
        self.boundary = TileBoundary()

    def find_boundaries(self, x, y, step=5, max_steps=100,
                        validation_rounds=3, check_interval=10):
        self.boundary.tile_info.controller.activate()
        return self.boundary.find_boundaries(
            x=x, y=y, directions=self.DIRECTIONS,
            step=step, max_steps=max_steps,
            validation_rounds=validation_rounds,
            check_interval=check_interval
        )


if __name__ == "__main__":
    detector = MultiDirectionBoundary()
    detector.boundary.tile_info.controller.activate()
    width, height = detector.boundary.get_window_size()
    try:
        result = detector.find_boundaries(width // 2, height // 2)
        print("\n========== MULTI-DIRECTION RESULT ==========")
        for key, value in result.items():
            if key != "boundaries":
                print(f"{key}: {value}")
        for name, boundary in result["boundaries"].items():
            print(f"\nDirection: {name}")
            for key, value in boundary.items():
                print(f"  {key}: {value}")
    except (ValueError, RuntimeError) as error:
        print("\n========== MULTI-DIRECTION SEARCH FAILED ==========")
        print(error)
        raise SystemExit(1)
