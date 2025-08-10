from MazeGenerator import MazeGenerator 
from pathlib import Path
from Player import Player
import json, random

class GameHandler():
    """
    GameHandler class implies debuffing functionality, difficulty selection\n
    based on user input and maze presets' transition including start and end\n
    presets screens.

    Attributes
    -----------
        prompt : list[str]
            A prompt with name at [0] and role description at [1] for ChatGPT setup.
        maze : [list[list[int]]]
            A maze object represented as list of lists of int.
        debuffDuration : int = 0
            Applied debuffs last this amount of moves.\n
            Updates every time a new debuff is applied (doesn't stack).
        renderDistance : int = 17
            A range of tiles around player to be displayed.
        rotationCounter : int = 0
            Amount of rotations by 90 degrees counterclockwise\n
            applied to the current maze.
        isGameOver : bool = False
            A flag to be set when finish is arrived.

    Methods
    -----------
        **set_level** (player, level)
            Sets a maze preset and prompt according to given level (difficulty).
        **check_wall** (position) -> *bool*
            Checks if there's a wall on the given position.
        **check_finish** (position) -> *bool*
            Checks if the given position is the finish of the maze.
        **check_border** (position) -> *bool*
            Checks if the given position lays outside the maze.
        **switch_section** (player)
            Switches active maze to another one according to pre-defined
            preset connections.
        **apply_debuffs** (player) -> *list[str]*
            Applies single or multiple debuffs to the given player instance
            depending on selected difficulty.
        **reduce_debuffs** (player)
            Reduces current debuffDuration by 1 and clears all temporary\n
            debuffs applied by their expiration.
        **get_game_stats** () -> *list[list[int]]*
            Returns all game related variables such as active maze and debuffs. 
        **restart_game** (player)
            Restarts current game session without changing selected\n
            difficulty, maze or ChatGPT prompt.
        **reset_game** (player, isFinished)
            Sets the current session to initial/end state.
        **switch_idle_maze** (nextFrame)
            Returns (the next) idle screen's frame.
    """
    
    def __init__(self):
        self._DIFFICULTY = {
            #"key"  : [maze_preset_level, wall_penalties, debuff_duration]
            "TEST"  :   [0, 1, 1],
            "EASY"  :   [1, 0, 0],
            "NORMAL":   [2, 1, 5],
            # * Note: due to presentation's format no komplex/hard mazes will be included
            "HARD"  :   [3, 3, 10]
            }
        
        self._DEBUFFS = {
            1: ["ROTATION",     self.__maze_rotation],
            2: ["BLINDNESS",    self.__blind],
            3: ["INVISIBILITY", self.__set_invisible],
            4: ["RANDOM MOVE",  self.__random_move],
            5: ["TELEPORT",     self.__teleport]
            }
        self._DEBUFF_INFOS = {}
        
        # Loading debuffs' descriptions
        _file_debuffsTexts = Path(__file__).parent / "assets" / "debuffs_texts.json"
        _file_debuffsTexts.resolve()       
        with open(file= _file_debuffsTexts, encoding= 'utf-8') as json_file:
            data = json.load(json_file)
            
            self._DEBUFF_INFOS = data

        self._PROMPT_LIBRARY = {}
        self._GENERAL_PROMPT = ""
        self.prompt = []
        """
        An array of current char's prompt-related variables stored as
        - [0] - promptName : str
        - [1] - promptLine : str
        - [2] - promptHints : list[str]
        """
        
        # Loading prompt library and choosing a start ChatGPT prompt
        _file_prompts = Path(__file__).parent / "assets" / "prompts.json"
        _file_prompts.resolve()
        with open(file= _file_prompts, encoding= 'utf-8') as json_file:
            data = json.load(json_file)
            
            # Constructing the basic prompt for all characters
            for instruction in data["GENERAL"].values():
                self._GENERAL_PROMPT += f"{instruction} "
            self._GENERAL_PROMPT = self._GENERAL_PROMPT[:-1]
            
            # and removing it from loaded library since it shouldn't
            # be seen as a left choice option
            data.pop("GENERAL")
            self._PROMPT_LIBRARY = data
            
            self.__set_prompt("TEST 1")
        
        # Maze generation's variables
        self._difficulty = self._DIFFICULTY["TEST"]
        self._mazeGenerator = MazeGenerator()
        self._startMazePreset = "FINISH_2.0"
        self._activeMazePreset = "FINISH_2.0"
        self.maze = self._mazeGenerator.get_preset(self._startMazePreset)
        
        # Debuffing variables
        self.appliedDebuffs = {
            "ROTATION": 0,
            "BLINDNESS": [[0, 17], [0, 17]],
            "INVISIBILITY": [0, 0],
            "HINT": ''
        }
        
        # Finish flag
        self.isGameOver = False        
    
    # region [Setup section]
    # Here are set _difficulty, prompt and maze upon given level selection
    # as well as player's name and position.    
    
    def get_character_list(self):
        """Provides a list of available opponents
        grouped by their difficulties.

        Returns:
            dict[str : list[str]]: A dictionary with
            key-value pairs as [difficulty : list[names]].
        """

        characters = {}
        for difficulty in self._PROMPT_LIBRARY.keys():
            characters[difficulty] = []
            for opponent in self._PROMPT_LIBRARY[difficulty].keys():
                characters[difficulty].append(opponent)
        
        characters.pop("TEST")

        return characters
    
    def get_difficulties(self):
        """Provides a list of available difficulties.

        Returns:
            dict[str : str]: A dictionary with key-value pairs
            as [difficulty : "<amount of penalties> x <duration>"].
        """

        difficulties = {}
        for difficulty in self._DIFFICULTY.keys():
            difficulties[difficulty] = f"({self._DIFFICULTY[difficulty][1]} x " \
                                        f"{self._DIFFICULTY[difficulty][2]})"
        
        difficulties.pop("TEST")

        return difficulties
    
    def get_mazes(self):
        """Provides a list of available mazes
        grouped by their difficulties.

        Returns:
            dict[str : list[str]]: A dictionary with key-value pairs
            as [difficulty : list[maze_presets]].
        """

        mazes = {}
        for difficulty in self._DIFFICULTY.keys():
            mazes[difficulty] = []
            for i in range(3):
                mazes[difficulty].append(f"maze_{self._DIFFICULTY[difficulty][0]}.{i + 1}")

        mazes.pop("TEST")
        
        return mazes

    def set_level(self, player : Player,
                  difficulty : str = None,
                  maze : str = None,
                  character : str = None):
        """
        Sets the next session with a given difficulty,
        maze preset and ChatGPT prompt as well
        as configures the player according to selections.
        
        Parameters
        ----------
            player : Player
                An instance of a player to configure.
            difficulty : str = None
                The chosen difficulty to set GameHandler class to.
            maze : str = None
                The name of the chosen maze preset. If None is passed,
                a random one will be set.
            character : str = None
                The name of the chosen character. If None is passed,
                a random one will be set.
        
        Returns:
            None : Doesn't return any value.
        """

        difficulty = difficulty if difficulty != None else "TEST"
        self._difficulty = self._DIFFICULTY[difficulty]
        print(f"[Setup]\nSelected difficulty: {difficulty}")
        
        # Setting the maze
        preset = f'{maze}.0'
        if (maze == None):
            presetList = [1, 2, 3] if difficulty != "TEST" else [1]
            preset = f"maze_{self._difficulty[0]}.{random.choice(presetList)}.0"
        self.__set_maze(preset)

        # Setting the prompts
        name = character
        if (character == None):
            keyList = list(self._PROMPT_LIBRARY[difficulty].keys())
            name = random.choice(keyList)
        self.__set_prompt(name)

        # Adjusting the player's instance
        player.change_name(self.prompt[0])
        player.set_position(self.maze[1])
        
        self.isGameOver = False
    
    def __set_maze(self, preset : str):
        """
        Sets a maze with given preset.

        Args:
            preset (str): The name of the preset (e.g. maze_1.1.0).
        """

        self._startMazePreset = preset
        self._activeMazePreset = preset
        self.maze = self._mazeGenerator.get_preset(self._startMazePreset)

        print(f"[Setup]\nSetting maze preset: {self._startMazePreset}")
                    
    def __set_prompt(self, name : str):
        """
        Sets a ChatGPT prompt with given preset.

        Args:
            name (str): The name of the prompt (e.g. "Larry")
        """
        
        # Searching for the given prompt name
        for difficulty in self._PROMPT_LIBRARY:
            if (not name in self._PROMPT_LIBRARY[difficulty]):
                continue

            # Getting character's specific prompt parts
            characterInstructions = ""
            for instruction in self._PROMPT_LIBRARY[difficulty][name].values():
                # Skipping every non-string element
                if (type(instruction) != str):
                    continue
                
                characterInstructions += instruction
            
            # Constructing the prompt and copying the hints
            promptLine = f"{characterInstructions} {self._GENERAL_PROMPT}"
            promptHints = self._PROMPT_LIBRARY[difficulty][name]["HINTS"].copy()
            
            break

        # Finally setting the prompt list
        self.prompt = [name, promptLine, promptHints]
        print(f"[Setup]\nIn this round ChatGPT is {name}")
    
    # endregion
    # region [Maze-look-ups and switching]
    # These are methods to interact with maze maps
    # and to switch between them while playing.
    
    def check_wall(self, position: list[int]) -> bool:
        """
        Checks if there's a wall on the given position.
        
        Parameters
        ----------
            position: [int, int]
                The point of the maze to be checked.
        
        Returns
        ----------
            bool : True if there's a wall on a given position, False otherwise.
        """
        return self.maze[0][position[1]][position[0]] == 1
    
    def check_finish(self, position: list[int]) -> bool:
        """
        Checks if the given position is the finish of the maze.
        
        Parameters
        ----------
            position: [int, int]
                The point of the maze to be checked.
        
        Returns
        ----------
            bool : True if the given position is the finish, False otherwise.
        """
        return self.maze[2] == position
    
    def check_border(self, position: list[int]) -> bool:
        """
        Checks if the given position is inside the maze.
        
        Parameters
        ----------
            position: [int, int]
                The point to be checked.
        
        Returns
        ----------
            bool : True if both coordinates of the given position,
                       are in range of 0 to 15, False otherwise.
        """
        return not (position[0] in range(0, 16) and position[1] in range(0, 16))
    
    def switch_section(self, player: Player):
        """
        Switches active maze according to preset's connection\n
        setting (graph) to the next one. Works only if the player\n
        is on a key point of a connection.
        
        Parameters
        ----------
            player : Player
                An instance of a player, that went to the next section.
        
        Returns:
            None : Doesn't return any value.
        """
        graph = self._mazeGenerator.get_preset_connections(self._activeMazePreset)
        sectionSwitched = False
        
        startSection = self._activeMazePreset[-1]
        # Stock player position (in non-rotated maze)
        playerPosition = player.get_rotated_position(4 - self.appliedDebuffs["ROTATION"]);
        
        # bridge = [target_section, start_point (active section), end_point]
        for bridge in graph[startSection]:
            if bridge[1] != playerPosition:
                continue
            
            print(f"[Section switch]\nfrom: {self._activeMazePreset} : {playerPosition}")
            self._activeMazePreset = f"{self._activeMazePreset[:-1]}{bridge[0]}"
            self.maze = self._mazeGenerator.get_preset(self._activeMazePreset)
                
            player.set_position(bridge[2])
            print(f"to {self._activeMazePreset} : {bridge[2]}")
            
            sectionSwitched = True
            break

        if not sectionSwitched:
            return
        
        for i in range(self.appliedDebuffs["ROTATION"]):
            # Rotating target_section by same angle as start_section
            self.__maze_rotation(player= player, debuffApplied= False)
    
    # endregion
    # region [Debuffs' management]
    # Here are all the debuffs' implementation,
    # their application and reduction.
     
    def apply_debuffs(self, player: Player, get_hint : bool = False) -> list[str]:
        """
        Applies debuffs to a player. The amount of applied debuffs \n
        is defined by selected difficulty. Every debuff can be applied\n
        maximum 1 time pro this function's call.
        
        Parameters
        ----------
            player : Player
                An instance of a player to apply debuffs onto.
            get_hint : bool
                A flag to load a char's hint that should be displayed.
                (False by default).
        
        Returns
        ----------
            debuffInfosList : list[str]
                A list with applied debuffs' descriptions.
        """
        # Avoiding teleporting and random moving in maze_3.3 (start in void)
        cases = 3 if self._startMazePreset[5:-2] == "3.3" else 5
        
        debuffList = []
        
        while not len(debuffList) == self._difficulty[1]:
            choice = random.randint(1, cases)
            if choice in debuffList:
                continue
            
            debuffList.append(choice)
            self._DEBUFFS[choice][1](player)
            
            print(f"[DEBUFF]\n{self._DEBUFFS[choice][0]} were applied")
        
        self.appliedDebuffs["HINT"] = ''
        # Providing a random hint, if there's any left
        if (get_hint and len(self.prompt[2]) != 0):
            hintIndex = random.randint(0, len(self.prompt[2]) - 1)
            # and removing it to avoid duplicates
            self.appliedDebuffs["HINT"] = self.prompt[2].pop(hintIndex)

        # Packing applied debuffs' descriptions
        debuffInfosList = []
        for debuff in debuffList:
            debuffName = self._DEBUFFS[debuff][0]
            debuffInfosList.append(self._DEBUFF_INFOS[debuffName])
            
        return debuffInfosList
    
    def reduce_debuffs(self, player: Player):
        """
        Reduces debuffs' duration by 1 and clearing them if expired.\n
        Only player visibility and render distance will be restored by\n
        this method.
        
        Parameters
        ----------
            player : Player
                An instance of a player to clear from debuffs.
        
        Returns:
            None : Doesn't return any value.
        """

        # Differing between human and AI players
        player_index = 0 if player.name != 'AI_Solver.exe' else 1

        # Flags to avoid unnecessary debuff clearance
        isBlindnessExpired = self.appliedDebuffs["BLINDNESS"][player_index][0] == 1
        isInvisExpired = self.appliedDebuffs["INVISIBILITY"][player_index] == 1
        
        # Reducing debuffs' durations
        self.appliedDebuffs["BLINDNESS"][player_index][0] = max(0, self.appliedDebuffs["BLINDNESS"][player_index][0] - 1)
        self.appliedDebuffs["INVISIBILITY"][player_index] = max(0, self.appliedDebuffs["INVISIBILITY"][player_index] - 1)

        # Removing expired temporary debuffs
        if (isBlindnessExpired):
            self.appliedDebuffs["BLINDNESS"][player_index][1] = 17
        if (isInvisExpired):
            player.hide(False)
        
    def get_game_stats(self):
        """
        Access function for getting all game related variables such as\n
        active maze and debuffs.
        
        Returns
        ----------
            list[maze, dict[str : int]]
                List with active maze and applied debuffs:
                rotation, blindness and invisibility.
        """
        return {'MAZE': self.maze, 'DEBUFFS': self.appliedDebuffs}    
    
    def clear_char_hint(self):
        """
        Removes the last char's hint line from related dict.
        """

        self.appliedDebuffs["HINT"] = ''

    def __maze_rotation(self, player: Player, debuffApplied: bool = True):
        """
        Rotates active maze 1 time using MazeGenerator.rotate_maze()\n
        including setting new player position.
        
        Parameters
        ----------
            player : Player
                An instance of a player to rotate with the maze.
            debuffApplied : bool = True
                A flag to increment rotationCounter if rotation was applied as a debuff.
            
        Returns:
            None : Doesn't return any value.
        """
        # Increment rotationCounter if debuff was applied
        if (debuffApplied):
            self.appliedDebuffs["ROTATION"] = (self.appliedDebuffs["ROTATION"] + 1) % 4
        
        # and rotating the maze with the player one time
        self.maze = self._mazeGenerator.rotate_maze(self.maze)
        
        newPosition = player.get_rotated_position()
        player.set_position(newPosition)
    
    def __blind(self, player: Player):
        """
        Reduces render distance and updates current debuffDuration.\n
        
        Parameters
        ----------
            player : Player
                The instance of a player to apply blindness onto.
        
        Returns:
            None : Doesn't return any value.
        """
        player_index = 0 if player.name != 'AI_Solver.exe' else 1
        self.appliedDebuffs["BLINDNESS"][player_index][0] = self._difficulty[2]
        self.appliedDebuffs["BLINDNESS"][player_index][1] = 4
    
    def __random_move(self, player: Player):
        """
        Moves the player in a random direction onto the next field\n
        that's not a wall.
        
        Parameters
        ----------
            player : Player
                An instance of a player to move.
        
        Returns:
            None : Doesn't return any value.
        """
        moves = [[0, -1], [0, 1], [-1, 0], [1, 0]]
        while True:    
            randOption = random.randint(0, 3)
            mVector = moves[randOption]
            nextStep = [player.currentPosition[0] + mVector[0], player.currentPosition[1] + mVector[1]]
            
            if not self.check_wall(nextStep):
                break
                
        player.move(mVector)
    
    def __teleport(self, player: Player):
        """
        Sets the player's current position to a random point of the maze.
        
        Parameters
        ----------
            player : Player
                An instance of a player to teleport.
        
        Returns:
            None : Doesn't return any value.
        """
        player.set_position(self._mazeGenerator.get_random_point(self.maze))
    
    def __set_invisible(self, player: Player):
        """
        Hides the player so it won't be rendered and updates\n
        the current debuffDuration.
        
        Parameters
        ----------
            player : Player
                An instance of a player to hide.
        
        Returns:
            None : Doesn't return any value.
        """
        player.hide(True)
        player_index = 0 if player.name != 'AI_Solver.exe' else 1
        self.appliedDebuffs["INVISIBILITY"][player_index] = self._difficulty[2]
    
    # endregion
    # region [End-, restart and idle states]
    # These methods restart and reset the current game session
    # as well as switch IDLE frames.
        
    def restart_game(self, player: Player):
        """
        Restarts current session without changing difficulty, maze
        or ChatGPT prompt. Removes all debuffs including maze rotations
        and returns the player to the beginning of the maze.
        
        Parameters
        ----------
            player : Player
                An instance of a player in current session to reset.
        
        Returns:
            None : Doesn't return any value.
        """
        # Removing debuffs
        self.appliedDebuffs = {
            "ROTATION": 0,
            "BLINDNESS": [[0, 17], [0, 17]],
            "INVISIBILITY": [0, 0],
            "HINT": ''
        }
        player.isHidden = False
        
        # Reloading character's hints
        for diff in self._PROMPT_LIBRARY.keys():
            if (self.prompt[0] in self._PROMPT_LIBRARY[diff].keys()):
                self.prompt[2] = self._PROMPT_LIBRARY[diff][self.prompt[0]]["HINTS"].copy()

        # Restarting active maze preset
        self._activeMazePreset = self._startMazePreset
        self.maze = self._mazeGenerator.get_preset(self._activeMazePreset)
        player.set_position(self.maze[1])
        
        self.isGameOver = False
    
    def reset_game(self, player: Player, isFinished: bool = False, hasOpponent : bool = False):
        """
        Restarts the game an sets the current maze to an idle frame.
        Removes all debuffs including maze rotations.
        Doesn't clear chosen difficulty or ChatGPT prompt.
        
        Parameters
        ----------
            player : Player
                An instance of a player in current session to reset.
            isFinished : bool = False
                An end game flag. If set True, the game will be considered
                as finished.
            hasOpponent : bool = False
                A flag to indicate whether there's an AI-opponent or not.
        
        Returns:
            None : Doesn't return any value.
        """
        # Removing debuffs
        self.restart_game(player)
        
        # Choosing a start(end)screen
        presetList = [1, 2]
        if (isFinished):
            presetList = [3] if player.name != 'AI_Solver.exe' else [4]
            if (not hasOpponent):
                presetList[0] = 0
        self._activeMazePreset = f"FINISH_{random.choice(presetList)}.0"
                
        self.maze = self._mazeGenerator.get_preset(self._activeMazePreset)
        player.set_position(self.maze[1])

        self.isGameOver = isFinished
    
    def switch_idle_maze(self):
        """
        Switches the current idle maze to the next one connected to it.\n
        ! **Used with FINISH and IDLE presets only** !
        
        Returns:
            None : Doesn't return any value.
        """
        preset = self._activeMazePreset[-3]
        if (preset == '.'):
            preset = self._activeMazePreset[-4]
        nextFrame = self.maze[4]
        
        self._activeMazePreset = f"IDLE_{preset}.{nextFrame}"
        self.maze = self._mazeGenerator.get_preset(self._activeMazePreset)
    # endregion