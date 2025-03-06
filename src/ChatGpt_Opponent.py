import openai
from ChatGPT_Controller import ChatGPT
from ChatGPT_Client import ApiClientCreator

class ChatGPT_Opponent():
    
    def __init__(self, config_file, chatgpt_model, sys_prompt_maze_solver, sys_prompt_character_engagement):
        api_client = ApiClientCreator(config_file)
        self.chatgpt_maze_solver = ChatGPT(api_client)
        self.sys_prompt_maze_solver = sys_prompt_maze_solver
        self.sys_prompt_character_engagement = sys_prompt_character_engagement
        self.model = chatgpt_model
    
    
    def get_movement_message(self, maze, current_pos, end_pos, chara_response):
        
        move = self.__solve_maze__(maze, current_pos, end_pos)
        
        instruction = chara_response + " " + move
        
        try:
            response = self.chatgpt_maze_solver.text_to_text(instruction, self.sys_prompt_character_engagement, self.model)
        except openai.APIError as e:
            raise e
        
        movement_message = response.choices[0].message.content
        
        return movement_message
    
    
    def __solve_maze__(self, maze, current_pos, end_pos):
        maze_info = maze +  " " + current_pos + " " + end_pos
            
        try:
            oponent_response = self.chatgpt_maze_solver.text_to_text(maze_info, self.sys_prompt_maze_solver, self.model)
        except openai.APIError as e:
            raise e
        
        next_move = oponent_response.choices[0].message.content
        
        return next_move