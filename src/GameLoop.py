from AudioHandler import AudioHandler
from ChatGPT_Client import ApiClientCreator
from ChatGPT_Controller import ChatGPT
from ChatGpt_Opponent import ChatGPT_Opponent
from ChatScreen import ChatScreen
from CommandHandler import Command
from GameHandler import GameHandler
from Player import Player
import openai
import queue, threading
import time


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
    
    
    def __init__(self, game_data_queue : queue, enable_ai_opponent = False):
        ###################################################################################################
        #The ChatGPT_Controller expects the json file to be in the same directory as ChatGPT_Controller.py
        #and it musst contain a key-value-pair where the key is called: "api_key"
        ###################################################################################################
        print(f"[Debug]\n AI Opponent: {enable_ai_opponent}")
        
        self.ai_opponent_enabled = enable_ai_opponent
        
        self.chat_window = ChatScreen()
        self._audio_handler = AudioHandler()
        
        self._gameHandler = GameHandler()
        # Setting start idle frame (maze)
        self.maze = self._gameHandler.get_game_stats()[0]
        # and a timer for switching idle frames
        self._idleTimer = threading.Timer(self.maze[3], self.__switch_idle_frame)
        
        self._apiClient = ApiClientCreator.get_client(file_name=CONFIG_FILE_NAME)
        self.chatgpt = ChatGPT(self._apiClient)
        
        
        
        
        # Print welcome message by initializing CommandHandler
        self._commandHandler = Command(self)
        
        self.player = Player(self.maze[1])
        self._maze_window_queue = game_data_queue
        self._maze_window_queue.put((self.player, self.maze, 17, self.chat_window.is_quit))

        self.__choose_difficulty()
        # Print start message
        self._commandHandler.execute("__/start")
        
        self.prompt = self._gameHandler.prompt               # [name, promptLine]
        self._gameStats = self._gameHandler.get_game_stats() # [[(active)maze], [debuffDuration, renderDistance, rotationCounter]]
        self.maze = self._gameStats[0]
        
        self.audio_mode = False
        self._audio_is_ready_event = threading.Event()
        self._gameOver_event = threading.Event()
        self._chat_queue = queue.Queue()
        self._chatgpt_queue = queue.Queue()
        self._chatGPT_thread = threading.Thread(target=self.__get_chatgpt_response, kwargs={
            "chatgpt"   : self.chatgpt,
            "prompt"    : self.prompt[1]
        })
        
        if self.ai_opponent_enabled:
            self._ai_opponent_queue = queue.Queue()
            self.chara_reply_queue = queue.Queue()
            self.ai_opponent_thread = threading.Thread(target=self.__get_ai_opponent_response, kwargs={
                "sys_prompt_solve_maze"     :   "",
                "sys_prompt_answer"         :   ""
            })
            self.ai_opponent_thread.start()
        
        self._chatGPT_thread.start()

    
    def run(self):
        """
        The main game loop related to the current Game instance.

        Returns:
            None : Doesn't return any value.
        """
        
        last_chara_reply = ""
        running = not self.chat_window.is_quit
        if self.ai_opponent_enabled:
            self.chara_reply_queue.put(last_chara_reply)
        
        while running:    
            input = ""
            role = ""
                
            if (self.ai_opponent_enabled):
                try:
                    input = self._ai_opponent_queue.get(False)
                    role = "AI_Solver.exe"
                except queue.Empty as e:
                    pass
            else:
                input = self._get_user_input()
                role = "You"
                
            if (input != ""):
                print(f"[Interaction]\n{role}: {input}")
            
                # diplay user input on screen
                self.chat_window.add_message(input, role)
                
                if not self._commandHandler.execute(input):
                    self._chat_queue.put(input)
                            
            last_chara_reply = self.__apply_movement()
            
            if last_chara_reply != "" and self.ai_opponent_enabled:
                self.chara_reply_queue.put(last_chara_reply)
            
            self.chat_window.update()
            running = not self.chat_window.is_quit
            
            if self._gameHandler.isGameOver:
                self.__run_idle()
                continue

            self.__update_game_stats()


    def close(self):
        """
        Closes the game with finishing pygame and used threads.
        
        Returns:
            None : Doesn't return any value.
        """
        if self._idleTimer.is_alive():
            self.__stop_idle()
        self._gameOver_event.set()
        self._chatGPT_thread.join()
        self.chat_window.close()

        self._maze_window_queue.put((self.player, self.maze, self._gameStats[1][1], self.chat_window.is_quit))


    def _get_user_input(self):
        user_input = ""
        
        # get user input either via audio or text input
        if (self.audio_mode):
            user_input = self.__get_audio_user_input().strip()
        else:
            user_input = self.chat_window.get_user_input()
        
        return user_input
    
    
    def __get_ai_opponent_response(self, sys_prompt_solve_maze, sys_prompt_answer):
        chatGPT_opponent = ChatGPT_Opponent(CONFIG_FILE_NAME, GPT_MODEL, sys_prompt_solve_maze, sys_prompt_answer)
        
        while not self._gameOver_event.is_set():
            try:
                chara_reply = self.chara_reply_queue.get(False)
                opponent_input_message = chatGPT_opponent.get_movement_message(maze=self.maze, current_pos=self.player.currentPosition, end_pos=self.maze[2], chara_response=chara_reply)
                self._ai_opponent_queue.put(opponent_input_message)
            except queue.Empty as e:
                pass
    

    def __move_until_wall(self, mVector: list[int]):
        """
        Moves the player towards the given move vector till the next wall\n
        or finish point. If the player runs out of maze, it'll be switched to\n
        the next one according to maze preset's connection.
        
        Parameters
        ----------
            mVector : list[int]
                The movement vector to add to player's position.
        
        Returns:
            None : Doesn't return any value.
        """
        while True:
            # Showing end screen if finish arrived
            if self._gameHandler.check_finish(self.player.currentPosition):
                print(f"[Session ended]\n" +
                      "Player successfully arrived the finish at {self.maze[2]} (~ UwU)~")
                
                self._gameHandler.reset_game(player = self.player, isFinished = True)
                self._gameOver_event.set()
                # Print end message
                self._commandHandler.execute("__/finish")
                break
            
            nextStep = [self.player.currentPosition[0] + mVector[0],
                        self.player.currentPosition[1] + mVector[1]]

            # Going to the next section of the maze preset if reached the border
            if self._gameHandler.check_border(nextStep):
                self._gameHandler.switch_section(self.player)
                self.__update_game_stats()
                nextStep = [self.player.currentPosition[0] + mVector[0],
                            self.player.currentPosition[1] + mVector[1]]
            
            # Stop moving in front of a wall
            if self._gameHandler.check_wall(nextStep):
                self._gameHandler.reduce_debuffs(self.player)
                break
            
            self.player.move(mVector)
            # * The maze and player are displayed on separate Process
            # * bcs of pygame for now :)
            self._maze_window_queue.put((self.player, self.maze, self._gameStats[1][1], self.chat_window.is_quit))

            time.sleep(0.3)
        
        # Stock player position (in non-rotated maze)
        position = self.player.get_rotated_position(4 - self._gameStats[1][2])
        # Console output of player position for debugging
        print(f"[Movement stopped]\nPlayer position: {position}")


    def __rough_request_debuff(self):
        """
        Lets GameHandler apply debuffs and print them in chat afterwards.
        
        Returns:
            None : Doesn't return any value.
        """
        debuffInfos = self._gameHandler.apply_debuffs(self.player)
        for debuff in debuffInfos:
            self.chat_window.add_message(debuff, "System")

    
    def __apply_movement(self):
        """
        Retrieves the movement vector from the ChatGPT response.

        This method fetches the movement vector from the ChatGPT response queue.
        It also calls the display/audio methods of the screen class in order to display/playback the ChatGPT response.
        
        It then moves the player or applays debuffs.

        Parameters
        ----------
        None

        Returns
        -------
        string
            Character message from the maze.
        """
        mVector = [0, 0]
        
        try:
            data = self._chatgpt_queue.get(False)
        except queue.Empty as e:
            return ""
        
        mVector = data.get("mVector")
        chatGPT_content = data.get("content")
        role = data.get("role")
        
        if role == "Error":
            self.chat_window.add_message(chatGPT_content, role)
        else:
            self.chat_window.add_message(chatGPT_content, self.prompt[0])
        
        # play ChatGpt message as audio if audio is turnd on  
        if (self.audio_mode):
            self._audio_is_ready_event.wait()
            self._audio_handler.play()
            self._audio_is_ready_event.clear()
        
        # apply debuffs or move the player accordingly        
        if mVector == [-1, -1]:
                self.__rough_request_debuff()
        elif mVector != [0,0]:
            self.__move_until_wall(mVector)    
        
        return chatGPT_content
    
    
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
            print("Audio input is ready")
            try:
                audio_input_as_text = self.chatgpt.audio_to_text()
            except openai.APIError as e:
                print("Audio to text Api call failed!")
                print(e)
                self.chat_window.add_message("Ups, es scheint als könnte ich dich nicht verstehen. Versuch es doch einfach nochmal :)", "Error")
            
            self._audio_handler.is_audio_ready = False
        
        return audio_input_as_text
    

    def reset(self):
        """
        Resets the game to the start instance (selecting difficulty).

        Returns:
            None : Doesn't return any value.
        """
        self.__stop_idle()
        self._gameHandler.reset_game(self.player)
        self.__update_game_stats()
        
        # gameStats will be additionally updated here
        self.__choose_difficulty()
        
        self.__clear_queues()
        self.__restart_chatGPT_thread()
        
        
    def restart(self):
        """
        Lets the user retry the current maze with the current prompt.
        Doesn't reset chatgpt history.

        Returns:
            None : Doesn't return any value.
        """
        self.__stop_idle()
        self._gameHandler.restart_game(self.player)

        self.__update_game_stats()

        self.chat_window.update()
        
        self.__clear_queues()
        self.__restart_chatGPT_thread()       

       
    def __choose_difficulty(self):
        """
        Lets the user choose the next difficulty and start a new game.\n
        The choice is given to GameHandler instance to receive\n
        a ChatGPT prompt and selected maze.

        Returns:
            None : Doesn't return any value.
        """
        options = ["TEST", "EASY", "NORMAL", "HARD"]
        self.chat_window.add_message("Please choose a difficulty: EASY, NORMAL, HARD",
                                     "System")
        level = ""
        
        while level == "":
            self.chat_window.update()
            level = self.chat_window.get_user_input().upper()
            
            # Drawing idle frame (maze)
            self.__run_idle()
            
            if level == "":
                continue
            if not level in options:
                self.chat_window.add_message("A valid one, please.", "System")
                level = ""
                print(f"<{level}>")
        
        self._gameHandler.set_level(self.player, level)
        self.__update_game_stats()
        self.prompt = self._gameHandler.prompt

        self.__stop_idle()
        self.chat_window.clear_chat()
        
       
    def __get_chatgpt_response(self, chatgpt, prompt):
        """
        Retrieves and processes responses from the ChatGPT model.

        This method runs in a separate thread and continuously fetches user inputs
        from the screen queue and sends them to the ChatGPT model. 

        Parameters
        ----------
        chatgpt : ChatGPT
            An instance of the ChatGPT class used to interact with the ChatGPT model.
        prompt : str
            The initial prompt to set the context for the ChatGPT model.

        Returns
        -------
        data : dict
            A dictionary containing the movement vector and the ChatGPT response.
            In order to be processed by the main game loop the data is put into the chatGPT queue.
        """
        from ChatGPT_Movment_Controller import chatgpt_movment
        
        #map character names to voices
        #for reference, see the OpenAI API documentation: https://platform.openai.com/docs/guides/text-to-speech/overview        
        voices={ "Prinz Reginald":"onyx", "Larry":"echo","Clyde":"shimmer","Lawrie":"fable", "Imane":"alloy","Sophia":"nova"}
        
        temperatur = 0.25
        data = {
            "content": "",
            "role": "GPT-4o",
            "mVector": [0, 0]
        }

        movmentChatGPT = chatgpt_movment(chatgpt=chatgpt, model=GPT_MODEL)

        while not self._gameOver_event.is_set():
            try:        
                msg = self._chat_queue.get(False)
                #chatGPT call
                data["mVector"], data["content"] = movmentChatGPT.get_vector(msg, temperatur, prompt)
                
                if (self.audio_mode):
                    name = self.prompt[0]
                    current_voice = voices.get(name, "onyx")
                    chatgpt.text_to_audio(data["content"],voice=current_voice)
                    self._audio_is_ready_event.set()
                
                data["role"] = "GPT-4o" 
                self._chatgpt_queue.put(data)
            except queue.Empty:
                pass
            except OSError as e:
                #This is a huge problem. We most certainly need to restart the entire program.
                data["mVector"] = [0, 0]
                data["content"] = "Ohhhhhh, da ist etwas gewaltig schiefgelaufen, wenden sie sich bitte an die betreuenden Studenten :("
                data["role"] = "Error"
                print("FATAL ERROR")
            except openai.APIError as e: 
                data["mVector"] = [0, 0]
                data["content"] = "Ups es scheint als könnte ich die OpenAI Server nicht erreichen. Versuch es doch einfach nochmal :)"
                data["role"] = "Error"
                self._chatgpt_queue.put(data)
                print("API CALL ERROR")

            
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

    
    def __update_game_stats(self):
        """
        Gets new gameStats[] with active(switched/rotated) maze\n
        as well as debuff's infos.
                
        Returns:
            None : Doesn't return any value.
        """
        self._gameStats = self._gameHandler.get_game_stats()      #[[(active)maze], [debuffDuration, renderDistance, rotationCounter]]
        self.maze = self._gameStats[0]

        self._maze_window_queue.put((self.player, self.maze, self._gameStats[1][1], self.chat_window.is_quit))


    def __clear_queues(self):
        """
        Clears the ChatGPT and screen input queues.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        self._chatgpt_queue.queue.clear()
        self._chat_queue.queue.clear()
    
    
    def __restart_chatGPT_thread(self):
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
        
        self._chatGPT_thread.join()
        self.ai_opponent_thread.join()
        
        self._gameOver_event.clear()
        
        self.chatgpt = ChatGPT(self._apiClient)

        self._chatGPT_thread = threading.Thread(target=self.__get_chatgpt_response,
                                               kwargs={
                                                "chatgpt"   : self.chatgpt,
                                                "prompt"    : self.prompt[1]
                                                })
        self._chatGPT_thread.start()
        
        self.ai_opponent_thread = threading.Thread(target=self.__get_ai_opponent_response, kwargs={
                "sys_prompt_solve_maze"     :   "",
                "sys_prompt_answer"         :   ""
            })
        self.ai_opponent_thread.start()