from Colors import Colors
from Screen import Screen
import pygame

class MazeScreen(Screen):

    # The amount of maze's cells
    MATRIX_SIZE = (16, 16)
    CELL_BORDER = 2

    # The list of currently active timed debuffs
    APPLIED_DEBUFFS = {
        'BLINDNESS': [0, 17],
        'INVISIBILITY': 0
    }

    def __init__(self, monitor_number : int = 0):
        # Initializing pygame
        super().__init__(caption= "Chat_Leap: Maze",
                         monitor_number= monitor_number)
         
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
        
        self.maze = None
        self.player = None
    
    def update(self):
        if (len(pygame.event.get(pygame.QUIT)) != 0):
            self.is_quit = True
            return

        # Clearing the screen
        self._window.fill(Colors.BLACK.value)

        # Drawing the maze
        self._draw_maze()

        # TODO: Add debuffs' box
        # TODO: Add characters' hints' box
        # TODO: Add rules' box

        # Showing notification if needed
        if (self._is_notified):
            self._draw_note_box()

        # and showing the updated screen
        pygame.display.flip()

    def _draw_maze(self):
        """Draws the entire maze with the player and applied render distance.

        Args:
            player (Player, optional):
                An instance of a player. (None by default).
            render_distance (int, optional):
                The amount of cells around the player to render.
                (17 by default).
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
        if (self.player or self.maze) == None:
            return

        render_distance = self.APPLIED_DEBUFFS["BLINDNESS"][1]

        # Iterating through every field in maze
        for y in range(16):
            for x in range(16):
                # Calculating, whether field is in render distance or not
                isRendered = (
                    (x - render_distance < self.player.currentPosition[0] < x + render_distance) and
                    (y - render_distance < self.player.currentPosition[1] < y + render_distance))
                # If not, do nothing :)
                if not isRendered:
                    continue
                
                # Defining cell as a pygame's rect otherwise
                cell_rect = pygame.rect.Rect(
                    self._maze_rect.x + x * self._cell_size + self.CELL_BORDER,
                    self._maze_rect.y + y * self._cell_size + self.CELL_BORDER,
                    self._cell_size - self.CELL_BORDER * 2,
                    self._cell_size - self.CELL_BORDER * 2)

                # Selecting cell's color
                cell_color = Colors.BLACK.value
                # If cell is declared as wall,
                if self.maze[0][y][x] == 1:
                    cell_color = Colors.WHITE.value
                # or if it lays on player's coordinates and the player is visible,
                if self.player.currentPosition == [x, y] and (not self.player.isHidden):
                    cell_color = self.PERSONALITY_COLORS.get(self.player.name,
                                                             Colors.LIMEGREEN.value)
                # or if it lays on the finish point
                if self.maze[2] == [x, y]:                      
                    cell_color = Colors.RED.value

                # and finally drawing the cell
                pygame.draw.rect(self._window, cell_color, cell_rect)