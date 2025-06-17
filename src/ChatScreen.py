from Colors import Colors
from Screen import Screen
import pygame
import textwrap
import time

class ChatScreen(Screen):

    INPUT_CURSOR = '_'
    BACKSPACE_CURSOR = '<'
    DELETE_CURSOR = '>'
    INSERT_CURSOR = '|'

    # The keys that shouldn't be added to the input directly
    MOD_KEYS = [pygame.K_LCTRL, pygame.K_LALT, pygame.K_LSHIFT, pygame.K_CAPSLOCK, pygame.K_TAB]

    # Re-referencing default color to freely access it
    # as methods' default parameter ¯\_(ツ)_/¯
    DEFAULT_TEXT_COLOR = Screen.DEFAULT_TEXT_COLOR
    TIMER_TEXT_COLOR = Screen.TIMER_TEXT_COLOR
    
    # Maximal amount of chat's messages
    MAX_CHAT_LEN = 10

    # The thickness of horizontal border
    BORDER_OFFSET = 40

    def __init__(self, caption = 'Chat_Leap: Chat', monitor_number : int = 0):
        # Initializing pygame
        super().__init__(caption, monitor_number= monitor_number)

        # Maximal amount of chars in a single message
        self.MAX_MESSAGE_LENGTH = round(((self._res_x - self.BORDER_OFFSET * 2) * (2 / 3)) / self.CHAR_WIDTH)
        
        # A rect for user's input
        self._reset_input_rect_size()

        # A list[str] of all messages in form "author: message"
        self.chat = []
        # A str placeholder for user's input
        self.user_text = self.INPUT_CURSOR
        # and entered text
        self.return_text = ''

        # A flag to temporary prevent returning input 
        self._is_input_blocked = False

        # The cursor's char index
        self._cursor_pos = 0

        # A flag to trigger user's audio recording
        self.is_record_pressed = False

    #region Chat Moderation
    
    def add_message(self, message_text : str, author : str = 'None'):
        """
        Adds a message to the chat's history.
        If maximum amount of messages is reached,
        the latest one will be removed

        Args:
            message_text (str): The message to add.
            author (str, optional): The author of the message.
            (None by default).
        """

        # Removing the oldest message, if capacity's been exceeded
        if (len(self.chat) >= self.MAX_CHAT_LEN):
            self.chat.pop(0)
        
        # Splitting the message in pre-defined places
        split_text = message_text.split(self.LINE_BREAK_CHAR)
        # Adding message's time for signed messages
        if (author != 'None'):
            message_time = self.get_play_time()
            if (self._start_time == None):
                message_time = self.get_current_time()
            split_text.append(f'[{message_time}]')
        # and then splitting the lines into parts of pre-defined length
        lines = []
        for split_line in split_text:
            wrapped_text = textwrap.wrap(split_line, self.MAX_MESSAGE_LENGTH)
            for wrapped_line in wrapped_text:
                lines.append(wrapped_line)

        author = author if author != 'You' else 'Du'
        # and adding the message to the chat history
        self.chat.append((author, lines))

    def clear_chat(self):
        self.chat.clear()

    def set_input_lock(self, is_blocked : bool = True):
        """
        Sets the inner flag to prevent returning any input
        except commands starting with '/'.

        Args:
            is_blocked (bool, optional): The value to set the flag to.
                (True by default).
        """

        self._is_input_blocked = is_blocked

    #endregion
    #region Input Processing
    
    def _process_pressed_button(self):
        if (len(pygame.event.get(pygame.QUIT)) != 0):
            self.is_quit = True
            return

        is_focused = pygame.key.get_focused()
        if (not is_focused):
            return

        # Processing pressed buttons        
        key_down_events = pygame.event.get(pygame.KEYDOWN)
        for pressed_button in key_down_events:
            key = pressed_button.key

            if (self._is_notified):
                # If it's final notification, wait for specific keys being pressed
                if (self.NOTES[0]['ID'] == 'FINISH'):
                    if (key in [pygame.K_r, pygame.K_n]):
                        # Resetting the input and adding the pressed key to it
                        self.user_text = self.INPUT_CURSOR
                        self._add_input_chars('/' + pressed_button.unicode)
                        # "Pressing" <Enter> to provide the input further
                        self._save_user_input()
                    else:
                        continue
                
                # If notification's been closed, remove it from the list
                self.NOTES.pop(0)
                self._is_notified = len(self.NOTES) != 0
                # and skip this iteration
                # to avoid adding the key straight to the input
                continue
            
            # * Note: <Ctrl> gets different code on different machines / keyboards
            is_ctrl_hold = pygame.key.get_mods() in [64, 4160]
            # Excluding adding raw mod keys to the input
            if (key in self.MOD_KEYS):
                continue
            # If <Ctrl> + <Space> is hold, skipping the iteration
            if (self.is_record_pressed):
                continue
            # If <Ctrl> + <Space> are pressed for the first time, enabling audio
            if (is_ctrl_hold and key == pygame.K_SPACE):
                self.is_record_pressed = True
                continue
            if (key == pygame.K_RIGHT):
                self._move_input_cursor(self._cursor_pos + 1, is_ctrl_hold)
                continue
            if (key == pygame.K_LEFT):
                self._move_input_cursor(self._cursor_pos - 1, is_ctrl_hold)
                continue
            if (key == pygame.K_UP):
                self._move_input_cursor(0)
                continue
            if (key == pygame.K_DOWN):
                self._move_input_cursor(len(self.user_text) - 1)
                continue
            if (key == pygame.K_RETURN):
                # Saving commands and unblocked inputs
                if (not self._is_input_blocked or self.user_text[0] == '/'):
                    self._save_user_input()
                else:
                    self.add_message('Warte doch bis der Vorgang zu Ende ist.|(-_-)',
                                     'System')
                continue
            if (key == pygame.K_BACKSPACE):
                self._remove_input_char(is_ctrl_hold)
                continue
            if (key == pygame.K_DELETE):
                self._delete_input_char(is_ctrl_hold)
                continue
            
            self._add_input_chars(pressed_button.unicode)
            
        # Processing released buttons
        key_up_events = pygame.event.get(pygame.KEYUP)
        for released_button in key_up_events:
            key = released_button.key

            if (key in [pygame.K_BACKSPACE, pygame.K_DELETE]):
                # Swapping backspace cursor with input's / insert's one
                is_cursor_outside = self._cursor_pos in [0, len(self.user_text) - 1]
                cursor = self.INPUT_CURSOR if is_cursor_outside else self.INSERT_CURSOR

                # Placing the cursor on it's position
                self.user_text = f'{self.user_text[:self._cursor_pos]}' \
                                 f'{cursor}' \
                                 f'{self.user_text[self._cursor_pos + 1:]}'
                continue

            if (key in [pygame.K_SPACE, pygame.K_LCTRL]):
                self.is_record_pressed = False
                continue

    def _move_input_cursor(self, target_pos : int, is_ctrl_hold : bool = False):
        # If the given position is invalid, do nothing :)
        if (not target_pos in range(0, len(self.user_text))):
            return

        # If <Ctrl> is hold, jumping to the start / end of the current or next word
        if (is_ctrl_hold):
            # Splitting the input by the cursor's position
            # and getting separate words of each half
            space_split = [
                self.user_text[:self._cursor_pos].split(' '),
                self.user_text[self._cursor_pos + 1:].split(' ')
            ]

            # Removing empty elements from splits
            for split in space_split:
                for i in range(split.count('')):
                    split.remove('')

            # Deciding into which half of the input the cursor should be shifted
            # * Note: since there're only two halves, there're also only [0] and [1] indexes
            cursor_split_index = int(self._cursor_pos < target_pos)

            # Calculating the shift direction (either +1 or -1)
            shift_direction = cursor_split_index * 2 - 1

            # Getting the length of the next (piece of) word to shift the cursor for
            # * Note: it's either the last from the left [-1] or the first  from the right [0]
            shift_element = space_split[cursor_split_index][cursor_split_index - 1]
            # Also checking, if there's a whitespace at the cursor (on both sides)
            space_char = int(self.user_text[self._cursor_pos + shift_direction] == ' ')

            # Calculating the shift length
            shift_length = len(shift_element) + space_char

            # Skipping the next whitespace at cursor (on both sides)
            target_pos -= shift_direction
            # Adjusting the target position and ensuring that it's valid
            target_pos += shift_direction * shift_length
            target_pos = max(0, min(target_pos, len(self.user_text) - 1))

        # Removing the cursor from input and updating its position
        self.user_text = self.user_text[:self._cursor_pos] + self.user_text[self._cursor_pos + 1:]
        self._cursor_pos = target_pos

        # Choosing the cursor depending on its position (either on edge or inside)
        is_cursor_outside = self._cursor_pos in [0, len(self.user_text)]
        cursor = self.INPUT_CURSOR if is_cursor_outside else self.INSERT_CURSOR

        # and placing it on the new position
        self.user_text = self.user_text[:self._cursor_pos] + cursor + self.user_text[self._cursor_pos:]
    def _add_input_chars(self, char : str):
        # Choosing the new cursor depending on its position (either on edge or inside)
        is_cursor_outside = self._cursor_pos + len(char) in [0, len(self.user_text)]
        cursor = self.INPUT_CURSOR if is_cursor_outside else self.INSERT_CURSOR

        # Adding the new char before it
        self.user_text = f'{self.user_text[:self._cursor_pos]}' \
                         f'{char}{cursor}' \
                         f'{self.user_text[self._cursor_pos + 1:]}'
        # and shifting the cursor one to the right
        self._cursor_pos += len(char)
    def _remove_input_char(self, is_ctrl_hold : bool = False):
        # If the cursor's position is invalid, do nothing :)
        if (not self._cursor_pos in range(1, len(self.user_text))):
            return

        shift_length = 1
        # If <Ctrl> is hold, scoping to the start of the current or next word
        # * Note: if there're only trimming whitespaces left, skipping this section
        if (is_ctrl_hold and (len(self.user_text) != 2 or self.user_text[0] != ' ')):
            space_split = self.user_text[:self._cursor_pos].split(' ')

            # Removing empty elements from splits
            for i in range(space_split.count('')):
                space_split.remove('')

            # If there's nothing left, logging to the terminal and breaking
            if (len(space_split) == 0):
                print('[WARNING]\n' \
                      'No input line to split for ChatScreen._remove_input_char(). ' \
                      f'> Input: \'{self.user_text}\'')
                return

            # Calculating the shift length
            space_char = int(self.user_text[self._cursor_pos - 1] == ' ')
            shift_length = min(len(space_split[-1]) + space_char, len(self.user_text) - 1)
            
        # Replacing the old cursor with the char before it
        self.user_text = f'{self.user_text[:self._cursor_pos - shift_length]}' \
                         f'{self.BACKSPACE_CURSOR}' \
                         f'{self.user_text[self._cursor_pos + 1:]}'
        # and shifting the cursor one to the left
        self._cursor_pos -= shift_length
    def _delete_input_char(self, is_ctrl_hold : bool = False):
        # If the cursor's position is invalid, do nothing :)
        if (not self._cursor_pos in range(0, len(self.user_text) - 1)):
            return

        shift_length = 1
        # If <Ctrl> is hold, scoping to the end of the current or next word
        # * Note: if there're only trimming whitespaces left, skipping this section
        if (is_ctrl_hold and (len(self.user_text) != 2 or self.user_text[1] != ' ')):
            space_split = self.user_text[self._cursor_pos + 1:].split(' ')

            # Removing empty elements from splits
            for i in range(space_split.count('')):
                space_split.remove('')
            
            # If there's nothing left, logging to the terminal and breaking
            if (len(space_split) == 0):
                print('[WARNING]\n' \
                      'No input line to split for ChatScreen._delete_input_char(). ' \
                      f'> Input: \'{self.user_text}\'')
                return

            # Calculating the shift length
            space_char = int(self.user_text[self._cursor_pos + 1] == ' ')
            shift_length = min(len(space_split[0]) + space_char, len(self.user_text) - 1)

        # Replacing the old cursor with the char after it
        self.user_text = f'{self.user_text[:self._cursor_pos]}' \
                         f'{self.DELETE_CURSOR}' \
                         f'{self.user_text[self._cursor_pos + 1 + shift_length:]}'
        # Not shifting the cursor since it's position remained the same

    def _save_user_input(self):
        # If there's no input, do nothing :)
        if (self.user_text.strip() == self.INPUT_CURSOR):
            return

        # Removing the cursor and
        # saving user's input w/o trimming spaces
        self.user_text = self.user_text.strip()
        self.return_text = self.user_text[:self._cursor_pos] + self.user_text[self._cursor_pos + 1:]
        
        # And resetting the placeholder with cursor
        self._move_input_cursor(0)
        self.user_text = self.INPUT_CURSOR
    def get_user_input(self):
        text = self.return_text
        self.return_text = ""

        return text

    #endregion
    #region Drawing

    def update(self):
        """
        Redraws the whole chat window with updated chat's history
        and user's input.
        """

        self._window.fill(Colors.BLACK.value)

        self._process_pressed_button()
        self._draw_input_box()

        self._draw_chat_history()

        if (self._is_notified):
            self._draw_note_box()

        pygame.display.flip()

    def _draw_input_box(self):
        """
        Shows a rectangle for user's text input.
        """

        # Resetting input box's size in order
        # to calculate it's new height right
        self._reset_input_rect_size()

        # Splitting user's input into lines and
        max_input_line_length = self._input_rect.width / self.CHAR_WIDTH - 1
        input_lines = textwrap.wrap(self.user_text, max_input_line_length)
        # expanding input box vertically depending on amount of lines
        # Note: the first line doesn't cause any stretching
        input_rect_stretch = 0
        if (len(input_lines) > 1):
            input_rect_stretch = (len(input_lines) - 1) * self.TEXTBOX_HEIGHT
        self._input_rect.y -= input_rect_stretch
        self._input_rect.height += input_rect_stretch

        # Drawing input rect
        pygame.draw.rect(self._window,
                         Colors.WHITE.value,
                         self._input_rect,
                         2)
        
        # Showing the input rect's title
        input_title_pos = (self._input_rect.x,
                           self._input_rect.y - self.TEXTBOX_HEIGHT)
        self._draw_text_line('Enter a message:',
                             input_title_pos,
                             self.DEFAULT_TEXT_COLOR)

        # Drawing user's input
        input_lines_count = 0
        for line in input_lines:
            # Calculating line's position
            line_pos = (self._input_rect.x
                        # Shifting the lines to the middle of the input box
                        + self._input_rect.width / 2
                        - self.base_font.size(line)[0] / 2,
                        self._input_rect.y
                        # Slightly shifting the lines down
                        # by the part of initial input's rect
                        + self.TEXTBOX_HEIGHT / 4
                        # and by the amount of displayed lines
                        + input_lines_count * self.TEXTBOX_HEIGHT
                        - 2)
            # and drawing it
            self._draw_text_line(line, line_pos, self.DEFAULT_TEXT_COLOR)

            input_lines_count += 1
    
    def _draw_chat_history(self):
        """
        Shows all cached messages with their authors.
        """

        # Calculating chat's position depending on the amount of messages
        # Note: the chat is located right above the input box
        chat_x_offset = round(self.BORDER_OFFSET)
        chat_y_offset = round(self._input_rect.y
                              - 2 * self.TEXTBOX_HEIGHT)
        
        # A horizontal offset for messages from user
        user_line_offset = self._res_x - 2 * self.BORDER_OFFSET

        # Splitting messages and shifting chat
        for message_components in self.chat:
            # Splitting message's content
            author = message_components[0]
            lines = message_components[1]
            
            # Shifting chat rect to the top by the amount of gotten lines
            # + 1 for blank
            chat_y_offset -= (len(lines) + 1) * self.TEXTBOX_HEIGHT
            # and + 1 for author's ones
            if (author != 'None'):
                chat_y_offset -= self.TEXTBOX_HEIGHT

        # Drawing each message with it's author and side column
        chat_lines_count = 0
        for message_components in self.chat:
            # Splitting message's content again -_-
            author = message_components[0]
            lines = message_components[1]
            # Choosing text's color based on specified author
            color = self.PERSONALITY_COLORS.get(author, [self.DEFAULT_TEXT_COLOR])[0]
            line_horizontal_offset = self.base_font.size('| ')[0]
            if(author in ['You', 'Du', 'AI_Solver.exe']):
                line_horizontal_offset = user_line_offset - self.base_font.size(author + ' |')[0]

            # Drawing author on a separate line
            if (author != 'None'):
                chat_lines_count += 1
                # Calculating author's line position
                line_pos = (chat_x_offset + line_horizontal_offset,
                            chat_y_offset + chat_lines_count * self.TEXTBOX_HEIGHT)
                # and drawing it
                self._draw_text_line(author, line_pos, color)    
            
            # Calculating message's column position
            column_pos = (chat_x_offset + 2,
                          chat_y_offset + chat_lines_count * self.TEXTBOX_HEIGHT)
            if(author in ['You', 'Du', 'AI_Solver.exe']):
                column_pos = (chat_x_offset + user_line_offset - 2, column_pos[1])
            if (author == 'None'):
                column_pos = (column_pos[0], column_pos[1] + self.TEXTBOX_HEIGHT)
            
            message_lines_count = len(lines) + 1 if (author != 'None') else len(lines)
            # and drawing it
            self._draw_message_column(column_pos,
                                      message_lines_count,
                                      color)

            # Drawing lines
            line_color = self.DEFAULT_TEXT_COLOR
            for line in lines:
                chat_lines_count += 1

                line_horizontal_offset = self.base_font.size('| ')[0]
                if(author in ['You', 'Du', 'AI_Solver.exe']):
                    line_horizontal_offset = user_line_offset - self.base_font.size(line + ' |')[0]
                # Calculating line's position
                line_pos = (chat_x_offset + line_horizontal_offset,
                            chat_y_offset + chat_lines_count * self.TEXTBOX_HEIGHT)
                # Checking the last line for message's time
                if (line == lines[-1] and author != 'None'):
                    line_color = self.TIMER_TEXT_COLOR
                # and drawing it
                self._draw_text_line(line, line_pos, line_color)

            # Adding a blank line between messages
            chat_lines_count += 1
            line_pos = (chat_x_offset,
                        chat_y_offset + chat_lines_count * self.TEXTBOX_HEIGHT)
            self._draw_text_line('', line_pos)

    def _draw_text_line(self, line : str,
                        text_pos : tuple[int],
                        color : tuple = DEFAULT_TEXT_COLOR):
        """
        Shows given text at the given position on the window.

        Args:
            line (str): The text to show.
            text_pos (tuple[int]): The coordinates to place the text at.
            color (tuple): The color of the text.
            (DEFAULT_TEXT_COLOR by default).
        """

        # Preparing pygame stuff
        text = self.base_font.render(line, True, color)
        text_rect = text.get_rect()
        # and drawing the line
        self._window.blit(
            text,
            text_pos,
            text_rect
        )
    
    def _draw_message_column(self, start_pos : tuple[int],
                             lines_count : int = 1,
                             color : tuple = DEFAULT_TEXT_COLOR):
        """
        Shows a side column of a message.

        Args:
            start_pos (tuple[int]): The top of the column.
            lines_count (int, optional):
                The amount of messages to stretch the column of. (1 by default).
            color (tuple, optional):
                The color of the column. (DEFAULT_TEXT_COLOR by default).
        """

        end_pos = (start_pos[0], start_pos[1] + lines_count * self.TEXTBOX_HEIGHT)
        width = round(self.CHAR_WIDTH / 4)

        pygame.draw.line(self._window, color, start_pos, end_pos, width)

    def _reset_input_rect_size(self):
        """
        Sets the input rect's size to default value.
        """

        # Calculating rect's bounds
        input_rect_width = self._res_x - self.BORDER_OFFSET * 2
        input_rect_height = round(self.TEXTBOX_HEIGHT * 1.5)
        # and applying them
        self._input_rect = pygame.Rect(
            self._res_x / 2 - input_rect_width / 2,
            self._res_y - input_rect_height - self.TEXTBOX_HEIGHT / 2,
            input_rect_width,
            input_rect_height)
        
    #endregion