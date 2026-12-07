from typing import TYPE_CHECKING

from evennia import CmdSet
from evennia.utils import evtable

from commands.command import Command

if TYPE_CHECKING:
    from typeclasses.characters import MuriasPC


class CmdChar(Command):
    """
    Deine Charakteristiken

    Verwendung:
        charakteristiken

    Zeigt deine Charakteristiken an.
    """

    key = "charakteristiken"
    aliases = ["char", "ch", "characteristics"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        labels = []
        values = []
        for key in caller.traits.all():
            trait = caller.traits.get(key)
            assert trait is not None
            if key.startswith("characteristic_"):
                short = key.removeprefix("characteristic_")
                label = "[" + short.upper() + "] " + trait.name
                labels.append(label)
                value = trait.value
                values.append(str(round(value)))
        table = evtable.EvTable(
            "Charakteristika", "Wert", table=[labels, values], border=None
        )
        caller.msg(table)


class CmdAttributes(Command):
    """
    Die Attribute

    Verwendung:
        attribute

    Zeigt deine Attribute an.
    """

    key = "attribute"
    aliases = ["attr", "at", "attributes"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        labels = []
        values = []
        for key in caller.traits.all():
            trait = caller.traits.get(key)
            assert trait is not None
            if key.startswith("attribute_"):
                short = key.removeprefix("attribute_").removesuffix("_rate")
                label = "[" + short.upper() + "] " + trait.name
                labels.append(label)
                value = trait.value
                if key.endswith("_rate"):
                    values.append(str(value))
                else:
                    values.append(str(round(value)))
        table = evtable.EvTable("Attribut", "Wert", table=[labels, values], border=None)
        caller.msg(table)


class CmdSkills(Command):
    """
    Deine Fertigkeiten

    Verwendung:
        fertigkeiten

    Zeigt deine Fertigkeiten an.
    """

    key = "fertigkeiten"
    aliases = ["fert", "fe", "skills"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        labels = []
        values = []
        for key in caller.traits.all():
            trait = caller.traits.get(key)
            assert trait is not None
            if key.startswith("skill_"):
                short = trait.trait_type.removeprefix("skill_")
                label = "[" + short.upper() + "] " + trait.name
                labels.append(label)
                value = trait.value
                values.append(str(round(value)) + " (" + trait.desc() + ")")
        table = evtable.EvTable(
            "Fertigkeit", "Wert", table=[labels, values], border=None
        )
        caller.msg(table)


class MuriasPCCmdSet(CmdSet):
    def at_cmdset_creation(self):
        self.add(CmdChar)
        self.add(CmdAttributes)
        self.add(CmdSkills)
