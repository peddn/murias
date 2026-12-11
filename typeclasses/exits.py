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


# ------------------------------------------------------------------ Türen und Durchgänge
#
# Ausgänge in den Karten der Orte, die ein Zusatz an einem Weg im
# Karteneditor verändert (`world/karten.py`, `exits`). Sie entstehen beim
# `spawn` des XYZGrid aus dem Prototyp des Ausgangs; ihre Angaben aus der
# Kartendatei stehen als Attribute an ihnen. Wird dabei aus einem
# vorhandenen Ausgang eine Tür, tauscht er seine Klasse sofort aus
# (`PlaceExit.at_object_post_spawn`).

from evennia import CmdSet  # noqa: E402

from world.ambient import render  # noqa: E402
from world.karten import normalize_command  # noqa: E402
from world.wildlands.places import PlaceExit  # noqa: E402

# Artikel im Nominativ und Akkusativ, und „geschlossen“ vor dem Wort, je
# Geschlecht des Worts einer Tür.
_ARTICLES = {"m": ("der", "den"), "f": ("die", "die"), "n": ("das", "das")}
_CLOSED = {"m": "geschlossener", "f": "geschlossene", "n": "geschlossenes"}
# In dieser Gruppe trägt ein Schlüssel die Kennung der Türen, die er öffnet.
KEY_TAG_CATEGORY = "schluessel"


def _spellings(word):
    """Ein Wort klein, dazu ohne Umlaute geschrieben: „tür“, „tuer“."""
    word = word.lower()
    plain = word.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return [word] if plain == word else [word, plain]


class DoorExit(PlaceExit):
    """
    Eine Tür: ein Ausgang, der offen oder geschlossen ist und sich, wenn
    ein Schlüssel passt, abschließen lässt. Zu ihr gehört der Ausgang auf
    der anderen Seite, der ebenfalls eine Tür ist; beide sind immer im
    selben Zustand. Eine geschlossene Tür hält alle auf, Spieler, Gegner
    und auch Superuser.

    Attribute aus der Kartendatei: `door_noun` und `door_gender` (das Wort,
    etwa „Luke“, „f“), `door_key` (die Kennung der Schlüssel, die passen),
    `closed_at_start`, `locked_at_start` und `desc` (die Beschreibung bei
    `schau tür`, vor dem Zustand). Der Zustand steht in
    `db.closed` und `db.locked`; ohne ihn gilt der Anfangszustand. So ändert
    ein erneutes `spawn` eine Tür nicht, die schon jemand geöffnet hat.

    Aufgebaut nach Evennias Contrib `grid/simpledoor`, aber mit einem
    Zustand statt Sperren: Sperren gelten nicht für Superuser.
    """

    def noun(self):
        """Das Wort der Tür, etwa „Tür“ oder „Gitter“."""
        return self.db.door_noun or "Tür"

    def noun_gender(self):
        """
        Das Geschlecht des Worts: „m“, „f“ oder „n“. Heißt nicht `gender`:
        Das ist im Contrib `german` die Grammatik des Namens („Osten“).
        """
        return self.db.door_gender if self.db.door_gender in _ARTICLES else "f"

    def the(self, case="nom", capital=False):
        """
        Das Wort mit bestimmtem Artikel: „die Tür“, „den Riegel“.

        Args:
            case (str): „nom“ oder „akk“.
            capital (bool): Den Artikel großschreiben, am Satzanfang.

        """
        article = _ARTICLES[self.noun_gender()][0 if case == "nom" else 1]
        text = f"{article} {self.noun()}"
        return text[:1].upper() + text[1:] if capital else text

    def feature_words(self):
        """Die Stichwörter, unter denen man die Tür findet: ihr Wort."""
        return _spellings(self.noun())

    def is_closed(self):
        """Sagt, ob die Tür geschlossen ist; ohne Zustand gilt der Anfang."""
        if self.db.closed is not None:
            return bool(self.db.closed)
        start = self.db.closed_at_start
        return True if start is None else bool(start)

    def is_locked(self):
        """Sagt, ob die Tür abgeschlossen ist; ohne Zustand gilt der Anfang."""
        if self.db.locked is not None:
            return bool(self.db.locked)
        return bool(self.db.locked_at_start)

    def key_id(self):
        """Die Kennung der Schlüssel, die passen; leer, wenn die Tür kein Schloss hat."""
        return self.db.door_key or ""

    def fitting_key(self, holder):
        """
        Ein passender Schlüssel, den jemand bei sich trägt; einer, der ewig
        hält, vor einem, der nur einmal benutzbar ist.

        Args:
            holder (Object): Wer die Tür ab- oder aufschließen will.

        Returns:
            Object or None: Der Schlüssel, oder `None`, wenn keiner passt.

        """
        key_id = self.key_id()
        keys = [
            item
            for item in holder.contents
            if key_id and item.tags.has(key_id, category=KEY_TAG_CATEGORY)
        ]
        return min(keys, key=lambda item: bool(item.db.single_use), default=None)

    def fits(self, holder):
        """Sagt, ob jemand einen passenden Schlüssel bei sich trägt."""
        return self.fitting_key(holder) is not None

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
        for side in (self, self.partner()):
            if side:
                side.db.closed = closed

    def set_locked(self, locked):
        """Schließt die Tür ab oder auf, auf beiden Seiten."""
        for side in (self, self.partner()):
            if side:
                side.db.locked = locked

    def at_revier_reset(self, territory):
        """
        Hook für den Reset eines Reviers (`world/reset.py`): Die Tür geht auf
        beiden Seiten in den Anfangszustand aus der Kartendatei zurück. Wer
        auf einer der beiden Seiten steht, merkt es.

        Args:
            territory (str): Das Revier, das zurückgesetzt wird.

        """
        closed, locked = self.is_closed(), self.is_locked()
        sides = [side for side in (self, self.partner()) if side]
        for side in sides:
            side.attributes.remove("closed")
            side.attributes.remove("locked")
        heard = []
        if self.is_closed() != closed:
            heard.append(
                f"{self.the(capital=True)} {'schließt' if self.is_closed() else 'öffnet'} sich."
            )
        if self.is_locked() != locked:
            heard.append("Im Schloss dreht sich ein Schlüssel.")
        if heard:
            for side in sides:
                if side.location:
                    side.location.msg_contents(" ".join(heard))

    def at_traverse(self, traversing_object, target_location, **kwargs):
        """Hält auf, solange die Tür geschlossen ist."""
        if self.is_closed():
            self.at_failed_traverse(traversing_object)
            return False
        return super().at_traverse(traversing_object, target_location, **kwargs)

    def at_failed_traverse(self, traversing_object, **kwargs):
        """Sagt, warum es hier nicht weitergeht."""
        traversing_object.msg(f"{self.the(capital=True)} ist zu.")

    def get_display_name(self, looker=None, **kwargs):
        """Die Richtung mit der Tür und ihrem Zustand: „Unten (geschlossene Tür)“."""
        direction = super().get_display_name(looker, **kwargs)
        closed = f"{_CLOSED[self.noun_gender()]} " if self.is_closed() else ""
        return f"{direction} ({closed}{self.noun()})"

    def get_display_desc(self, looker, **kwargs):
        """Sagt, ob die Tür offen ist, nach der Beschreibung, wenn es eine gibt."""
        if self.is_locked():
            state = "abgeschlossen"
        else:
            state = "geschlossen" if self.is_closed() else "offen"
        sentence = f"{self.the(capital=True)} ist {state}."
        return f"{self.db.desc} {sentence}" if self.db.desc else sentence


class PassageExit(PlaceExit):
    """
    Ein Durchgang: ein Ausgang, durch den man nur mit einer seiner Eingaben
    kommt, etwa „klettere loch runter“ oder „zwänge durch spalt“. Er steht
    nicht unter den Ausgängen des Raums, keine Richtung führt hindurch, und
    die Suche (`schau runter`) findet ihn nicht; beschrieben wird er über
    eine Einzelheit des Raums. Erkannt werden die Eingaben in
    `commands/parser.py` (`cmdparser`).

    Attribute aus der Kartendatei: `commands` (die Eingaben), `mobs` (ob
    Gegner hindurch dürfen) und die Texte `text_self` (für den, der
    hindurchgeht), `text_others` (für die im Raum) und `text_arrive` (im
    neuen Raum). In den Texten steht `{Wer}` oder `{wer}` für den, der geht.
    """

    # in der Zeile „Ausgänge“ nicht genannt (world/wildlands/rooms.py)
    hidden = True

    def access(
        self, accessing_obj, access_type="read", default=False, no_superuser_bypass=False, **kwargs
    ):
        """
        Niemand findet einen Durchgang, über kein Wort, auch kein Superuser:
        Er ist nur über seine Eingaben zu benutzen. Sonst gelten die Sperren
        wie immer.
        """
        if access_type == "search":
            return False
        return super().access(
            accessing_obj,
            access_type=access_type,
            default=default,
            no_superuser_bypass=no_superuser_bypass,
            **kwargs,
        )

    def create_exit_cmdset(self, exidbobj):
        """Keine Richtung führt hindurch: der Ausgang bringt keinen Befehl mit."""
        cmdset = CmdSet()
        cmdset.key = "ExitCmdSet"
        cmdset.priority = self.priority
        cmdset.duplicates = True
        return cmdset

    def commands(self):
        """Die Eingaben, in der Form, in der das Spiel vergleicht."""
        return [normalize_command(text) for text in self.db.commands or []]

    def matches(self, text):
        """Sagt, ob eine Eingabe zu diesem Durchgang gehört."""
        return normalize_command(text) in self.commands()

    def at_traverse(self, traversing_object, target_location, **kwargs):
        """Gegner kommen nur hindurch, wenn die Kartendatei es erlaubt."""
        if getattr(traversing_object, "is_mob", False) and not self.db.mobs:
            return False
        return super().at_traverse(traversing_object, target_location, **kwargs)

    def pass_through(self, traveller):
        """
        Geht mit jemandem hindurch, mit den Texten aus der Kartendatei. Ohne
        Texte ist es eine gewöhnliche Bewegung mit Evennias Meldungen.

        Args:
            traveller (Object): Wer hindurchgeht.

        Returns:
            bool: Ob er drüben angekommen ist.

        """
        own, others, arrive = (self.db.text_self, self.db.text_others, self.db.text_arrive)
        if not (own or others or arrive):
            return bool(self.at_traverse(traveller, self.destination))
        if own:
            traveller.msg(own)
        if others and traveller.location:
            traveller.location.msg_contents(render(others, traveller), exclude=traveller)
        moved = traveller.move_to(self.destination, quiet=True, move_type="traverse")
        if moved and arrive:
            self.destination.msg_contents(render(arrive, traveller), exclude=traveller)
        return bool(moved)
