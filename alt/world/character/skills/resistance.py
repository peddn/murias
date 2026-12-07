from evennia.contrib.rpg.traits import CounterTrait, TraitException
from world.character.skills.types import SkillTypes

from .levels import SKILL_LEVELS

#########################################################
#                  Resistance Skills
#########################################################
class DodgeSkill(CounterTrait):
    """
    Dodge = DEX + 10 (als Basis), mit 0..100-Grenzen.
    current startet bei base; value = current + mod.
    """
    trait_type = SkillTypes.SKILL_RESISTANCE_DODGE.value
    default_keys = CounterTrait.default_keys | {
        "min": 0,
        "max": 100,
        # optional: Stufenbeschreibung
        "descs": SKILL_LEVELS,
    }

    @property
    def base(self) -> int:
        dex = self.get_trait("characteristic_dex")
        return (dex.value if dex else 0) + 10

    @base.setter
    def base(self, value):
        # bewusst NICHT setzbar - Grundlage ist immer DEX+10
        raise TraitException("Dodge.base ist abgeleitet (DEX+10) und nicht setzbar.")


class PersistenceSkill(CounterTrait):
    """
    Persistence = POW + 10 (als Basis), mit 0..100-Grenzen.
    current startet bei base; value = current + mod.
    """
    trait_type = SkillTypes.SKILL_RESISTANCE_PERSISTENCE.value
    default_keys = CounterTrait.default_keys | {
        "min": 0,
        "max": 100,
        # optional: Stufenbeschreibung
        "descs": SKILL_LEVELS,
    }

    @property
    def base(self) -> int:
        pow = self.get_trait("characteristic_pow")
        return (pow.value if pow else 0) + 10

    @base.setter
    def base(self, value):
        # bewusst NICHT setzbar - Grundlage ist immer DEX+10
        raise TraitException("Persistence.base ist abgeleitet (POW+10) und nicht setzbar.")


class ResilienceSkill(CounterTrait):
    """
    Resilience = CON + POW (als Basis), mit 0..100-Grenzen.
    current startet bei base; value = current + mod.
    """
    trait_type = SkillTypes.SKILL_RESISTANCE_RESILIENCE.value
    default_keys = CounterTrait.default_keys | {
        "min": 0,
        "max": 100,
        # optional: Stufenbeschreibung
        "descs": SKILL_LEVELS,
    }

    @property
    def base(self) -> int:
        con = self.get_trait("characteristic_con")
        pow = self.get_trait("characteristic_pow")
        return (con.value if con else 0) + (pow.value if pow else 0)

    @base.setter
    def base(self, value):
        # bewusst NICHT setzbar - Grundlage ist immer DEX+10
        raise TraitException("Resilience.base ist abgeleitet (CON+POW) und nicht setzbar.")
