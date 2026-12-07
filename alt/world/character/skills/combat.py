from evennia.contrib.rpg.traits import CounterTrait, TraitException

from .levels import SKILL_LEVELS
from .types import SkillTypes


#########################################################
#                  Combat Skills
#########################################################
class UnarmedCombatSkill(CounterTrait):
    """
    Unarmed Combat = DEX + STR (als Basis), mit 0..100-Grenzen.
    current startet bei base; value = current + mod.
    """
    trait_type = SkillTypes.SKILL_COMBAT_UNARMED.value
    default_keys = CounterTrait.default_keys | {
        "min": 0,
        "max": 100,
        # optional: Stufenbeschreibung
        "descs": SKILL_LEVELS,
    }

    @property
    def base(self) -> int:
        dex = self.get_trait("characteristic_dex")
        str = self.get_trait("characteristic_str")
        return (dex.value if dex else 0) + (str.value if str else 0)

    @base.setter
    def base(self, value):
        # bewusst NICHT setzbar - Grundlage ist immer DEX+10
        raise TraitException("UnarmedCombat.base ist abgeleitet (DEX+STR) und nicht setzbar.")


class CloseCombatSkill(CounterTrait):
    """
    Close Combat = DEX + STR (als Basis), mit 0..100-Grenzen.
    current startet bei base; value = current + mod.
    """
    trait_type = SkillTypes.SKILL_COMBAT_CLOSE.value
    default_keys = CounterTrait.default_keys | {
        "min": 0,
        "max": 100,
        # optional: Stufenbeschreibung
        "descs": SKILL_LEVELS,
    }

    @property
    def base(self) -> int:
        dex = self.get_trait("characteristic_dex")
        str = self.get_trait("characteristic_str")
        return (dex.value if dex else 0) + (str.value if str else 0)

    @base.setter
    def base(self, value):
        # bewusst NICHT setzbar - Grundlage ist immer DEX+10
        raise TraitException("CloseCombat.base ist abgeleitet (DEX+STR) und nicht setzbar.")

class RangedCombatSkill(CounterTrait):
    """
    Ranged Combat = DEX + INT (als Basis), mit 0..100-Grenzen.
    current startet bei base; value = current + mod.
    """
    trait_type = SkillTypes.SKILL_COMBAT_RANGED.value
    default_keys = CounterTrait.default_keys | {
        "min": 0,
        "max": 100,
        # optional: Stufenbeschreibung
        "descs": SKILL_LEVELS,
    }

    @property
    def base(self) -> int:
        dex = self.get_trait("characteristic_dex")
        int = self.get_trait("characteristic_int")
        return (dex.value if dex else 0) + (int.value if str else 0)

    @base.setter
    def base(self, value):
        # bewusst NICHT setzbar - Grundlage ist immer DEX+10
        raise TraitException("RangedCombat.base ist abgeleitet (DEX+INT) und nicht setzbar.")
