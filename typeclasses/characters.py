"""
Characters

Characters are (by default) Objects setup to be puppeted by Accounts.
They are what you "see" in game. The Character class in this module
is setup to be the "default" character type created by the default
creation commands.

"""

from evennia.contrib.rpg.dice import roll
from evennia.contrib.rpg.traits import TraitHandler
from evennia.objects.objects import DefaultCharacter
from evennia.utils import lazy_property

from world import regeln

from .objects import ObjectParent


class Character(ObjectParent, DefaultCharacter):
    """
    Eine Figur mit Werten: Charakteristiken, Trefferpunkte, Magiepunkte und
    Fertigkeiten. Die Werte liegen in `self.traits` (Evennias Contrib
    `rpg/traits`), gerechnet wird in `world/regeln.py`; die abgeleiteten
    Arten von Werten stehen in `world/traits.py`.

    Jede Figur entsteht als Mensch mit den Startwerten; das Menü
    `world/chargen.py` ändert Volk und Werte danach.

    See mygame/typeclasses/objects.py for a list of
    properties and methods available on all Object child classes like this.

    """

    @lazy_property
    def traits(self):
        """Der Zugang zu den Werten, etwa `self.traits.str.value`."""
        return TraitHandler(self)

    def at_object_creation(self):
        """Legt beim Erschaffen der Figur alle Werte an."""
        super().at_object_creation()
        self.db.folk = regeln.DEFAULT_FOLK
        start = regeln.FOLKS[regeln.DEFAULT_FOLK].start
        for key, name in regeln.CHARACTERISTICS.items():
            self.traits.add(key, name, trait_type="static", base=start[key], mult=1)
        self.traits.add("hp", "Trefferpunkte", trait_type="hp")
        self.traits.add("mp", "Magiepunkte", trait_type="mp")
        for key, skill in regeln.SKILLS.items():
            self.traits.add(key, skill.name, trait_type="skill", skill=key)

    @property
    def characteristics(self):
        """
        Die Charakteristiken als Wörterbuch.

        Returns:
            dict: Kürzel zu Wert, etwa `{"str": 12, …}`.

        """
        return {key: int(self.traits.get(key).value) for key in regeln.CHARACTERISTICS}

    @property
    def damage_modifier(self):
        """
        Der Schadensbonus aus Stärke und Statur.

        Returns:
            tuple: Anzahl und Seitenzahl der Würfel, siehe
            `regeln.damage_modifier`.

        """
        values = self.characteristics
        return regeln.damage_modifier(values["str"], values["siz"])

    def skill_test(self, key, modifier=0):
        """
        Würfelt eine Probe auf eine Fertigkeit.

        Args:
            key (str): Der Schlüssel der Fertigkeit, etwa "dodge".
            modifier (int, optional): Zu- oder Abschlag für die Umstände.

        Returns:
            str: Der Ausgang, eine der Konstanten `regeln.CRITICAL`,
            `regeln.SUCCESS`, `regeln.FAILURE`, `regeln.FUMBLE`.

        """
        return regeln.skill_test(self.traits.get(key).value, roll(1, 100), modifier)
