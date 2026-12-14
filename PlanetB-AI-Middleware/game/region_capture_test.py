
import time

from game.game_controller import GameController


if __name__ == "__main__":

    controller = GameController()

    controller.activate()

    width = controller.game.width
    height = controller.game.height

    # Move mouse to the center of the map
    controller.move_mouse(
        width // 2,
        height // 2
    )

    time.sleep(0.5)

    # Calculate coordinate information region
    region_x = 0
    region_y = int(height * 0.96)

    region_width = int(width * 0.145)
    region_height = height - region_y

    print("\n========== REGION CAPTURE TEST ==========")

    print("Window size:", width, height)

    print(
        "Region size:",
        region_width,
        region_height
    )

    for attempt in range(1, 4):

        print(f"\nTest {attempt}/3")

        start = time.perf_counter()

        full_image = controller.capture_screen()

        full_duration = time.perf_counter() - start

        start = time.perf_counter()

        region_image = controller.capture_region(
            region_x,
            region_y,
            region_width,
            region_height
        )

        region_duration = time.perf_counter() - start

        print(
            f"Full screenshot: "
            f"{full_duration:.4f} seconds"
        )

        print(
            f"Region screenshot: "
            f"{region_duration:.4f} seconds"
        )

        print(
            f"Time saved: "
            f"{full_duration - region_duration:.4f} seconds"
        )

    # Save region for visual verification
    region_image = region_image.resize((
        region_image.width * 4,
        region_image.height * 4
    ))

    region_image.save("region_capture_test.png")

    print("\nSaved: region_capture_test.png")
