"""
Gegner: Wesen, die nicht von Spielern gesteuert werden und sich angreifen
lassen. Sie haben dieselben Werte wie eine Spielerfigur
(`typeclasses/characters.py`) und kämpfen nach denselben Regeln.

Eine Art von Gegner ist eine Unterklasse von `Mob`, die nur Zahlen angibt;
`world/prototypes.py` macht daraus Prototypen (`spawn RATTE`).

"""

from evennia import create_object
from evennia.prototypes.spawner import spawn


from .characters import Character
from .objects import Object


class Mob(Character):
    """
    Ein Gegner.

    Unterklassen setzen diese Vorgaben:

    Attribute:
        grammar (dict): Die Grammatik des Namens für das Contrib `german`,
            etwa `{"gender": "f", "plural": "Ratten"}`.
        stats (dict): Charakteristiken, Kürzel zu Wert. Was fehlt, bleibt
            beim Startwert.
        skill_values (dict): Fertigkeit zu ihrem Wert in Prozent.
        gear (tuple): Namen von Prototypen, die der Gegner bei sich hat und
            anlegt; nach seinem Tod bleiben sie liegen.
        desc (str): Die Beschreibung.

    """

    retaliates = True
    grammar = {}
    stats = {}
    skill_values = {}
    gear = ()
    desc = ""

    def at_object_creation(self):
        """Setzt die Vorgaben der Klasse in Werte und Ausrüstung um."""
        super().at_object_creation()
        self.locks.add("attack:all()")
        self.set_grammar(**self.grammar)
        if self.desc:
            self.db.desc = self.desc
        for key, value in self.stats.items():
            self.traits.get(key).base = value
        for key, value in self.skill_values.items():
            skill = self.traits.get(key)
            skill.points = value - skill.base
        for prototype_key in self.gear:
            item = spawn(prototype_key)[0]
            item.location = self
            self.equip(item)

    def at_defeat(self, attacker):
        """
        Ein besiegter Gegner stirbt: Was er bei sich hatte, bleibt liegen,
        an seiner Stelle liegt eine Leiche.

        Args:
            attacker (Object): Wer ihn besiegt hat.

        """
        room = self.location
        for item in self.contents:
            item.move_to(room, quiet=True, move_type="drop")
        corpse = create_object(Object, key="Leiche", location=room)
        corpse.set_grammar(gender="f", plural="Leichen")
        name = self.get_numbered_name(1, None, case="gen", return_string=True)
        corpse.db.desc = f"Die übel zugerichtete Leiche {name}."
        self.delete()


class Ratte(Mob):
    """Eine Ratte: schwach, flink, bissig."""

    grammar = {"gender": "f", "plural": "Ratten"}
    desc = "Eine flinke, stinkende Ratte. Mit ihren scharfen Zähnen ist sie nicht ungefährlich."
    stats = {"str": 4, "con": 8, "dex": 16, "siz": 3, "int": 3, "pow": 6, "cha": 3}
    skill_values = {"close": 35, "dodge": 40}
    natural_weapon = ("einem Biss", "1W4")


class Ork(Mob):
    """Ein Ork mit Krummschwert, Schild und Lederrüstung."""

    grammar = {"gender": "m", "plural": "Orks"}
    desc = "Ein hässlicher, schmutziger Ork, der dich aus kleinen Augen feindselig mustert."
    stats = {"str": 14, "con": 11, "dex": 14, "siz": 10, "int": 11, "pow": 10, "cha": 7}
    skill_values = {"close": 40, "dodge": 35, "persistence": 35, "resilience": 35}
    gear = ("KRUMMSCHWERT", "MITTLERER_SCHILD", "LEDERRUESTUNG")
