
from game.game_controller import GameController


def capture_map_region():
    controller = GameController()

    # Capture the complete game screen
    image = controller.capture_screen()

    # Crop a clear section of the map
    map_region = image.crop((
        520,  # Left
        200,  # Top
        1400, # Right
        800   # Bottom
    ))

    map_region.save("map_region.png")

    print("Map region captured!")
    print("Original resolution:", image.size)
    print("Map region resolution:", map_region.size)


if __name__ == "__main__":
    capture_map_region()
