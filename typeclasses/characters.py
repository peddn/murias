"""
Characters

Characters are (by default) Objects setup to be puppeted by Accounts.
They are what you "see" in game. The Character class in this module
is setup to be the "default" character type created by the default
creation commands.

"""

from evennia import TICKER_HANDLER
from evennia.contrib.rpg.dice import roll
from evennia.contrib.rpg.traits import TraitHandler
from evennia.objects.objects import DefaultCharacter
from evennia.utils import lazy_property

from world import regeln

from .gear import Armour, Shield, Weapon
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

    # Womit ein Wesen ohne Waffe in der Hand angreift: ein Paar aus dem Text
    # nach "mit" und dem Schaden, etwa ("einem Biss", "1W4"). Ohne Angabe
    # schlägt es mit der Faust (Fertigkeit Waffenloser Kampf).
    natural_weapon = None
    # Rüstungspunkte, die ein Wesen von Natur aus hat (dickes Fell, Schuppen).
    natural_armour = 0
    # Ob das Wesen von selbst zurückschlägt, wenn es im Kampf getroffen wird.
    retaliates = False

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
        # Figuren von Spielern lassen sich nicht angreifen; Gegner
        # (`typeclasses/mobs.py`) öffnen diese Sperre.
        self.locks.add("attack:false()")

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

    # Kampf. Den Ablauf einer Runde steuert `world/kampf.py`; hier steht,
    # womit die Figur angreift und sich wehrt und was bei einer Niederlage
    # geschieht.

    @property
    def armour_points(self):
        """
        Wie viel Schaden die Rüstung von jedem Treffer abzieht.

        Returns:
            int: Die Rüstungspunkte der angelegten Rüstung und der Natur.

        """
        worn = [item for item in self.equipped("body") if isinstance(item, Armour)]
        return self.natural_armour + sum(item.armour_points for item in worn)

    def attack_weapon(self):
        """
        Nennt den Gegenstand, mit dem die Figur angreift.

        Returns:
            Weapon or None: Die erste Waffe in den Händen; nur wenn keine
            da ist, ein Schild. `None`, wenn sie nichts dergleichen führt.

        """
        held = [item for item in self.equipped("hand") if isinstance(item, Weapon)]
        weapons = [item for item in held if not isinstance(item, Shield)]
        return (weapons or held or [None])[0]

    def attack_skill(self):
        """
        Nennt die Fertigkeit, mit der die Figur angreift.

        Returns:
            str: Die Fertigkeit der geführten Waffe; mit natürlicher Waffe
            "close", mit bloßen Fäusten "unarmed".

        """
        if weapon := self.attack_weapon():
            return weapon.skill
        return "close" if self.natural_weapon else "unarmed"

    def attack_phrase(self, looker=None):
        """
        Beschreibt, womit die Figur angreift, für einen Satz mit "mit".

        Args:
            looker (Object, optional): Für wen der Text ist.

        Returns:
            str: Etwa "dem Kurzschwert", "einem Biss" oder "der Faust".

        """
        if weapon := self.attack_weapon():
            return weapon.get_numbered_name(
                1, looker, case="dat", definite=True, return_string=True
            )
        return self.natural_weapon[0] if self.natural_weapon else "der Faust"

    def parry_skill(self):
        """
        Nennt die Fertigkeit, mit der die Figur einen Angriff pariert.

        Returns:
            str: "close" mit Nahkampfwaffe, Schild oder natürlicher Waffe,
            sonst "unarmed".

        """
        held = [item for item in self.equipped("hand") if isinstance(item, Weapon)]
        if self.natural_weapon or any(item.skill == "close" for item in held):
            return "close"
        return "unarmed"

    def _damage_dice(self):
        """Die Würfel des Angriffs, wie `regeln.parse_dice` sie liefert."""
        if weapon := self.attack_weapon():
            return regeln.parse_dice(weapon.damage)
        if self.natural_weapon:
            return regeln.parse_dice(self.natural_weapon[1])
        return regeln.parse_dice(regeln.UNARMED_DAMAGE)

    def roll_damage(self):
        """
        Würfelt den Schaden eines Treffers.

        Returns:
            tuple: Der Wurf der Waffe und der Wurf des Schadensbonus; der
            zweite ist negativ, wenn die Figur schwach und klein ist.

        """
        count, sides, bonus = self._damage_dice()
        modifier_count, modifier_sides = self.damage_modifier
        modifier_roll = roll(abs(modifier_count), modifier_sides) if modifier_count else 0
        if modifier_count < 0:
            modifier_roll = -modifier_roll
        return roll(count, sides) + bonus, modifier_roll

    def max_damage(self):
        """
        Der höchste Schaden, den die Figur mit einem Treffer anrichtet.

        Returns:
            int: Der Schaden eines Volltreffers; die Rüstung zählt dann
            nicht.

        """
        return regeln.max_damage(self._damage_dice(), self.damage_modifier)

    def at_defeat(self, attacker):
        """
        Wird gerufen, wenn die Trefferpunkte der Figur im Kampf auf null
        fallen. Eine Spielerfigur stirbt nicht: Sie verliert das
        Bewusstsein und erwacht mit einem Trefferpunkt an ihrem Heimatort.

        Args:
            attacker (Object): Wer sie besiegt hat.

        """
        self.traits.hp.current = 1
        self.start_recovery("hp")
        self.msg("|rDir wird schwarz vor Augen.|n")
        if self.home and self.home != self.location:
            self.move_to(self.home, quiet=True, move_type="teleport")
        self.msg("Als du wieder zu dir kommst, bist du in Sicherheit, aber schwer angeschlagen.")

    # Erholung. Wer verletzt ist oder Magiepunkte verbraucht hat, meldet
    # sich bei Evennias TickerHandler an (ein Zeitgeber, der angemeldete
    # Methoden in festem Abstand aufruft) und bekommt bei jedem Aufruf einen
    # Punkt zurück, bis der Vorrat voll ist. Im Kampf ruht die Erholung.
    # `self.db.recovery` merkt sich je Vorrat den Abstand der Anmeldung,
    # damit sie sich wieder lösen lässt.

    # je Vorrat: die Charakteristik, die das Tempo bestimmt, und die Meldung
    _RECOVERY = {"hp": ("con", "|gTP +1|n"), "mp": ("pow", "|cMP +1|n")}

    def in_combat(self):
        """
        Sagt, ob die Figur gerade kämpft.

        Returns:
            bool: Wahr, wenn sie jemanden im selben Raum angreift oder von
            jemandem dort angegriffen wird.

        """
        room = self.location
        if not room:
            return False
        target = self.db.combat_target
        if target and target.location == room:
            return True
        return any(obj.db.combat_target == self for obj in room.contents)

    def start_recovery(self, key):
        """
        Beginnt die Erholung eines Vorrats, wenn er nicht voll ist und sie
        nicht schon läuft.

        Args:
            key (str): "hp" für Trefferpunkte oder "mp" für Magiepunkte.

        """
        trait = self.traits.get(key)
        recovery = self.db.recovery or {}
        if key in recovery or trait.value >= trait.max:
            return
        interval = regeln.recovery_interval(self.characteristics[self._RECOVERY[key][0]])
        TICKER_HANDLER.add(interval, self.recover, idstring=key, persistent=True, key=key)
        recovery[key] = interval
        self.db.recovery = recovery

    def stop_recovery(self, key):
        """
        Beendet die Erholung eines Vorrats.

        Args:
            key (str): "hp" oder "mp".

        """
        recovery = self.db.recovery or {}
        if key in recovery:
            TICKER_HANDLER.remove(recovery.pop(key), self.recover, idstring=key, persistent=True)
            self.db.recovery = recovery

    def recover(self, key="hp", **kwargs):
        """
        Der Zeitgeber ruft das in festem Abstand: ein Punkt dazu, mit einer
        kurzen Meldung. Im Kampf geschieht nichts; ist der Vorrat voll,
        endet die Erholung.

        Args:
            key (str): "hp" oder "mp".
            **kwargs: Was der TickerHandler sonst mitgibt.

        """
        trait = self.traits.get(key)
        if trait.value < trait.max and not self.in_combat():
            trait.current += 1
            self.msg(f"{self._RECOVERY[key][1]} ({trait.value} von {trait.max})")
        if trait.value >= trait.max:
            self.stop_recovery(key)

    def at_post_puppet(self, **kwargs):
        """
        Evennia ruft das, wenn ein Spieler die Figur betritt. Wer dabei
        nicht bei vollen Kräften ist, erholt sich von da an (wieder).

        Args:
            **kwargs: Was Evennia durchreicht.

        """
        super().at_post_puppet(**kwargs)
        for key in self._RECOVERY:
            self.start_recovery(key)

    def at_object_delete(self):
        """
        Evennia ruft das, bevor die Figur gelöscht wird: Sie meldet sich
        vorher beim Zeitgeber ab.

        Returns:
            bool: Ob gelöscht werden darf.

        """
        for key in list(self.db.recovery or {}):
            self.stop_recovery(key)
        return super().at_object_delete()
