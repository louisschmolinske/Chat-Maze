from Colors import Colors, Tints
import pygame
import sys
import textwrap
import time

class Screen():
    # Default screens' resolution
    TEST_RES = (1280, 720)

    FONT_SIZE = 28

    DEFAULT_TEXT_COLOR = Colors.WHITE.value
    TIMER_TEXT_COLOR = Colors.GREY.value

    # A list to store multiple notes
    NOTES = []
    NOTE_BACKGROUND = Colors.GREY.value
    NOTE_BOUND_COLOR = Colors.PINK.value
    # Amount of chars of a single notification's line
    NOTE_LINE_LENGTH = 60

    # The char to mark line breaks
    LINE_BREAK_CHAR = '|'

    # Individual colors and tints for each message author
    PERSONALITY_COLORS = {
        "##### ": [Colors.PINK.value, Tints.PINK.value],
        "System": [Colors.GREY.value, Tints.GREY.value],
        "Du"    : [Colors.LIMEGREEN.value, Tints.LIMEGREEN.value],
        "You"   : [Colors.LIMEGREEN.value, Tints.LIMEGREEN.value],
        "Prinz Reginald": [Colors.YELLOW.value, Tints.YELLOW.value],
        "Larry" : [Colors.CYAN.value, Tints.CYAN.value],
        "Clyde" : [Colors.BLUE.value, Tints.BLUE.value],
        "Lawrie": [Colors.ORANGE.value, Tints.ORANGE.value],
        "Imane" : [Colors.PINK.value, Tints.PINK.value],
        "Sophia": [Colors.GREEN.value, Tints.GREEN.value],
        "Error" : [Colors.RED.value, Tints.RED.value]
    }

    def __init__(self, caption : str = "Chat_Leap", monitor_number : int = 0):
        # Initializing pygame
        pygame.init()
        pygame.mixer.init()
        pygame.display.set_caption(caption)
        # Setting the KEYDOWN events' repeat intervals for every key
        pygame.key.set_repeat(250, 50)
        
        # Adapting UI parameters to selected main screen's resolution
        # * Note: 0 is reserved for test-resolution
        self._resize_ui(monitor_number)

        self._res_x = self._window.get_width()
        self._res_y = self._window.get_height()

        self.base_font = pygame.font.SysFont('monospace821', self.FONT_SIZE)

        # The width of a single char
        self.CHAR_WIDTH = self.base_font.size('A')[0]
        # The height of message/text boxes
        self.TEXTBOX_HEIGHT = self.base_font.size('A|)')[1]

        self.is_quit = False
        # A flag to signalize, whether the last
        # saved notification should be shown or not
        self._is_notified = False

        # The start / end time of current session (not runtime)
        self._start_time = None
        self._play_time = None

    def _resize_ui(self, monitor_number: int = 0):
        """
        Calculates UI elements' offsets and parameters based on screen resolution.

        Args:
            monitor_number (int): The number of the monitor to adjust UI onto.
            (0 by default)
        """

        # * Setting the test resolution and enabling top bar by default
        res_x, res_y = self.TEST_RES
        flags = 0

        # If monitor number is specified
        if (monitor_number > 0):
            # Getting sizes of all connected screens
            display_sizes = pygame.display.get_desktop_sizes()
            flags = pygame.NOFRAME
            # and index of the given one based on its number
            monitor_number -= 1
            
            # If monitor's index is out of range (too big), choose the first monitor
            if (len(display_sizes)- 1 < monitor_number):
                monitor_number = 0
            
            # Setting the target resolution
            res_x , res_y = display_sizes[monitor_number]

        # Setting pygame display
        # * Pass pygame.NOFRAME for flags to hide window's closing x
        self._window = pygame.display.set_mode(
            size= [res_x, res_y],
            flags= flags,
            display= monitor_number)
        
    def add_note(self, note_id : str,
                 line : str,
                 pos : tuple[int],
                 line_len : int,
                 show_close_hint : bool = True,
                 close_hint : str = 'Beliebige [Taste] drücken um fortzufahren'):
        """
        Saves a note to show at the given point.

        Args:
            note_id (str) : The id of a note.
            line (str): The text to save.
            pos (tuple[int]) : The center point of the text.
            line_len (int) : The amount of chars in a single line.
            show_close_hint (bool): A flag to add a "Click-To-Continue" line.
                (True by default).
            close_hint (str) : The line that guides the user to close the notification.
                ('Beliebige [Taste] um fortzufahren' by default).
        """

        self._is_notified = True

        lines = []

        line_len = line_len if (line_len != -1) else self.NOTE_LINE_LENGTH
        bound_rect = pygame.Rect(
            0,
            0,
            0,
            0.1 * self.TEXTBOX_HEIGHT
        )
        
        split_text = line.split(self.LINE_BREAK_CHAR)
        for split_line in split_text:
            wrapped_text = textwrap.wrap(split_line, line_len)

            # Stretching the bound rect to fit the lines
            for wrapped_line in wrapped_text:
                rendered_text = self.base_font.render(wrapped_line, True, self.DEFAULT_TEXT_COLOR)

                bound_rect.width = max(bound_rect.width, rendered_text.get_width())
                bound_rect.height += self.TEXTBOX_HEIGHT

                lines.append(rendered_text)

        # Adding the finish line with a hint to close the notification's window
        if (show_close_hint):
            end_line = self.base_font.render(close_hint,
                                            True,
                                            self.DEFAULT_TEXT_COLOR)
            
            bound_rect.width = max(bound_rect.width, end_line.get_width())
            bound_rect.height += 2 * self.TEXTBOX_HEIGHT

            lines.append(end_line)

        # Centering note's coords, if specified
        if (pos[0] == -1):
            pos = (self._res_x / 2, pos[1])
        if (pos[1] == -1):
            pos = (pos[0], self._res_y / 2)

        # Adjusting text's first line's position to the given point
        # Note: the coords are considered to begin at the top-left corner
        text_pos = (pos[0], pos[1] - bound_rect.height / 2)
        # and adjusting bound rect's properties
        bound_rect.x = pos[0] - bound_rect.width / 2 - self.CHAR_WIDTH
        bound_rect.y = pos[1] - bound_rect.height / 2 - 0.025 * self.TEXTBOX_HEIGHT
        bound_rect.width += 2 * self.CHAR_WIDTH

        # Saving the notification
        note = {
            'ID': note_id,
            'TEXT': lines,
            'POSITION': text_pos,
            'BOUND_RECT': bound_rect,
            'BACKGROUND_COLOR': self.NOTE_BACKGROUND,
            'BOUND_COLOR': self.NOTE_BOUND_COLOR
        }
        self.NOTES.append(note)
    def remove_notes(self):
        """
        Resets the note's list and disables their's showing.
        """

        self.NOTES.clear()
        self._is_notified = False
    def _draw_note_box(self):
        # Getting the first note on the list
        note = self.NOTES[0]

        # Drawing background rect
        pygame.draw.rect(self._window,
                         note['BACKGROUND_COLOR'],
                         note['BOUND_RECT'])
        # Drawing the bound of the box
        pygame.draw.rect(self._window,
                         note['BOUND_COLOR'],
                         note['BOUND_RECT'],
                         2)
        # And finally the notification's text
        lines = note['TEXT']
        start_pos = note['POSITION']
        for i in range(len(lines) - 1):
            # Centering each line horizontally around the start point
            # and shifting it downwards
            blit_pos = (start_pos[0] - lines[i].get_width() / 2,
                        start_pos[1] + i * self.TEXTBOX_HEIGHT)
            self._window.blit(lines[i], blit_pos)
        
        # Drawing the last line
        end_line = lines[len(lines) - 1]
        blit_pos = (start_pos[0] - end_line.get_width() / 2,
                    start_pos[1] + (len(lines) - 1) * self.TEXTBOX_HEIGHT)
        # Leaving one line space to the last one
        if ((len(lines) + 0.1) * self.TEXTBOX_HEIGHT < note['BOUND_RECT'].height):
            blit_pos = (blit_pos[0], blit_pos[1] + self.TEXTBOX_HEIGHT)
        
        self._window.blit(end_line, blit_pos)

    def set_timer(self):
        """
        Sets the start time of the inner timer.
        Playtime will be set to None.
        """

        self._start_time = time.time()
        self._play_time = None
    def stop_timer(self):
        """
        Stops the inner timer and records its play time.
        Start time will be set to None.
        """

        if (self._start_time == None):
            print('[ERROR]\nFailed to stop an unset timer')
            return 

        self._play_time = time.localtime(time.time() - self._start_time)
        self._start_time = None
    def get_play_time(self):
        """
        Provides saved play time of lastly played session, if the timer was
        stopped previously or current play time otherwise.

        Returns:
            str: The string in format "MM:SS" representing the play time.
        """

        # If timer's stopped, calculate the session's finish time
        play_time = self._play_time
        # or current playing time otherwise
        if (self._play_time == None):
            start_time = self._start_time if self._start_time != None else 0
            play_time = time.localtime(time.time() - start_time)

        # Converting the amount of passed seconds into time struct
        # and formatting it to a string
        return time.strftime('%M:%S', play_time)
    def get_current_time(self):
        """
        Provides current local time.

        Returns:
            str: The string in format "HH:MM" representing the current time.
        """

        return time.strftime('%H:%M', time.localtime())

    def close(self):
        """
        Finishes pygame and closes the app.
        """

        pygame.quit()
        sys.exit()