"""
Ausrüstung: Dinge, die eine Figur in die Hand nimmt oder am Körper trägt.

Was ein Stück kann, steht in Attributen mit Vorgabewerten
(`AttributeProperty`); einzelne Waffen und Rüstungen sind Prototypen in
`world/prototypes.py`, die diese Werte setzen. Wo an der Figur ein Stück
hinkommt, regeln `typeclasses/characters.py` und `world/regeln.py`.

"""

from evennia import AttributeProperty, create_object

from world import regeln

from .objects import Object


class Gear(Object):
    """
    Ein Ausrüstungsstück.

    Attribute:
        slot_type (str): Die Art von Platz, die es braucht, ein Schlüssel
            von `regeln.SLOT_TYPES`.
        slots_needed (int): Wie viele solche Plätze es belegt.
        encumbrance (int): Wie schwer und sperrig es ist. Wird noch nicht
            ausgewertet.
        material (str): Woraus es besteht, ein Schlüssel von
            `regeln.MATERIALS`; als Rest ist es dieser Rohstoff.
        ruined_adjective (str): Das Eigenschaftswort, das es als
            unbrauchbarer Rest bekommt, etwa "zerbrochen".

    """

    slot_type = AttributeProperty("hand")
    slots_needed = AttributeProperty(1)
    encumbrance = AttributeProperty(0)
    material = AttributeProperty(None)
    ruined_adjective = AttributeProperty(regeln.RUINED_DEFAULT)

    def guild(self):
        """
        Nennt die Gilde, die das Stück herstellt; nur ihre Mitglieder
        dürfen es zerlegen. Sie folgt aus dem Rohstoff (siehe
        `regeln.gear_guild`) und steht deshalb nicht in der Datenbank:
        Stücke, die schon im Spiel liegen, haben sie auch.

        Returns:
            str: Ein Schlüssel von `regeln.GUILDS`.

        """
        return regeln.gear_guild(self.material)

    def ruin(self):
        """
        Macht das Stück unbrauchbar: An seiner Stelle bleibt ein Rest
        zurück, der so heißt wie das Stück, aber keine Ausrüstung mehr ist
        (ein "zerbrochenes Krummschwert"). Der Rest ist eine Einheit des
        Rohstoffs, aus dem das Stück bestand: Er trägt dessen Marke in der
        Gruppe für Zutaten des Handwerks, und seine Beschreibung nennt ihn.
        Das Stück selbst wird gelöscht.

        Returns:
            Object: Der Rest, am selben Ort wie zuvor das Stück.

        """
        rest = create_object(Object, key=self.key, location=self.location)
        adjectives = f"{self.ruined_adjective} {self.adjective or ''}".strip()
        rest.set_grammar(
            gender=self.gender,
            plural=self.plural,
            adjective=adjectives,
            oblique=self.oblique,
            genitive=self.genitive,
        )
        rest.db.desc = "Zu nichts mehr zu gebrauchen."
        if self.material:
            rest.db.desc += f" Rohstoff: {regeln.MATERIALS[self.material]}."
            rest.tags.add(self.material, category=regeln.MATERIAL_CATEGORY)
        self.delete()
        return rest


class Weapon(Gear):
    """
    Eine Waffe.

    Attribute:
        damage (str): Der Schaden als Würfelangabe, etwa "1W8" oder
            "1W4+1".
        skill (str): Die Fertigkeit, mit der sie geführt wird, ein
            Schlüssel von `regeln.SKILLS`: "close", "ranged" oder
            "unarmed".

    """

    damage = AttributeProperty("1W6")
    skill = AttributeProperty("close")

    def guild(self):
        """
        Wie bei jedem Ausrüstungsstück, nur dass Fernwaffen immer die
        Jägergilde herstellt.

        Returns:
            str: Ein Schlüssel von `regeln.GUILDS`.

        """
        return regeln.gear_guild(self.material, ranged=self.skill == "ranged")


class Shield(Weapon):
    """
    Ein Schild: Er wird wie eine Waffe in der Hand geführt und kann auch
    zuschlagen. Was er bei der Abwehr leistet, kommt mit dem Kampf.

    """

    damage = AttributeProperty("1W4")


class Clothing(Gear):
    """
    Ein Kleidungsstück oder ein Schmuckstück. Es schützt nicht und belegt
    einen eigenen Platz, zusätzlich zur Rüstung (`regeln.WEAR_SLOTS`): Am
    Torso lassen sich zwei Kleidungsstücke tragen, dazu zwei Ringe, zwei
    Bänder am Handgelenk und etwas um den Hals.

    Attribute:
        slot_type (str): Die Art des Platzes: für Kleidung
            `regeln.CLOTHING_PREFIX` und die Zone, etwa "kleidung_torso";
            für Schmuck "hals", "finger" oder "handgelenk".

    """

    slot_type = AttributeProperty(f"{regeln.CLOTHING_PREFIX}torso")
    material = AttributeProperty("stoff")
    ruined_adjective = AttributeProperty("zerrissen")

    @property
    def is_jewellery(self):
        """Ob es Schmuck ist; den legt man an, Kleidung zieht man an."""
        return self.slot_type in regeln.JEWELLERY_TYPES


class Armour(Gear):
    """
    Ein Rüstungsteil für eine Zone des Körpers.

    Attribute:
        slot_type (str): Die Zone, die es schützt, ein Schlüssel von
            `regeln.ZONES`; zugleich der Platz, an dem es getragen wird.
        armour_points (int): Wie viel Schaden es von einem Treffer in
            seiner Zone abzieht.

    """

    slot_type = AttributeProperty("torso")
    armour_points = AttributeProperty(0)
