"""
Leichen: Was von einem Besiegten am Ort des Kampfs zurückbleibt. Eine
Leiche hält, was er bei sich hatte oder als Beute hinterlässt; mit
`plündere` nimmt man es heraus. Nach einer Weile zerfällt sie, und was noch
in ihr lag, liegt offen am Boden.

"""

from evennia import create_object

from world import regeln

from .objects import Object
from .scripts import Script

DECAY_KEY = "corpse_decay"


class Corpse(Object):
    """Eine Leiche. Man kann sie nicht aufheben, nur plündern."""

    def at_object_creation(self):
        """Sperrt das Aufheben und stellt die Uhr für den Zerfall."""
        super().at_object_creation()
        self.set_grammar(gender="f", plural="Leichen")
        self.locks.add("get:false()")
        self.db.get_err_msg = "Eine Leiche trägst du nicht mit dir herum."
        self.scripts.add(CorpseDecay)

    def harvested(self):
        """
        Vermerkt, dass die Leiche verwertet ist: Ein zweites Mal geht es
        nicht, und ihre Beschreibung sagt es.

        Returns:
            str: Das Wort für ihren Zustand, etwa "abgezogen".

        """
        _prototype_key, word = self.db.harvest
        self.attributes.remove("harvest")
        self.db.harvested = word
        self.db.desc += f" Sie ist {word}."
        return word

    def decay(self):
        """
        Lässt die Leiche zerfallen: Ihr Inhalt fällt auf den Boden, sie
        selbst verschwindet.

        """
        room = self.location
        for item in self.contents:
            item.move_to(room, quiet=True, move_type="drop")
        if room:
            room.msg_contents("Eine Leiche zerfällt zu Staub.")
        self.delete()


class CorpseDecay(Script):
    """
    Die Uhr an einer Leiche: Sie läuft einmal ab, nach
    `regeln.CORPSE_DECAY` Sekunden, auch über einen Neustart des Servers
    hinweg, und lässt die Leiche dann zerfallen.

    """

    def at_script_creation(self):
        """Stellt die Frist ein."""
        self.key = DECAY_KEY
        self.desc = "Zerfall einer Leiche"
        self.interval = regeln.CORPSE_DECAY
        self.start_delay = True
        self.repeats = 1
        self.persistent = True

    def at_repeat(self, **kwargs):
        """Die Frist ist um."""
        self.obj.decay()


def create_corpse(dead, whose, kind=None, harvest=None):
    """
    Legt am Ort eines Besiegten seine Leiche an.

    Args:
        dead (Object): Der Besiegte; die Leiche entsteht in seinem Raum.
        whose (str): Wessen Leiche es ist, für die Beschreibung, etwa
            "eines Orks" oder "von Brunhild".
        kind (str, optional): Die Art des Besiegten, etwa "tier"; die
            Leiche trägt sie als Marke in der Gruppe "art".
        harvest (tuple, optional): Was sich mit `verwerte` aus der Leiche
            gewinnen lässt: der Name eines Prototyps und das Wort für die
            verwertete Leiche, etwa `("RATTENFELL", "abgezogen")`.

    Returns:
        Corpse: Die leere Leiche.

    """
    corpse = create_object(Corpse, key="Leiche", location=dead.location)
    corpse.db.desc = f"Die übel zugerichtete Leiche {whose}."
    if kind:
        corpse.tags.add(kind, category="art")
    if harvest:
        corpse.db.harvest = harvest
    return corpse
