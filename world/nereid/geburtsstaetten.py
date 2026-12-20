"""
Die Geburtsstätten von Nereid: je Volk ein Ort, an dem neue Figuren
beginnen und an den sie nach dem Tod zurückkehren (`BIRTHPLACES` in den
Einstellungen, `world/chargen.py`). Die Karten stehen in
`karten/geburtsstaetten.json` und werden im Karteneditor bearbeitet; bisher
ist jede ein einzelner Raum mit einer einfachen, sachlichen Beschreibung,
die der Besitzer überschreibt.

    geburt_mensch    die Geburtsstätte der Menschen
    geburt_elf       die Geburtsstätte der Elfen

Ins Spiel bringen (im Spielverzeichnis):

    evennia xyzgrid add world.nereid.geburtsstaetten
    evennia xyzgrid spawn
    evennia reload

Die Zugänge aus der Wildnis stehen in `world/nereid/portals.py`.

"""

from pathlib import Path

from world import karten
from world.nereid.places import EXIT_PARENT, ROOM_PARENT
from world.wildlands.places import prepare_prototypes

SOURCE = Path(__file__).parent / "karten" / "geburtsstaetten.json"

# Gilt für alle Karten der Datei: kein Wetter, alles drinnen.
_OPTIONS = {"map_visual_range": 1, "wildlands": {"world": "world.nereid", "outdoor": False}}


def _finish(prototypes):
    """Hängt die Eltern-Prototypen von Nereid an die Räume und Ausgänge."""
    return prepare_prototypes(prototypes, ROOM_PARENT, EXIT_PARENT)


def __getattr__(name):
    """
    Übergänge, die die Datenbank noch kennt, dieses Modul aber nicht mehr;
    ohne das ließen sich die gespeicherten Karten nicht mehr lesen, siehe
    `karten.missing_transition`.
    """
    return karten.missing_transition(__name__, name)


_DATA = karten.read(SOURCE)

XYMAP_DATA_LIST = karten.build(_DATA, __name__, finish=_finish, options=_OPTIONS)

# Die Bestände und festen Gegner der Datei, für world/bestaende.py.
RULES = karten.rules(_DATA, __name__)

# Die Reset-Zeiten der Karten, für world/reset.py.
RESETS = karten.resets(_DATA)
