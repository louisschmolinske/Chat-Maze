from Colors import Colors
import pygame
import textwrap
import sys

class Screen():
    # Default screens' resolution
    TEST_RES = (1280, 720)

    FONT_SIZE = 28

    DEFAULT_TEXT_COLOR = Colors.WHITE.value

    # A dict to store a notification message
    NOTE = {
        'TEXT': [],
        'POSITION': (),
        'BOUND_RECT': None,
        'BACKGROUND_COLOR': Colors.GREY.value,
        'BOUND_COLOR': Colors.PINK.value
    }
    # Amount of chars of a single notification's line
    NOTE_LINE_LENGTH = 60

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
        # A flag to signalize, whether the last
        # saved notification should be shown or not
        self._is_notified = False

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
        
    def add_note(self, line : str, pos : tuple[int]):
        """
        Saves a note to show at the given point.

        Args:
            line (str): The text to save.
            pos (tuple[int]): The center point of the text.
        """

        self._is_notified = True

        lines = []

        wrapped_text = textwrap.wrap(line, self.NOTE_LINE_LENGTH)
        bound_rect = pygame.Rect(
            0,
            0,
            0,
            0.1 * self.TEXTBOX_HEIGHT
        )

        # Stretching the bound rect to fit the lines
        for wrapped_line in wrapped_text:
            rendered_text = self.base_font.render(wrapped_line, True, self.DEFAULT_TEXT_COLOR)

            bound_rect.width = max(bound_rect.width, rendered_text.get_width())
            bound_rect.height += rendered_text.get_height()

            lines.append(rendered_text)

        # Adding the finish line with a hint to close the notification's window
        end_line = self.base_font.render('[Leertaste] um fortzufahren',
                                         True,
                                         self.DEFAULT_TEXT_COLOR)
        
        bound_rect.width = max(bound_rect.width, end_line.get_width())
        bound_rect.height += 2 * end_line.get_height()

        lines.append(end_line)

        # Adjusting text's first line's position to the given point
        # Note: the coords are considered to begin at the top-left corner
        text_pos = (pos[0], pos[1] - bound_rect.height / 2)
        # and adjusting bound rect's properties
        bound_rect.x = pos[0] - bound_rect.width / 2 - self.CHAR_WIDTH
        bound_rect.y = pos[1] - bound_rect.height / 2 - 0.025 * self.TEXTBOX_HEIGHT
        bound_rect.width += 2 * self.CHAR_WIDTH

        # Saving the notification
        self.NOTE['TEXT'] = lines
        self.NOTE['POSITION'] = text_pos
        self.NOTE['BOUND_RECT'] = bound_rect
    def remove_note(self):
        """
        Resets the note's placeholder and disables it's showing.
        """

        self.add_note('No text here :3', (self._res_x / 2, self._res_y / 2))
        self._is_notified = False
    def _draw_note_box(self):
        # Drawing background rect
        pygame.draw.rect(self._window,
                         self.NOTE['BACKGROUND_COLOR'],
                         self.NOTE['BOUND_RECT'])
        # Drawing the bound of the box
        pygame.draw.rect(self._window,
                         self.NOTE['BOUND_COLOR'],
                         self.NOTE['BOUND_RECT'],
                         2)
        # And finally the notification's text
        lines = self.NOTE['TEXT']
        start_pos = self.NOTE['POSITION']
        for i in range(len(lines) - 1):
            # Centering each line horizontally around the start point
            # and shifting it downwards
            blit_pos = (start_pos[0] - lines[i].get_width() / 2,
                        start_pos[1] + i * self.TEXTBOX_HEIGHT)
            self._window.blit(lines[i], blit_pos)
        
        # Drawing the last line
        end_line = lines[len(lines) - 1]
        # Leaving one line space to the last one
        blit_pos = (start_pos[0] - end_line.get_width() / 2,
                    start_pos[1] + (len(lines)) * self.TEXTBOX_HEIGHT)
        self._window.blit(end_line, blit_pos)

    def close(self):
        """
        Finishes pygame and closes the app.
        """

        pygame.quit()
        sys.exit()