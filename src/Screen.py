from Colors import Colors
import pygame
import sys

class Screen():
    # Default screens' resolution
    TEST_RES = (1280, 720)

    FONT_SIZE = 28

    DEFAULT_TEXT_COLOR = Colors.WHITE.value

    # Dictionary that associates Authors with colors displayed in the chat
    PERSONALITY_COLORS = {
        "##### ": Colors.PINK.value,
        "System": Colors.GREY.value,
        "You"   : Colors.LIMEGREEN.value,
        "Prinz Reginald": Colors.YELLOW.value,
        "Larry" : Colors.CYAN.value,
        "Clyde" : Colors.BLUE.value,
        "Lawrie": Colors.ORANGE.value,
        "Imane" : Colors.PINK.value,
        "Sophia": Colors.GREEN.value,
        "Error" : Colors.RED.value
    }

    def __init__(self, caption : str = "Chat_Leap", monitor_number : int = 0):
        # Initializing pygame
        pygame.init()
        pygame.mixer.init()
        pygame.display.set_caption(caption)

        # Adapting UI parameters to selected main screen's resolution
        # * Note: -1 is reserved for test-resolution
        self._resize_ui(-1)

        self._res_x = self._window.get_width()
        self._res_y = self._window.get_height()

        self.base_font = pygame.font.SysFont('monospace821', self.FONT_SIZE)

        # The width of a single char
        self.CHAR_WIDTH = self.base_font.size('a')[0]
        # The height of message/text boxes
        self.TEXTBOX_HEIGHT = self.base_font.size('A')[1]

        self.is_quit = False

    def _resize_ui(self, monitor_number: int = 0):
        """
        Calculates UI elements' offsets and parameters based on screen resolution.

        Args:
            monitor_number (int): The number of the monitor to adjust UI onto.
            (0 by default)
        """

        # * Setting the test resolution if specified
        if (monitor_number == -1):
            res_x, res_y = self.TEST_RES
            monitor_number = 0
        else:
            # Getting sizes of all connected screens
            display_sizes = pygame.display.get_desktop_sizes()
            
            # and choosing the right screen based on it's number and the number of connected ones
            if len(display_sizes) >= monitor_number + 1:
                res_x , res_y = display_sizes[monitor_number]
            else:
                res_x , res_y = display_sizes[0]
                monitor_number = 0

        # Setting pygame display
        # * Pass pygame.NOFRAME for flags to hide window's closing x
        self._window = pygame.display.set_mode(
            size= [res_x, res_y],
            flags= 0,
            display= monitor_number)
        
    def close(self):
        """
        Finishes pygame and closes the app.
        """

        pygame.quit()
        sys.exit()