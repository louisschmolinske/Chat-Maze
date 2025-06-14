from pathlib import Path
import json

class Command():
    
    def __init__(self, game):
        self.game = game
        self.chatgpt = self.game.chatgpt
        
        self.info_txt = "This is a info text, it texts infos"
        self.command_list = "This is a help texts , it texts helps"
        self.help_txt = {"placeholder" : "This is a help text, it texts helps"}
        self.guide_txt = "Text to show, if user requested a guide w/o selecting an option at the beginning xd"
        self.welcome_txt = "Text to show at the start"
        self.start_txt = "Text to show after a game has started"
        self.end_txt_win = "Text to show after a game is finished"
        self.end_txt_lost = "Text to show after a game is finished"
        self.help_prompt = "Du bekommst einen Text übergeben. Bitte fass ihn in drei Sätzen zusammen."        
        self.quack_txt = "quack"

        self.winner = ""
        
        self.__get_command_txt_from_json()
        
        self.commands = {
            "/guide"     :   self.load_notes,
            "/help"      :   self.__help,
            "/info"      :   self.__info,
            "/newgame"   :   self.__newgame,
            "/restart"   :   self.__restart,
            "/clear"     :   self.__clear,
            "/commands"  :   self.__commands,
            "/audio on"  :   self.__audio_on,
            "/audio off" :   self.__audio_off,
            "/quack"     :   self.__quack,
            "/exit"      :   self.__exit,
            "__/start"   :   self.__print_start_message,
            "__/finish"  :   self.__print_end_message
        }

        self.shortcuts = {
            "/g" : "/guide",
            "/h" : "/help",
            "/i" : "/info",
            "/n" : "/newgame",
            "/r" : "/restart",
            "/cl": "/clear",
            "/c" : "/commands",
            "/e" : "/exit"
        }
        
        self.is_guide_required = False
        # A placeholder for guide's preview's messages
        self._guide_messages = {}
        # A placeholder for the MazeScreen's note
        self.rules_note = ['id',
                            "Text with game rules to show on the MazeScreen",
                           [-1, -1],
                           -1]

        self.__print_welcome_message()
        
    def execute(self, user_input):
        shortcut = self.shortcuts.get(user_input.lower().strip(), None)
        user_input = user_input if shortcut == None else shortcut

        command = self.commands.get(user_input.lower().strip(), None)

        if command == None:
            return False
        try:
            command()
        except Exception as e:
            print(f"Exception in Command: {user_input.upper().strip()}")
            print(e)
            pass
        
        return True

    def __help(self):
        promptKey = self.game.prompt[0]
        self.game.chat_window.add_message(self.help_txt.get(promptKey), promptKey)
    
    def __info(self):
        self.game.chat_window.add_message(self.info_txt)
    
    
    def __newgame(self):
        self.__clear()
        self.__print_welcome_message()
        self.game.reset()
        
    
    def __restart(self):
        self.__clear()
        self.game.restart()


    def show_guide_messages(self, note_id : str = 'blank'):
        """
        Adds pre-loaded guide messages related to the note with
        given note_id. If no guide option was selected, shows the
        default message instead.

        Args:
            note_id (str): The id of a note to show messages for.
                If invalid id is given, returns w/o doing anything.
                ('blank' by default).
        """

        if (not note_id in self._guide_messages.keys()):
            return
        
        self.__clear()
        for i in range(len(self._guide_messages[note_id])):
            line = self._guide_messages[note_id][i][0]
            author = self._guide_messages[note_id][i][1]

            if (author == 'Player'):
                author = self.game.player.name

            self.game.chat_window.add_message(line, author)
        
        self._guide_messages.pop(note_id)


    def __clear(self):
        self.game.chat_window.clear_chat()

    
    def __commands(self):
        self.game.chat_window.add_message(self.command_list, "System")
    
    
    def __audio_on(self):
        # self.game.audio_mode = True
        # self.game.chat_window.add_message("Drücke STRG und Leertaste zum sprechen", "System")
        print('[Interaction]\nTried to enable audio I/O')
    
    def __audio_off(self):
        # self.game.audio_mode = False
        # self.game.chat_window.add_message("Die Spracheingabe ist nun deaktiviert", "System")
        print('[Interaction]\nTried to disable audio I/O')

    def __print_welcome_message(self):
        self.__clear()
        self.game.chat_window.add_message("      __  __     ______   __     __           "
                                        + "|     /\ \_\ \   /\__  _\ /\ \  _ \ \         "
                                        + "|     \ \  __ \  \/_/\ \/ \ \ \/ \".\ \       "
                                        + "|      \ \_\ \_\    \ \_\  \ \__/\".~\_\      "
                                        + "|       \/_/\/_/     \/_/   \/_/   \/_/       ")
        
        self.game.chat_window.add_message(self.welcome_txt)
    
    def __print_start_message(self):
        self.game.chat_window.add_message(self.start_txt, 'System')

    def __print_end_message(self):
        if self.winner != "AI_Solver.exe":
            finish_message = "********************************************" \
                            "*            --Congratulations--           *" \
                            "********************************************|" + self.end_txt_win
        else:
            finish_message = "********************************************" \
                            "*               --Game Over--              *" \
                            "********************************************|" + self.end_txt_lost
        self.game.chat_window.add_note(note_id= 'FINISH',
                                       line= finish_message,
                                       pos= [-1, -1],
                                       line_len= -1,
                                       show_close_hint = True,
                                       close_hint =
                                       '[R]estart - wiederholen    ' \
                                       '[N]ew game - neues Spiel')
    
        play_time = self.game.chat_window.get_play_time()        
        winner_name = 'Maschine' if self.winner == 'AI_Solver.exe' else 'Menschheit'
        finish_message = f'Das Spiel ist zu Ende. ' \
                         f'Du hast {int(play_time[:2])} m und {int(play_time[3:])} s ' \
                         f'für dieses Maze gebraucht.'                         
        self.game.chat_window.add_message(finish_message, 'System')

        finish_message = f'In dieser Runde hat die {winner_name} gewonnen.'
        self.game.chat_window.add_message(finish_message, 'System')
        self.game.opponent_chat_queue.put({'MESSAGE': [f'Das Spiel ist zu Ende.|{finish_message}',
                                                       'System']})


    def __quack(self):
        self.game.chat_window.add_message(self.quack_txt, "System")

    def __exit(self):
        self.game.chat_window.is_quit = True
    
    
    def __get_command_txt_from_json(self):
        display_texts_file = Path(__file__).parent / "assets" / "command_texts.json"
        display_texts_file.resolve()
        
        try:
            with open(file= display_texts_file, mode= "r", encoding= "utf-8") as file:
                data = json.load(file)
                
                self.info_txt = data["info_text"]
                self.command_list = data["command_list"]
                self.help_txt = data["help_text"]
                self.guide_txt = data["guide_text"]
                self.welcome_txt = data["welcome_text"]
                self.start_txt = data["start_text"]
                self.end_txt_win = data["end_text_win"]
                self.end_txt_lost = data["end_text_lost"]
                self.help_prompt = data["help_prompt"]
                self.quack_txt = data["quack_text"]
        except FileNotFoundError as e: 
            print("display_texts.json was not found")
            print(e)
        except json.JSONDecodeError as e: 
            print("There was an Error while decoding command_texts.json")
            print(e)
        except OSError as e: 
            print("There was an Error while reading a File")
            print(e)
    def load_notes(self, load_messages = False):
        """
        Loads and adds pre-defined guiding notes to the chat and maze screens.

        Args:
            load_messages (bool, optional):
                An addition flag to load support messages for a guide.
                (False by default).
        """
        
        # If user hasn't selected the option, show the default message
        if (not self.is_guide_required):
            self.game.chat_window.add_message(self.guide_txt, 'System')
            return
        
        notes = {}
        # Reading the file with notes
        file_guide_texts = Path(__file__).parent / "assets" / "guide_texts.json"
        file_guide_texts.resolve()
        with open(file= file_guide_texts, encoding= "utf-8") as json_file:
            notes = json.load(json_file)
        # and adding them to the chat screen
        for key in notes.keys():
            for i in range(len(notes[key])):
                note_id = f'{key}_{i + 1}'
                # Saving a rules' note separately
                # to add after the guide is complete
                if (key == 'RULES'):
                    self.rules_note = [note_id,
                                        notes[key][i][0],
                                        notes[key][i][1],
                                        notes[key][i][2]]
                    continue

                self.game.chat_window.add_note(note_id,
                                               notes[key][i][0],
                                               notes[key][i][1],
                                               notes[key][i][2])

        # If notes've been loaded for the second time in a session,
        # don't load the preview's messages
        if (not load_messages):
            return
        
        # Reading the file with notes' messages
        file_guide_messages = Path(__file__).parent / "assets" / "guide_messages.json"
        file_guide_messages.resolve()
        with open(file= file_guide_messages, encoding= "utf-8") as json_file:
            self._guide_messages = json.load(json_file)


    def __get_help_txt_from_chatgpt(self):
        
        message = self.game.chatgpt.construct_message(userInput=self.game.prompt, system_prompt=self.help_prompt)
        print(message)
        chat_response = self.game.chatgpt.text_to_text(message=message, model="gpt-4o")
        
        content = chat_response.choices[0].message.content
        
        return content