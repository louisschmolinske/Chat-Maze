from AudioHandler import AudioHandler
from ChatGPT_Client import ApiClientCreator
from ChatGPT_Controller import ChatGPT
from ChatScreen import ChatScreen
from CommandHandler import Command
from GameHandler import GameHandler
from Player import Player
import openai
import queue, threading
import random
import time
import logging as log

###################################################################################################
#The ChatGPT_Controller expects the json file to be in the same directory as ChatGPT_Controller.py
#and it musst contain a key-value-pair where the key is called: "api_key"
###################################################################################################
CONFIG_FILE_NAME = "config.json"
GPT_MODEL = "gpt-4o"


class Game():
    """
    Game class is a general class that combines all other classes (except MazeScreen)
    together in one single restart- and resettable session.

    Attributes
    ----------
    _chat_window : ChatScreen
        An instance of the ChatScreen class that is responsible for
        drawing the chat and receiving user text inputs.
    chatGPT : ChatGPT
        An instance of the ChatGPT_Controller class that is responsible
        for processing the conversation between user and OpenAI's GPT models.
    prompt : list[str]
        The current prompt to set a ChatGPT model onto.
        Contains the name of the associated character at [0] and the prompt line at [1].
    maze : list[list[int]]
        The current maze preset's section the player is on.
    _gameHandler : GameHandler
        An instance of the GameHandler class that manages game logic and state.
    player : Player
        An instance of the Player class representing the player in the game.
    _apiClient : ApiClientCreator
        An instance of the ApiClientCreator class to create a access point to OpenAI's API.
    _commandHandler : Command
        An instance of the Command class to handle user commands.
    _maze_window_queue : multiprocessing.Queue
        A queue to exchange data between pygame windows on different processes.
    _idleTimer : threading.Timer
        A timer for switching idle frames.
    _audio_is_ready_event : threading.Event
        An event to signal when audio is ready.
    _gameOver_event : threading.Event
        An event to signal when the game is over.
    _chat_queue : queue.Queue
        A queue to handle text inputs.
    _chatgpt_queue : queue.Queue
        A queue to handle ChatGPT responses.
    _chatGPT_thread : threading.Thread
        A thread to handle ChatGPT responses.

    Methods
    -------
    run()
        The main loop of the game. Starts the current session after setup.
    reset()
        Resets the current session to initial state. Lets the user select
        new difficulty.
    restart()
        Resets the current session to the start state. Lets the user retry
        current maze from the beginning.
    close()
        Closes the game with finishing pygame and used threads.
    __move_until_wall(mVector)
        Moves the player towards the given move vector till the next wall
        or finish point.
    __rough_request_debuff()
        Lets GameHandler apply debuffs and print them in chat afterwards.
    __get_movement()
        Retrieves the movement vector from the ChatGPT response.
    __get_audio_user_input()
        Retrieves the user's audio input as text.
    __choose_difficulty()
        Lets the user choose the next difficulty and start a new game.
    __get_chatgpt_response(chatgpt, prompt)
        Retrieves and processes responses from the ChatGPT model.
    __run_idle()
        Updates idleTimer if expired according to time stamp of current idle frame.
    __stop_idle()
        Stops idle animations by cancelling and finishing active idleTimers.
    __switch_idle_frame()
        Switches active maze (idle frame) to the next one.
    __update_game_stats()
        Gets new gameStats[] with active(switched/rotated) maze as well as debuff's infos.
    __clear_queues()
        Clears the ChatGPT and screen input queues.
    __restart_chatGPT_thread()
        Restarts the ChatGPT response handling thread.
    """
    

    def __init__(self, maze_data_queue : queue,
                 opponent_chat_queue : queue):
        
        # Logging 
        self.logger = log.getLogger("ChatMaze.Main.GameLoop.Game")
        self.player_tokens = 0
        self.ai_opponent_tokens = 0
        
        self.total_session_tokens = 0
        
        self.chat_window = ChatScreen(monitor_number= 1)

        self.startTime = -1
        
        self._gameHandler = GameHandler()
        
        # [name, promptLine, [promptHints]]
        self.prompt = []
        self.player = Player(startPosition= [-1, -1])
        self.opponent = Player(startPosition= [-1, -1], name= 'AI_Solver.exe')

        self.opponent_chat_queue = opponent_chat_queue

        # Setting start idle frame (maze)
        self._gameStats = self._gameHandler.get_game_stats()
        self.maze = self._gameStats['MAZE']
        self._maze_solution = []
        # and a timer for switching idle frames
        self._idleTimer = threading.Timer(self.maze[3], self.__switch_idle_frame)
        
        # Preparing ChatGPT clients to interact with
        self._apiClient = ApiClientCreator.get_client(file_name= CONFIG_FILE_NAME)
        self.chatgpt = ChatGPT(self._apiClient)
        self._ai_apiClient = ApiClientCreator.get_client(file_name= CONFIG_FILE_NAME)
        self._ai_chatgpt = ChatGPT(self._ai_apiClient)
        # and stuff for it's own thread
        self._gameOver_event = threading.Event()
        
        # The threads to move players
        self._player_moving_thread = threading.Thread()
        self._ai_moving_thread = threading.Thread()

        # The thread with a queue to retrieve ChatGPT's answers
        self._player_response_thread = None
        self._player_response_queue = queue.Queue()
        # The queue to pass user's inputs to the ChatGPT's thread
        self._player_input_queue = queue.Queue()
        
        # Preparing AI-opponent threads and queues
        self.ai_opponent_enabled = False

        # The thread to execute AI-opponent's logic
        self._ai_opponent_thread = None
        # The thread with a queue to retrieve AI-inputs
        self._ai_input_thread = None
        self._ai_input_queue = queue.Queue()
        # The queue to pass ChatGPT's answers to the AI-opponent
        # to generate an input
        self._ai_context_queue = queue.Queue()
        # The second ChatGPT's thread with a queue to pass AI-inputs
        self._ai_response_thread = None
        self._ai_response_queue = queue.Queue()

        # Preparing audio stuff
        self._audio_handler = AudioHandler()
        self.audio_mode = False
        self._audio_is_ready_event = threading.Event()

        # Setting the queue for external maze screen and
        # passing initial data to it
        self._maze_window_queue = maze_data_queue
        self.__update_game_stats()

        # Print welcome message by initializing CommandHandler
        self._commandHandler = Command(self)
    
    def run(self):
        """
        The main game loop related to the current Game instance that processes
        one player instance with direct input on game's chat screen.

        Returns:
            None : Doesn't return any value.
        """
        
        self.logger.info('ChatMaze started')
        
        # # content, if last move was successful
        # last_chara_reply = ["", False]
        # self._ai_context_queue.put(last_chara_reply)
        
        # Initializing the first session
        options = self.__choose_difficulty()
        if (options != None and not self.chat_window.is_quit):
            self.__set_up_session(options['DIFFICULTY'], options['MAZE'], options['CHARACTER'])
            self.__show_start_messages(options['GUIDE'])

        running = not self.chat_window.is_quit
        while running:
            # Unlocking the input, if player's movement stopped
            self.chat_window.set_input_lock(self._player_moving_thread.is_alive())

            # Getting user's input
            # * Note: '/' commands are passed even with locked input
            player_input = self.__get_user_input()
            if (player_input != ""):
                # Displaying it
                print(f'[Interaction]\nPlayer: {player_input}')
                # Exclude printing shortcuts after finishing
                if (not self._gameHandler.isGameOver):
                    self.chat_window.add_message(player_input, 'You')
                # Trying to execute it
                is_command = self._commandHandler.execute(player_input)
                
                if (not is_command):
                    # Just to be sure typos won't be passed to ChatGPT
                    if (self._player_moving_thread.is_alive() or player_input[0] == '/'):
                        self.chat_window.add_message('Haha, sehr schlau von dir ( >_0)|' \
                                                     'aber diesen Befehl gibt\'s nicht.',
                                                     'System')
                    else:
                        # and if failed sending the message to ChatGPT
                        self._player_input_queue.put(player_input)

            # Processing player's ChatGPT's answer
            if (not self._player_response_queue.empty()
                and not self._player_moving_thread.is_alive()):
                data = self._player_response_queue.get(False)

                chatGPT_content = data.get("content")
                role = data.get("role")
                self.player_tokens += data.get("tokens", 0)
                
                if role != "Error":
                    role = self.prompt[0]
                self.chat_window.add_message(chatGPT_content, role)
                self.chat_window.update()

                mVector = data.get("mVector")
                self.__apply_movement(self.player, mVector)

                # Playing ChatGPT's message as audio, if audio is turned on
                if (self.audio_mode):
                    self._audio_is_ready_event.wait()
                    self._audio_handler.play()
                    self._audio_is_ready_event.clear()

            self.chat_window.update()
            running = not self.chat_window.is_quit
            
            if self._gameHandler.isGameOver:
                self.__run_idle()
                continue
            
            # Loading support messages during tutorial
            if (len(self.chat_window.NOTES) != 0):
                self._commandHandler.show_guide_messages(self.chat_window.NOTES[0]['ID'])
                # Adding the rules' box after the guide is complete
                if (len(self.chat_window.NOTES) == 1):
                    self.__update_game_stats(maze_note= self._commandHandler.rules_note)
            elif (self._ai_opponent_thread == None and self.ai_opponent_enabled):
                self.__start_ai_opponent()

        # Final update to close maze window
        self.__update_game_stats()


    def _run_ai(self):
        """
        Processes AI-opponent's ChatGPT client's answers according to game rules
        and passes them as context for further AI-inputs.
        """
        
        self.logger.info('AI-opponent started')

        move_options = {"[0, -1]": "up", "[0, 1]": "down", "[-1, 0]": "left", "[1, 0]": "right", "[0, 0]": "weird", "[-1, -1]": "deny"}
        
        random_moves = list(move_options.values())
        random_moves.remove("weird")
        random_moves.remove("deny")
        
        while (not self._gameOver_event.is_set()):
            # Idling, if there's no response from ChatGPT
            # or the previous movement isn't finished
            if (self._ai_response_queue.empty()
                or self._ai_moving_thread.is_alive()):
                continue

            check_bool = False

            # Getting ChatGPT's response
            data = self._ai_response_queue.get(False)

            # Showing it's content on the second chat screen
            chatGPT_content = data.get("content")
            role = data.get("role")
            self.ai_opponent_tokens += data.get("tokens", 0)
            
            message_dict = {"MESSAGE": [chatGPT_content, self.prompt[0]]}
            if (role == "Error"):
                message_dict["MESSAGE"][1] = "Error"
            self.opponent_chat_queue.put(message_dict)

            # Processing it's movement vector
            mVector = data.get("mVector")
                        
            move = move_options[str(mVector)]
        
            if (len(self._maze_solution) == 1):
                self._maze_solution.append(random.choice(random_moves))
            if (self._maze_solution[0] == move):
                check_bool = True
                self._maze_solution.pop(0)

            self.__apply_movement(self.opponent, mVector)

            # Passing the answer's text as context for further AI-inputs
            # (onto __get_ai_input() running on _ai_input_thread)
            if (chatGPT_content != ""):
                resp = [chatGPT_content,check_bool]
                self._ai_context_queue.put(resp)

        
        # Moving (hiding) the player out of the maze at the end
        self.opponent.set_position([-1, -1])


    def close(self):
        """
        Closes the game with finishing pygame and used threads.
        
        Returns:
            None : Doesn't return any value.
        """
        
        if self._idleTimer.is_alive():
            self.__stop_idle()

        self._gameOver_event.set()
        
        if(self._player_response_thread != None):
            self._player_response_thread.join()
            
        self.__stop_ai_input_output()
        
        self.total_session_tokens = self.player_tokens + self.ai_opponent_tokens
        
        self.logger.debug('Total tokens used: %d', self.total_session_tokens)
        self.logger.info('ChatMaze closed\n---------------------------------------------------------------------------------------------------')


        self.opponent_chat_queue.put({'MESSAGE': None})
        self.chat_window.close()

        data_dict = {
            'PLAYER': self.player,
            'OPPONENT': self.opponent,
            'STATS': self._gameStats,
            'RUN': self.chat_window.is_quit,
            'NOTE': None
        }
        self._maze_window_queue.put(data_dict)
        
        
       

    def __get_user_input(self):
        """
        Provides last user's input as text. The source is defined by
        self.audio_mode flag and is either the audio file or a line received
        from internal chat window.

        Returns:
            tupel: First Value is the user's input, second value is a bool for if the input is a command.
        """
        
        user_input = self.chat_window.get_user_input()

        if(self.audio_mode):
            user_input = self.__get_audio_user_input()
            
        return user_input
               
        
    def __get_audio_user_input(self):
        """
        Retrieves the user's audio input as text.

        This method checks if the audio mode is enabled and processes the
        push-to-talk (PTT) and audio return events to capture the user's
        audio input and convert it to text.

        Parameters
        ----------
        None

        Returns
        -------
        str
            The user's audio input converted to text.
        """
        audio_input_as_text = ""
        
        if (not self.chat_window.is_record_pressed):
            return audio_input_as_text
        
        self._audio_handler.record_audio()

        if self._audio_handler.is_audio_ready:
            print("[Audio]\nAudio input is ready")
            try:
                audio_input_as_text = self.chatgpt.audio_to_text()
            except openai.APIError as e:
                print(f"[Error]\nAudio to text Api call failed!\n{e}")
                self.chat_window.add_message("Ups, es scheint als könnte ich dich nicht verstehen. ' \
                                             'Versuch es doch einfach nochmal :)",
                                             "Error")
            
            self._audio_handler.is_audio_ready = False
        
        return audio_input_as_text


    def __get_ai_input(self, sys_prompt_solve_maze, sys_prompt_answer):
        """
        Retrieves a generated input from a ChatGPT_Opponent client
        with reference to the last answer from a standard ChatGPT client.

        Args:
            sys_prompt_solve_maze (str): The setup prompt with maze solving's instructions.
            sys_prompt_answer (str): The setup prompt with answer building's instructions.
        """

        from ChatGpt_Opponent import ChatGPT_Opponent

        chatGPT_opponent = ChatGPT_Opponent(CONFIG_FILE_NAME, GPT_MODEL, sys_prompt_solve_maze, sys_prompt_answer)

        while not self._gameOver_event.is_set():
            try:
                if (self._ai_moving_thread.is_alive()):
                    continue

                # Getting the last ChatGPT's answer
                chara_reply = self._ai_context_queue.get(False)

                # Generating an input, passing it to ChatGPT's thread
                # (onto __get_chatgpt_response() running on _ai_response_thread)
                ai_input_message = chatGPT_opponent.get_movement_message(maze= self.maze,
                                                                         move= self._maze_solution[0],
                                                                         current_pos= self.opponent.currentPosition,
                                                                         end_pos= self.maze[2],
                                                                         chara_response= chara_reply)
                self._ai_input_queue.put(ai_input_message)

                # and showing it on the second chat screen
                message_dict = {"MESSAGE": [ai_input_message, self.opponent.name]}
                self.opponent_chat_queue.put(message_dict)
            except queue.Empty as e:
                pass
                

    def __move_until_wall(self, player : Player, mVector: list[int]):
        """
        Moves the player towards the given moving vector till the next wall
        or finish point. If the player runs out of maze, it'll be switched to
        the next one according to maze preset's connection.
        
        Parameters
        ----------
            player : Player
                The instance of a player to move.
            mVector : list[int]
                The movement vector to add to player's position.
        
        Returns:
            None : Doesn't return any value.
        """
        while True:
            # Checking, if the opponent has finished the game earlier
            if self._gameOver_event.is_set():
                # and hiding the player
                player.set_position([-1, -1])
                break

            # Showing end screen, if finish was arrived
            if self._gameHandler.check_finish(player.currentPosition):
                print(f"[Session ended]\n" +
                      f"{player.name} successfully arrived the finish at {self.maze[2]} (~ UwU)~")
                
                self._finish(winner= player)
                break
            
            nextStep = [player.currentPosition[0] + mVector[0],
                        player.currentPosition[1] + mVector[1]]

            # Going to the next section of the maze preset if reached the border
            if self._gameHandler.check_border(nextStep):
                self._gameHandler.switch_section(player)
                self.__update_game_stats()
                nextStep = [player.currentPosition[0] + mVector[0],
                            player.currentPosition[1] + mVector[1]]
            
            # Stop moving in front of a wall
            if self._gameHandler.check_wall(nextStep):
                self._gameHandler.reduce_debuffs(player)
                break
            
            player.move(mVector)
            # * The maze and player are displayed on separate Process
            # * bcs of pygame :)
            self.__update_game_stats()

            time.sleep(0.3)
        
        # Stock player position (in non-rotated maze)
        position = player.get_rotated_position(4 - self._gameStats['DEBUFFS']['ROTATION'])
        # Console output of player position for debugging
        print(f"[Movement stopped]\n{player.name}'s position: {position}")

        # Finally ensuring game stats are actual
        self.__update_game_stats()


    def __rough_request_debuff(self, player : Player, get_hint : bool = False):
        """
        Lets GameHandler apply debuffs and print them in chat afterwards.
        
        Parameters
        ----------
        player : Player - The player's instance (either of human or AI)
            to apply debuffs onto.
        get_hint : bool - A flag to load a char's hint that should be displayed.
            (False by default).

        Returns:
            None : Doesn't return any value.
        """
        applied_rotations = self._gameStats['DEBUFFS']['ROTATION']
        debuffInfos = self._gameHandler.apply_debuffs(player, get_hint)
        for debuff in debuffInfos:
            if (get_hint):
                self.chat_window.add_message(debuff, "System")
            else:
                message_dict = {'MESSAGE': [debuff, 'System']}
                self.opponent_chat_queue.put(message_dict)
        
        # If a rotation was applied, rotating the opponent as well
        if (applied_rotations != self._gameHandler.appliedDebuffs['ROTATION']):
            opponent = self.opponent if player == self.player else self.player
            newPosition = opponent.get_rotated_position()
            opponent.set_position(newPosition)

    
    def __apply_movement(self, player : Player, mVector : list[int]):
        """
        This method fetches the movement vector from the ChatGPT's response
        to move the player's instance or to apply debuffs on it.

        Parameters
        ----------
        player : Player - The player's instance (either of human or AI)
            to apply movement onto after processing it's input.
        mVector : list[int] - The movement vector of ChatGPT client's response
            that's related to the given player's instance.
        """

        # If update was requested from AI-opponent (default),
        # no hints should be provided
        provide_char_hint = False
        # apply debuffs
        if mVector == [-1, -1]:
                get_hint = player != self.opponent
                self.__rough_request_debuff(player, get_hint)
                # If update is requested from a player, show a char hint
                provide_char_hint = player == self.player
        # or move the player accordingly on a separate thread
        # the game stats will be updated there as well
        elif mVector != [0,0]:
            self._gameHandler.clear_char_hint()
            self.chat_window.set_input_lock(True)
            if (player == self.player):
                self._player_moving_thread = threading.Thread(target= self.__move_until_wall,
                                kwargs= {'player': player,
                                        'mVector': mVector})
                self._player_moving_thread.start()
            elif (player == self.opponent):
                self._ai_moving_thread = threading.Thread(target= self.__move_until_wall,
                                kwargs= {'player': player,
                                        'mVector': mVector})
                self._ai_moving_thread.start()
        
        self.__update_game_stats(provide_char_hint= provide_char_hint)


    def reset(self):
        """
        Stops all threads, clears all chats and resets the game to the start instance
        (selecting difficulty).

        Returns:
            None : Doesn't return any value.
        """
        
        self.__stop_idle()

        self._gameOver_event.set()

        self.__stop_movement_threads()
        self.chat_window.remove_notes()
        self.chat_window.set_input_lock(False)

        self.__clear_queues()
        self._player_response_thread.join()
        self.__stop_ai_input_output()
        if (self._ai_opponent_thread != None):
            self._ai_opponent_thread.join()
            self._ai_opponent_thread = None
        self.__clear_queues()

        self._gameHandler.reset_game(self.player)
        self.__update_game_stats(maze_note= 'CLEAR')
        self.opponent_chat_queue.put({'MESSAGE': ['CLEAR', 'System']})
        
        self.opponent_chat_queue.put({'TIMER': 'STOP'})
        self.chat_window.stop_timer()
        
        # To be sure players are invisible on start screen :)
        self.player.set_position([-1, -1])
        self.opponent.set_position([-1, -1])

        # gameStats will be additionally updated here
        self._gameOver_event.clear()
        options = self.__choose_difficulty()
        if (options != None and not self.chat_window.is_quit):
            self.__set_up_session(options['DIFFICULTY'], options['MAZE'], options['CHARACTER'])
            self.__show_start_messages(options['GUIDE'])

        
    def restart(self):
        """
        Lets the user retry the current maze with the current prompt.

        Returns:
            None : Doesn't return any value.
        """
        
        self.logger.info('--------------------  Restarted maze  --------------------')
        
        self.__stop_idle()
        self._gameOver_event.set()

        self.__stop_movement_threads()
        self.chat_window.set_input_lock(False)

        self._gameHandler.restart_game(self.player)

        self.__stop_ai_input_output()
        if (self._ai_opponent_thread != None):
            self._ai_opponent_thread.join()
            self._ai_opponent_thread = None
        self.__restart_player_response_thread()
        self.__clear_queues()

        self.__update_game_stats(maze_note= 'CLEAR')
        self._maze_solution = self.maze[3].copy()
        self.opponent_chat_queue.put({'MESSAGE': ['CLEAR', 'System']})

        self.chat_window.remove_notes()
        self.chat_window.update()

        self.opponent.set_position([-1, -1])

        # Restarting timers
        self.opponent_chat_queue.put({'TIMER': 'SET'})
        self.chat_window.set_timer()

        # AI-opponent will start in the run() after all notes are shown
        system_message = 'Der KI-Gegner ist bereit.'
        if (self.ai_opponent_enabled):
            self.opponent.set_position(self.player.currentPosition)
        else:
            system_message = 'In dieser Runde ist der KI-Gegner ausgeschaltet. ' \
                             'Starte eine neue mit \"/newgame\", um dies zu ändern :)'
        # Showing the system messages on the screens
        self.opponent_chat_queue.put({'MESSAGE': [system_message, 'System']})
        self._commandHandler.execute('__/start')


    def _finish(self, winner : Player):
        """
        Stops current session, clears all queues and
        stops all ChatGPT threads including ones of AI-opponent.

        Args:
            winner (Player): The instance of a player that should be
                considered as the winner of this session.
        """

        # Clearing queues and stopping all ChatGPT threads
        self._gameOver_event.set()
        
        self.__clear_queues()
        self._player_response_thread.join()
        self.__stop_ai_input_output()

        # To be sure there's no rest messages from the session :)
        self.__clear_queues()

        # Resetting the game
        self._gameHandler.reset_game(player= winner,
                                     isFinished= True,
                                     hasOpponent= self.ai_opponent_enabled)
        self.player.set_position([-1, -1])
        self.opponent.set_position([-1, -1])

        # Removing all info boxes from MazeScreen
        self.__update_game_stats(maze_note= 'CLEAR')
        
        # Showing ending messages
        self._commandHandler.winner = winner.name
        self._commandHandler.execute("__/finish")
        # and stopping timers
        self.opponent_chat_queue.put({'TIMER': 'STOP'})
        self.chat_window.stop_timer()


    def __choose_difficulty(self):
        """
        Lets the user choose the next difficulty, maze and character
        and start a new game whether with a tutorial/AI-opponent or not.
        The choices are given to GameHandler instance to receive
        a ChatGPT prompt and selected maze.

        Returns:
            dict[str : any] : The dictionary with chosen options.
        """

        # Defining choices
        characters = self._gameHandler.get_character_list()
        mazes = self._gameHandler.get_mazes()
        difficulties = self._gameHandler.get_difficulties()

        # Defining choice placeholder and default (newbies') options
        user_choice = ''
        options = {
            'DIFFICULTY': 'EASY',
            'MAZE': random.choice(mazes['EASY']),
            'CHARACTER': random.choice(characters['EASY']),
            'GUIDE': True
        }
        self.ai_opponent_enabled = False

        # Asking for the newbies' preset
        request_message = ['Hi, spielst du Chat Maze zum ersten Mal?|' \
                           '[J]a / [N]ein',
                           'System']
        user_choice = self.__get_user_choice(request_message)

        is_newbie = user_choice == 'Ja'
        if (is_newbie):
            print(f'[Choice]\nNewbie\'s preset - <{is_newbie}>')
            return options

        # Asking for difficulty
        request_message = ['Welchen Schwierigkeitsgrad möchtest du spielen?|',
                           'System']
        choices = {}
        for diff in difficulties:
            request_message[0] += f'[{diff[0]}]' + diff[1:] + ' / '
            choices[diff[0].upper()] = diff
        denial_message = ['Bitte einen [Buchstaben] wählen und dann [Enter] -_-',
                          'System']
        options['DIFFICULTY'] = self.__get_user_choice(request_message, choices, None, denial_message)
        print(f'[Choice]\nDifficulty - <{options['DIFFICULTY']}>')

        # Asking for maze
        request_message = ['Welches Maze möchtest du erkunden?|',
                           'System']
        choices = {}
        for diff in mazes.keys():
            request_message[0] += f'{diff.upper()}:|'
            for i in range(len(mazes[diff])):
                request_message[0] += f'[{len(choices) + 1}] ' + mazes[diff][i] + '|'
                choices[f'{len(choices.keys()) + 1}'] = mazes[diff][i]
        # This won't change the input, so that user has to enter a given option exactly
        translate = lambda i: i
        denial_message = ['Bitte eine [Nummer] wählen und dann [Enter] -_-',
                          'System']
        options['MAZE'] = self.__get_user_choice(request_message, choices, translate, denial_message)
        print(f'[Choice]\nMaze - <{options['MAZE']}>')

        # Asking for character
        request_message = ['Welchen Charakter willst du begleiten?|',
                           'System']
        choices = {}
        for diff in characters.keys():
            request_message[0] += f'{diff.upper()}:|'
            for i in range(len(characters[diff])):
                request_message[0] += f'[{len(choices) + 1}] ' + characters[diff][i] + '|'
                choices[f'{len(choices.keys()) + 1}'] = characters[diff][i]
        # This won't change the input, so that user has to enter a given option exactly
        translate = lambda i: i
        # Denial message is the same as the previous
        options['CHARACTER'] = self.__get_user_choice(request_message, choices, translate, denial_message)
        print(f'[Choice]\nCharacter - <{options['CHARACTER']}>')

        # Control check before setting up
        if (self.chat_window.is_quit
            or len(options['MAZE']) < 8 or not(options['DIFFICULTY'] in difficulties)):
            print(f'[Error]\nFailed to set up the session: ' \
                  f'Difficulty: {options['DIFFICULTY']} | Maze: {options['MAZE']} | Character: {options['CHARACTER']}')
            return

        # Asking for AI-opponent excluding HARD diffs & mazes
        self.ai_opponent_enabled = False
        if (options['DIFFICULTY'] != 'HARD' and options['MAZE'][5] != '3'):
            request_message = ['Willst du gegen einen KI spielen?|' \
                               '[J]a / [N]ein',
                               'System']
            user_choice = self.__get_user_choice(request_message)
            self.ai_opponent_enabled = user_choice == 'Ja'

        print(f"[Choice]\nAI-opponent enabled: <{self.ai_opponent_enabled}>")

        # Asking for a tutorial
        request_message = ['Willst du eine kurze Anleitung anschauen?|' \
                           '[J]a / [N]ein',
                           'System']
        user_choice = self.__get_user_choice(request_message)
        
        options['GUIDE'] = user_choice == 'Ja'
        print(f'[Choice]\nGuide required: <{options['GUIDE']}>')

        return options


    def __get_user_choice(self, request_message : list[str],
                          choices : dict[str : any] = None,
                          translate : callable = None,
                          denial_message : list[str] = None):
        """
        Lets the user to choose an option from the <choices> list.
        A simple yes / no request is set by default
        (request_message is always required).

        Args:
            request_message (list[str]): The message to guide the user
                constructed as ['message_text', 'author'].
            choices (dict[str : any], optional): The dictionary of [options : value]
                to choose from. (None by default).
            translate (callable, optional): A function to turn keyboard inputs
                into valid values to easily compare with choice's options.
                (None by default).
            denial_message (list[str], optional): The message to show
                to the user in case of bad input.
                (None by default).

        Returns:
            Any: The chosen option from choices' dictionary
            or None if program was interrupted.
        """
        
        # Exiting, if program was interrupted earlier
        if (self.chat_window.is_quit):
            return None

        # Default choice parameters for simple requests
        default_choices = {'J': 'Ja', 'N': 'Nein'}
        default_translate = lambda i: i[0].upper() if len(i) >= 1 else ''
        default_denial_message = ['Bitte [J] oder [N] drücken und dann [Enter] -_-',
                                  'System']
        
        # If no parameters were provided, set the default ones
        choices = default_choices if choices is None else choices
        translate = default_translate if translate is None else translate
        denial_message = default_denial_message if denial_message is None else denial_message

        self.chat_window.add_message(message_text= request_message[0],
                                     author= request_message[1])
        
        user_input = ''
        choice = ''
        while (choice == ''):
            self.chat_window.update()
            user_input = self.__get_user_input()

            # Drawing idle frame (maze)
            self.__run_idle()

            if (user_input == ''):
                continue
            
            self.chat_window.add_message(user_input, 'You')

            is_allowed_command = user_input in ['/e', '/exit']
            if (is_allowed_command):
                print(f'[Command]\n{user_input}')
                self._commandHandler.execute(user_input)
                break
                        
            # Transforming the input into option and validating it
            choice = translate(user_input)
            print(f'[Interaction]\nPlayer: {user_input} -> choice: {choice}')
            if (not choice in choices.keys()):
                self.chat_window.add_message(message_text= denial_message[0],
                                             author= denial_message[1])
                choice = ''

        return choices[choice] if not self.chat_window.is_quit else None


    def __set_up_session(self, difficulty : str, maze : str, character : str):
        """
        Applies given options to the current session.

        Args:
            difficulty (str): The chosen difficulty.
            maze (str): The chosen maze.
            character (str): The name of the chosen character.
        """
        
        self.logger.info('--------------------  New Game  --------------------')
        self.logger.info(f'Setting up session with difficulty: {difficulty}, maze: {maze}, character: {character}')

        # Stopping idle animation
        self.__stop_idle()
        # Setting the session
        self._gameHandler.set_level(self.player, difficulty, maze, character)
        self.opponent.set_position(self.player.currentPosition)

        # Preparing the game
        self.__update_game_stats()
        self.prompt = self._gameHandler.prompt
        self._maze_solution = self.maze[3].copy()

        # Setting the ChatGPT client with a thread
        # to answer to both players' inputs
        self.__restart_player_response_thread()


    def __show_start_messages(self, is_guide_required : bool):
        """
        Displays session's information and guide messages if requested.

        Args:
            is_guide_required (bool): A flag to show the tutorial.
        """

        # Preventing any user input to be added to chat
        self.chat_window.set_input_lock(True)

        # Building session's info strings
        maze_info = f'Lade das Maze: ' \
                    f'{self._gameHandler._startMazePreset}'
        player_info = f'In dieser Runde spielst du mit: ' \
                      f'{self.player.name}'
        # Why not (。・ω・。)
        good_luck_message = 'Viel Spaß!'
        if (self._gameHandler._difficulty == 'HARD'):
            good_luck_message = 'Viel Erfolg >:3'
        if (self._gameHandler._startMazePreset == 'maze_3.3.0'):
            good_luck_message = '[ ]'

        # Packing messages and setting a timer to delay each one
        info_messages = [maze_info, player_info, good_luck_message]
        notifier = threading.Timer(0, None)

        is_informing = True
        # This will stop the informing loop
        def stop_informing():
            # * Note: nonlocal = reference a global variable
            # * while global = create a global variable
            nonlocal is_informing
            is_informing = False
        # Showing info messages with some delay w/o interrupting inputs
        while (is_informing):
            self.chat_window.update()

            if (notifier.is_alive()):
                continue

            if (len(info_messages) == 0):
                notifier = threading.Timer(interval= 2, function= stop_informing)
                notifier.start()

                continue

            notifier = threading.Timer(interval= 2, function= self.chat_window.add_message,
                                    kwargs= {'message_text': info_messages.pop(0), 'author': 'System'})
            notifier.start()

        # Starting timers on both chat screens
        self.opponent_chat_queue.put({'TIMER': 'SET'})
        self.chat_window.set_timer()

        # Notifying the player about the AI-opponent
        system_message = 'Der KI-Gegner ist bereit.'
        if (is_guide_required):
            system_message += ' Er wartet bis die Anleitung beendet wird.'
        if (not self.ai_opponent_enabled):
            self.opponent.set_position([-1, -1])
            system_message = 'In dieser Runde ist der KI-Gegner ausgeschaltet. ' \
                             'Starte eine neue mit \"/newgame\", um dies zu ändern :)'
        self.opponent_chat_queue.put({'MESSAGE': [system_message, 'System']})

        # Clearing the chat
        self.chat_window.clear_chat()
        # and loading the tutorial if requested
        if (is_guide_required):
            self._commandHandler.is_guide_required = True
            self._commandHandler.load_notes(load_messages= True)
        else:
            # otherwise showing the default start message
            self._commandHandler.is_guide_required = False
            self._commandHandler.execute('__/start')

        # Unblocking inputs again
        self.chat_window.set_input_lock(False)


    def __get_chatgpt_response(self, chatgpt, prompt, input_queue, output_queue):
        """
        Retrieves responses from the ChatGPT model.

        This method runs in a separate thread and continuously fetches user inputs
        from the screen queue and sends them to the ChatGPT model. 

        Parameters
        ----------
        chatgpt : ChatGPT
            An instance of the ChatGPT class used to interact with the ChatGPT model.
        prompt : str
            The initial prompt to set the context for the ChatGPT model.
        input_queue : threading.Queue
            The queue to get player's inputs from.
        output_queue : threading.Queue
            The queue to put ChatGPT's answers into.

        Returns
        -------
        data : dict
            A dictionary containing the movement vector and the ChatGPT response.
            In order to be processed by the main game loop the data is put
            into the passed output queue.
        """
        from ChatGPT_Movment_Controller import chatgpt_movment
        
        #map character names to voices
        #for reference, see the OpenAI API documentation: https://platform.openai.com/docs/guides/text-to-speech/overview        
        voices={ "Prinz Reginald":"onyx", "Larry":"echo","Clyde":"shimmer","Lawrie":"fable", "Imane":"alloy","Sophia":"nova"}
        
        temperatur = 0.25
        data = {
            "content": "",
            "role": "GPT-4o",
            "tokens": 0,
            "mVector": [0, 0]
        }

        movmentChatGPT = chatgpt_movment(chatgpt=chatgpt, model=GPT_MODEL)

        while not self._gameOver_event.is_set():
            try:      
                msg = input_queue.get(False)
                #chatGPT call
                data["mVector"], data["content"], data['tokens'] = movmentChatGPT.get_vector(msg, temperatur, prompt)
                
                if (self.audio_mode):
                    name = self.prompt[0]
                    current_voice = voices.get(name, "onyx")
                    chatgpt.text_to_audio(data["content"],voice=current_voice)
                    self._audio_is_ready_event.set()
                
                data["role"] = "GPT-4o" 
                output_queue.put(data)
            except queue.Empty:
                pass
            except OSError as e:
                #This is a huge problem. We most certainly need to restart the entire program.
                data["mVector"] = [0, 0]
                data["content"] = "Ohhhhhh, da ist etwas gewaltig schiefgelaufen, wenden sie sich bitte an die betreuenden Studenten :("
                data["role"] = "Error"
                print("[FATAL]\n OS ERROR")
            except openai.APIError as e: 
                data["mVector"] = [0, 0]
                data["content"] = "Ups es scheint als könnte ich die OpenAI Server nicht erreichen. Versuch es doch einfach nochmal :)"
                data["role"] = "Error"
                output_queue.put(data)
                print("[Error]\nAPI CALL ERROR")

            
    def __run_idle(self):
        """
        Updates idleTimer if expired according to time stamp\n
        of current idle frame.
        
        Returns:
            None : Doesn't return any value.
        """
        if self._idleTimer.is_alive():
            return
        # Duration of current frame
        runTime = self.maze[3]
        
        self._idleTimer = threading.Timer(runTime, self.__switch_idle_frame)
        self._idleTimer.start()        
    
    
    def __stop_idle(self):
        """
        Stops idle animations by cancelling and finishing active idleTimers.
        
        Returns:
            None : Doesn't return any value.
        """
        self._idleTimer.cancel()
        self._idleTimer.join()
    
    
    def __switch_idle_frame(self):
        """
        Switches active maze (idle frame) to the next one.\n
        ! **Only used in idleTimer threads** !\n
        ! **Only used with FINISH and IDLE presets** !
        
        Returns:
            None : Doesn't return any value.
        """
        self._gameHandler.switch_idle_maze()
        self.__update_game_stats()

    
    def __update_game_stats(self, maze_note : list = None, provide_char_hint : bool = False):
        """
        Gets new gameStats[] with active(switched/rotated) maze
        as well as debuff's infos.

        provide_char_hint (bool):
            A flag to indicate, whether a character's hint should be
            provided for human player after a debuff has been applied.
            (False by default).

        maze_note (list or str):
            A note to add to the MazeScreen bound to this game.
            Pass 'CLEAR' to remove all notes from MazeScreen.
            (None by default).
                
        Returns:
            None : Doesn't return any value.
        """
        
        #[[(active)maze], appliedDebuffs[str : int or int[]]]
        self._gameStats = self._gameHandler.get_game_stats()
        self.maze = self._gameStats['MAZE']

        data_dict = {
            'PLAYER': self.player,
            'OPPONENT': self.opponent,
            'STATS': self._gameStats,
            'HINT': provide_char_hint,
            'RUN': self.chat_window.is_quit,
            'NOTE': maze_note
        }
        self._maze_window_queue.put(data_dict)


    def __clear_queues(self):
        """
        Clears the ChatGPT's and input queues.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        self._player_response_queue.queue.clear()
        self._player_input_queue.queue.clear()

        self._ai_response_queue.queue.clear()
        self._ai_input_queue.queue.clear()
        self._ai_context_queue.queue.clear()
    
    
    def __restart_player_response_thread(self):
        """
        Restarts the ChatGPT response handling thread.

        This method stops the current ChatGPT thread, waits for it to finish,
        and then starts a new thread to handle ChatGPT responses. It also
        reinitializes the ChatGPT instance.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        # Ending the game to finish chatGPT's thread
        self._gameOver_event.set()
        
        if (self._player_response_thread != None):
            self._player_response_thread.join()
        
        self._gameOver_event.clear()
        
        self.chatgpt = ChatGPT(self._apiClient)

        self._player_response_thread = threading.Thread(target= self.__get_chatgpt_response,
                                                        kwargs= {
                                                            "chatgpt": self.chatgpt,
                                                            "prompt": self.prompt[1],
                                                            "input_queue": self._player_input_queue,
                                                            "output_queue": self._player_response_queue
                                                            })
        self._player_response_thread.start()
 
    
    def __start_ai_opponent(self):
        """
        (Re-)starts AI-opponent's input, response and logic threads.
        """
        self._ai_response_thread = threading.Thread(target= self.__get_chatgpt_response,
                                                    kwargs= {
                                                        "chatgpt": self._ai_chatgpt,
                                                        "prompt": self.prompt[1],
                                                        "input_queue": self._ai_input_queue,
                                                        "output_queue": self._ai_response_queue
                                                    })
        self._ai_response_thread.start()

        self._ai_input_thread = threading.Thread(target= self.__get_ai_input,
                                                 kwargs= {
                                                     "sys_prompt_solve_maze": "",
                                                     "sys_prompt_answer": self._gameHandler.ai_opponent_prompt,
                                                     })
        self._ai_input_thread.start()
        #self._ai_context_queue.put('')
     
        last_chara_reply = ["", False]
        self._ai_context_queue.put(last_chara_reply)


        self._ai_opponent_thread = threading.Thread(target= self._run_ai,
                                                    kwargs= {})
        self._ai_opponent_thread.start()
    
    
    def __stop_ai_input_output(self):
        """
        Stops all AI-opponent input/output threads.
        """

        if (self._ai_input_thread != None):
            self._ai_input_thread.join()
        if (self._ai_response_thread != None):
            self._ai_response_thread.join()


    def __stop_movement_threads(self):
        """
        Stops all movements threads, if some are still alive.
        """

        if (self._player_moving_thread.is_alive()):
            self._player_moving_thread.join()
        if (self._ai_moving_thread.is_alive()):
            self._ai_moving_thread.join()