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

from typeclasses.gear import Armour, Clothing, Gear
from world import regeln

from .command import Command

_RUESTE_USAGE = (
    "Verwendung: rüste <Gegenstand> aus, rüste <Gegenstand> und <Gegenstand> aus,"
    " oder: rüste <Gegenstand> in <Platz> aus"
)
_AND = r"\s+und\s+|\s*,\s*"


def parse_rueste(args):
    """
    Zerlegt, was hinter `rüste` steht.

    Args:
        args (str): Etwa "das Schwert aus", "das Schwert und den Schild
            aus" oder "den Zweihänder in haupthand und nebenhand aus".

    Returns:
        tuple: Die Liste der Namen der Gegenstände und die Liste der
        genannten Plätze (leer, wenn keine genannt sind). Vor "in" trennt
        "und" Gegenstände, danach Plätze; Plätze lassen sich nur für einen
        einzelnen Gegenstand nennen. `None`, wenn die Eingabe nicht die
        Form des Befehls hat.

    """
    match = re.fullmatch(r"\s*(.+?)\s+aus\s*", args, re.IGNORECASE)
    if not match:
        return None
    items, slots = match.group(1), []
    if placed := re.fullmatch(r"(.+?)\s+in(\s+.*)?", items, re.IGNORECASE):
        items, places = placed.group(1), placed.group(2) or ""
        slots = [name.lower() for name in re.split(_AND, places.strip()) if name]
        if not slots:
            return None
    names = [name.strip() for name in re.split(_AND, items.strip(), flags=re.IGNORECASE) if name]
    if not names or (slots and len(names) > 1):
        return None
    return names, slots


class CmdRueste(Command):
    """
    Etwas aus deinem Besitz anlegen

    Verwendung:
      rüste <Gegenstand> aus
      rüste <Gegenstand> und <Gegenstand> aus
      rüste <Gegenstand> in <Platz> aus
      rüste <Gegenstand> in <Platz> und <Platz> aus

    Nimmt eine Waffe oder einen Schild in die Hand, legt ein Rüstungsteil
    an oder zieht ein Kleidungsstück an. Ohne Angabe eines Platzes kommt
    eine Waffe in die erste freie Hand; eine zweihändige braucht beide. Ein
    Rüstungsteil gehört an Kopf, Torso, Arme oder Beine. Kleidung und
    Schmuck trägst du zusätzlich: am Torso zwei Kleidungsstücke (etwa
    Kittel und Jacke), dazu zwei Ringe, zwei Bänder am Handgelenk und
    etwas um den Hals. Mehrere Stücke auf einmal
    trennst du mit "und" oder Komma. Deine Plätze zeigt "ausrüstung".

    Beispiele:
      rüste das Kurzschwert aus
      rüste das Kurzschwert und den Schild aus
      rüste den Schild in nebenhand aus
    """

    key = "rüste"
    aliases = ["rueste"]
    locks = "cmd:all()"
    help_category = "Ausrüstung"

    def func(self):
        """Sucht die Stücke im Besitz und legt sie der Reihe nach an."""
        parsed = parse_rueste(self.args)
        if not parsed:
            self.msg(_RUESTE_USAGE)
            return
        names, slots = parsed
        for name in names:
            self.equip(name, slots, several=len(names) > 1)

    def equip(self, name, slots, several=False):
        """
        Legt ein Stück an und meldet es.

        Args:
            name (str): Wie der Spieler das Stück genannt hat.
            slots (list): Die genannten Plätze; leer, wenn keine genannt
                sind.
            several (bool): Ob der Befehl mehrere Stücke nennt. Dann sagt
                eine Absage dazu, welches Stück gemeint ist.

        """
        caller = self.caller
        item = self.find(
            name,
            location=caller,
            nofound_string=f"Du trägst nichts bei dir, das '{name}' heißt.",
        )
        if not item:
            return
        if caller.slots_of(item):
            # von mehreren gleichen eines, das noch nicht angelegt ist
            same = caller.search(name, location=caller, quiet=True)
            free = [obj for obj in same if obj.key == item.key and not caller.slots_of(obj)]
            item = free[0] if free else item
        if not isinstance(item, Gear):
            name = named(item, caller)
            self.msg(f"{name[:1].upper()}{name[1:]} lässt sich nicht anlegen.")
            return
        if problem := caller.equip(item, slots):
            which = named(item, caller)
            self.msg(f"{which[:1].upper()}{which[1:]}: {problem}" if several else problem)
            return
        if item.slot_type == "hand":
            where = "in beide Hände" if item.slots_needed > 1 else "in die Hand"
            own = f"Du nimmst {named(item, caller, case='akk')} {where}."
            others = f"{{actor}} nimmt {named(item, caller, case='akk', definite=False)} {where}."
        elif isinstance(item, Clothing) and not item.is_jewellery:
            own = f"Du ziehst {named(item, caller, case='akk')} an."
            others = f"{{actor}} zieht {named(item, caller, case='akk', definite=False)} an."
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

    Steckt eine Waffe oder einen Schild weg, legt eine Rüstung oder
    Schmuck ab oder zieht ein Kleidungsstück aus. Das Stück bleibt in deinem Besitz.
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
        if isinstance(item, Clothing) and not item.is_jewellery:
            you, they = "ziehst {} aus", "zieht {} aus"
        elif item.slot_type == "hand":
            you, they = "steckst {} weg", "steckt {} weg"
        else:
            you, they = "legst {} ab", "legt {} ab"
        self.msg("Du " + you.format(named(item, caller, case="akk")) + ".")
        verb = they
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
    Ein Rüstungsteil schützt nur die Stelle, an der du es trägst; die Zahl
    dahinter ist der Schaden, den es von einem Treffer dort abzieht.
    Alles, was du bei dir hast, zeigt "besitz".
    """

    key = "ausrüstung"
    aliases = ["ausr"]
    locks = "cmd:all()"
    help_category = "Ausrüstung"

    def func(self):
        """Gibt die Plätze mit ihrem Inhalt aus."""
        caller = self.caller
        caller.ensure_slots()
        lines = ["|wDeine Ausrüstung:|n"]
        worn = False
        for name, slot in caller.db.slots.items():
            item = slot["item"]
            wear = regeln.WEAR_SLOTS.get(name)
            if wear and not item:
                # von Kleidung und Schmuck nur, was getragen wird
                continue
            worn = worn or bool(wear)
            what = named(item, caller, definite=False) if item else "nichts"
            if isinstance(item, Armour):
                what += f" (Rüstung {item.armour_points})"
            label = wear[1] if wear else name.capitalize()
            lines.append(f"  {label + ':':<25}{what}")
        if not worn:
            lines.append(f"  {'Kleidung und Schmuck:':<25}nichts")
        self.msg("\n".join(lines))


class AusruestungCmdSet(CmdSet):
    """Die Befehle rund um die Ausrüstung."""

    key = "Ausruestung"

    def at_cmdset_creation(self):
        """Füllt das Set mit den drei Befehlen."""
        self.add(CmdRueste)
        self.add(CmdEntferne)
        self.add(CmdAusruestung)
