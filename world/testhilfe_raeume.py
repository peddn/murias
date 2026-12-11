"""
Eine Raumklasse nur für die Tests des Felds „Verhalten“ (Kartendatei,
Karteneditor). Im Spiel kommt sie nicht vor.
"""

from evennia import CmdSet, Command

from world.wildlands.places import PlaceRoom


class CmdProbe(Command):
    """Ein Befehl, den es nur im Probenraum gibt."""

    key = "probe"

    def func(self):
        """Antwortet."""
        self.caller.msg("Probe.")


class ProbenCmdSet(CmdSet):
    """Die Befehle des Probenraums."""

    key = "ProbenCmdSet"

    def at_cmdset_creation(self):
        """Nimmt den Befehl auf."""
        self.add(CmdProbe())


class Probenraum(PlaceRoom):
    """Ein Raum für Tests. Zweite Zeile, die der Editor nicht zeigt."""

    def at_object_creation(self):
        """Hängt die Befehle des Raums an, so wie es eine Raumklasse üblicherweise tut."""
        super().at_object_creation()
        self.cmdset.add(ProbenCmdSet, persistent=True)
