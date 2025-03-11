from pathlib import Path
import json

class Command():
    
    def __init__(self, game):
        self.game = game
        self.chatgpt = self.game.chatgpt
        
        self.info_txt = "This is a info text, it texts infos"
        self.command_list = "This is a help texts , it texts helps"
        self.help_txt = {"placeholder" : "This is a help text, it texts helps"}
        self.welcome_txt = "Text to show at the start"
        self.start_txt = "Text to show after a game has started"
        self.end_txt = "Text to show after a game is finished"
        self.help_prompt = "Du bekommst einen Text übergeben. Bitte fass ihn in drei Sätzen zusammen."        
        self.quack_txt = "quack"
        
        self.__get_command_txt_from_json()
        
        self.commands = {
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
        
        self.__print_welcome_message()
        
    def execute(self, input):
        command = self.commands.get(input.lower().strip(), None)

        if command == None:
            return False
        
        command()
        
        return True
    
    
    def __help(self):
        promptKey = self.game.prompt[0]
        self.game.chat_window.add_message(self.help_txt.get(promptKey), promptKey)
    
    def __info(self):
        self.game.chat_window.add_message(self.info_txt)
    
    
    def __newgame(self):
        self.__print_welcome_message()
        self.game.reset()
        self.game.chat_window.add_message(self.start_txt)
        
    
    def __restart(self):
        self.game.restart()
        self.game.chat_window.add_message(self.start_txt)
    
    
    def __clear(self):
        self.game.chat_window.clear_chat()

    
    def __commands(self):
        self.game.chat_window.add_message(self.command_list, "System")
    
    
    def __audio_on(self):
        self.game.audio_mode = True
        self.game.chat_window.add_message("Drücke STRG und Leertaste zum sprechen", "System")

    
    def __audio_off(self):
        self.game.audio_mode = False
        self.game.chat_window.add_message("Die Spracheingabe ist nun deaktiviert", "System")
        

    def __print_welcome_message(self):
        self.__clear()
        self.game.chat_window.add_message("      __  __     ______   __      __         ")
        self.game.chat_window.add_message("     /\ \_\ \   /\__  _\ /\ \  _  \ \        ")
        self.game.chat_window.add_message("     \ \  __ \  \/_/\ \/ \ \ \/ \".\ \       ")
        self.game.chat_window.add_message("      \ \_\ \_\    \ \_\  \ \__/\".~\_\      ")
        self.game.chat_window.add_message("       \/_/\/_/     \/_/   \/_/   \/_/       ")
        self.game.chat_window.add_message("*********************************************")
        
        self.game.chat_window.add_message(self.welcome_txt)
    
    def __print_start_message(self):
        self.game.chat_window.add_message(self.start_txt)

    def __print_end_message(self):
        self.game.chat_window.add_message("*********************************************")
        self.game.chat_window.add_message("*            --Congratulations--            *")
        self.game.chat_window.add_message("*********************************************")

        self.game.chat_window.add_message(self.end_txt, "")
        self.__info()
    
    def __quack(self):
        self.game.chat_window.add_message(self.quack_txt, "System")

    def __exit(self):
        self.game.chat_window.is_quit = True
    
    
    def __get_command_txt_from_json(self):
        display_texts_file = Path(__file__).parent / "assets" / "command_texts.json"
        display_texts_file.resolve()
        
        try:
            with open(display_texts_file, "r") as file:
                data = json.load(file)
                
                self.info_txt = data["info_text"]
                self.command_list = data["command_list"]
                self.help_txt = data["help_text"]
                self.welcome_txt = data["welcome_text"]
                self.start_txt = data["start_text"]
                self.end_txt = data["end_text"]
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
    def _load_notes(self, code : str = 'LOAD'):
        """
        Loads and adds pre-defined guiding notes to the chat and maze screen.
        """
        
        notes = {}
        # Reading the file with notes
        file_guide_texts = Path(__file__).parent / "assets" / "guide_texts.json"
        file_guide_texts.resolve()
        with open(file_guide_texts) as json_file:
            notes = json.load(json_file)
        # and adding them to the chat screen
        for key in notes.keys():
            for i in range(len(notes[key])):
                note_id = f'{key}_{i + 1}'
                self.game.chat_window.add_note(note_id,
                                               notes[key][i][0],
                                               notes[key][i][1],
                                               notes[key][i][2])


    def __get_help_txt_from_chatgpt(self):
        
        message = self.game.chatgpt.construct_message(userInput=self.game.prompt, system_prompt=self.help_prompt)
        print(message)
        chat_response = self.game.chatgpt.text_to_text(message=message, model="gpt-4o")
        
        content = chat_response.choices[0].message.content
        
        return content