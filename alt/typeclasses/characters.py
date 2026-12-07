"""
Characters

Characters are (by default) Objects setup to be puppeted by Accounts.
They are what you "see" in game. The Character class in this module
is setup to be the "default" character type created by the default
creation commands.

"""

from typing import Union, cast
from enum import Enum, StrEnum

from evennia.comms.comms import DefaultChannel
from evennia.contrib.rpg.dice import roll
from evennia.contrib.rpg.traits import TraitHandler
from evennia.objects.objects import DefaultCharacter
from evennia.utils import lazy_property

from world.character.commands import MuriasPCCmdSet
from world.combat.commands import CombatCmdSet
from world.items.weapons import Weapon
from world.character.slot_types import SlotType

from .objects import Gear, Object, ObjectParent




class Character(ObjectParent, DefaultCharacter):
    """
    The Character just re-implements some of the Object's methods and hooks
    to represent a Character entity in-game.

    See mygame/typeclasses/objects.py for a list of
    properties and methods available on all Object child classes like this.
    """

    def at_object_creation(self, **kwargs):
        super().at_object_creation(**kwargs)

    def at_say(
        self,
        message,
        msg_self=None,
        msg_location=None,
        receivers=None,
        msg_receivers=None,
        **kwargs,
    ):
        msg_self = 'Du sagst: "{speech}"'
        msg_location = '{object} sagt: "{speech}"'
        msg_receivers = '{object} flüstert: "{speech}"'
        super().at_say(
            message,
            msg_self=msg_self,
            msg_location=msg_location,
            receivers=receivers,
            msg_receivers=msg_receivers,
            **kwargs,
        )

class LivingMixin(DefaultCharacter):
    @lazy_property
    def traits(self):
        # this adds the handler as .traits
        return TraitHandler(self)

    def at_object_creation(self, **_):
        super().at_object_creation(**_)

        # characteristics
        self.traits.add("characteristic_str", "Stärke", trait_type="static", base=8)
        self.traits.add(
            "characteristic_con", "Konstitution", trait_type="static", base=8
        )
        self.traits.add(
            "characteristic_dex", "Gewandtheit", trait_type="static", base=8
        )
        self.traits.add("characteristic_siz", "Statur", trait_type="static", base=8)
        self.traits.add(
            "characteristic_int", "Intelligenz", trait_type="static", base=8
        )
        self.traits.add(
            "characteristic_pow", "Seelenkraft", trait_type="static", base=8
        )
        self.traits.add("characteristic_cha", "Charisma", trait_type="static", base=8)

        # attributes
        self.traits.add(
            "attribute_hp", "Trefferpunkte", trait_type="attribute_hp", min=0
        )
        self.traits.add(
            "attribute_hp_regen_rate",
            "Trefferpunkte Regeneration",
            trait_type="static",
            base=(0.1),
        )
        self.traits.add("attribute_mp", "Magiepunkte", trait_type="attribute_mp", min=0)
        self.traits.add(
            "attribute_mp_regen_rate",
            "Magiepunkte Regeneration",
            trait_type="static",
            base=(0.1),
        )

        # resistance skills
        self.traits.add(
            "skill_resistance_dodge",
            "Ausweichen",
            trait_type="skill_resistance_dodge"
        )
        self.traits.add(
            "skill_resistance_persistence",
            "Seelenstärke",
            trait_type="skill_resistance_persistence",
        )
        self.traits.add(
            "skill_resistance_resilience",
            "Zähigkeit",
            trait_type="skill_resistance_resilience",
        )

        # combat skills
        self.traits.add(
            "skill_combat_unarmed",
            "Waffenloser Kampf",
            trait_type="skill_combat_unarmed",
        )
        self.traits.add(
            "skill_combat_close", "Nahkampf", trait_type="skill_combat_close"
        )
        self.traits.add(
            "skill_combat_ranged", "Fernkampf", trait_type="skill_combat_ranged"
        )

        # magic skills
        self.traits.add(
            "skill_magic_personal",
            "Persönliche Magie",
            trait_type="skill_magic_personal",
        )

    def get_combat_skill(self):
        return self.traits.skill_combat_unarmed

    def roll_damage_modifier(self):
        """
        Rolls the damage modifier based on str und siz
        """
        s = self.traits.get("characteristic_str")
        z = self.traits.get("characteristic_siz")
        assert s is not None and z is not None, (
            "STR oder SIZ fehlt auf diesem Character."
        )
        total = s.value + z.value

        if total <= 10:
            return roll(1, 6, return_tuple=False)
        if total <= 15:
            return roll(1, 4, return_tuple=False)
        if total <= 25:
            return 0
        if total <= 30:
            return roll(1, 4, return_tuple=False)
        if total <= 45:
            return roll(1, 6, return_tuple=False)
        if total <= 60:
            return roll(2, 6, return_tuple=False)
        if total <= 75:
            return roll(3, 6, return_tuple=False)
        if total <= 90:
            return roll(4, 6, return_tuple=False)

        # > 90: je +15 ⇒ +1D6 mehr  (91–105 → 5d6, 106–120 → 6d6, …)
        nd = 5 + (total - 91) // 15
        return cast(int, roll(nd, 6, return_tuple=False))

    def test_skill(self, skill_key):
        if skill_key in self.traits.all() and skill_key.startswith("skill_"):
            skill = self.traits.get(skill_key)
            assert skill is not None
            skill_roll = roll(1, dicetype=100, return_tuple=False)
            if skill_roll <= skill.current:
                return True
            else:
                return False
        else:
            return "Diese Fertigkeit besitzt du nicht."


class EquipmentMixin(DefaultCharacter):
    """
    """

    def at_object_creation(self, **_):
        super().at_object_creation(**_)
        self.db.slots = {}

    # Slot management
    def add_slot(self, slot_name: str, slot_type: SlotType):
        slot_key = slot_name.lower()
        if slot_key in self.db.slots:
            raise ValueError(f"Slot '{slot_name}' existiert bereits.")
        self.db.slots[slot_key] = {
            "slot_type": slot_type,
            "item": None,
        }

    def remove_slot(self, slot_name: str):
        slot_key = slot_name.lower()
        if slot_key in self.db.slots:
            del self.db.slots[slot_key]

    # Equipment logic
    def equip(self, slot_name: str, item: Gear):
        slot_key = slot_name.lower()
        if slot_key not in self.db.slots:
            raise ValueError(f"Slot '{slot_name}' existiert nicht.")
        self._validate_equip(slot_key, item)
        self.db.slots[slot_key]["item"] = item

    def unequip(self, slot_name: str):
        slot_key = slot_name.lower()
        if slot_key not in self.db.slots:
            raise ValueError(f"Slot '{slot_name}' existiert nicht.")
        slot = self.db.slots[slot_key]
        old_item = slot["item"]
        self.db.slots[slot_key]["item"] = None
        return old_item

    # Abfragen

    def is_empty(self, slot_name: str):
        slot_key = slot_name.lower()
        return self.db.slots[slot_key]["item"] is None

    def get_slot(self, slot_name: str):
        slot_key = slot_name.lower()
        return self.db.slots[slot_key]

    def all_slots(self):
        return self.db.slots

    def equipped_items(self):
        seen = set()
        result = []
        for slot in self.db.slots.values():
            item = slot["item"]
            if item is not None and item not in seen:
                seen.add(item)
                result.append(item)
        return result

    def get_slot_count_by_type(self, slot_type: SlotType):
        return sum(1 for slot in self.db.slots.values() if slot["slot_type"] == slot_type)

    def get_free_slot_count_by_type(self, slot_type: SlotType):
        return sum(1 for slot in self.db.slots.values() if slot["slot_type"] == slot_type and slot["item"] is None)

    def check_slot_requirements(self, slot_requirements: dict):
        errors = []
        for slot_type, req_count in slot_requirements.items():
            assert isinstance(slot_type, SlotType)
            if self.get_slot_count_by_type(slot_type) < req_count:
                errors.append(self.get_slot_count_by_type(slot_type))
                errors.append(req_count)
                errors.append(slot_requirements)
                errors.append(f"Du hast nicht genügend Slots vom Typ [{slot_type.value}] zur Verfügung.")
            elif self.get_free_slot_count_by_type(slot_type) < req_count:
                errors.append(f"Du hast nicht genügend freie Slots vom Typ [{slot_type.value}] zur Verfügung.")
        return errors

    # Validation
    def _validate_equip(self, slot_name: str, item: Gear):
        slot_key = slot_name.lower()
        slot = self.db.slots[slot_key]
        slot_type = slot["slot_type"]

        slot_requirements = item.db.slot_requirements or {}

        if slot_type not in slot_requirements:
            raise ValueError(
                f"'{item.key}' kann nicht in Slot '{slot_name}' "
                f"[{slot_type.value}] ausgerüstet werden."
            )

class MuriasCharacter(LivingMixin, EquipmentMixin, Character):
    """"""

    def at_object_creation(self, **_):
        super().at_object_creation(**_)

        # cmd sets
        #self.cmdset.add(MuriasCharacterCmdSet, persistent=True)
        self.cmdset.add(CombatCmdSet, persistent=True)

class MuriasHuman(MuriasCharacter):
    """"""

    def at_object_creation(self, **_):
        super().at_object_creation(**_)

        # Slots
        self.add_slot("Haupthand", SlotType.HUMAN_WEAPON)
        self.add_slot("Nebenhand", SlotType.HUMAN_WEAPON)


class MuriasPC(MuriasHuman):
    """"""

    def at_object_creation(self, **_):
        super().at_object_creation(**_)


class MuriasNPC(MuriasHuman):
    """"""

    def at_object_creation(self, **_):
        super().at_object_creation(**_)


class MuriasMob(MuriasCharacter):
    """"""

    def at_object_creation(self, **_):
        super().at_object_creation(**_)
