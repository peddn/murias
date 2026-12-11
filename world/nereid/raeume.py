"""
Räume mit eigenem Verhalten in Nereid.

Hier stehen Raumklassen für Räume, die mehr können als die anderen: einen
Befehl nur in diesem Raum, eine Reaktion auf etwas, ein Rätsel. Jede ist
eine Unterklasse von `PlaceRoom` (`world/wildlands/places.py`) und erbt
damit alles, was die Räume der Karten schon können (Beschreibung,
Einzelheiten, Revier, feste Dinge, Reset).

Im Karteneditor wählst du sie am Raum unter „Verhalten“; dort steht jede
Raumklasse aus dieser Datei mit der ersten Zeile ihrer Beschreibung.
Danach „Ins Spiel bringen“.

Achtung: Der Name einer Klasse darf nicht mit _ beginnen oder enden.
Evennia legt für jede Klasse ein Datenbankmodell an, und Django lehnt
solche Namen ab; der Server startet dann nicht.

Eine weitere Datei dieser Art trägst du in `BEHAVIOR_MODULES` in
`world/karten.py` ein.

"""

from evennia import CmdSet, Command
from evennia.prototypes.spawner import spawn

from world.wildlands.places import PlaceRoom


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
        if room.db.angehoben:
            self.msg("Die Bretter sind schon angehoben.")
            return
        thing = spawn("EDELSTEIN")[0]
        thing.location = caller.location
        self.msg("Als du die Bretter anhebst, fällt ein kleiner Edelstein auf den Boden.")
        caller.location.msg_contents(
            "Als {actor} die Bretter anhebt, fällt etwas kleines auf den Boden.", exclude=caller, mapping={"actor": caller}
        )
        room.db.angehoben = True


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
    
    def at_object_creation(self):
        """Hängt die Befehle des Raums an."""
        super().at_object_creation()
        self.cmdset.add(BretterraumCmdSet, persistent=True)

    def at_revier_reset(self, territory):
        """Beim Reset des Reviers lassen sich die Bretter wieder anheben."""
        super().at_revier_reset(territory)
        self.db.angehoben = False

