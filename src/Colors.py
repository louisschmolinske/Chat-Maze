from enum import Enum

class Colors(Enum):
    WHITE = (255, 255, 255)        # Walls
    BLACK = (0, 0, 0)              # Canvas (default)
    RED = (255, 0, 0)              # Finish
    LIMEGREEN = (124, 218, 88)     # Human
    GREY = (100 ,100, 100)         # AI-opponent
    BLUE = (0, 125, 250)           # ChatGPT-Role colors
    CYAN = (90, 226, 230)           
    GREEN = (0, 220, 90)
    ORANGE = (254, 152, 0)
    PINK = (254, 0, 254)
    YELLOW = (254, 222, 90)

class Tints(Enum):
    RED = (122, 0, 0)              # Finish
    LIMEGREEN = (62, 109, 44)      # Human
    GREY = (50 ,50, 50)            # Ai-opponent / Canvas (default)
    BLUE = (0, 63, 125)            # ChatGPT-Role colors
    CYAN = (45, 113, 115)           
    GREEN = (0, 122, 0)
    ORANGE = (126, 76, 0)
    PINK = (127, 0, 127)
    YELLOW = (127, 111, 45)