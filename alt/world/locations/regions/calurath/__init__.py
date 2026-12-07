"""
Island wilderness package.

Exports the IslandMapProvider for use when creating the island wilderness.

Example:
    py from world.wilderness.island import IslandMapProvider
    py from evennia.contrib.grid import wilderness
    py wilderness.create_wilderness(name="island", mapprovider=IslandMapProvider())
"""

from .map_provider import CalurathMapProvider  # noqa
