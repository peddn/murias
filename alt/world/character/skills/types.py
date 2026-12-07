from enum import Enum

class SkillTypes(Enum):
    SKILL_COMBAT_UNARMED         = "skill_combat_unarmed"
    SKILL_COMBAT_CLOSE           = "skill_combat_close"
    SKILL_COMBAT_RANGED          = "skill_combat_ranged"
    SKILL_RESISTANCE_DODGE       = "skill_resistance_dodge"
    SKILL_RESISTANCE_PERSISTENCE = "skill_resistance_persistence"
    SKILL_RESISTANCE_RESILIENCE  = "skill_resistance_resilience"
    SKILL_MAGIC_PERSONAL         = "skill_magic_personal"

#    def __str__(self):
#        return self.value
