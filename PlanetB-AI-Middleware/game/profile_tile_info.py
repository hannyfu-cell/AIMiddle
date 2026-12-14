
import cProfile
import pstats

from game.tile_info import TileInfo


if __name__ == "__main__":

    tile_info = TileInfo()

    controller = tile_info.controller

    game = controller.game

    x = game.width // 2
    y = game.height // 2

    controller.activate()

    profiler = cProfile.Profile()

    print("\nStarting detailed performance test...")

    profiler.enable()

    for attempt in range(3):

        result = tile_info.get_tile_info(x, y)

        print(result)

    profiler.disable()

    print("\n========== PROFILING RESULTS ==========")

    stats = pstats.Stats(profiler)

    stats.strip_dirs()

    stats.sort_stats("cumulative")

    stats.print_stats(30)
