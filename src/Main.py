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
        maze_window.player = data['PLAYER']
        # _gameStats from GameLoop
        maze_window.maze = data['STATS']['MAZE']
        maze_window.update_debuffs(data['STATS']['DEBUFFS'])
        if (data['STATS']['DEBUFFS']['HINT'] != ''):
            maze_window.add_char_hint(data['STATS']['DEBUFFS']['HINT'])
        # Removing additional UI elements if requested
        if (data['NOTE'] == 'CLEAR'):
            maze_window.remove_notes()
            maze_window.clear_char_hints()
        # A note with some text :3
        elif (data['NOTE'] != None):
            maze_window.remove_notes()
            maze_window.add_note(data['NOTE'][0],
                                 data['NOTE'][1],
                                 data['NOTE'][2],
                                 data['NOTE'][3],
                                 show_close_hint= False)
        # ChatScreen's is_quit
        running = not data['RUN']
    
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
