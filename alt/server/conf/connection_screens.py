# -*- coding: utf-8 -*-
"""
Connection screen

This is the text to show the user when they first connect to the game (before
they log in).

To change the login screen in this module, do one of the following:

- Define a function `connection_screen()`, taking no arguments. This will be
  called first and must return the full string to act as the connection screen.
  This can be used to produce more dynamic screens.
- Alternatively, define a string variable in the outermost scope of this module
  with the connection string that should be displayed. If more than one such
  variable is given, Evennia will pick one of them at random.

The commands available to the user when the connection screen is shown
are defined in evennia.default_cmds.UnloggedinCmdSet. The parsing and display
of the screen is done by the unlogged-in "look" command.

"""

import random

from django.conf import settings
from evennia import utils

MURIAS_LOGOS = [
    r"""
    ___ ___            __
   |   Y   .--.--.----|__.---.-.-----.
   |.      |  |  |   _|  |  _  |__ --|
   |. \_/  |_____|__| |__|___._|_____|
   |:  |   |
   |::.|:. |
   `--- ---'
    """,
    r"""
    _  _ _  _ ____ _ ____ ____
    |\/| |  | |__/ | |__| [__
    |  | |__| |  \ | |  | ___]
    """,
    r"""
    __  __  __ __  _____  ___  _____  _____
   /  \/  \/  |  \/  _  \/___\/  _  \/  ___>
   |  \/  ||  |  ||  _  <|   ||  _  ||___  |
   \__ \__/\_____/\__|\_/\___/\__|__/<_____/
    """,
]

MURIAS_SLOGAN = " Ein deutschsprachiges Fantasy MUD. |rMetzeln. |GLooten. |BLeveln.|n\n"

MURIAS_WELCOME = " Willkommen in der |g-={}=-|n, Version [{}]!".format(
    settings.SERVERNAME, utils.get_evennia_version("short")
)

MURIAS_INFO = """
 Wenn Du schon einen Account hast, kannst Du Dich mit |wconnect|n einlogen:
      |gconnect <username> <password>|n
 Um einen Account zu erstellen, gib dieses Kommando ein:
      |gcreate <username> <password>|n

 Wenn Dein Benutzername Leerzeichen enthält, setze ihn in Anführungszeichen:
     z. B. "dein Name"

 Mit |ghelp|n erhälst du mehr Informationen.
 Gib |glook|n ein, um diese Anzeige erneut zu sehen.
 """


def get_line_thin() -> str:
    return "|b----------------------------------------------------------------------------|n\n"


def get_line_thick() -> str:
    return "|b============================================================================|n\n"


def get_logo() -> str:
    return random.choice(MURIAS_LOGOS).replace("|", "||") + "\n"


def connection_screen():
    screen = get_line_thick()
    screen += get_logo()
    screen += get_line_thick()
    screen += MURIAS_SLOGAN
    screen += get_line_thin()
    screen += MURIAS_INFO
    screen += "\n"
    screen += get_line_thin()
    return screen
