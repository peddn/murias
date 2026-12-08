"""
Die Baumbar und der Keller darunter: Karten für das Contrib `grid/xyzgrid`.

Karten, Namen und Beschreibungen gehören dem Besitzer. Die Geschichte dazu
steht in `docs/welt.md`.

Drei Karten, jede eine Ebene:

    baumbar          die Baumbar selbst
    baumbar_keller   Ebene 1: der Vorratskeller
    baumbar_gaenge   Ebene 2: die Gänge der Ratten, am Ende die Höhle

Die Quelle ist `karten/baumbar.json`
------------------------------------

Zeichnung, Räume und Übergänge werden nicht hier von Hand geschrieben,
sondern im Karteneditor (`tools/karteneditor.html`, im Browser öffnen)
bearbeitet und in `world/nereid/karten/baumbar.json` gespeichert. Der
Editor erzeugt daraus die Blöcke dieser Datei:

    Zeichnung    <VORSILBE>_MAP
    Räume        <VORSILBE>_PROTOTYPES
    Übergänge    die Klassen unter "Übergänge" und die Zeile "legend" je Karte

Nach einer Änderung im Editor: JSON speichern, die Blöcke hier ersetzen. Ein
Test (`world/test_texte.py`) vergleicht beide Dateien und schlägt an, wenn
sie auseinanderlaufen. Die Anleitung steht in `docs/karteneditor.md`.

Ins Spiel bringen (im Spielverzeichnis, bei laufendem oder angehaltenem
Server):

    evennia xyzgrid add world.nereid.baumbar
    evennia xyzgrid spawn
    evennia reload

`spawn` fragt nach; mit Enter bestätigen. Wer nur einen Text ändert, kann
`evennia xyzgrid add` weglassen. Hinkommen als Builder:

    tel (0,1,baumbar)

Was noch fehlt
--------------

- Die schwere Tür zwischen Baumbar und Keller und das Loch im Kellerboden
  sind bisher gewöhnliche Wege nach unten und oben. Tür (`öffne`,
  `schließe`) und Loch (`klettere loch runter`) kommen später.
- Wer in welchem Raum lebt, lässt sich noch nicht eintragen; bis dahin
  erzeugt ein Builder Gegner mit `spawn`.

"""

from evennia.contrib.grid.xyzgrid import xymap_legend

from world.nereid.places import EXIT_PARENT, ROOM_PARENT
from world.wildlands.places import prepare_prototypes

# Gilt für alle drei Karten: kein Wetter, alles drinnen.
_AREA = {"world": "world.nereid", "outdoor": False}


def _finish(prototypes):
    """Hängt die Eltern-Prototypen von Nereid an die Räume und Ausgänge."""
    return prepare_prototypes(prototypes, ROOM_PARENT, EXIT_PARENT)


# -------------------------------------------------------------- Übergänge
# Aus dem Karteneditor. Jede Klasse ist ein Zeichen auf einer Karte und nennt
# den Raum, in dem man ankommt: (x, y, Karte).


class BaumbarToKeller(xymap_legend.TransitionMapNode):
    """Auf der Karte `baumbar`: Übergang `T` nach `baumbar_keller`."""

    symbol = "T"
    target_map_xyz = (0, 1, "baumbar_keller")


class KellerToBaumbar(xymap_legend.TransitionMapNode):
    """Auf der Karte `baumbar_keller`: Übergang `T` nach `baumbar`."""

    symbol = "T"
    target_map_xyz = (0, 1, "baumbar")


class KellerToGaenge(xymap_legend.TransitionMapNode):
    """Auf der Karte `baumbar_keller`: Übergang `L` nach `baumbar_gaenge`."""

    symbol = "L"
    target_map_xyz = (0, 0, "baumbar_gaenge")


class GaengeToKeller(xymap_legend.TransitionMapNode):
    """Auf der Karte `baumbar_gaenge`: Übergang `L` nach `baumbar_keller`."""

    symbol = "L"
    target_map_xyz = (2, 1, "baumbar_keller")


# ---------------------------------------------------------------- Baumbar

BAUMBAR_MAP = r"""
 + 0

 1 #
   d
 0 T

 + 0
"""

BAUMBAR_PROTOTYPES = _finish(
    {
        (0, 1): {
            "key": "Baumbar",
            "desc": "(Beschreibung fehlt.)",
        },
    }
)

BAUMBAR = {
    "zcoord": "baumbar",
    "map": BAUMBAR_MAP,
    "legend": {"T": BaumbarToKeller},
    "prototypes": BAUMBAR_PROTOTYPES,
    "options": {"map_visual_range": 1, "wildlands": dict(_AREA)},
}

# ----------------------------------------------------- Ebene 1: der Keller

KELLER_MAP = r"""
 + 0 1 2

 2 T
   u
 1 #-#-#
       d
 0     L

 + 0 1 2
"""

KELLER_PROTOTYPES = _finish(
    {
        (0, 1): {
            "key": "Kellerraum 1",
            "desc": "(Beschreibung fehlt.)",
        },
        (1, 1): {
            "key": "Kellerraum 2",
            "desc": "(Beschreibung fehlt.)",
        },
        (2, 1): {
            "key": "Kellerraum 3",
            "desc": "(Beschreibung fehlt.)",
        },
    }
)

KELLER = {
    "zcoord": "baumbar_keller",
    "map": KELLER_MAP,
    "legend": {"T": KellerToBaumbar, "L": KellerToGaenge},
    "prototypes": KELLER_PROTOTYPES,
    "options": {"map_visual_range": 1, "wildlands": dict(_AREA)},
}

# ------------------------------------------------------ Ebene 2: die Gänge

GAENGE_MAP = r"""
 + 0 1 2

 1 L
   u
 0 #-#-#

 + 0 1 2
"""

GAENGE_PROTOTYPES = _finish(
    {
        (0, 0): {
            "key": "Gang 1",
            "desc": "(Beschreibung fehlt.)",
        },
        (1, 0): {
            "key": "Gang 2",
            "desc": "(Beschreibung fehlt.)",
        },
        (2, 0): {
            "key": "Höhle",
            "desc": "(Beschreibung fehlt.)",
        },
    }
)

GAENGE = {
    "zcoord": "baumbar_gaenge",
    "map": GAENGE_MAP,
    "legend": {"L": GaengeToKeller},
    "prototypes": GAENGE_PROTOTYPES,
    "options": {"map_visual_range": 1, "wildlands": dict(_AREA)},
}

XYMAP_DATA_LIST = [BAUMBAR, KELLER, GAENGE]
