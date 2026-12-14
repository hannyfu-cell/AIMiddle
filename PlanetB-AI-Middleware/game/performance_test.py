
import time

from game.tile_info import TileInfo


def measure(name, function):

    start = time.perf_counter()

    result = function()

    duration = time.perf_counter() - start

    print(f"{name}: {duration:.4f} seconds")

    return result


if __name__ == "__main__":

    tile_info = TileInfo()

    controller = tile_info.controller

    game = controller.game

    x = game.width // 2
    y = game.height // 2

    print("\n========== PERFORMANCE TEST ==========")

    for attempt in range(1, 4):

        print(f"\nTest {attempt}/3")

        measure(
            "Window activation",
            controller.activate
        )

        measure(
            "Mouse movement",
            lambda: controller.move_mouse(x, y)
        )

        measure(
            "Screenshot capture",
            controller.capture_screen
        )

        result = measure(
            "Complete tile recognition",
            lambda: tile_info.get_tile_info(x, y)
        )

        print(result)

    print("\nPerformance test completed!")
