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

# This is the name of your game. Make it catchy!
SERVERNAME = "murias"


# Orte aus normalen Räumen liegen auf Karten des XYZGrid-Contribs.
# Verwaltung im Terminal: evennia xyzgrid help
EXTRA_LAUNCHER_COMMANDS["xyzgrid"] = "evennia.contrib.grid.xyzgrid.launchcmd.xyzcommand"
PROTOTYPE_MODULES += ["evennia.contrib.grid.xyzgrid.prototypes"]

# Wo eine neue Figur beginnt und wohin sie nach dem Tod zurückkehrt: je
# Volk (Schlüssel von regeln.FOLKS) ein Raum des XYZGrid (world/chargen.py).
BIRTHPLACES = {
    "mensch": (0, 0, "geburt_mensch"),
    "elf": (0, 0, "geburt_elf"),
}

# Dateien mit Quests (world/quests.py)
QUEST_MODULES = ["world.nereid.quests.baumbar"]

# Rezepte für das Herstellen (Evennias Contrib game_systems/crafting)
CRAFT_RECIPE_MODULES = ["world.rezepte"]

# Befehle zuordnen: erst die Eingaben der Durchgänge im Raum („zwänge durch
# spalt“), dann Evennias eigene Zuordnung (commands/parser.py)
COMMAND_PARSER = "commands.parser.cmdparser"

# Welten der Wildnis: Name der Wildnis -> Python-Pfad der Weltdefinition.
# Beim Serverstart wird jede Wildnis angelegt, und die Ausgänge der Orte
# zurück in die Wildnis werden abgeglichen (siehe at_server_startstop.py).
WILDLANDS_WORLDS = {"nereid": "world.nereid"}

# Meldet Wetterwechsel an Spieler in der Wildnis (siehe world/wildlands/scripts.py)
GLOBAL_SCRIPTS = {
    "wildlands_weather": {
        # Intervall und Beschreibung legt das Skript selbst fest
        "typeclass": "world.wildlands.scripts.WeatherWatch",
    },
    # Zufällige Raummeldungen der Gegner (siehe world/ambient.py)
    "ambient": {
        "typeclass": "world.ambient.Ambient",
    },
    # Gegner wachsen nach, nach den Regeln der Kartendateien (world/bestaende.py)
    "bestaende": {
        "typeclass": "world.bestaende.Bestaende",
    },
}

# Deutsch. Die ersten beiden schalten Evennias eigene Übersetzung ein
# ("Ausgänge:", "Du siehst:", "Kann 'Besen' nicht finden."). Die letzten
# beiden legen fest, wie man eines von mehreren gleichen Dingen auswählt:
# "2. Apfel" statt "Apfel-2". Empfohlen vom Contrib `german`, siehe dessen README.
USE_I18N = True
LANGUAGE_CODE = "de"
SEARCH_MULTIMATCH_REGEX = r"^(?P<number>[0-9]+)\.\s*(?P<name>.*)(?P<args>)$"
SEARCH_MULTIMATCH_TEMPLATE = " {number}. {name}{aliases}{info}\n"

# Zeitangaben des Spiels in deutscher Zeit statt in Weltzeit (UTC), mit
# Sommerzeit: wann eine Nachricht kam, wann etwas angelegt wurde. Gespeichert
# wird weiter in Weltzeit, umgerechnet wird nur beim Anzeigen.
TIME_ZONE = "Europe/Berlin"

# Mehrere Figuren je Konto. Nach dem Anmelden steht man außerhalb einer
# Figur in der Übersicht und wählt mit `spiele`, wen man spielt; ein neues
# Konto bekommt keine Figur mehr geschenkt, sondern erstellt sie mit
# `erschaffe` im Menü aus `world/chargen.py` (Contrib `character_creator`).
AUTO_PUPPET_ON_LOGIN = False
AUTO_CREATE_CHARACTER_WITH_ACCOUNT = False
MAX_NR_CHARACTERS = 3
CHARGEN_MENU = "world.chargen"

# Die Werte der Figuren: eigene Arten von Traits für Evennias Contrib
# `rpg/traits` (Trefferpunkte, Magiepunkte, Fertigkeiten).
TRAIT_CLASS_PATHS = [
    "world.traits.HitPoints",
    "world.traits.MagicPoints",
    "world.traits.SkillTrait",
]

######################################################################
# Settings given in secret_settings.py override those in this file.
######################################################################
try:
    from server.conf.secret_settings import *
except ImportError:
    print("secret_settings.py file not found or failed to import.")
