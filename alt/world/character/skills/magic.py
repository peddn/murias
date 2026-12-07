from evennia.contrib.rpg.traits import CounterTrait, TraitException

from .levels import SKILL_LEVELS
from .types import SkillTypes

#########################################################
#                  Magic Skills
#########################################################
class PersonalMagicSkill(CounterTrait):
    """
    Personal Magic base = POW * 3 (als Basis), mit 0..100-Grenzen.
    current startet bei base; value = current + mod.
    """
    trait_type = SkillTypes.SKILL_MAGIC_PERSONAL.value
    default_keys = CounterTrait.default_keys | {
        "min": 0,
        "max": 100,
        # optional: Stufenbeschreibung
        "descs": SKILL_LEVELS,
    }

    @property
    def base(self) -> int:
        pow = self.get_trait("characteristic_pow")
        return (pow.value if pow else 0) * 3

    @base.setter
    def base(self, value):
        # bewusst NICHT setzbar - Grundlage ist immer DEX+10
        raise TraitException("PersonalMagic.base ist abgeleitet (POW*3) und nicht setzbar.")
