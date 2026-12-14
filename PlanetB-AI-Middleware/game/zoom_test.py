
from game.zoom_controller import ZoomController


if __name__ == "__main__":

    zoom = ZoomController()

    zoom.center_mouse()

    for level in range(11):

        print(f"\nZoom level: {level}")

        view = zoom.view_detector.detect_view()

        print(view)

        screenshot = zoom.controller.capture_screen()

        filename = f"zoom_level_{level:02d}.png"

        screenshot.save(filename)

        print(f"Saved: {filename}")

        if level < 10:

            zoom.zoom_in(1)

    print("\nZoom test completed!")
