import openai
from ChatGPT_Controller import ChatGPT
from ChatGPT_Client import ApiClientCreator

class ChatGPT_Opponent():
    
    def __init__(self, config_file, chatgpt_model, sys_prompt_maze_solver, sys_prompt_character_engagement):
        api_client = ApiClientCreator().get_client(config_file)
        self.chatgpt_maze_solver = ChatGPT(api_client)
        
        
        self.sys_prompt_maze_solver = sys_prompt_maze_solver
        self.sys_prompt_character_engagement = sys_prompt_character_engagement
        
        self.sys_prompt_maze_solver = "Gib eine zufällige Richtung an. Valide Richtungen sind: right, left, up, down. Gib nur die Richtungen, nichts weiter, und verwende genau die Schreibweise: right, left, up, down"
        self.sys_prompt_character_engagement = "Du musst einen Character in einem Spiel steuern. Du bekommst die Richtung übergeben, in die der Charakter als nächstes laufen soll. Schreibe einen Satz, in dem du dem Charakter darauf hinweist, in die gegebene Richtung zu laufen. Wenn der Charakter mit deiner Anweisung nicht zufrieden ist, wird er es dir sagen und du musst es nochmal versuchen, indem du deine Anfrage entsprechend der Bemerkungen vom Charakter korrigierst. Falls die Anweisung akzeptiert wurde, solltest du dich ebenfalls die Antwortweise vom Character merken und die nächste Anfrage darauf anpassen."
        
        self.model = chatgpt_model
    
    
    def get_movement_message(self, maze, move, current_pos, end_pos, chara_response):
        #move = self.__solve_maze__(maze, current_pos, end_pos
        instruction = chara_response[0] + " " + move
 
        
        try:
            response = self.chatgpt_maze_solver.text_to_text(text=instruction, sys_prompt=self.sys_prompt_character_engagement, model=self.model)
        except openai.APIError as e:
            raise e
        
        movement_message = response.choices[0].message.content
        
        print(f"[Debug-AI-Opponent]\nMovement Message for {move}: {movement_message}")
        
        return movement_message
    
    
    def __solve_maze__(self, maze, current_pos, end_pos):
        maze_info = ""
        for row in maze:
            for cell in row:
                maze_info += str(cell)
            maze_info += "\n"
            
        maze_info += ("Aktuelle Position: " + str(current_pos) + "\n")
        maze_info += ("Ziel: " + str(end_pos) + "\n")
            
        try:
            oponent_response = self.chatgpt_maze_solver.text_to_text(text=maze_info, sys_prompt=self.sys_prompt_maze_solver, model=self.model)
        except openai.APIError as e:
            raise e
        
        next_move = oponent_response.choices[0].message.content
        
        print(f"[Debug-AI-Opponent]\nNext Move from {str(current_pos)} to {str(end_pos)}: {next_move}")
        
        return next_move