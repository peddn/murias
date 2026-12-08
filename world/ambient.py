"""
Zufällige Raummeldungen: Gegner tun ab und zu etwas, das man liest, ohne
dass es eine Wirkung hat ("Der Rattensoldat kratzt sich hinter dem Ohr.").

Die Sätze stehen je Gegnerart in `world/gegnertexte.py`. Ein einziges Skript
für die ganze Welt (`Ambient`, eingerichtet über `GLOBAL_SCRIPTS` in den
Einstellungen) sieht in festen Abständen nach, in welchen Räumen gerade
Spieler stehen, und lässt dort mit einer gewissen Wahrscheinlichkeit einen
Gegner, der nicht kämpft, einen seiner Sätze zeigen. Räume ohne Spieler
kosten nichts.

"""

import random

from evennia import SESSION_HANDLER
from evennia.contrib.base_systems.german.german import named

from typeclasses.scripts import Script

# Alle so viele Sekunden wird nachgesehen, und mit dieser Wahrscheinlichkeit
# erscheint dann in einem Raum mit Spielern eine Meldung. Zusammen etwa eine
# Meldung je Minute und Raum.
AMBIENT_TICK = 20
AMBIENT_CHANCE = 1 / 3

# Platzhalter in den Sätzen: Name zu Fall und Großschreibung am Anfang.
_FORMS = {
    "Wer": ("nom", True),
    "wer": ("nom", False),
    "wen": ("akk", False),
    "wem": ("dat", False),
    "wessen": ("gen", False),
}


def render(sentence, mob):
    """
    Setzt den Gegner in einen Satz ein.

    Args:
        sentence (str): Der Satz mit Platzhaltern, etwa "{Wer} regt sich."
        mob (Object): Der Gegner.

    Returns:
        str: Der fertige Satz, etwa "Die Riesenratte regt sich." Ein Satz
        mit einem unbekannten Platzhalter kommt unverändert zurück.

    """
    forms = {}
    for placeholder, (case, capital) in _FORMS.items():
        text = named(mob, None, case=case)
        forms[placeholder] = text[:1].upper() + text[1:] if capital else text
    try:
        return sentence.format(**forms)
    except (KeyError, IndexError, ValueError):
        return sentence


def rooms_with_players():
    """
    Nennt die Räume, in denen gerade jemand spielt.

    Returns:
        list: Die Räume, jeder einmal.

    """
    rooms = []
    for session in SESSION_HANDLER.get_sessions():
        puppet = session.get_puppet()
        room = puppet.location if puppet else None
        if room and room not in rooms:
            rooms.append(room)
    return rooms


def candidates(room):
    """
    Nennt, wer in einem Raum etwas zeigen könnte: Gegner mit Sätzen, die
    gerade nicht kämpfen.

    Args:
        room (Object): Der Raum.

    Returns:
        list: Die Gegner.

    """
    return [
        obj
        for obj in room.contents
        if getattr(obj, "is_mob", False) and obj.texts().get("ambient") and not obj.in_combat()
    ]


def tick(chance=AMBIENT_CHANCE):
    """
    Sieht einmal nach und lässt in jedem Raum mit Spielern mit der gegebenen
    Wahrscheinlichkeit einen Gegner einen seiner Sätze zeigen.

    Args:
        chance (float, optional): Die Wahrscheinlichkeit je Raum, 0 bis 1.

    Returns:
        list: Die gezeigten Sätze.

    """
    shown = []
    for room in rooms_with_players():
        mobs = candidates(room)
        if mobs and random.random() < chance:
            mob = random.choice(mobs)
            text = render(random.choice(mob.texts()["ambient"]), mob)
            room.msg_contents(text)
            shown.append(text)
    return shown


class Ambient(Script):
    """Der Takt der Raummeldungen für die ganze Welt."""

    def at_script_creation(self):
        """Stellt Namen und Takt ein."""
        self.key = "ambient"
        self.desc = "Zufällige Raummeldungen der Gegner"
        self.interval = AMBIENT_TICK
        self.persistent = True

    def at_repeat(self, **kwargs):
        """Sieht einmal nach."""
        tick()
