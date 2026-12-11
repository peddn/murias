"""
Türen und Durchgänge: öffnen, schließen, abschließen, und die freien
Eingaben der Durchgänge.

Die Ausgänge selbst stehen in `typeclasses/exits.py`; im Karteneditor wird
ein Weg mit einem Zusatz zu einer Tür oder einem Durchgang
(`world/karten.py`).

Die Eingaben eines Durchgangs (etwa „zwänge durch spalt“) sind keine
festen Befehle; sie erkennt `commands/parser.py` und gibt dann
`CmdPassage` von hier zurück.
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
    infinitive = ""
    you = ""
    other = ""

    def find_door(self, name):
        """Sucht eine Tür im Raum; sagt, wenn es keine ist."""
        if not name:
            self.msg(f"Was willst du {self.infinitive}?")
            return None
        door = self.caller.search(name, location=self.caller.location)
        if not door:
            return None
        if not isinstance(door, DoorExit):
            self.msg(f"Das lässt sich nicht {self.infinitive}.")
            return None
        return door

    def tell(self, door, you, other, beyond):
        """Meldet einen Handgriff an der Tür: dir, dem Raum, der anderen Seite."""
        caller = self.caller
        self.msg(you)
        caller.location.msg_contents(other, exclude=caller, mapping={"actor": caller})
        partner = door.partner()
        if partner and partner.location:
            partner.location.msg_contents(beyond)

    def func(self):
        """Öffnet oder schließt eine Tür, auf beiden Seiten."""
        door = self.find_door(self.args.strip())
        if not door:
            return
        if door.is_closed() == self.closing:
            self.msg(f"{door.the(capital=True)} ist schon {'zu' if self.closing else 'offen'}.")
            return
        if not self.closing and door.is_locked():
            self.msg(f"{door.the(capital=True)} ist abgeschlossen.")
            return
        door.set_closed(self.closing)
        self.tell(
            door,
            f"Du {self.you} {door.the('akk')}.",
            f"{{actor}} {self.other} {door.the('akk')}.",
            f"{door.the(capital=True)} {self.other} sich.",
        )


class CmdOeffne(_CmdDoor):
    """
    Eine Tür öffnen

    Verwendung:
      öffne <tür>

    Öffnet eine Tür, durch die du gehen willst. Sie ist danach auf beiden
    Seiten offen. Statt ihres Worts („tür“, „luke“ …) kannst du auch die
    Richtung nennen, etwa `öffne runter`. Eine abgeschlossene Tür musst du
    erst aufschließen (`schließe tür auf`).
    """

    key = "öffne"
    aliases = ["oeffne", "öffnen"]
    closing = False
    infinitive = "öffnen"
    you = "öffnest"
    other = "öffnet"


class CmdSchliesse(_CmdDoor):
    """
    Eine Tür schließen, abschließen, aufschließen

    Verwendung:
      schließe <tür>
      schließe <tür> ab
      schließe <tür> auf

    Schließt eine Tür, auf beiden Seiten. Durch eine geschlossene Tür kommt
    niemand, auch kein Gegner. Hat sie ein Schloss und du den passenden
    Schlüssel bei dir, kannst du sie ab- und wieder aufschließen. Manche
    Schlüssel lassen sich nur einmal benutzen.
    """

    key = "schließe"
    aliases = ["schliesse", "schließen"]
    closing = True
    infinitive = "schließen"
    you = "schließt"
    other = "schließt"

    def func(self):
        """Schließt, oder mit „ab“ oder „auf“ am Ende: schließt ab oder auf."""
        words = self.args.strip().split()
        if not words or words[-1].lower() not in ("ab", "auf"):
            return super().func()
        locking = words[-1].lower() == "ab"
        door = self.find_door(" ".join(words[:-1]))
        if not door:
            return
        the, the_akk = door.the(capital=True), door.the("akk")
        if not door.key_id():
            self.msg(f"{the} hat kein Schloss.")
        elif door.is_locked() == locking:
            self.msg(f"{the} ist {'schon' if locking else 'nicht'} abgeschlossen.")
        elif locking and not door.is_closed():
            self.msg(f"Erst musst du {the_akk} schließen.")
        elif not (key := door.fitting_key(self.caller)):
            self.msg("Dafür brauchst du den passenden Schlüssel.")
        else:
            door.set_locked(locking)
            way = "ab" if locking else "auf"
            self.tell(
                door,
                f"Du schließt {the_akk} {way}.",
                f"{{actor}} schließt {the_akk} {way}.",
                "Im Schloss dreht sich ein Schlüssel.",
            )
            if key.db.single_use:
                name = key.get_numbered_name(1, self.caller, definite=True, return_string=True)
                self.msg(f"{name[:1].upper()}{name[1:]} ist verbraucht.")
                key.delete()


class CmdPassage(Command):
    """
    Durch einen Durchgang gehen. Diesen Befehl tippt niemand: Ihn liefert
    `commands.parser.cmdparser`, wenn eine Eingabe zu einem Durchgang im
    Raum gehört, und hängt den Durchgang an (`passage`).
    """

    key = "durchgang"
    locks = "cmd:all()"
    auto_help = False
    passage = None

    def func(self):
        """Geht hindurch."""
        self.passage.pass_through(self.caller)


class DurchgaengeCmdSet(CmdSet):
    """Die Befehle für Türen."""

    key = "durchgaenge"

    def at_cmdset_creation(self):
        """Fügt die Befehle hinzu."""
        self.add(CmdOeffne())
        self.add(CmdSchliesse())
