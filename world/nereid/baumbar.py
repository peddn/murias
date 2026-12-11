"""
Die Baumbar und der Keller darunter: Karten für das Contrib `grid/xyzgrid`.

Karten, Namen und Beschreibungen gehören dem Besitzer. Die Geschichte dazu
steht in `docs/welt.md`.

Die Karten stehen nicht hier, sondern in `karten/baumbar.json`. Bearbeitet
wird diese Datei im Karteneditor (auf der Webseite des Spiels unter
`/karteneditor/`, Anleitung in `docs/karteneditor.md`); dieses Modul liest
sie und baut daraus, was das XYZGrid braucht (`world/karten.py`).

Bisher drei Karten, jede eine Ebene:

    baumbar          die Baumbar selbst
    baumbar_keller   Ebene 1: der Vorratskeller
    baumbar_gaenge   Ebene 2: die Gänge der Ratten, am Ende die Höhle

Eine neue Karte in der Datei gehört von selbst dazu.

Ins Spiel bringen, nachdem die Datei geändert wurde (im Spielverzeichnis,
bei laufendem oder angehaltenem Server):

    evennia xyzgrid add world.nereid.baumbar
    evennia xyzgrid spawn
    evennia reload

`spawn` fragt nach; mit Enter bestätigen. Hinkommen als Builder:

    tel (0,1,baumbar)

Türen und Durchgänge (Zusatz an einem Weg), Reviere, Bestände und feste Gegner
werden ebenfalls im Editor eingetragen und stehen in derselben Datei.

"""

from pathlib import Path

from world import karten
from world.nereid.places import EXIT_PARENT, ROOM_PARENT
from world.wildlands.places import prepare_prototypes

SOURCE = Path(__file__).parent / "karten" / "baumbar.json"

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
