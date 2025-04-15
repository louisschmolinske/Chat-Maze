from ChatScreen import ChatScreen
from MazeScreen import MazeScreen
from Player import Player
import multiprocessing

def run_chat():
    chat_window = ChatScreen()

    chat_window.add_message("Hello there OwO")
    chat_window.add_message("Oh, hi o/ How are you buddy? I hope everything is alright. What do you think about the weather today? Isn't it wonderful?", "Larry")
    chat_window.add_message("Hello! I'm Emu Otori!", "Emu Otori")

    is_running = True

    while (is_running):
        chat_window.update()
        is_running =  not chat_window.is_quit

    chat_window.close()

def run_maze():
    maze_window = MazeScreen()

    maze_window.maze = [
    [
        [ 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 ],
        [ 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1 ],
        [ 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1 ],
        [ 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 ],
        [ 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 ]
      ],
      [ 1, 1 ],
      [ 15, 14 ]]
    maze_window.player = Player(maze_window.maze[1])
    maze_window.opponent = Player(maze_window.maze[1])
    maze_window.opponent.set_position([14, 14])

    maze_window._applied_debuffs = {
        "ROTATION": 0,
        "BLINDNESS": [[0, 17], [5, 4]],
        "INVISIBILITY": [5, 5],
        "HINT": ''
    }

    is_running = True

    while (is_running):
        maze_window.update()
        is_running = not maze_window.is_quit

    maze_window.close

if (__name__ == '__main__'):
    multiprocessing.Process(target= run_chat).start()
    multiprocessing.Process(target= run_maze).start()
