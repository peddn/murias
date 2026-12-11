"""
Räume mit eigenem Verhalten in Nereid.

Hier stehen Raumklassen für Räume, die mehr können als die anderen: einen
Befehl nur in diesem Raum, eine Reaktion auf etwas, ein Rätsel. Jede ist
eine Unterklasse von `PlaceRoom` (`world/wildlands/places.py`) und erbt
damit alles, was die Räume der Karten schon können (Beschreibung,
Einzelheiten, Revier, feste Dinge, Reset).

Im Karteneditor wählst du sie am Raum unter „Verhalten“; dort steht jede
Raumklasse aus dieser Datei mit der ersten Zeile ihrer Beschreibung.
Danach „Ins Spiel bringen“.

Achtung: Der Name einer Klasse darf nicht mit _ beginnen oder enden.
Evennia legt für jede Klasse ein Datenbankmodell an, und Django lehnt
solche Namen ab; der Server startet dann nicht.

Eine weitere Datei dieser Art trägst du in `BEHAVIOR_MODULES` in
`world/karten.py` ein.

"""

from world.wildlands.places import PlaceRoom  # noqa: F401 – für die Raumklassen hier

class Bretterraum(PlaceRoom):
    """
    Ein Raum mit besonderen Brettern.
    """
    pass

