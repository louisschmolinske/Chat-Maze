from Colors import Colors, Tints
from Screen import Screen
import pygame
import textwrap

class MazeScreen(Screen):

    # The amount of maze's cells
    MATRIX_SIZE = (16, 16)
    CELL_BORDER = 2

    def __init__(self, monitor_number : int = 0):
        # Initializing pygame
        super().__init__(caption= "Chat_Leap: Maze",
                         monitor_number= monitor_number)
        
        # Initializing maze frame
        self._cell_size = round(self._res_y * 0.05)

        maze_width = self.MATRIX_SIZE[0] * self._cell_size
        maze_height = self.MATRIX_SIZE[1] * self._cell_size
        maze_horizontal_offset = round(self._res_x / 2 - maze_width / 2)
        maze_vertical_offset = round(self._res_y / 2 - maze_height / 2)

        self._maze_rect = pygame.Rect(
            maze_horizontal_offset,
            maze_vertical_offset,
            maze_width,
            maze_height)
        
        self._debuffs_title = self.base_font.render('[Aktive Strafen]',
                                                    True,
                                                    self.DEFAULT_TEXT_COLOR)
        # Debuffs rects for both players (0 - human, 1 - AI)
        self._debuffs_rects = [None, None]
        self._reset_debuffs_rect_size(0)
        self._reset_debuffs_rect_size(1)
        self._applied_debuffs = {
            "BLINDNESS": [[0, 17], [0, 17]],
            "INVISIBILITY": [0, 0]
        }

        self._hints_title = self.base_font.render('[Hinweise]',
                                                  True,
                                                  self.DEFAULT_TEXT_COLOR)
        self._reset_hints_rect_size()
        self._provided_hints = []

        self.maze = None
        self.player = None
        self.opponent = None
    
    def update(self):
        """
        Redraws the whole maze window.
        """

        if (len(pygame.event.get(pygame.QUIT)) != 0):
            self.is_quit = True
            return

        # Clearing the screen
        self._window.fill(Colors.BLACK.value)

        # Drawing the maze
        self._draw_maze()

        # Showing applied debuffs, if any's been applied
        for i in range(2):
            blind_duration = self._applied_debuffs['BLINDNESS'][i][0]
            invis_duration = self._applied_debuffs['INVISIBILITY'][i]
            if (blind_duration != 0 or invis_duration != 0):
                self._draw_debuffs_box(i)
                
        if (len(self._provided_hints) != 0):
            self._draw_hints_box()
        
        # Showing notification if needed
        if (self._is_notified):
            self._draw_note_box()

        # and showing the updated screen
        pygame.display.flip()

    def update_debuffs(self, debuffs : dict):
        """
        Saves related debuffs to display on this screen. 

        Args:
            debuffs (dict): A dict[str : int/int[]] with applied debuffs.
        """

        self._applied_debuffs['BLINDNESS'] = debuffs['BLINDNESS']
        self._applied_debuffs['INVISIBILITY'] = debuffs['INVISIBILITY']

    def add_char_hint(self, hint : str):
        """
        Wraps and saves a hint line about a character.

        Args:
            hint (str): The hint line to save.
        """

        wrapped_hint = []

        split_text = hint.split(self.LINE_BREAK_CHAR)
        for split_line in split_text:
            wrapped_text = textwrap.wrap(split_line, 15)
            for wrapped_line in wrapped_text:
                wrapped_hint.append(wrapped_line)
        self._provided_hints.append(wrapped_hint)
    def clear_char_hints(self):
        """
        Removes all saved character's hints.
        """
        
        self._provided_hints.clear()

    def _draw_maze(self):
        """
        Draws the entire maze with the player and applied render distance.
        """

        # Drawing the border
        border_rect = pygame.Rect(
            self._maze_rect.x - 2 * self.CELL_BORDER,
            self._maze_rect.y - 2 * self.CELL_BORDER,
            self._maze_rect.width + 4 * self.CELL_BORDER,
            self._maze_rect.height + 4 * self.CELL_BORDER
        )
        pygame.draw.rect(self._window, Colors.WHITE.value, border_rect, 2)
        
        # Checking, if player and maze were handed over
        if (self.player or self.opponent or self.maze) == None:
            return

        player_render_distance = self._applied_debuffs["BLINDNESS"][0][1]
        ai_render_distance = self._applied_debuffs["BLINDNESS"][1][1]

        # Iterating through every field in maze
        for y in range(16):
            for x in range(16):
                # Calculating, whether field is in render distance
                # of one of the players or not
                is_player_rendered = (
                    (x - player_render_distance < self.player.currentPosition[0] < x + player_render_distance) and
                    (y - player_render_distance < self.player.currentPosition[1] < y + player_render_distance))
                is_opponent_rendered = (
                    (x - ai_render_distance < self.opponent.currentPosition[0] < x + ai_render_distance) and
                    (y - ai_render_distance < self.opponent.currentPosition[1] < y + ai_render_distance))
                # If not, do nothing :)
                if ((is_player_rendered and player_render_distance != 17) or
                    is_opponent_rendered and ai_render_distance != 17):
                    continue
                
                # Defining cell as a pygame's rect otherwise
                cell_rect = pygame.rect.Rect(
                    self._maze_rect.x + x * self._cell_size + self.CELL_BORDER,
                    self._maze_rect.y + y * self._cell_size + self.CELL_BORDER,
                    self._cell_size - self.CELL_BORDER * 2,
                    self._cell_size - self.CELL_BORDER * 2)

                # Selecting cell's colors
                character_colors = self.PERSONALITY_COLORS['You']

                # The first layer of players' render
                fill_color = Colors.BLACK.value
                # The second layer of players' render
                border_color = Colors.BLACK.value
                # The thickness of the second layer
                thickness = self.CELL_BORDER * 2
                # If cell is declared as wall,
                if self.maze[0][y][x] == 1:
                    fill_color = Colors.WHITE.value
                    border_color = Colors.WHITE.value
                # or if it lays on opponent's coordinates and the opponent is visible,
                if self.opponent.currentPosition == [x, y] and (not self.opponent.isHidden):
                    fill_color = Tints.GREY.value
                    border_color = Colors.GREY.value
                    thickness = self.CELL_BORDER * 3
                # or if it lays on player's coordinates and the player is visible,
                # * Note: the player has a higher "drawing priority" in this case
                if self.player.currentPosition == [x, y] and (not self.player.isHidden):
                    character_colors = self.PERSONALITY_COLORS.get(self.player.name,
                                                                   character_colors)
                    fill_color = character_colors[0]
                    border_color = character_colors[1]
                    thickness = self.CELL_BORDER * 3
                # or if it lays on the finish point
                if self.maze[2] == [x, y]:                      
                    border_color = Colors.RED.value
                    # Setting the default finish fill color
                    if (fill_color in [Colors.BLACK.value, Colors.WHITE.value]):
                        fill_color = Tints.RED.value
                    # or a characters' specific one
                    elif (fill_color == character_colors[0]):
                        fill_color = character_colors[1]
                
                # and finally drawing the cell
                pygame.draw.rect(self._window, fill_color, cell_rect)
                pygame.draw.rect(self._window, border_color, cell_rect, thickness)

    def _draw_debuffs_box(self, player_index : int):
        """
        Draws a rectangle with applied debuffs' information. Debuffs with expired
        duration (0) will not be displayed.

        Args:
            player_index (int): The index of a player instance (0 - human, 1 - AI).
        """
        
        self._reset_debuffs_rect_size(player_index)
        
        debuffs_lines = []

        blind_duration = self._applied_debuffs['BLINDNESS'][player_index][0]
        invis_duration = self._applied_debuffs['INVISIBILITY'][player_index]
        if (blind_duration != 0):
            debuffs_lines.append(f'Blind: {blind_duration}')
        if (invis_duration != 0):
            debuffs_lines.append(f'Unsichtbar: {invis_duration}')

        # Drawing the lines
        for i in range(len(debuffs_lines)):
            rendered_line = self.base_font.render(debuffs_lines[i],
                                                  True,
                                                  self.DEFAULT_TEXT_COLOR)
            
            # Stretching debuffs' rect to fit the line
            self._debuffs_rects[player_index].height += self.TEXTBOX_HEIGHT

            line_width = rendered_line.get_width()
            if (line_width >= self._debuffs_rects[player_index].width):
                old_width = self._debuffs_rects[player_index].width
                self._debuffs_rects[player_index].width = line_width + 2 * self.CHAR_WIDTH
                self._debuffs_rects[player_index].x -= (self._debuffs_rects[player_index].width - old_width) / 2

            # Calculating line's position
            # * Note: debuffs' lines are shifted down by title's height
            line_pos = (self._debuffs_rects[player_index].x + self.CHAR_WIDTH,
                        self._debuffs_rects[player_index].y - 2 + (i + 1) * self.TEXTBOX_HEIGHT)
            # and showing it
            self._window.blit(rendered_line, line_pos)

        # Drawing the debuffs' rect
        pygame.draw.rect(self._window,
                         Colors.RED.value,
                         self._debuffs_rects[player_index],
                         2)
        # and finally it's title in the middle
        debuffs_title_pos = (self._debuffs_rects[player_index].x
                             + self._debuffs_rects[player_index].width / 2
                             - self._debuffs_title.get_width() / 2,
                             self._debuffs_rects[player_index].y)
        self._window.blit(self._debuffs_title, debuffs_title_pos)

    def _draw_hints_box(self):
        """
        Draws a rectangle with provided hints about current character.
        """

        self._reset_hints_rect_size()

        # Shifting hints downwards, if some debuffs are shown
        blind_duration = self._applied_debuffs['BLINDNESS'][0][0]
        invis_duration = self._applied_debuffs['INVISIBILITY'][0]
        if (blind_duration != 0 or invis_duration != 0):
            self._hints_rect.y += self._debuffs_rects[0].y + self._debuffs_rects[0].height
        
        # Stretching the rect to fit the lines
        hint_lines = []
        for hint in self._provided_hints:
            for line in hint:
                self._hints_rect.height += self.TEXTBOX_HEIGHT

                line_width = self.base_font.size(line)[0]
                if (line_width + 2 * self.CHAR_WIDTH >= self._hints_rect.width):
                    old_width = self._hints_rect.width
                    self._hints_rect.width = line_width + 2 * self.CHAR_WIDTH
                    self._hints_rect.x -= (self._hints_rect.width - old_width) / 2
                
                hint_lines.append(line)

        # Drawing the lines
        for i in range(len(hint_lines)):
            rendered_line = self.base_font.render(hint_lines[i],
                                                  True,
                                                  self.DEFAULT_TEXT_COLOR)
            
            # Calculating line's position
            # * Note: hints are shifted down by title's height
            line_pos = (self._hints_rect.x + self.CHAR_WIDTH,
                        self._hints_rect.y - 2 + (i + 1) * self.TEXTBOX_HEIGHT)
            if (hint_lines[i] == '[*]'):
                line_pos = (self._hints_rect.x
                            + self._hints_rect.width / 2
                            - rendered_line.get_width() / 2,
                            line_pos[1])
            # and showing it
            self._window.blit(rendered_line, line_pos)

        # Choosing text's color based on specified author
        color = self.PERSONALITY_COLORS.get(self.player.name,
                                            [self.DEFAULT_TEXT_COLOR])[0]
        # Drawing the hints' rect
        pygame.draw.rect(self._window,
                         color,
                         self._hints_rect,
                         2)
        # and finally it's title in the middle
        hints_title_pos = (self._hints_rect.x
                             + self._hints_rect.width / 2
                             - self._hints_title.get_width() / 2,
                             self._hints_rect.y)
        self._window.blit(self._hints_title, hints_title_pos)

    def _reset_debuffs_rect_size(self, player_index : int):
        """
        Sets player's debuffs' rect's size to default value.

        Args:
            player_index (int): The index of a player's debuffs rect
                (0 - human, 1 - AI).
        """

        # Calculating rect's horizontal bounds
        # * Note: Both rects have 2 px distance to the maze rect's borders
        debuffs_rect_width = self._debuffs_title.get_width() + 2 * self.CHAR_WIDTH
        debuffs_rect_x = self._maze_rect.x + self._maze_rect.width + 2
        if (player_index == 1):
            debuffs_rect_x = -1 * debuffs_rect_x
        # and applying them
        self._debuffs_rects[player_index] = pygame.Rect(
            debuffs_rect_x
            + (self._res_x - debuffs_rect_x) / 2
            - debuffs_rect_width / 2,
            self.TEXTBOX_HEIGHT,
            debuffs_rect_width,
            self.TEXTBOX_HEIGHT)
    
    def _reset_hints_rect_size(self):
        """
        Sets character's hints' rect's size to default value.
        """

        # Calculating rect's horizontal bounds
        # * Note: Start x-coord is the right edge of the maze
        hints_rect_x = self._maze_rect.x + self._maze_rect.width + 2
        hints_rect_width = self._hints_title.get_width() + 2 * self.CHAR_WIDTH
        # and applying them
        self._hints_rect = pygame.Rect(
            hints_rect_x
            + (self._res_x - hints_rect_x) / 2
            - hints_rect_width / 2,
            self.TEXTBOX_HEIGHT,
            hints_rect_width,
            self.TEXTBOX_HEIGHT)