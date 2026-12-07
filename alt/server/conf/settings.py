r"""
Evennia settings file.

The available options are found in the default settings file found
here:

https://www.evennia.com/docs/latest/Setup/Settings-Default.html

Remember:

Don't copy more from the default file than you actually intend to
change; this will make sure that you don't overload upstream updates
unnecessarily.

When changing a setting requiring a file system path (like
path/to/actual/file.py), use GAME_DIR and EVENNIA_DIR to reference
your game folder and the Evennia library folders respectively. Python
paths (path.to.module) should be given relative to the game's root
folder (typeclasses.foo) whereas paths within the Evennia library
needs to be given explicitly (evennia.foo).

If you want to share your game dir, including its settings, you can
put secret game- or server-specific settings in secret_settings.py.

"""

# Use the defaults from Evennia unless explicitly overridden
from evennia.settings_default import *

######################################################################
# Evennia base server config
######################################################################

DEBUG = True

# This is the name of your game. Make it catchy!
SERVERNAME = "Murias"
GAME_SLOGAN = "Ein deutschsprachiges Fantasy-MUD powered by Evennia."

# I18N
USE_I18N = True
LANGUAGE_CODE = "de"

# character_creator
AUTO_CREATE_CHARACTER_WITH_ACCOUNT = False
AUTO_PUPPET_ON_LOGIN = False
CHARGEN_MENU = "world.character.creation"
# use this class for character creation
BASE_CHARACTER_TYPECLASS = "typeclasses.characters.MuriasPC"

# traits
TRAIT_CLASS_PATHS = [
    "world.character.attributes.HitPoints",
    "world.character.attributes.MagicPoints",
    "world.character.skills.resistance.DodgeSkill",
    "world.character.skills.resistance.PersistenceSkill",
    "world.character.skills.resistance.ResilienceSkill",
    "world.character.skills.combat.UnarmedCombatSkill",
    "world.character.skills.combat.CloseCombatSkill",
    "world.character.skills.combat.RangedCombatSkill",
    "world.character.skills.magic.PersonalMagicSkill",
]

# ingame_reports
INGAME_REPORT_TYPES = ("bugs", "ideas", "players")
INGAME_REPORT_STATUS_TAGS = ("in progress", "rejected", "completed")


######################################################################
# Settings given in secret_settings.py override those in this file.
######################################################################
try:
    from server.conf.secret_settings import *
except ImportError:
    print("secret_settings.py file not found or failed to import.")
