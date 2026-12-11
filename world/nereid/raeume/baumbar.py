"""
Räume mit eigenem Verhalten in der Baumbar.
"""

from evennia import CmdSet, Command
from evennia.contrib.game_systems.cooldowns import CooldownHandler
from evennia.prototypes.spawner import spawn
from evennia.utils.utils import lazy_property

from world.wildlands.places import PlaceRoom

# So viele Sekunden dauert es, bis sich die Bretter wieder anheben lassen.
BRETTER_WARTEZEIT = 60


class CmdHebe(Command):
    """
    Etwas anheben

    Verwendung:
      hebe <was>

    (Hilfetext fehlt.)
    """

    key = "hebe"
    locks = "cmd:all()"
    help_category = "Allgemein"

    def func(self):
        """Hebt die Bretter an; darunter liegt ein Ding."""
        caller = self.caller
        what = self.args.strip().lower()
        if not what:
            self.msg("Was willst du anheben?")
            return
        if what != "bretter":
            self.msg("Das lässt sich nicht anheben.")
            return
        room = self.obj
        if not room.cooldowns.ready("bretter"):
            self.msg("Die Bretter sind schon angehoben.")
            return
        thing = spawn("EDELSTEIN")[0]
        thing.location = caller.location
        self.msg("Als du die Bretter anhebst, fällt ein kleiner Edelstein auf den Boden.")
        caller.location.msg_contents(
            "Als {actor} die Bretter anhebt, fällt etwas kleines auf den Boden.",
            exclude=caller,
            mapping={"actor": caller},
        )
        room.cooldowns.add("bretter", BRETTER_WARTEZEIT)


class BretterraumCmdSet(CmdSet):
    """Die Befehle des Bretterraums."""

    key = "BretterraumCmdSet"

    def at_cmdset_creation(self):
        """Nimmt den Befehl auf."""
        self.add(CmdHebe())


class Bretterraum(PlaceRoom):
    """
    Ein Raum mit besonderen Brettern.
    """

    @lazy_property
    def cooldowns(self):
        """Die Abklingzeiten des Raums, etwa für das Anheben der Bretter."""
        return CooldownHandler(self, db_attribute="cooldowns")

    def at_object_creation(self):
        """Hängt die Befehle des Raums an."""
        super().at_object_creation()
        self.cmdset.add(BretterraumCmdSet, persistent=True)

