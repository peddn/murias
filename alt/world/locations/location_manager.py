"""
Location Manager for Evennia Wilderness

This module provides a script-based LocationManager that loads and manages
map data for wilderness areas. It is designed to serve multiple wilderness
areas, each with their own instance of LocationManager.

A helper function `get_or_create_location_manager` is provided so that
individual map providers do not need to duplicate the creation logic.

Map files
---------
Three text files are required per wilderness area:

- walkable.txt:  A grid of spaces and exactly one other character.
                 The non-space character marks walkable tiles.
- biome.txt:     A grid using one character per biome type.
                 Each character must be present in the biome_data dict.
- display.txt:   A visual representation of the map shown to players.
                 Any characters are allowed.

All files use the same coordinate system: the first line in the file
corresponds to the highest y-coordinate (top of the map). The manager
compensates for this automatically when loading.
"""

from evennia import DefaultScript, create_script


def get_or_create_location_manager(key, walkable_path, biome_path, biome_data, display_path):
    """
    Retrieve an existing LocationManager by key, or create a new one.

    This helper is intended to be called from map providers so that
    the creation logic does not need to be duplicated across providers.

    Args:
        key (str): Unique script key for this manager, e.g. "calurath_location_manager".
        walkable_path (Path or str): Path to the walkable map text file.
        biome_path (Path or str): Path to the biome map text file.
        biome_data (dict): Mapping of biome characters to name and desc dicts.
            Example: {"w": {"name": "Forest", "desc": "Trees surround you."}}
        display_path (Path or str): Path to the visual display map text file.

    Returns:
        LocationManager: The existing or newly created script instance.
    """
    existing = LocationManager.objects.filter(db_key=key)
    if existing.exists():
        return existing.first()

    manager = create_script(
        LocationManager,
        key=key,
        persistent=True,
    )
    manager.setup(
        walkable_path=walkable_path,
        biome_path=biome_path,
        biome_data=biome_data,
        display_path=display_path,
    )
    return manager


class LocationManager(DefaultScript):
    """
    A persistent script that loads and manages map data for a wilderness area.

    Map data is stored in ndb (non-persistent) attributes after loading,
    meaning it lives only in memory. The file paths and biome definitions
    are stored in db (persistent) attributes so the maps can be reloaded
    automatically after a server restart.

    Attributes:
        locations (dict): Maps (x, y) tuples to dicts with "name" and "desc".
        display (dict): Maps (x, y) tuples to single display characters.
    """

    def at_script_creation(self):
        """
        Called once when the script is first created.
        Sets up persistent storage for file paths and biome data.
        """
        self.persistent = True
        self.db.walkable_path = None
        self.db.biome_path = None
        self.db.display_path = None
        self.db.biome_data = {}
        # In-memory map data, populated by setup() and at_server_start()
        self.locations = {}
        self.display = {}

    def at_server_start(self):
        """
        Called after every server start or reload.
        Reloads all map data from the stored file paths.
        """
        if self.db.walkable_path:
            self._load_walkable(self.db.walkable_path)
        if self.db.biome_path and self.db.biome_data:
            self._load_biome(self.db.biome_path)
        if self.db.display_path:
            self._load_display(self.db.display_path)

    def setup(self, walkable_path, biome_path, biome_data, display_path):
        """
        Configure this manager and load all map data.

        Should be called once after the script is created, before it is
        used by any map provider. Stores all configuration persistently
        so it survives server restarts.

        Args:
            walkable_path (Path or str): Path to the walkable map text file.
            biome_path (Path or str): Path to the biome map text file.
            biome_data (dict): Mapping of biome characters to name/desc dicts.
            display_path (Path or str): Path to the display map text file.
        """
        self.db.walkable_path = str(walkable_path)
        self.db.biome_path = str(biome_path)
        self.db.biome_data = biome_data
        self.db.display_path = str(display_path)

        self.locations = {}
        self.display = {}

        self._load_walkable(walkable_path)
        self._load_biome(biome_path)
        self._load_display(display_path)

    def _load_walkable(self, filepath):
        """
        Load the walkable map from a text file.

        The file must contain exactly one non-space character (besides newlines).
        That character marks all walkable tiles. Every walkable tile is added
        to self.locations with name and desc set to None initially.

        Args:
            filepath (Path or str): Path to the walkable map file.

        Raises:
            ValueError: If the file contains more or fewer than one distinct
                non-space character.
        """
        with open(filepath, "r") as f:
            lines = f.readlines()

        chars = set(c for line in lines for c in line if c not in (" ", "\n"))

        if len(chars) != 1:
            raise ValueError(
                f"Invalid walkable map: expected exactly 1 non-space character, found: {chars}"
            )

        walkable = chars.pop()
        # Reverse lines so that y=0 is at the bottom, matching wilderness conventions
        lines = list(reversed(lines))

        for y, line in enumerate(lines):
            for x, char in enumerate(line):
                if char == walkable:
                    self.locations[(x, y)] = {
                        "name": None,
                        "desc": None,
                    }

    def _load_biome(self, filepath):
        """
        Load the biome map from a text file and merge into self.locations.

        Each non-space character in the file must exist as a key in
        self.db.biome_data. Every biome tile must correspond to a walkable
        tile already present in self.locations.

        Args:
            filepath (Path or str): Path to the biome map file.

        Raises:
            ValueError: If the file contains unknown biome characters.
            ValueError: If a biome tile has no corresponding walkable tile.
            ValueError: If a walkable tile has no biome assigned after loading.
        """
        with open(filepath, "r") as f:
            lines = f.readlines()

        chars = set(c for line in lines for c in line if c not in (" ", "\n"))
        unknown = chars - set(self.db.biome_data.keys())
        if unknown:
            raise ValueError(f"Unknown biome characters in map: {unknown}")

        lines = list(reversed(lines))

        for y, line in enumerate(lines):
            for x, char in enumerate(line):
                if char in self.db.biome_data:
                    if (x, y) not in self.locations:
                        raise ValueError(
                            f"Biome map has entry at {(x, y)}, but that coordinate is not walkable."
                        )
                    self.locations[(x, y)]["name"] = self.db.biome_data[char]["name"]
                    self.locations[(x, y)]["desc"] = self.db.biome_data[char]["desc"]

        # Verify every walkable tile received a biome
        for coords, data in self.locations.items():
            if data["name"] is None:
                raise ValueError(f"Walkable coordinate {coords} has no biome assigned.")

    def _load_display(self, filepath):
        """
        Load the visual display map from a text file into self.display.

        Every character in the file is stored as-is. No validation is
        performed on the characters used.

        Args:
            filepath (Path or str): Path to the display map file.
        """
        with open(filepath, "r") as f:
            lines = f.readlines()

        lines = list(reversed(lines))

        for y, line in enumerate(lines):
            line = line.rstrip("\n")
            for x, char in enumerate(line):
                self.display[(x, y)] = char

    def _get_map_excerpt(self, coordinates, radius=2):
        """
        Return a 2D excerpt of the display map centered on coordinates.

        The player's current position is marked with '@'. Coordinates
        outside the map boundaries are shown as '?'.

        Args:
            coordinates (tuple): Current (x, y) position.
            radius (int): Number of tiles to show in each direction.
                Defaults to 2, producing a 5x5 excerpt.

        Returns:
            list[str]: A list of strings, one per row, from top to bottom.
        """
        cx, cy = coordinates
        lines = []
        for dy in range(radius, -radius - 1, -1):
            row = ""
            for dx in range(-radius, radius + 1):
                x, y = cx + dx, cy + dy
                if dx == 0 and dy == 0:
                    row += "@"
                else:
                    row += self.display.get((x, y), "?")
            lines.append(row)
        return lines

    def is_valid_coordinates(self, coordinates):
        """
        Return True if the given coordinates are walkable.

        Args:
            coordinates (tuple): (x, y) coordinates to check.

        Returns:
            bool: True if the coordinates exist in self.locations.
        """
        return coordinates in self.locations

    def get_location_name(self, coordinates):
        """
        Return the name of the location at the given coordinates.

        Args:
            coordinates (tuple): (x, y) coordinates.

        Returns:
            str: The location name as defined by the biome data.
        """
        return self.locations[coordinates]["name"]

    def get_active_desc(self, coordinates):
        """
        Return the full room description for the given coordinates.

        The description is composed of two columns side by side:
        - Left:  A 5x5 excerpt of the display map, with '@' marking the player.
        - Right: The location name on the first line, followed by the description
                 wrapped to approximately 25 characters per line.

        Args:
            coordinates (tuple): (x, y) coordinates.

        Returns:
            str: The formatted room description, ready to display to a player.
        """
        excerpt = self._get_map_excerpt(coordinates)
        name = self.locations[coordinates]["name"]
        desc = self.locations[coordinates]["desc"]

        # Word-wrap the description to fit the right column
        words = desc.split()
        desc_lines = []
        current = ""
        for word in words:
            if not current:
                current = word
            elif len(current) + 1 + len(word) <= 25:
                current += " " + word
            else:
                desc_lines.append(current)
                current = word
        if current:
            desc_lines.append(current)

        # Right column: name, blank line, then wrapped description
        right_col = [name, ""] + desc_lines

        result = []
        for i, map_line in enumerate(excerpt):
            right = right_col[i] if i < len(right_col) else ""
            result.append(f"{map_line}  {right}")

        return "\n".join(result)
