"""
Die Baumbar und der Keller darunter: Karten für das Contrib `grid/xyzgrid`.

Diese Datei ist ein Gerüst. Karten, Namen und Beschreibungen gehören dem
Besitzer; was hier steht, sind Platzhalter, die nur zeigen, wie es geht.
Die Geschichte dazu steht in `docs/welt.md`.

Drei Karten, jede eine Ebene:

    baumbar          die Baumbar selbst (bisher ein einziger Raum)
    baumbar_keller   Ebene 1: der Vorratskeller
    baumbar_gaenge   Ebene 2: die Gänge der Ratten, am Ende die Höhle

Einrichten oder nach Änderungen an einer Karte aktualisieren (im
Spielverzeichnis, bei laufendem oder angehaltenem Server):

    evennia xyzgrid add world.nereid.baumbar
    evennia xyzgrid spawn
    evennia reload

`spawn` fragt nach; mit Enter bestätigen. Wer nur einen Text ändert, kann
`evennia xyzgrid add` weglassen. Hinkommen als Builder:

    tel (0,1,baumbar)

So wird eine Karte gezeichnet
-----------------------------

Die Karte ist Text. Am Rand stehen die Koordinaten; `x` zählt nach rechts,
`y` nach oben. Zwischen zwei Räumen ist immer eine Spalte oder Zeile frei,
in der die Verbindung steht.

Wichtig: Die Zahlen am Rand sind nur Beschriftung zum Ablesen. Gezählt wird
von der Karte selbst: Die unterste Zeile ist immer `y = 0`, die Spalte ganz
links `x = 0`. Die Beschriftung muss dazu passen, sonst stimmen die
Koordinaten der Einträge nicht, und ein Raum bekommt keinen Text oder ein
Übergang findet sein Ziel nicht.

    #        ein Raum
    - |      Verbindung nach Osten/Westen und nach Norden/Süden
    / \\      schräge Verbindung
    u d      Verbindung nach oben und nach unten; im Spiel "hoch", "runter"
    T L      Übergang auf eine andere Karte, siehe unten

Zu jedem `#` gehört weiter unten ein Eintrag unter seiner Koordinate
`(x, y)` mit Name (`key`) und Beschreibung (`desc`). In `attrs` können
Einzelheiten stehen, die man mit `schau <wort>` ansieht:

    (1, 1): {
        "key": "…",
        "desc": "…",
        "attrs": [("details", {"fass": "…"})],
    },

Übergänge zwischen den Karten
-----------------------------

Ein `T` oder `L` ist kein Raum, sondern ein Sprung auf eine andere Karte.
Wohin, steht in den kleinen Klassen gleich unter dieser Erklärung, als
`(x, y, "name der karte")` des Zielraums. Wer einen Raum verschiebt, zu
dem ein Übergang führt, muss dort die Koordinate nachziehen. Jeder
Übergang braucht sein Gegenstück auf der anderen Karte, sonst führt er nur
in eine Richtung.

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

MISSING = "(Beschreibung fehlt.)"


def _finish(prototypes):
    """Hängt die Eltern-Prototypen von Nereid an die Räume und Ausgänge."""
    return prepare_prototypes(prototypes, ROOM_PARENT, EXIT_PARENT)


# -------------------------------------------------------------- Übergänge
# Jede Klasse ist ein Zeichen auf einer Karte und nennt den Raum, in dem
# man ankommt: (x, y, Karte).


class BaumbarToKeller(xymap_legend.TransitionMapNode):
    """Auf der Karte `baumbar`: die Kellertreppe hinunter."""

    symbol = "T"
    target_map_xyz = (0, 1, "baumbar_keller")


class KellerToBaumbar(xymap_legend.TransitionMapNode):
    """Auf der Karte `baumbar_keller`: die Kellertreppe hinauf."""

    symbol = "T"
    target_map_xyz = (0, 1, "baumbar")


class KellerToGaenge(xymap_legend.TransitionMapNode):
    """Auf der Karte `baumbar_keller`: durch das Loch hinunter."""

    symbol = "L"
    target_map_xyz = (0, 0, "baumbar_gaenge")


class GaengeToKeller(xymap_legend.TransitionMapNode):
    """Auf der Karte `baumbar_gaenge`: durch das Loch hinauf."""

    symbol = "L"
    target_map_xyz = (2, 1, "baumbar_keller")


# ---------------------------------------------------------------- Baumbar
# Bisher ein einziger Raum als Platzhalter, von dem die Kellertreppe abgeht.

BAUMBAR_MAP = r"""
 + 0

 1 #
   d
 0 T

 + 0
"""

BAUMBAR_PROTOTYPES = _finish(
    {
        (0, 1): {"key": "Baumbar", "desc": MISSING},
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
# Raum (0,1) liegt am Fuß der Kellertreppe, in Raum (2,1) ist das Loch.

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
        (0, 1): {"key": "Kellerraum 1", "desc": MISSING},
        (1, 1): {"key": "Kellerraum 2", "desc": MISSING},
        (2, 1): {"key": "Kellerraum 3", "desc": MISSING},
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
# Raum (0,0) liegt unter dem Loch, Raum (2,0) ist die Höhle am Ende.

GAENGE_MAP = r"""
 + 0 1 2

 1 L
   u
 0 #-#-#

 + 0 1 2
"""

GAENGE_PROTOTYPES = _finish(
    {
        (0, 0): {"key": "Gang 1", "desc": MISSING},
        (1, 0): {"key": "Gang 2", "desc": MISSING},
        (2, 0): {"key": "Höhle", "desc": MISSING},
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
