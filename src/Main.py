from GameLoop import Game
import multiprocessing

def display_maze(game_data_queue : multiprocessing.Queue):
    """
    A method for showing additional pygame window.

    Args:
        game_data_queue (multiprocessing.Queue):
            The queue to get data to display from.
    """
    from MazeScreen import MazeScreen

    maze_window = MazeScreen()

    running = True
    render_distance = 17
    while (running):
        maze_window.update(render_distance)

        running = not maze_window.is_quit

        if (game_data_queue.empty()):
            continue

        data = game_data_queue.get()
        maze_window.player = data[0]
        maze_window.maze = data[1]
        render_distance = data[2]
        running = not data[3]
    
    maze_window.close()

if __name__ == "__main__":
    game_data_queue = multiprocessing.Queue()

    game = Game(game_data_queue)
    maze_window_process = multiprocessing.Process(
                            target= display_maze,
                            kwargs= {
                                "game_data_queue": game_data_queue
                            })
    
    maze_window_process.start()
    game.run()

    game.close()
    maze_window_process.join()
    maze_window_process.close()
