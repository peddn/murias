"""
Calurath Map Provider for Evennia Wilderness

This module defines the CalurathMapProvider, a WildernessMapProvider subclass
that uses a LocationManager script to serve map data for the Calurath wilderness.

The provider delegates all coordinate validation, name lookups and room
descriptions to the LocationManager. It is responsible only for:
- Defining the biome data specific to this area.
- Pointing to the correct map files.
- Wiring the LocationManager into the Evennia wilderness hooks.

Map files are located in the maps/ subdirectory next to this file:
- maps/walkable.txt:  Defines which tiles can be walked on.
- maps/biome.txt:     Assigns a biome to each walkable tile.
- maps/display.txt:   Visual representation shown to players as a minimap.

Usage
-----
Create the wilderness once from inside Evennia:

    py from world.locations.regions.calurath import CalurathMapProvider
    py from evennia.contrib.grid import wilderness
    py wilderness.create_wilderness(name="calurath", mapprovider=CalurathMapProvider())

Then move a character into it:

    py from evennia.contrib.grid import wilderness
    py wilderness.enter_wilderness(me, name="calurath", coordinates=(17, 10))
"""

from pathlib import Path
from evennia.contrib.grid import wilderness
from world.locations.location_manager import get_or_create_location_manager

# Absolute path to the maps/ folder, resolved relative to this file.
# This ensures the provider works regardless of the current working directory.
MAPS = Path(__file__).parent / "maps"

# Unique key for the LocationManager script associated with this area.
MANAGER_KEY = "calurath_location_manager"

# Biome definitions for the island.
# Each key is the character used in biome.txt.
# Each value provides the room name and description for that biome.
BIOME_DATA = {
    "w": {
        "name": "Dichter Wald",
        "desc": "Du bist umgeben von uralten Bäumen. Die luft duftet frisch nach feuchtem Moos und Pilzen.",
    },
    "s": {
        "name": "Sandstrand",
        "desc": "Der Sand knirscht unter deinen Füßen.Du hörst das Geräusch von Wellen.",
    },
    "g": {
        "name": "Grüne Wiese",
        "desc": "Weiches Gras erstrecht sich vor dir soweit das Auge reicht.",
    },
}


class CalurathMapProvider(wilderness.WildernessMapProvider):
    """
    Map provider for the Calurath wilderness area.

    Delegates all map logic to a LocationManager script identified by
    MANAGER_KEY. The manager is created on first access and reused
    on subsequent calls, including after server restarts.
    """

    def __init__(self):
        super().__init__()

    @property
    def manager(self):
        """
        Lazy property that retrieves or creates the LocationManager script.

        Using a property instead of assigning in __init__ ensures the manager
        reference is always valid, even after the provider has been unpickled
        from the database following a server restart.

        Returns:
            LocationManager: The script instance for this wilderness area.
        """
        if not hasattr(self, "_manager"):
            self._manager = get_or_create_location_manager(
                key=MANAGER_KEY,
                walkable_path=MAPS / "walkable.txt",
                biome_path=MAPS / "biome.txt",
                biome_data=BIOME_DATA,
                display_path=MAPS / "display.txt",
            )
        return self._manager

    def is_valid_coordinates(self, wilderness, coordinates):
        """
        Return True if the given coordinates are walkable on this map.

        Args:
            wilderness (WildernessScript): The wilderness script (unused here,
                but required by the WildernessMapProvider interface).
            coordinates (tuple): (x, y) coordinates to validate.

        Returns:
            bool: True if the coordinates exist on the walkable map.
        """
        return self.manager.is_valid_coordinates(coordinates)

    def get_location_name(self, coordinates):
        """
        Return the display name for the given coordinates.

        Args:
            coordinates (tuple): (x, y) coordinates.

        Returns:
            str: The name of the biome at this location.
        """
        return self.manager.get_location_name(coordinates)

    def at_prepare_room(self, coordinates, caller, room):
        """
        Called by the wilderness system whenever a room is activated for new
        coordinates. Sets the room description via ndb so it can be shown to
        players without writing to the database.

        Args:
            coordinates (tuple): (x, y) coordinates the room now represents.
            caller (Object): The object that triggered the room activation.
            room (WildernessRoom): The room object being prepared.
        """
        room.ndb.active_desc = self.manager.get_active_desc(coordinates)
