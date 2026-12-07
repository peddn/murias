"""
Gegner: Wesen, die nicht von Spielern gesteuert werden und sich angreifen
lassen. Sie haben dieselben Werte wie eine Spielerfigur
(`typeclasses/characters.py`) und kämpfen nach denselben Regeln.

Eine Art von Gegner ist eine Unterklasse von `Mob`, die nur Zahlen angibt;
`world/prototypes.py` macht daraus Prototypen (`spawn RATTE`).

"""

from evennia.contrib.rpg.dice import roll
from evennia.prototypes.spawner import spawn


from .characters import Character
from .corpse import create_corpse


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
        mob_level (int): Die Stufe des Gegners. Sie hebt seine
            Trefferpunkte wie bei einer Spielerfigur und senkt die
            Erfahrung, die er Stärkeren bringt.
        xp_value (int): Wie viel Erfahrung ein Sieg über ihn wert ist. Als
            Faustregel 10 für Stufe 1 und gut das Doppelte für Stufe 3.
        gear (tuple): Was der Gegner im Leben bei sich hat und anlegt:
            Paare aus dem Namen eines Prototyps und der Wahrscheinlichkeit
            in Prozent, dass das Stück bei seinem Tod unbrauchbar wird. In
            der Leiche liegt es so oder so, heil oder als Rest.
        loot (tuple): Was erst in seiner Leiche entsteht (ein Edelstein
            etwa): Paare aus dem Namen eines Prototyps und der
            Wahrscheinlichkeit in Prozent.
        kind (str): Die Art des Wesens, "tier" oder "humanoid". Gegner und
            Leiche tragen sie als Marke in der Gruppe "art".
        harvest (tuple): Was sich mit `verwerte` aus der Leiche gewinnen
            lässt: der Name eines Prototyps und das Wort für die verwertete
            Leiche, etwa `("RATTENFELL", "abgezogen")`. Ohne Angabe lässt
            sich die Leiche nicht verwerten, gleich welcher Art sie ist.
        desc (str): Die Beschreibung.

    """

    retaliates = True
    mob_level = 1
    grammar = {}
    stats = {}
    skill_values = {}
    gear = ()
    loot = ()
    kind = "tier"
    harvest = None
    desc = ""

    def at_object_creation(self):
        """Setzt die Vorgaben der Klasse in Werte und Ausrüstung um."""
        super().at_object_creation()
        self.level = self.mob_level
        self.locks.add("attack:all()")
        self.tags.add(self.kind, category="art")
        self.set_grammar(**self.grammar)
        if self.desc:
            self.db.desc = self.desc
        for key, value in self.stats.items():
            self.traits.get(key).base = value
        for key, value in self.skill_values.items():
            skill = self.traits.get(key)
            skill.points = value - skill.base
        for prototype_key, ruin_chance in self.gear:
            item = spawn(prototype_key)[0]
            item.location = self
            item.db.ruin_chance = ruin_chance
            self.equip(item)

    def at_defeat(self, attacker):
        """
        Ein besiegter Gegner stirbt; zurück bleibt seine Leiche. In ihr
        liegt alles, was er bei sich hatte: jedes Stück heil oder, wenn der
        Wurf es so will, als unbrauchbarer Rest. Dazu kommt Beute, die erst
        jetzt entsteht und ebenfalls ausgewürfelt wird.

        Args:
            attacker (Object): Wer ihn besiegt hat.

        """
        whose = self.get_numbered_name(1, None, case="gen", return_string=True)
        corpse = create_corpse(self, whose, kind=self.kind, harvest=self.harvest)
        for item in self.contents:
            ruined = roll(1, 100) <= (item.db.ruin_chance or 0)
            item.attributes.remove("ruin_chance")
            item.move_to(corpse, quiet=True, move_type="drop")
            if ruined and hasattr(item, "ruin"):
                item.ruin()
        for prototype_key, chance in self.loot:
            if roll(1, 100) <= chance:
                spawn(prototype_key)[0].location = corpse
        self.delete()


class Ratte(Mob):
    """Eine Ratte: schwach, flink, bissig."""

    grammar = {"gender": "f", "plural": "Ratten"}
    desc = "Eine flinke, stinkende Ratte. Mit ihren scharfen Zähnen ist sie nicht ungefährlich."
    stats = {"str": 4, "con": 8, "dex": 16, "siz": 3, "int": 3, "pow": 6, "cha": 3}
    skill_values = {"close": 35, "dodge": 40}
    natural_weapon = ("einem Biss", "1W4")
    xp_value = 10
    harvest = ("RATTENFELL", "abgezogen")


class Ork(Mob):
    """Ein Ork mit Krummschwert, Schild und Lederrüstung."""

    grammar = {"gender": "m", "plural": "Orks"}
    desc = "Ein hässlicher, schmutziger Ork, der dich aus kleinen Augen feindselig mustert."
    stats = {"str": 14, "con": 11, "dex": 14, "siz": 10, "int": 11, "pow": 10, "cha": 7}
    skill_values = {"close": 40, "dodge": 35, "persistence": 35, "resilience": 35}
    gear = (("KRUMMSCHWERT", 50), ("MITTLERER_SCHILD", 50), ("LEDERRUESTUNG", 98))
    loot = (("EDELSTEIN", 10),)
    kind = "humanoid"
    mob_level = 3
    xp_value = 25
