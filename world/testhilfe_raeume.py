"""
Eine Raumklasse nur für die Tests des Felds „Verhalten“ (Kartendatei,
Karteneditor). Im Spiel kommt sie nicht vor.
"""

from world.wildlands.places import PlaceRoom


class Probenraum(PlaceRoom):
    """Ein Raum für Tests. Zweite Zeile, die der Editor nicht zeigt."""
