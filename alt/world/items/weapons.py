from evennia.contrib.rpg.dice import roll

from typeclasses.objects import Gear
from world.character.skills.types import SkillTypes
from world.character.slot_types import SlotType


class Weapon(Gear):
    """
    This is the basic weapon class.
    """
    def at_object_creation(self, **kwargs):
        super().at_object_creation(**kwargs)
        self.db.damage_dice = 1
        self.db.damage_dicetype = 6
        self.db.damage_modifier = None
        self.db.skill_type = SkillTypes.SKILL_COMBAT_CLOSE
        self.db.slot_requirements = {
            SlotType.HUMAN_WEAPON: 1
        }
        self.db.encumbrance = 1

    def roll_damage(self):
        return roll(self.db.damage_dice, self.db.damage_dicetype, modifier=self.db.damage_modifier)

class Fist(Weapon):
    """
    This represents one fist of a Human Character
    """
    def at_object_creation(self, **_):
        super().at_object_creation(**_)
        self.db.damage_dicetype = 4
        self.db.skill_type = SkillTypes.SKILL_COMBAT_UNARMED
        self.db.slot_requirements = {
            SlotType.HUMAN_WEAPON: 1
        }
        self.db.encumbrance = 0


class Longsword(Weapon):
    """"""
    def at_object_creation(self, **_):
        super().at_object_creation(**_)
        self.db.damage_dicetype = 8
        self.db.skill_type = SkillTypes.SKILL_COMBAT_CLOSE
        self.db.slot_requirements = {
            SlotType.HUMAN_WEAPON: 1
        }
        self.db.encumbrance = 2

class Greatsword(Weapon):
    """"""
    def at_object_creation(self, **_):
        super().at_object_creation(**_)
        self.db.damage_dice = 2
        self.db.damage_dicetype = 8
        self.db.slot_requirements = {
            SlotType.HUMAN_WEAPON: 2
        }
        self.db.encumbrance = 4

class RatBite(Weapon):
    """
    A natural mob attack.
    """
    def at_object_creation(self, **_):
        super().at_object_creation(**_)
        self.damage_dicetype = 4
        self.db.skill_type = SkillTypes.SKILL_COMBAT_UNARMED
        self.db.slot_requirements = {
            SlotType.NATURAL_WEAPON: 1
        }
        self.db.encumbrance = 0
