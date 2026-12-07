"""
Characters

Characters are (by default) Objects setup to be puppeted by Accounts.
They are what you "see" in game. The Character class in this module
is setup to be the "default" character type created by the default
creation commands.

"""

from evennia.contrib.rpg.dice import roll
from evennia.contrib.rpg.traits import TraitHandler
from evennia.objects.objects import DefaultCharacter
from evennia.utils import lazy_property

from world import regeln

from .objects import ObjectParent


class Character(ObjectParent, DefaultCharacter):
    """
    Eine Figur mit Werten: Charakteristiken, Trefferpunkte, Magiepunkte und
    Fertigkeiten. Die Werte liegen in `self.traits` (Evennias Contrib
    `rpg/traits`), gerechnet wird in `world/regeln.py`; die abgeleiteten
    Arten von Werten stehen in `world/traits.py`.

    Jede Figur entsteht als Mensch mit den Startwerten; das Menü
    `world/chargen.py` ändert Volk und Werte danach.

    See mygame/typeclasses/objects.py for a list of
    properties and methods available on all Object child classes like this.

    """

    @lazy_property
    def traits(self):
        """Der Zugang zu den Werten, etwa `self.traits.str.value`."""
        return TraitHandler(self)

    def at_object_creation(self):
        """Legt beim Erschaffen der Figur alle Werte an."""
        super().at_object_creation()
        self.db.folk = regeln.DEFAULT_FOLK
        start = regeln.FOLKS[regeln.DEFAULT_FOLK].start
        for key, name in regeln.CHARACTERISTICS.items():
            self.traits.add(key, name, trait_type="static", base=start[key], mult=1)
        self.traits.add("hp", "Trefferpunkte", trait_type="hp")
        self.traits.add("mp", "Magiepunkte", trait_type="mp")
        for key, skill in regeln.SKILLS.items():
            self.traits.add(key, skill.name, trait_type="skill", skill=key)
        self.db.slots = {
            name: {"type": slot_type, "item": None}
            for name, slot_type in regeln.DEFAULT_SLOTS.items()
        }

    @property
    def characteristics(self):
        """
        Die Charakteristiken als Wörterbuch.

        Returns:
            dict: Kürzel zu Wert, etwa `{"str": 12, …}`.

        """
        return {key: int(self.traits.get(key).value) for key in regeln.CHARACTERISTICS}

    @property
    def damage_modifier(self):
        """
        Der Schadensbonus aus Stärke und Statur.

        Returns:
            tuple: Anzahl und Seitenzahl der Würfel, siehe
            `regeln.damage_modifier`.

        """
        values = self.characteristics
        return regeln.damage_modifier(values["str"], values["siz"])

    def skill_test(self, key, modifier=0):
        """
        Würfelt eine Probe auf eine Fertigkeit.

        Args:
            key (str): Der Schlüssel der Fertigkeit, etwa "dodge".
            modifier (int, optional): Zu- oder Abschlag für die Umstände.

        Returns:
            str: Der Ausgang, eine der Konstanten `regeln.CRITICAL`,
            `regeln.SUCCESS`, `regeln.FAILURE`, `regeln.FUMBLE`.

        """
        return regeln.skill_test(self.traits.get(key).value, roll(1, 100), modifier)

    # Ausrüstung. `self.db.slots` hält die Plätze der Figur: Name zu einem
    # Wörterbuch mit der Art des Platzes ("type") und dem Stück dort
    # ("item", sonst None). Ein Zweihänder steht in beiden Händen.

    def slots_of(self, item):
        """
        Nennt die Plätze, an denen ein Stück angelegt ist.

        Args:
            item (Object): Das Stück.

        Returns:
            list: Die Namen der Plätze; leer, wenn es nicht angelegt ist.

        """
        return [name for name, slot in self.db.slots.items() if slot["item"] == item]

    def equipped(self, slot_type=None):
        """
        Nennt, was die Figur angelegt hat.

        Args:
            slot_type (str, optional): Nur Stücke an Plätzen dieser Art,
                etwa "hand".

        Returns:
            list: Die Stücke in der Reihenfolge der Plätze, jedes einmal.

        """
        items = []
        for slot in self.db.slots.values():
            item = slot["item"]
            if item and item not in items and slot_type in (None, slot["type"]):
                items.append(item)
        return items

    def equip(self, item, wanted=None):
        """
        Legt ein Stück an, wenn die Regeln es erlauben.

        Args:
            item (Gear): Das Stück; die Figur muss es bei sich tragen.
            wanted (list, optional): Die Plätze, an die es soll. Ohne
                Angabe wählt `regeln.choose_slots` die ersten freien.

        Returns:
            str: Was dagegen spricht, oder ein leerer Text, wenn es
            angelegt ist.

        """
        if self.slots_of(item):
            return "Das hast du schon angelegt."
        slots = {name: (slot["type"], bool(slot["item"])) for name, slot in self.db.slots.items()}
        names, problem = regeln.choose_slots(slots, item.slot_type, item.slots_needed, wanted)
        for name in names:
            self.db.slots[name]["item"] = item
        return problem

    def unequip(self, item):
        """
        Legt ein Stück ab; es bleibt im Besitz der Figur.

        Args:
            item (Object): Das Stück.

        Returns:
            list: Die Plätze, die dadurch frei wurden.

        """
        names = self.slots_of(item)
        for name in names:
            self.db.slots[name]["item"] = None
        return names

    def at_object_leave(self, moved_obj, target_location, move_type="move", **kwargs):
        """
        Evennia ruft das, wenn etwas den Besitz der Figur verlässt. Was sie
        weggibt oder fallen lässt, hat sie danach nicht mehr angelegt.

        Args:
            moved_obj (Object): Was die Figur verlässt.
            target_location (Object): Wohin es geht.
            move_type (str): Die Art der Bewegung, etwa "drop" oder "give".
            **kwargs: Weiteres, das Evennia durchreicht.

        """
        super().at_object_leave(moved_obj, target_location, move_type=move_type, **kwargs)
        if self.db.slots:
            self.unequip(moved_obj)
