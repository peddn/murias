"""
Exits

Exits are connectors between Rooms. An exit always has a destination property
set and has a single command defined on itself with the same name as its key,
for allowing Characters to traverse the exit to its destination.

"""

from evennia.objects.objects import DefaultExit

from .objects import ObjectParent


class Exit(ObjectParent, DefaultExit):
    """
    Exits are connectors between rooms. Exits are normal Objects except
    they defines the `destination` property and overrides some hooks
    and methods to represent the exits.

    See mygame/typeclasses/objects.py for a list of
    properties and methods available on all Objects child classes like this.

    """

    pass


# ------------------------------------------------------------------ Türen und Löcher
#
# Ausgänge in den Karten der Orte, die ein Zusatz an einem Weg im
# Karteneditor verändert (`world/karten.py`, `exits`). Sie entstehen beim
# `spawn` des XYZGrid aus dem Prototyp des Ausgangs; wird dabei aus einem
# vorhandenen Ausgang eine Tür, tauscht er seine Klasse sofort aus
# (`PlaceExit.at_object_post_spawn`), und `at_object_creation` der neuen
# Klasse gibt ihm sein Stichwort.

from world.wildlands.places import PLACE_DIRECTIONS, PlaceExit  # noqa: E402


class DoorExit(PlaceExit):
    """
    Eine Tür: ein Ausgang, der offen oder geschlossen ist. Zu ihr gehört der
    Ausgang auf der anderen Seite, der ebenfalls eine Tür ist; beide sind
    immer im selben Zustand. Eine geschlossene Tür hält alle auf, Spieler,
    Gegner und auch Superuser.

    Der Zustand steht in `db.closed`. Hat eine Tür noch keinen, gilt
    `db.closed_at_start` aus der Kartendatei (ohne Angabe: geschlossen). So
    ändert ein erneutes `spawn` eine Tür nicht, die schon jemand geöffnet hat.

    Aufgebaut nach Evennias Contrib `grid/simpledoor`, aber mit einem
    Zustand statt Sperren: Sperren gelten nicht für Superuser.
    """

    noun = "Tür"
    words = ("tür", "tuer")

    def at_object_creation(self):
        """Gibt der Tür ihr Stichwort, damit man sie mit `öffne tür` findet."""
        super().at_object_creation()
        self.aliases.add(list(self.words))

    def is_closed(self):
        """
        Sagt, ob die Tür geschlossen ist.

        Returns:
            bool: Der Zustand; ohne einen den aus der Kartendatei.

        """
        if self.db.closed is not None:
            return bool(self.db.closed)
        start = self.db.closed_at_start
        return True if start is None else bool(start)

    def partner(self):
        """
        Die andere Seite der Tür: der Ausgang im Zielraum, der zurückführt.

        Returns:
            DoorExit or None: Die andere Seite, wenn sie eine Tür ist.

        """
        destination = self.destination
        for candidate in destination.exits if destination else ():
            if candidate.destination == self.location and isinstance(candidate, DoorExit):
                return candidate
        return None

    def set_closed(self, closed):
        """Öffnet oder schließt die Tür, auf beiden Seiten."""
        self.db.closed = closed
        if partner := self.partner():
            partner.db.closed = closed

    def at_traverse(self, traversing_object, target_location, **kwargs):
        """Hält auf, solange die Tür geschlossen ist."""
        if self.is_closed():
            self.at_failed_traverse(traversing_object)
            return False
        return super().at_traverse(traversing_object, target_location, **kwargs)

    def at_failed_traverse(self, traversing_object, **kwargs):
        """Sagt, warum es hier nicht weitergeht."""
        traversing_object.msg("Die Tür ist zu.")

    def get_display_name(self, looker=None, **kwargs):
        """Die Richtung mit der Tür und ihrem Zustand: „Unten (geschlossene Tür)“."""
        direction = super().get_display_name(looker, **kwargs)
        return f"{direction} ({'geschlossene Tür' if self.is_closed() else 'Tür'})"

    def get_display_desc(self, looker, **kwargs):
        """Sagt, ob die Tür offen ist, nach der Beschreibung, wenn es eine gibt."""
        desc = super().get_display_desc(looker, **kwargs)
        state = "Die Tür ist geschlossen." if self.is_closed() else "Die Tür ist offen."
        return f"{desc} {state}".strip() if self.db.desc else state


class HoleExit(PlaceExit):
    """
    Ein Loch: ein Ausgang, durch den man nicht einfach geht, sondern
    klettert (`klettere loch runter`, `klettere loch hoch`). Wer es mit der
    bloßen Richtung versucht, bekommt einen Hinweis. Gegner gehen nicht
    hindurch.
    """

    noun = "Loch"
    words = ("loch",)
    # `klettere` (world/wildlands/commands.py) lässt hier hindurch
    needs_climbing = True

    def at_object_creation(self):
        """Gibt dem Loch sein Stichwort."""
        super().at_object_creation()
        self.aliases.add(list(self.words))

    def direction_word(self):
        """Das deutsche Wort für die Richtung, wie man es tippt: „runter“, „hoch“."""
        aliases = PLACE_DIRECTIONS.get(self.key, ((self.key,),))[0]
        return aliases[0] if aliases else self.key

    def at_traverse(self, traversing_object, target_location, **kwargs):
        """Lässt nur durch, wer klettert (`ndb.climbing`, gesetzt von `klettere`)."""
        if not traversing_object.ndb.climbing:
            traversing_object.msg(
                f"Dort geht es nur kletternd weiter (|wklettere loch {self.direction_word()}|n)."
            )
            return False
        return super().at_traverse(traversing_object, target_location, **kwargs)

    def climb_text(self):
        """Was der Kletternde liest: „Du kletterst durch das Loch nach unten.“"""
        where = {"down": "nach unten", "up": "nach oben"}.get(
            self.key, f"nach {super().get_display_name(None)}"
        )
        return f"Du kletterst durch das Loch {where}."

    def get_display_name(self, looker=None, **kwargs):
        """Die Richtung mit dem Loch: „Unten (Loch)“."""
        return f"{super().get_display_name(looker, **kwargs)} (Loch)"
