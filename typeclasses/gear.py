"""
Ausrüstung: Dinge, die eine Figur in die Hand nimmt oder am Körper trägt.

Was ein Stück kann, steht in Attributen mit Vorgabewerten
(`AttributeProperty`); einzelne Waffen und Rüstungen sind Prototypen in
`world/prototypes.py`, die diese Werte setzen. Wo an der Figur ein Stück
hinkommt, regeln `typeclasses/characters.py` und `world/regeln.py`.

"""

from evennia import AttributeProperty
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

    slot_type = AttributeProperty("hand")
    slots_needed = AttributeProperty(1)
    encumbrance = AttributeProperty(0)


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

    damage = AttributeProperty("1W4")


class Armour(Gear):
    """
    Eine Rüstung für den ganzen Körper.

    Attribute:
        armour_points (int): Wie viel Schaden sie von jedem Treffer
            abzieht.

    """

    slot_type = AttributeProperty("body")
    armour_points = AttributeProperty(0)
