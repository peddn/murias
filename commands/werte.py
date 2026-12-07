"""
Befehle, mit denen ein Spieler die Werte seiner Figur ansieht: der
Spielstand auf einen Blick, Charakteristiken, Attribute und Fertigkeiten. Die Werte selbst liegen an
der Figur (`typeclasses/characters.py`), die Regeln in `world/regeln.py`.

"""

from evennia import CmdSet
from evennia.contrib.base_systems.german.german import named, numbered_names
from evennia.utils.evtable import EvTable
from evennia.utils.utils import iter_to_str

from world import regeln

from .command import Command


class CmdSpielstand(Command):
    """
    Den Stand deiner Figur auf einen Blick ansehen

    Verwendung:
      spielstand

    Zeigt in wenigen Zeilen, wie es um deine Figur steht: Trefferpunkte
    und Magiepunkte, was du in den Händen führst und am Körper trägst und
    wen du gerade angreifst. Ausführlicher sind "attribute",
    "fertigkeiten" und "ausrüstung".
    """

    key = "spielstand"
    aliases = ["sp"]
    locks = "cmd:all()"
    help_category = "Allgemein"

    def func(self):
        """Gibt die Übersicht aus."""
        caller = self.caller
        hp, mp = caller.traits.hp, caller.traits.mp

        def listed(slot_type):
            names = numbered_names(caller.equipped(slot_type), caller, case="nom")
            return iter_to_str(names, endsep=" und") or "nichts"

        lines = [
            f"|w{caller.key}|n ({regeln.FOLKS[caller.db.folk].name})",
            f"  Trefferpunkte: {hp.value} von {hp.max}   Magiepunkte: {mp.value} von {mp.max}",
            f"  In den Händen: {listed('hand')}",
            f"  Am Körper:     {listed('body')}",
        ]
        target = caller.db.combat_target
        if target and target.location == caller.location:
            lines.append(f"  Du greifst {named(target, caller, case='akk')} an.")
        self.msg("\n".join(lines))


class CmdCharakteristiken(Command):
    """
    Die Charakteristiken deiner Figur ansehen

    Verwendung:
      charakteristiken

    Zeigt die sieben Grundwerte deiner Figur: Stärke, Konstitution,
    Gewandtheit, Statur, Intelligenz, Seelenkraft und Charisma. Aus ihnen
    ergeben sich deine Attribute und die Grundwerte deiner Fertigkeiten.
    """

    key = "charakteristiken"
    aliases = ["char"]
    locks = "cmd:all()"
    help_category = "Allgemein"

    def func(self):
        """Gibt die Tabelle der Charakteristiken aus."""
        values = self.caller.characteristics
        table = EvTable("|wCharakteristik|n", "", "|wWert|n", border=None)
        for key, name in regeln.CHARACTERISTICS.items():
            table.add_row(name, key.upper(), values[key])
        table.reformat_column(2, align="r")
        self.msg(str(table))


class CmdAttribute(Command):
    """
    Die Attribute deiner Figur ansehen

    Verwendung:
      attribute

    Zeigt, was sich aus deinen Charakteristiken ergibt: Trefferpunkte (wie
    viel Schaden du aushältst), Magiepunkte (dein Vorrat für Zauber) und den
    Schadensbonus, der im Nahkampf zum Schaden deiner Waffe gewürfelt wird.
    """

    key = "attribute"
    aliases = ["attr"]
    locks = "cmd:all()"
    help_category = "Allgemein"

    def func(self):
        """Gibt die Tabelle der Attribute aus."""
        traits = self.caller.traits
        table = EvTable("|wAttribut|n", "|wWert|n", border=None)
        for trait in (traits.hp, traits.mp):
            table.add_row(trait.name, f"{trait.value} von {trait.max}")
        table.add_row("Schadensbonus", regeln.dice_text(self.caller.damage_modifier))
        self.msg(str(table))


class CmdFertigkeiten(Command):
    """
    Die Fertigkeiten deiner Figur ansehen

    Verwendung:
      fertigkeiten

    Zeigt deine Fertigkeiten mit ihrem Wert in Prozent und der Stufe, der
    er entspricht: Anfänger (bis 25), Lehrling (bis 50), Veteran (bis 75),
    Experte (bis 99), Meister (100). Eine Probe gelingt, wenn ein Wurf mit
    dem W100 höchstens so hoch ist wie der Wert.
    """

    key = "fertigkeiten"
    aliases = ["fert"]
    locks = "cmd:all()"
    help_category = "Allgemein"

    def func(self):
        """Gibt die Tabelle der Fertigkeiten aus."""
        table = EvTable("|wFertigkeit|n", "|wWert|n", "|wStufe|n", border=None)
        for key in regeln.SKILLS:
            trait = self.caller.traits.get(key)
            table.add_row(trait.name, f"{trait.value} %", trait.level)
        table.reformat_column(1, align="r")
        self.msg(str(table))


class WerteCmdSet(CmdSet):
    """Die Befehle zum Ansehen der eigenen Werte."""

    key = "Werte"

    def at_cmdset_creation(self):
        """Füllt das Set mit den vier Befehlen."""
        self.add(CmdSpielstand)
        self.add(CmdCharakteristiken)
        self.add(CmdAttribute)
        self.add(CmdFertigkeiten)
