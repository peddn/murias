"""
Befehle für die Ausrüstung einer Figur: anlegen, ablegen, ansehen. Die
Plätze an der Figur verwaltet `typeclasses/characters.py`, was erlaubt ist,
entscheidet `world/regeln.py`.

`rüste <ding> aus` ist die eine Ausnahme von der Regel, dass Befehle kein
nachgestelltes Wort haben (Entscheidung des Besitzers, 07.12.2026).

"""

import re

from evennia import CmdSet
from evennia.contrib.base_systems.german.german import named

from typeclasses.gear import Gear

from .command import Command

_RUESTE_USAGE = "Verwendung: rüste <Gegenstand> aus, oder: rüste <Gegenstand> in <Platz> aus"


def parse_rueste(args):
    """
    Zerlegt, was hinter `rüste` steht.

    Args:
        args (str): Etwa "das Schwert aus" oder "den Zweihänder in
            haupthand und nebenhand aus".

    Returns:
        tuple: Der Name des Gegenstands und die Liste der genannten Plätze
        (leer, wenn keine genannt sind). `None`, wenn die Eingabe nicht
        die Form des Befehls hat.

    """
    match = re.fullmatch(r"\s*(.+?)\s+aus\s*", args, re.IGNORECASE)
    if not match:
        return None
    item, slots = match.group(1), []
    if placed := re.fullmatch(r"(.+?)\s+in(\s+.*)?", item, re.IGNORECASE):
        item, places = placed.group(1), placed.group(2) or ""
        slots = [name.lower() for name in re.split(r"\s+und\s+|\s*,\s*", places.strip()) if name]
        if not slots:
            return None
    return item.strip(), slots


class CmdRueste(Command):
    """
    Etwas aus deinem Besitz anlegen

    Verwendung:
      rüste <Gegenstand> aus
      rüste <Gegenstand> in <Platz> aus
      rüste <Gegenstand> in <Platz> und <Platz> aus

    Nimmt eine Waffe oder einen Schild in die Hand oder legt eine Rüstung
    an. Ohne Angabe eines Platzes kommt das Stück in die erste freie Hand;
    eine zweihändige Waffe braucht beide. Deine Plätze zeigt "ausrüstung".

    Beispiele:
      rüste das Kurzschwert aus
      rüste den Schild in nebenhand aus
    """

    key = "rüste"
    aliases = ["rueste"]
    locks = "cmd:all()"
    help_category = "Ausrüstung"

    def func(self):
        """Sucht das Stück im Besitz und legt es an."""
        caller = self.caller
        parsed = parse_rueste(self.args)
        if not parsed:
            self.msg(_RUESTE_USAGE)
            return
        name, slots = parsed
        item = caller.search(
            name,
            location=caller,
            nofound_string=f"Du trägst nichts bei dir, das '{name}' heißt.",
        )
        if not item:
            return
        if not isinstance(item, Gear):
            name = named(item, caller)
            self.msg(f"{name[:1].upper()}{name[1:]} lässt sich nicht anlegen.")
            return
        if problem := caller.equip(item, slots):
            self.msg(problem)
            return
        if item.slot_type == "hand":
            where = "in beide Hände" if item.slots_needed > 1 else "in die Hand"
            own = f"Du nimmst {named(item, caller, case='akk')} {where}."
            others = f"{{actor}} nimmt {named(item, caller, case='akk', definite=False)} {where}."
        else:
            own = f"Du legst {named(item, caller, case='akk')} an."
            others = f"{{actor}} legt {named(item, caller, case='akk', definite=False)} an."
        self.msg(own)
        caller.location.msg_contents(others, exclude=caller, mapping={"actor": caller})


class CmdEntferne(Command):
    """
    Etwas Angelegtes ablegen

    Verwendung:
      entferne <Gegenstand>

    Steckt eine Waffe oder einen Schild weg oder legt eine Rüstung ab. Das
    Stück bleibt in deinem Besitz.
    """

    key = "entferne"
    locks = "cmd:all()"
    help_category = "Ausrüstung"

    def func(self):
        """Sucht das Stück unter dem Angelegten und legt es ab."""
        caller = self.caller
        name = self.args.strip()
        if not name:
            self.msg("Was willst du ablegen?")
            return
        item = caller.search(
            name,
            candidates=caller.equipped(),
            nofound_string=f"Du hast nichts angelegt, das '{name}' heißt.",
        )
        if not item:
            return
        caller.unequip(item)
        verb = "steckst {} weg" if item.slot_type == "hand" else "legst {} ab"
        self.msg("Du " + verb.format(named(item, caller, case="akk")) + ".")
        verb = "steckt {} weg" if item.slot_type == "hand" else "legt {} ab"
        caller.location.msg_contents(
            "{actor} " + verb.format(named(item, caller, case="akk", definite=False)) + ".",
            exclude=caller,
            mapping={"actor": caller},
        )


class CmdAusruestung(Command):
    """
    Ansehen, was du angelegt hast

    Verwendung:
      ausrüstung

    Zeigt deine Plätze für Ausrüstung und was du dort führst oder trägst.
    Alles, was du bei dir hast, zeigt "besitz".
    """

    key = "ausrüstung"
    aliases = ["ausr"]
    locks = "cmd:all()"
    help_category = "Ausrüstung"

    def func(self):
        """Gibt die Plätze mit ihrem Inhalt aus."""
        caller = self.caller
        lines = ["|wDeine Ausrüstung:|n"]
        for name, slot in caller.db.slots.items():
            item = slot["item"]
            what = named(item, caller, definite=False) if item else "nichts"
            lines.append(f"  {name.capitalize() + ':':<11}{what}")
        self.msg("\n".join(lines))


class AusruestungCmdSet(CmdSet):
    """Die Befehle rund um die Ausrüstung."""

    key = "Ausruestung"

    def at_cmdset_creation(self):
        """Füllt das Set mit den drei Befehlen."""
        self.add(CmdRueste)
        self.add(CmdEntferne)
        self.add(CmdAusruestung)
