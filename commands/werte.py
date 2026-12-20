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

    Zeigt in wenigen Zeilen, wie es um deine Figur steht: Stufe und
    Erfahrung, Trefferpunkte und Magiepunkte, was du in den Händen führst
    und am Körper trägst, wie hungrig und durstig du bist, welche
    Wirkungen gerade anhalten und wen du gerade angreifst. Ausführlicher
    sind "attribute", "fertigkeiten" und "ausrüstung".
    """

    key = "spielstand"
    aliases = ["sp"]
    locks = "cmd:all()"
    help_category = "Allgemein"

    def func(self):
        """Gibt die Übersicht aus."""
        caller = self.caller
        hp, mp = caller.traits.hp, caller.traits.mp

        def listed(*slot_types):
            items = [item for slot_type in slot_types for item in caller.equipped(slot_type)]
            names = numbered_names(items, caller, case="nom")
            return iter_to_str(names, endsep=" und") or "nichts"

        lines = [
            f"|w{caller.key}|n ({regeln.FOLKS[caller.db.folk].name}, Stufe {caller.level})",
            f"  Erfahrung: {caller.xp} von {regeln.xp_for_next(caller.level)}"
            f"   Wachstumspunkte: {caller.growth_points}",
            f"  Trefferpunkte: {hp.value} von {hp.max}   Magiepunkte: {mp.value} von {mp.max}",
            f"  In den Händen: {listed('hand')}",
            f"  Am Körper:     {listed(*regeln.ZONES)}",
            f"  Kleidung:      {listed(*regeln.CLOTHING_TYPES)}",
            f"  Schmuck:       {listed(*regeln.JEWELLERY_TYPES)}",
        ]
        if stages := caller.need_stages():
            lines.append(f"  Hunger: {stages['food']}   Durst: {stages['water']}")
            effects = [f"{name} (noch {minutes} Min)" for name, minutes in caller.effect_status()]
            lines.append(f"  Wirkungen: {iter_to_str(effects, endsep=' und') or 'keine'}")
        target = caller.db.combat_target
        if target and target.location == caller.location:
            lines.append(f"  Du greifst {named(target, caller, case='akk')} an.")
        self.msg("\n".join(lines))


class CmdSteigere(Command):
    """
    Eine Fertigkeit oder Charakteristik steigern

    Verwendung:
      steigere
      steigere <Fertigkeit oder Charakteristik>

    Gibt Wachstumspunkte aus, die du mit jeder neuen Stufe bekommst. Eine
    Fertigkeit steigt um 5 und kostet umso mehr, je höher sie schon ist;
    eine Charakteristik steigt um 1. Ohne Angabe siehst du, was du steigern
    kannst und was es kostet. Im Kampf geht das nicht.

    Beispiele:
      steigere nahkampf
      steigere kon
    """

    key = "steigere"
    locks = "cmd:all()"
    help_category = "Allgemein"

    def func(self):
        """Zeigt die Möglichkeiten oder steigert einen Wert."""
        caller = self.caller
        options = caller.growth_options()
        wanted = self.args.strip().lower()
        if not wanted:
            table = EvTable("", "|wjetzt|n", "|wdanach|n", "|wKosten|n", border=None)
            for name, value, new_value, cost in options.values():
                table.add_row(name, value, new_value, cost)
            for column in (1, 2, 3):
                table.reformat_column(column, align="r")
            self.msg(
                f"Du hast |w{caller.growth_points}|n Wachstumspunkte. Steigern kannst du:\n{table}"
            )
            return
        if caller.in_combat():
            self.msg("Mitten im Kampf kannst du nichts steigern.")
            return
        names = regeln.CHARACTERISTICS | {key: skill.name for key, skill in regeln.SKILLS.items()}
        if wanted in names:
            matches = [wanted]
        else:
            matches = [key for key, name in names.items() if name.lower().startswith(wanted)]
        if len(matches) != 1:
            self.msg(f"„{wanted}“ kenne ich nicht. Ohne Angabe zeigt |wsteigere|n, was geht.")
            return
        key = matches[0]
        if problem := caller.grow(key):
            self.msg(problem)
            return
        value = caller.traits.get(key).value
        self.msg(
            f"{names[key]} steigt auf {int(value)}. "
            f"Dir bleiben {caller.growth_points} Wachstumspunkte."
        )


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

    Darunter stehen deine Gilden und die Handwerke, die zu ihnen gehören.
    Ein Handwerk beginnt bei null und wächst nicht mit "steigere", sondern
    durch Gebrauch: Jeder Versuch bringt Erfahrung.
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
        guilds = self.caller.guilds()
        names = [regeln.GUILDS[guild]["name"] for guild in guilds]
        text = f"{table}\n\nGilden: {iter_to_str(names, endsep=' und') or 'keine'}"
        if keys := regeln.crafts_of(guilds):
            crafts = EvTable("|wHandwerk|n", "|wWert|n", "|wErfahrung|n", border=None)
            for key in keys:
                value, xp = self.caller.craft_state(key)
                crafts.add_row(
                    regeln.CRAFTS[key], f"{value} %", f"{xp} von {regeln.craft_cost(value)}"
                )
            crafts.reformat_column(1, align="r")
            text += f"\n\n{crafts}"
        self.msg(text)


class WerteCmdSet(CmdSet):
    """Die Befehle zum Ansehen der eigenen Werte."""

    key = "Werte"

    def at_cmdset_creation(self):
        """Füllt das Set mit den fünf Befehlen."""
        self.add(CmdSpielstand)
        self.add(CmdSteigere)
        self.add(CmdCharakteristiken)
        self.add(CmdAttribute)
        self.add(CmdFertigkeiten)
