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
    while (running):
        maze_window.update()

        running = not maze_window.is_quit

        if (game_data_queue.empty()):
            continue

        data = game_data_queue.get()
        # Shared player's instance from GameLoop
        maze_window.player = data[0]
        # _gameStats from GameLoop
        maze_window.maze = data[1][0]
        maze_window.APPLIED_DEBUFFS['BLINDNESS'] = data[1][1]['BLINDNESS']
        maze_window.APPLIED_DEBUFFS['INVISIBILITY'] = data[1][1]['INVISIBILITY']
        # ChatScreen's is_quit
        running = not data[2]
    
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
