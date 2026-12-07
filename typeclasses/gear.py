"""
Ausrüstung: Dinge, die eine Figur in die Hand nimmt oder am Körper trägt.

Was ein Stück kann, steht in Attributen mit Vorgabewerten
(`AttributeProperty`); einzelne Waffen und Rüstungen sind Prototypen in
`world/prototypes.py`, die diese Werte setzen. Wo an der Figur ein Stück
hinkommt, regeln `typeclasses/characters.py` und `world/regeln.py`.

"""

from evennia import AttributeProperty, create_object
from evennia.contrib.rpg.dice import roll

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

    """

    # das Eigenschaftswort, das ein unbrauchbar gewordenes Stück bekommt
    ruined_adjective = "zerbrochen"

    slot_type = AttributeProperty("hand")
    slots_needed = AttributeProperty(1)
    encumbrance = AttributeProperty(0)

    def ruin(self):
        """
        Macht das Stück unbrauchbar: An seiner Stelle bleibt ein Rest
        zurück, der so heißt wie das Stück, aber keine Ausrüstung mehr ist
        (ein "zerbrochenes Krummschwert"). Der Rest trägt die Marke
        "unbrauchbar" in der Gruppe "rohstoff", damit ihn später etwa ein
        Handwerk verwerten kann. Das Stück selbst wird gelöscht.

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
        rest.db.desc = "Zu nichts mehr zu gebrauchen, höchstens noch als Rohstoff."
        rest.tags.add("unbrauchbar", category="rohstoff")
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

    def roll_damage(self):
        """
        Würfelt den Schaden der Waffe, ohne den Schadensbonus der Figur.

        Returns:
            int: Der gewürfelte Schaden.

        """
        count, sides, bonus = regeln.parse_dice(self.damage)
        return roll(count, sides) + bonus


class Shield(Weapon):
    """
    Ein Schild: Er wird wie eine Waffe in der Hand geführt und kann auch
    zuschlagen. Was er bei der Abwehr leistet, kommt mit dem Kampf.

    """

    ruined_adjective = "gespalten"

    damage = AttributeProperty("1W4")


class Armour(Gear):
    """
    Eine Rüstung für den ganzen Körper.

    Attribute:
        armour_points (int): Wie viel Schaden sie von jedem Treffer
            abzieht.

    """

    ruined_adjective = "zerfetzt"

    slot_type = AttributeProperty("body")
    armour_points = AttributeProperty(0)
