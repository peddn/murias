"""
Türen öffnen und schließen. Die Türen selbst stehen in
`typeclasses/exits.py`; im Karteneditor wird ein Weg mit dem Zusatz „Tür“
zu einer (`world/karten.py`).
"""

from evennia import CmdSet

from typeclasses.exits import DoorExit

from .command import Command


class _CmdDoor(Command):
    """Gemeinsame Logik für Öffnen und Schließen."""

    locks = "cmd:all()"
    help_category = "Bewegung"
    # Unterklassen: was der Befehl tut
    closing = False
    verb_infinitive = ""
    verb_you = ""
    verb_other = ""
    verb_self = ""
    already = ""

    def func(self):
        """Sucht die Tür im Raum und ändert ihren Zustand, auf beiden Seiten."""
        caller = self.caller
        name = self.args.strip()
        if not name:
            self.msg(f"Was willst du {self.verb_infinitive}?")
            return
        door = caller.search(name, location=caller.location)
        if not door:
            return
        if not isinstance(door, DoorExit):
            self.msg(f"Das lässt sich nicht {self.verb_infinitive}.")
            return
        if door.is_closed() == self.closing:
            self.msg(self.already)
            return
        door.set_closed(self.closing)
        self.msg(f"Du {self.verb_you} die Tür.")
        caller.location.msg_contents(
            f"{{actor}} {self.verb_other} die Tür.", exclude=caller, mapping={"actor": caller}
        )
        partner = door.partner()
        if partner and partner.location:
            partner.location.msg_contents(f"Die Tür {self.verb_self} sich.")


class CmdOeffne(_CmdDoor):
    """
    Eine Tür öffnen

    Verwendung:
      öffne <tür>

    Öffnet eine Tür, durch die du gehen willst. Sie ist danach auf beiden
    Seiten offen. Statt „tür“ kannst du auch die Richtung nennen, etwa
    `öffne runter`.
    """

    key = "öffne"
    aliases = ["oeffne", "öffnen"]
    closing = False
    verb_infinitive = "öffnen"
    verb_you = "öffnest"
    verb_other = "öffnet"
    verb_self = "öffnet"
    already = "Die Tür ist schon offen."


class CmdSchliesse(_CmdDoor):
    """
    Eine Tür schließen

    Verwendung:
      schließe <tür>

    Schließt eine Tür, auf beiden Seiten. Durch eine geschlossene Tür kommt
    niemand, auch kein Gegner.
    """

    key = "schließe"
    aliases = ["schliesse", "schließen"]
    closing = True
    verb_infinitive = "schließen"
    verb_you = "schließt"
    verb_other = "schließt"
    verb_self = "schließt"
    already = "Die Tür ist schon zu."


class DurchgaengeCmdSet(CmdSet):
    """Die Befehle für Türen."""

    key = "durchgaenge"

    def at_cmdset_creation(self):
        """Fügt die Befehle hinzu."""
        self.add(CmdOeffne())
        self.add(CmdSchliesse())
