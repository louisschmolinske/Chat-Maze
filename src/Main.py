from GameLoop import Game

from pathlib import Path
import multiprocessing
import logging as log 
import os, datetime


def display_chat(connection_queue : multiprocessing.Queue):
    """
    Creates and shows a pygame chat window.
    * Note: This method must to be started on a separate process
    * in order to display the window correctly.

    Args:
        connection_queue (multiprocessing.Queue):
            A queue to retrieve data from other processes.
    """

    from ChatScreen import ChatScreen

    chat_window = ChatScreen(caption= 'Chat_Leap: AI', monitor_number= 2)

    running = True
    while (running):
        chat_window.update()

        running = not chat_window.is_quit
        
        # Processing incoming data
        if (connection_queue.empty()):
            continue

        data = connection_queue.get()
        for key in data.keys():
            if (key == 'MESSAGE'):
                if (data['MESSAGE'] == None):
                    running = False
                    break
                message_text = data['MESSAGE'][0]
                author = data['MESSAGE'][1]
                if (message_text == 'CLEAR'):
                    chat_window.clear_chat()
                    continue
                
                chat_window.add_message(message_text, author)
                continue

            if (key == 'TIMER'):
                if (data[key] == 'SET'):
                    chat_window.set_timer()
                elif (data[key] == 'STOP'):
                    chat_window.stop_timer()
                continue

    chat_window.close()


def display_maze(maze_data_queue : multiprocessing.Queue):
    """
    A method for showing additional pygame window.

    Args:
        maze_data_queue (multiprocessing.Queue):
            The queue to get data to display from.
    """

    from MazeScreen import MazeScreen

    maze_window = MazeScreen(monitor_number= 3)

    running = True
    while (running):
        maze_window.update()

        running = not maze_window.is_quit

        if (maze_data_queue.empty()):
            continue

        # Processing queue's data
        data = maze_data_queue.get()

        # Updating player's instance shared by GameLoop
        maze_window.player = data['PLAYER']
        maze_window.opponent = data['OPPONENT']

        # same with it's _gameStats
        maze_window.maze = data['STATS']['MAZE']
        maze_window.update_debuffs(data['STATS']['DEBUFFS'])
        # Adding a char hint, if one should be provided
        if (data['HINT']):
            maze_window.add_char_hint(data['STATS']['DEBUFFS']['HINT'])

        # Removing additional UI elements
        if (data['NOTE'] == 'CLEAR'):
            maze_window.remove_notes()
            maze_window.clear_char_hints()

        # or adding a note with some text if requested :3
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


def setup_logger():
    
    logging_dir = Path(__file__).parent / "logs"
    
    os.makedirs(logging_dir, exist_ok=True)
    
    date = datetime.date.today().strftime('%Y_%m_%d')
    
    log_file_name = "chatmaze_" + date +".log"
    
    log_file_path = logging_dir / log_file_name
    
    logger = log.getLogger("ChatMaze")
    logger.setLevel(log.DEBUG)
    
    file_handler = log.FileHandler(filename=log_file_path, encoding='utf-8', delay=False)
    
    formatter = log.Formatter('%(asctime)s - %(threadName)s - %(name)s - %(levelname)s - %(message)s')
    
    file_handler.setFormatter(formatter)
    
    logger.addHandler(file_handler)


if __name__ == "__main__":
    
    setup_logger()
    
    main_logger = log.getLogger("ChatMaze.Main")
    
    maze_data_queue = multiprocessing.Queue()
    maze_window_process = multiprocessing.Process(
                            target= display_maze,
                            kwargs= {
                                "maze_data_queue": maze_data_queue
                            })
    maze_window_process.start()

    opponent_chat_queue = multiprocessing.Queue()
    opponent_chat_process = multiprocessing.Process(
        target= display_chat,
        kwargs= {
            "connection_queue": opponent_chat_queue
        }
    )
    opponent_chat_process.start()

    game = Game(maze_data_queue, opponent_chat_queue)
    
    main_logger.info('ChatMaze started')
    game.run()
    
    

    main_logger.info('ChatMaze closed')
    game.close()
    

    opponent_chat_process.join()
    opponent_chat_process.close()
    maze_window_process.join()
    maze_window_process.close()
