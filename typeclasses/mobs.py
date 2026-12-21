"""
Gegner: Wesen, die nicht von Spielern gesteuert werden und sich angreifen
lassen. Sie haben dieselben Werte wie eine Spielerfigur
(`typeclasses/characters.py`) und kämpfen nach denselben Regeln.

Eine Art von Gegner ist eine Unterklasse von `Mob`, die nur Zahlen angibt;
`world/prototypes.py` macht daraus Prototypen (`spawn RATTE`).

"""

import random

from evennia.contrib.rpg.dice import roll
from evennia.prototypes.spawner import spawn

from world import bestaende
from world.ambient import render
from world.gegnertexte import GEGNER
from world.regeln import armour_set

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
            Wahrscheinlichkeit in Prozent. Bei Geld folgt als Drittes der
            Betrag, von und bis: `("LAPIS", 100, (20, 60))`.
        kind (str): Die Art des Wesens, "tier" oder "humanoid". Gegner und
            Leiche tragen sie als Marke in der Gruppe "art".
        harvest (tuple): Was sich mit `verwerte` aus der Leiche gewinnen
            lässt: der Name eines Prototyps und das Wort für die verwertete
            Leiche, etwa `("RATTENFELL", "abgezogen")`. Ohne Angabe lässt
            sich die Leiche nicht verwerten, gleich welcher Art sie ist.
        aggressive (bool): Ob der Gegner von selbst angreift, sobald eine
            Spielerfigur seinen Raum betritt.
        pack (str): Der Name seines Trupps. Wird ein Gegner angegriffen,
            greifen die anderen seines Trupps im Raum mit an. Ohne Angabe
            hilft ihm niemand.
        helps_pack (bool): Ob er selbst seinem Trupp beisteht. Ein Anführer
            lässt sich helfen, ohne selbst zu helfen.
        uses_damage_modifier (bool): Ob Stärke und Statur seinen Schaden
            verändern. Bei kleinen Tieren aus, sonst zöge der Abzug für
            Schwache ihren Biss auf fast nichts.
        text_key (str): Unter welchem Namen Beschreibung und Raummeldungen
            dieser Art in `world/gegnertexte.py` stehen.

    `aggressive`, `pack` und `helps_pack` lassen sich am einzelnen Gegner
    überschreiben, etwa mit `set <gegner>/aggressive = False`.

    """

    is_mob = True
    has_zones = False
    retaliates = True
    aggressive = False
    pack = None
    helps_pack = True
    uses_damage_modifier = True
    mob_level = 1
    grammar = {}
    stats = {}
    skill_values = {}
    gear = ()
    loot = ()
    kind = "tier"
    harvest = None
    text_key = ""

    def at_object_creation(self):
        """Setzt die Vorgaben der Klasse in Werte und Ausrüstung um."""
        super().at_object_creation()
        self.level = self.mob_level
        self.locks.add("attack:all()")
        self.tags.add(self.kind, category="art")
        # Hat die Art Varianten, wird eine ausgelost; ihr Eigenschaftswort
        # steht von da an im Namen des Gegners
        variants = GEGNER.get(self.text_key, {}).get("variants")
        adjective = random.choice(variants)["adjective"] if variants else None
        self.set_grammar(**{**self.grammar, "adjective": adjective})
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

    def texts(self):
        """
        Liest die Texte dieses Gegners aus `world/gegnertexte.py`. Gehört er
        zu einer Variante seiner Art (erkennbar an seinem Eigenschaftswort),
        gelten deren Beschreibung und Raummeldungen, soweit sie welche hat;
        sonst die der Art.

        Returns:
            dict: `desc` (str) und `ambient` (list); leer, wenn dort nichts
            für die Art steht.

        """
        entry = GEGNER.get(self.text_key, {})
        for variant in entry.get("variants", ()):
            if variant["adjective"] == self.adjective:
                return {
                    "desc": variant.get("desc") or entry.get("desc", ""),
                    "ambient": variant.get("ambient") or entry.get("ambient", []),
                }
        return entry

    def get_display_desc(self, looker, **kwargs):
        """
        Evennia ruft das für die Beschreibung bei `schau`. Sie wird jedes
        Mal frisch aus `world/gegnertexte.py` gelesen; nur eine Beschreibung,
        die ein Builder diesem einen Gegner gegeben hat, geht vor. Im Text
        der Datei gelten dieselben Platzhalter wie in den Raummeldungen
        (`{Wer}`, `{wen}` und so weiter).

        Args:
            looker (Object): Wer hinsieht.
            **kwargs: Was Evennia durchreicht.

        Returns:
            str: Die Beschreibung.

        """
        if self.db.desc:
            return self.db.desc
        desc = self.texts().get("desc")
        return render(desc, self) if desc else self.default_description

    def is_aggressive(self):
        """
        Sagt, ob dieser Gegner von selbst angreift.

        Returns:
            bool: Der Wert am einzelnen Gegner, sonst der seiner Klasse.

        """
        return bool(self.attributes.get("aggressive", default=self.aggressive))

    def get_pack(self):
        """
        Nennt den Trupp dieses Gegners.

        Returns:
            str or None: Der Wert am einzelnen Gegner, sonst der seiner
            Klasse.

        """
        return self.attributes.get("pack", default=self.pack)

    def stands_by_pack(self):
        """
        Sagt, ob dieser Gegner seinem Trupp beisteht.

        Returns:
            bool: Der Wert am einzelnen Gegner, sonst der seiner Klasse.

        """
        return bool(self.attributes.get("helps_pack", default=self.helps_pack))

    @property
    def damage_modifier(self):
        """
        Der Schadensbonus aus Stärke und Statur; `(0, 0)`, wenn er für
        diesen Gegner nicht zählt.

        Returns:
            tuple: Anzahl und Seitenzahl der Würfel.

        """
        return super().damage_modifier if self.uses_damage_modifier else (0, 0)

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
        for prototype_key, chance, *amount in self.loot:
            if roll(1, 100) <= chance:
                thing = spawn(prototype_key)[0]
                if amount:
                    thing.amount = random.randint(*amount[0])
                thing.location = corpse
        # gehört er zu einem Bestand, wächst er nach (world/bestaende.py)
        bestaende.note_death(self)
        self.delete()


class Ratte(Mob):
    """Eine Ratte: schwach, flink, bissig."""

    grammar = {"gender": "f", "plural": "Ratten"}
    text_key = "Ratte"
    stats = {"str": 4, "con": 8, "dex": 16, "siz": 3, "int": 3, "pow": 6, "cha": 3}
    skill_values = {"close": 35, "dodge": 40}
    natural_weapon = ("einem Biss", "1W4")
    xp_value = 5
    harvest = ("RATTENFELL", "abgezogen")


class Riesenratte(Mob):
    """
    Eine Riesenratte: der gefährlichste Schädling des Kellers und der
    einzige dort, der von selbst angreift.
    """

    grammar = {"gender": "f", "plural": "Riesenratten"}
    text_key = "Riesenratte"
    stats = {"str": 8, "con": 10, "dex": 14, "siz": 10, "int": 3, "pow": 6, "cha": 3}
    skill_values = {"close": 55, "dodge": 45}
    natural_weapon = ("einem Biss", "1W6+1")
    uses_damage_modifier = False
    aggressive = True
    xp_value = 12
    harvest = ("RATTENFELL", "abgezogen")


class Fledermaus(Mob):
    """Eine Fledermaus: kaum Trefferpunkte, schwer zu treffen, nie allein."""

    grammar = {"gender": "f", "plural": "Fledermäuse"}
    text_key = "Fledermaus"
    stats = {"str": 3, "con": 4, "dex": 18, "siz": 3, "int": 3, "pow": 6, "cha": 3}
    skill_values = {"close": 45, "dodge": 65}
    natural_weapon = ("einem Biss", "1W4")
    uses_damage_modifier = False
    xp_value = 4
    harvest = ("FLEDERMAUSFLUEGEL", "zerlegt")


class Riesenassel(Mob):
    """Eine Riesenassel: langsam, aber gut gepanzert und zäh."""

    grammar = {"gender": "f", "plural": "Riesenasseln"}
    text_key = "Riesenassel"
    stats = {"str": 8, "con": 10, "dex": 6, "siz": 10, "int": 1, "pow": 4, "cha": 1}
    skill_values = {"close": 45, "dodge": 20}
    natural_weapon = ("einem Biss", "1W6")
    natural_armour = 3
    uses_damage_modifier = False
    xp_value = 8
    harvest = ("CHITINPLATTE", "aufgebrochen")


class Riesentausendfuessler(Mob):
    """
    Ein Riesentausendfüßler: flink, gepanzert und der eine Schädling der
    tieferen Gänge, der von selbst angreift.
    """

    grammar = {"gender": "m", "plural": "Riesentausendfüßler"}
    text_key = "Riesentausendfüßler"
    stats = {"str": 10, "con": 10, "dex": 17, "siz": 7, "int": 1, "pow": 6, "cha": 1}
    skill_values = {"close": 40, "dodge": 50}
    natural_weapon = ("einem Biss", "1W6")
    natural_armour = 2
    uses_damage_modifier = False
    aggressive = True
    mob_level = 2
    xp_value = 18
    harvest = ("CHITINPLATTE", "aufgebrochen")


class Rattensoldat(Mob):
    """
    Ein Rattensoldat: eine von der Riesenspinne mit Magie vergrößerte und
    aufgestachelte Ratte, die ihre Herrin und ihre Kameraden verteidigt. Er
    trägt eine Lederrüstung und führt einen Speer.
    """

    grammar = {"gender": "m", "plural": "Rattensoldaten", "oblique": "Rattensoldaten"}
    text_key = "Rattensoldat"
    stats = {"str": 12, "con": 12, "dex": 15, "siz": 8, "int": 5, "pow": 8, "cha": 3}
    skill_values = {"close": 55, "dodge": 45}
    natural_weapon = ("einem Biss", "1W6")
    gear = (("LANGSPEER", 50), *((key, 90) for key in armour_set("LEDER")))
    has_zones = True
    uses_damage_modifier = False
    pack = "spinnenbrut"
    mob_level = 3
    xp_value = 30
    harvest = ("RATTENFELL", "abgezogen")
    # etwas Geld; der Betrag ist eine Vorlage
    loot = (("LAPIS", 100, (20, 60)),)


class Riesenspinne(Mob):
    """
    Die Riesenspinne: der Endgegner unter dem Vorratskeller. Sie kann
    sprechen, hat die Ratten mit Magie vergrößert und aufgestachelt und will
    so mächtig werden, dass sie den Wirt angreifen kann. Ihr Panzer fängt
    gewöhnliche Treffer weitgehend ab; ohne Vorbereitung ist sie kaum zu
    schaffen. Ihre Rattensoldaten stehen ihr bei, sie ihnen nicht.
    """

    grammar = {"gender": "f", "plural": "Riesenspinnen"}
    text_key = "Riesenspinne"
    stats = {"str": 16, "con": 14, "dex": 14, "siz": 12, "int": 14, "pow": 16, "cha": 8}
    skill_values = {"close": 75, "dodge": 50}
    natural_weapon = ("einem Biss", "1W8")
    natural_armour = 5
    # den Edelstein kaufen Händler
    loot = (("EDELSTEIN", 100),)
    pack = "spinnenbrut"
    helps_pack = False
    mob_level = 5
    xp_value = 120
    harvest = ("SPINNENSEIDE", "ausgeweidet")


class Kobold(Mob):
    """
    Ein Kobold, die schwächste Sorte: so schwach, dass eine neue Figur ohne
    Waffe ihn mit der Faust besiegt. Er lebt im Wald und trägt etwas Geld;
    das ist das erste Geld für Neulinge (Entscheidung des Besitzers,
    20.12.2026). Er greift niemanden von selbst an. Werte und Betrag sind
    Vorlagen.
    """

    grammar = {"gender": "m", "plural": "Kobolde"}
    text_key = "Kobold"
    stats = {"str": 4, "con": 4, "dex": 8, "siz": 4, "int": 6, "pow": 4, "cha": 3}
    skill_values = {"close": 20, "dodge": 10}
    natural_weapon = ("einem Hieb", "1W2")
    uses_damage_modifier = False
    kind = "humanoid"
    xp_value = 3
    loot = (("LAPIS", 100, (3, 8)),)


class Hase(Mob):
    """
    Ein Hase: ein schwaches Tier der Wiesen, schwer zu treffen und harmlos.
    Er trägt kein Lapis (Entscheidung des Besitzers, 20.12.2026: Tiere
    tragen kein Geld); die Jägergilde zieht ihm das Fell ab. Werte sind
    Vorlagen.
    """

    grammar = {"gender": "m", "plural": "Hasen", "oblique": "Hasen"}
    text_key = "Hase"
    stats = {"str": 2, "con": 4, "dex": 16, "siz": 2, "int": 3, "pow": 4, "cha": 3}
    skill_values = {"close": 15, "dodge": 40}
    natural_weapon = ("einem Biss", "1W2")
    uses_damage_modifier = False
    xp_value = 2
    harvest = ("HASENFELL", "abgezogen")


class Wildschwein(Mob):
    """
    Ein Wildschwein: ein wehrhaftes Tier des Waldes, für eine neue Figur
    ohne Ausrüstung gefährlich. Es greift nicht von selbst an und trägt
    kein Lapis; die Jägergilde zieht ihm das Fell ab. Werte sind Vorlagen.
    """

    grammar = {"gender": "n", "plural": "Wildschweine"}
    text_key = "Wildschwein"
    stats = {"str": 12, "con": 10, "dex": 10, "siz": 8, "int": 3, "pow": 6, "cha": 3}
    skill_values = {"close": 45, "dodge": 30}
    natural_weapon = ("seinen Hauern", "1W6")
    uses_damage_modifier = False
    mob_level = 2
    xp_value = 14
    harvest = ("WILDSCHWEINFELL", "abgezogen")


class Ork(Mob):
    """Ein Ork mit Krummschwert, Schild und Lederrüstung."""

    grammar = {"gender": "m", "plural": "Orks"}
    text_key = "Ork"
    stats = {"str": 14, "con": 11, "dex": 14, "siz": 10, "int": 11, "pow": 10, "cha": 7}
    skill_values = {"close": 40, "dodge": 35, "persistence": 35, "resilience": 35}
    gear = (
        ("KRUMMSCHWERT", 50),
        ("MITTLERER_SCHILD", 50),
        *((key, 98) for key in armour_set("LEDER")),
    )
    has_zones = True
    loot = (("EDELSTEIN", 10),)
    kind = "humanoid"
    mob_level = 3
    xp_value = 25
