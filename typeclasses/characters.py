"""
Characters

Characters are (by default) Objects setup to be puppeted by Accounts.
They are what you "see" in game. The Character class in this module
is setup to be the "default" character type created by the default
creation commands.

"""

from time import time

from evennia import TICKER_HANDLER, AttributeProperty
from evennia.contrib.rpg.buffs.buff import BuffHandler
from evennia.contrib.rpg.dice import roll
from evennia.contrib.rpg.traits import TraitHandler
from evennia.objects.objects import DefaultCharacter
from evennia.utils import lazy_property
from evennia.utils.utils import make_iter

from world import kampf, npcs, regeln

from .corpse import create_corpse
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
    # Rüstungspunkte, die ein Wesen von Natur aus hat (dickes Fell, Schuppen);
    # sie gelten in jeder Zone.
    natural_armour = 0
    # Ob Kampfmeldungen bei diesem Wesen die getroffene Zone nennen ("am
    # Arm"). Bei Tieren ohne Rüstungsteile wäre das nur Lärm.
    has_zones = True
    # Ob das Wesen von selbst zurückschlägt, wenn es im Kampf getroffen wird.
    retaliates = False
    # Ob es ein Gegner ist (`typeclasses/mobs.py`) statt einer Spielerfigur.
    is_mob = False

    # Wie viel Erfahrung ein Sieg über dieses Wesen wert ist. Spielerfiguren
    # sind nichts wert; Gegner setzen das in ihrer Klasse.
    xp_value = 0

    # Stufe, in der laufenden Stufe gesammelte Erfahrung und noch nicht
    # ausgegebene Wachstumspunkte. Mit Vorgaben, damit auch Figuren, die es
    # vorher schon gab, bei Stufe 1 anfangen.
    level = AttributeProperty(1)
    xp = AttributeProperty(0)
    growth_points = AttributeProperty(0)

    @lazy_property
    def traits(self):
        """Der Zugang zu den Werten, etwa `self.traits.str.value`."""
        handler = TraitHandler(self)
        # Trefferpunkte und Magiepunkte hängen an der Stufe der Figur. Der
        # Handler hält jede gewöhnliche Zuweisung für einen Trait, deshalb
        # am Handler vorbei.
        object.__setattr__(handler, "obj", self)
        return handler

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

    def armour_at(self, zone):
        """
        Wie viel Schaden die Rüstung von einem Treffer in einer Zone abzieht.

        Args:
            zone (str): Die getroffene Zone, ein Schlüssel von
                `regeln.ZONES`.

        Returns:
            int: Die Rüstungspunkte des Teils, das die Figur dort trägt,
            und der Natur.

        """
        item = (self.db.slots.get(zone) or {}).get("item")
        worn = item.armour_points if isinstance(item, Armour) else 0
        return self.natural_armour + worn

    def ensure_slots(self):
        """
        Bringt die Plätze einer Figur auf den Stand von
        `regeln.DEFAULT_SLOTS`. Figuren aus der Zeit vor den Rüstungsteilen
        haben statt der vier Zonen einen Platz für die ganze Rüstung; was
        dort angelegt war, bleibt im Besitz, ist aber nicht mehr angelegt.
        Was in den Händen ist, bleibt dort.

        Returns:
            bool: Ob etwas geändert wurde.

        """
        old = self.db.slots or {}
        if list(old) == list(regeln.DEFAULT_SLOTS):
            return False
        self.db.slots = {
            name: {
                "type": slot_type,
                "item": old[name]["item"] if old.get(name, {}).get("type") == slot_type else None,
            }
            for name, slot_type in regeln.DEFAULT_SLOTS.items()
        }
        return True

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
        fallen. Eine Spielerfigur stirbt und kehrt an ihrem Heimatort ins
        Leben zurück, mit einem Trefferpunkt und weniger Erfahrung. Alles,
        was sie bei sich trug, bleibt in ihrer Leiche am Ort des Kampfs.

        Args:
            attacker (Object): Wer sie besiegt hat.

        """
        corpse = create_corpse(self, f"von {self.key}")
        for item in self.contents:
            item.move_to(corpse, quiet=True, move_type="drop")
        lost = regeln.xp_loss(self.xp)
        self.xp -= lost
        self.db.safe_until = time() + regeln.REVIVE_GRACE
        self.traits.hp.current = 1
        self.start_recovery("hp")
        self.msg("|rDu stirbst.|n")
        if self.home and self.home != self.location:
            self.move_to(self.home, quiet=True, move_type="teleport")
        text = "Du kehrst ins Leben zurück, schwer angeschlagen und ohne deine Habe"
        text += "; sie liegt bei deiner Leiche."
        if lost:
            text += f" Du verlierst {lost} Erfahrung."
        self.msg(text)

    # Erfahrung, Stufen und Steigern.

    def gain_xp(self, amount):
        """
        Schreibt der Figur Erfahrung gut. Reicht sie für die nächste Stufe,
        steigt die Figur auf (auch mehrere Stufen auf einmal) und bekommt
        Wachstumspunkte.

        Args:
            amount (int): Die gewonnene Erfahrung.

        Returns:
            int: Wie viele Stufen sie dadurch aufgestiegen ist.

        """
        if amount <= 0:
            return 0
        self.xp += amount
        self.msg(f"Du gewinnst {amount} Erfahrung.")
        gained = 0
        while self.xp >= regeln.xp_for_next(self.level):
            self.xp -= regeln.xp_for_next(self.level)
            self.level += 1
            self.growth_points += regeln.GROWTH_PER_LEVEL
            gained += 1
            self.msg(
                f"|yDu erreichst Stufe {self.level}!|n Du bekommst "
                f"{regeln.GROWTH_PER_LEVEL} Wachstumspunkte; mit |wsteigere|n gibst du sie aus."
            )
        if gained:
            # die Vorräte sind gewachsen und füllen sich jetzt auf
            for key in self._RECOVERY:
                self.start_recovery(key)
        return gained

    def growth_options(self):
        """
        Nennt, was die Figur steigern kann.

        Returns:
            dict: Schlüssel einer Fertigkeit oder Charakteristik zu einem
            Tupel aus Name, jetzigem Wert, neuem Wert und Kosten in
            Wachstumspunkten. Was nicht mehr steigen kann, fehlt.

        """
        options = {}
        for key, skill in regeln.SKILLS.items():
            trait = self.traits.get(key)
            # gesteigert wird der Wert ohne vorübergehende Zu- und Abschläge
            value = min(regeln.SKILL_MAX, trait.base + trait.points)
            if step := regeln.skill_step(value):
                options[key] = (skill.name, value, *step)
        values = self.characteristics
        for key, name in regeln.CHARACTERISTICS.items():
            if values[key] < regeln.characteristic_cap(self.db.folk, key):
                options[key] = (name, values[key], values[key] + 1, regeln.CHARACTERISTIC_COST)
        return options

    def grow(self, key):
        """
        Steigert eine Fertigkeit oder Charakteristik um einen Schritt und
        zieht die Wachstumspunkte dafür ab.

        Args:
            key (str): Der Schlüssel der Fertigkeit oder Charakteristik.

        Returns:
            str: Was dagegen spricht, oder ein leerer Text, wenn gesteigert
            wurde.

        """
        options = self.growth_options()
        if key not in options:
            return "Das lässt sich nicht weiter steigern."
        _name, value, new_value, cost = options[key]
        if cost > self.growth_points:
            return f"Das kostet {cost} Wachstumspunkte, du hast {self.growth_points}."
        self.growth_points -= cost
        trait = self.traits.get(key)
        if key in regeln.SKILLS:
            trait.points += new_value - value
        else:
            trait.base = new_value
        return ""

    # Gilden. Die Mitgliedschaft ist eine Marke an der Figur in der Gruppe
    # `regeln.GUILD_CATEGORY`; Befehle einer Gilde sperren sich mit
    # `regeln.guild_lock` gegen alle anderen.

    def guilds(self):
        """
        Nennt die Gilden, in denen die Figur ist.

        Returns:
            list: Schlüssel von `regeln.GUILDS`, in deren Reihenfolge.

        """
        tags = self.tags.get(category=regeln.GUILD_CATEGORY, return_list=True)
        return [key for key in regeln.GUILDS if key in tags]

    def in_guild(self, guild):
        """
        Sagt, ob die Figur in einer Gilde ist.

        Args:
            guild (str): Ein Schlüssel von `regeln.GUILDS`.

        Returns:
            bool: Ob sie die Marke der Gilde trägt.

        """
        return self.tags.has(guild, category=regeln.GUILD_CATEGORY)

    def join_guild(self, guild):
        """
        Lässt die Figur einer Gilde beitreten, wenn die Regeln es erlauben
        (höchstens `regeln.MAX_GUILDS`). Von da an hat sie die Befehle der
        Gilde und sieht deren Vorkommen.

        Args:
            guild (str): Ein Schlüssel von `regeln.GUILDS`.

        Returns:
            str: Was dagegen spricht, oder ein leerer Text, wenn sie jetzt
            Mitglied ist.

        """
        problem = regeln.join_problem(self.guilds(), guild)
        if not problem:
            self.tags.add(guild, category=regeln.GUILD_CATEGORY)
        return problem

    # Handwerk. Diese Fertigkeiten beginnen bei null und wachsen durch
    # Gebrauch. `self.db.crafts` hält je Handwerk den Wert in Prozent und
    # die für das nächste Prozent gesammelte Erfahrung; ein Handwerk, das
    # die Figur nie ausgeübt hat, fehlt darin.

    def craft_state(self, key):
        """
        Nennt, wie weit die Figur in einem Handwerk ist.

        Args:
            key (str): Der Schlüssel des Handwerks in `regeln.CRAFTS`.

        Returns:
            tuple: Der Wert in Prozent und die für das nächste Prozent
            gesammelte Erfahrung.

        """
        return tuple((self.db.crafts or {}).get(key, (0, 0)))

    def craft_test(self, key, modifier=0):
        """
        Würfelt eine Probe auf ein Handwerk und schreibt die Erfahrung gut,
        die der Versuch bringt. Ob das Handwerk dadurch gestiegen ist, zeigt
        `craft_state` vorher und nachher; die Meldung dazu ist Sache des
        Befehls.

        Args:
            key (str): Der Schlüssel des Handwerks in `regeln.CRAFTS`.
            modifier (int, optional): Zu- oder Abschlag für die Umstände.

        Returns:
            str: Der Ausgang, eine der Konstanten `regeln.CRITICAL`,
            `regeln.SUCCESS`, `regeln.FAILURE`, `regeln.FUMBLE`.

        """
        value, xp = self.craft_state(key)
        outcome = regeln.skill_test(value, roll(1, 100), modifier)
        new_value, new_xp = regeln.craft_progress(value, xp, regeln.CRAFT_XP[outcome])
        crafts = dict(self.db.crafts or {})
        crafts[key] = (new_value, new_xp)
        self.db.crafts = crafts
        return outcome

    # Erholung. Wer verletzt ist oder Magiepunkte verbraucht hat, meldet
    # sich bei Evennias TickerHandler an (ein Zeitgeber, der angemeldete
    # Methoden in festem Abstand aufruft) und bekommt bei jedem Aufruf einen
    # Punkt zurück, bis der Vorrat voll ist. Im Kampf ruht die Erholung.
    # `self.db.recovery` merkt sich je Vorrat den Abstand der Anmeldung,
    # damit sie sich wieder lösen lässt.

    # je Vorrat: die Charakteristik, die das Tempo bestimmt, und die Meldung
    _RECOVERY = {"hp": ("con", "|gTP +1|n"), "mp": ("pow", "|cMP +1|n")}

    def is_prey(self):
        """
        Sagt, ob angriffslustige Gegner diese Figur von selbst angreifen:
        nur, wenn gerade jemand sie spielt, und nicht in der Schonfrist
        nach einem Tod. Wer selbst angreift, wird trotzdem bekämpft.

        Returns:
            bool: Wahr, wenn sie ein Ziel ist.

        """
        return bool(self.has_account) and time() >= (self.db.safe_until or 0)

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

    # Hunger und Durst (Regeln in `regeln.NEEDS`). Die Vorräte sind
    # Gauge-Traits aus Evennias Contrib; den Verbrauch über die Zeit rechnet
    # der Trait selbst über seine `rate` (Änderung je Sekunde, berechnet beim
    # Lesen). Seine Uhr läuft aber nur, solange der Stand nicht an einem
    # Rand liegt; ein voller Vorrat würde nie sinken. Deshalb geht der Trait
    # bis NEED_MAX + 1, und "voll" ist NEED_MAX: Mehr gibt Essen nie.
    # `self.db.need_stages` merkt sich je Vorrat die zuletzt gemeldete Stufe.
    # Gegner haben keine Vorräte.

    def need(self, key):
        """
        Ein Vorrat der Figur; fehlt er (eine Figur von vorher), entsteht er
        voll.

        Args:
            key (str): "food" oder "water".

        Returns:
            Trait: Der Vorrat; `.value` ist der Stand von 0 bis NEED_MAX.

        """
        trait = self.traits.get(key)
        if trait is None:
            self.traits.add(
                key,
                regeln.NEEDS[key]["name"],
                trait_type="gauge",
                base=float(regeln.NEED_MAX + 1),
                min=0,
            )
            trait = self.traits.get(key)
            trait.current = float(regeln.NEED_MAX)
        return trait

    def need_stages(self):
        """
        Die Stufen der Vorräte, wie `spielstand` sie zeigt.

        Returns:
            dict or None: Vorrat zum Namen seiner Stufe, etwa
            `{"food": "satt", "water": "durstig"}`; bei Gegnern None.

        """
        if self.is_mob:
            return None
        return {
            key: need["stages"][regeln.need_stage(key, self.need(key).value)][1]
            for key, need in regeln.NEEDS.items()
        }

    def _need_factor(self, key):
        """
        Wie schnell ein Vorrat gerade sinkt: der Faktor der Umgebung
        (Attribut `need_factors` am Raum) mal die Faktoren laufender
        Wirkungen.
        """
        factors = (self.location.attributes.get("need_factors") if self.location else None) or {}
        _stats, needs = regeln.effect_mods(self.active_effects())
        return float(factors.get(key, 1)) * needs.get(key, 1.0)

    def pace_needs(self, playing=True):
        """
        Stellt die Uhr der Vorräte: Solange jemand die Figur spielt, sinken
        sie im Takt der Umgebung, sonst gar nicht. Was bis jetzt verbraucht
        ist, wird vorher abgerechnet.

        Args:
            playing (bool, optional): Ob die Figur gerade gespielt wird.

        """
        if self.is_mob:
            return
        for key in regeln.NEEDS:
            trait = self.need(key)
            current = trait.current
            trait.last_update = None
            trait.rate = regeln.need_rate(key, self._need_factor(key)) if playing else 0
            # startet die Uhr neu, wenn die Rate nicht 0 ist
            trait.current = current

    def spend(self, action):
        """
        Zieht ab, was eine Tat an Sättigung und Wasser kostet.

        Args:
            action (str or float): Ein Schlüssel von `regeln.NEED_ACTIONS`
                oder die Sekunden, denen die Tat entspricht.

        """
        if self.is_mob:
            return
        for key in regeln.NEEDS:
            trait = self.need(key)
            trait.current = trait.current - regeln.need_cost(key, action, self._need_factor(key))
        self.check_needs()

    def nourish(self, key, amount):
        """
        Füllt einen Vorrat auf, höchstens bis voll.

        Args:
            key (str): "food" oder "water".
            amount (float): Wie viel.

        """
        trait = self.need(key)
        trait.current = min(trait.current + amount, regeln.NEED_MAX)
        self.check_needs()

    def check_needs(self, **kwargs):
        """
        Sieht nach, auf welcher Stufe die Vorräte stehen: setzt den
        Multiplikator der Charakteristiken und meldet, wenn sich eine Stufe
        geändert hat. Der Zeitgeber ruft das alle `regeln.NEED_CHECK`
        Sekunden, Taten und Essen gleich danach.

        Args:
            **kwargs: Was der TickerHandler sonst mitgibt.

        """
        if self.is_mob:
            return
        known = dict(self.db.need_stages or {})
        for key, need in regeln.NEEDS.items():
            index = regeln.need_stage(key, self.need(key).value)
            _bound, _name, share, worse, better = need["stages"][index]
            for characteristic in need["characteristics"]:
                trait = self.traits.get(characteristic)
                if trait.mult != share:
                    trait.mult = share
            old = known.get(key, 0)
            if index > old and worse:
                self.msg(f"|y{worse}|n")
            elif index < old and better:
                self.msg(better)
            known[key] = index
        self.db.need_stages = known

    # Wirkungen von Essen und Tränken (`world/wirkungen.py`, Regeln in
    # `regeln.py` bei EFFECT_SLOTS), verwaltet von Evennias BuffHandler. Mit
    # `autopause` pausiert er Wirkungen beim Abmelden; dafür muss er schon
    # beim Laden der Figur bestehen (`at_init`).

    @lazy_property
    def buffs(self):
        """Evennias BuffHandler für die Wirkungen."""
        return BuffHandler(self, autopause=True)

    def at_init(self):
        """Evennia ruft das beim Laden der Figur: Der BuffHandler entsteht."""
        super().at_init()
        if not self.is_mob:
            self.buffs

    def _effect_entries(self, exclude=None):
        """Schlüssel und Speicher der Wirkungen von Dingen, ohne die mit `exclude`."""
        from world.wirkungen import ItemEffect

        if self.is_mob:
            return []
        return [
            (key, cache)
            for key, cache in (self.buffs.buffcache or {}).items()
            if key != exclude and issubclass(cache.get("ref"), ItemEffect)
        ]

    def active_effects(self, exclude=None):
        """
        Die laufenden Wirkungen, ohne pausierte.

        Args:
            exclude (str, optional): Ein Schlüssel, der nicht mehr zählt.

        Returns:
            list: Die Wirkungen, wie sie an den Dingen standen.

        """
        return [
            cache.get("effect") or {}
            for _key, cache in self._effect_entries(exclude)
            if not cache.get("paused")
        ]

    def refresh_effects(self, exclude=None):
        """
        Schreibt die Zuschläge der laufenden Wirkungen in das Feld `mod`
        der Charakteristiken und Fertigkeiten und stellt das Tempo von
        Hunger und Durst neu.

        Args:
            exclude (str, optional): Eine Wirkung, die gerade endet.

        """
        stats, _needs = regeln.effect_mods(self.active_effects(exclude))
        for key in (*regeln.CHARACTERISTICS, *regeln.SKILLS):
            trait = self.traits.get(key)
            if trait.mod != stats.get(key, 0):
                trait.mod = stats.get(key, 0)
        if self.sessions.count():
            self.pace_needs(True)

    def effect_status(self):
        """
        Die laufenden Wirkungen für `spielstand`.

        Returns:
            list: Je Wirkung `(name, minuten)`, die verbleibende Spielzeit
            aufgerundet.

        """
        found = []
        for key, cache in self._effect_entries():
            buff = self.buffs.get(key)
            if buff:
                minutes = -(-int(max(buff.timeleft, 0)) // 60)
                found.append((buff.label, minutes))
        return found

    def take_effect(self, item):
        """
        Gibt der Figur die Wirkung eines Dings, wenn es eine hat und ein
        Platz frei ist. Läuft die Wirkung desselben Dings schon, läuft sie
        unverändert weiter.

        Args:
            item (Object): Das Ding mit dem Attribut `effect`.

        Returns:
            str or None: None ohne Wirkung, sonst "applied" (neu),
            "running" (lief schon) oder "full" (kein Platz frei).

        """
        from world.wirkungen import ItemEffect, RegenEffect

        effect = item.attributes.get("effect")
        if not effect:
            return None
        key = item.key.lower()
        if self.buffs.has(key):
            return "running"
        if len(self._effect_entries()) >= regeln.EFFECT_SLOTS:
            return "full"
        buff = RegenEffect if effect.get("regen") else ItemEffect
        self.buffs.add(
            buff, key=key, duration=effect.get("duration", 600), to_cache={"effect": dict(effect)}
        )
        return "applied"

    def free_hands(self):
        """
        Wie viele Plätze für Hände frei sind.

        Returns:
            int: Die Zahl der freien Hände.

        """
        return sum(
            1
            for slot in (self.db.slots or {}).values()
            if slot["type"] == "hand" and not slot["item"]
        )

    def at_post_puppet(self, **kwargs):
        """
        Evennia ruft das, wenn ein Spieler die Figur betritt. Wer dabei
        nicht bei vollen Kräften ist, erholt sich von da an (wieder).
        Hunger und Durst laufen von jetzt an.

        Args:
            **kwargs: Was Evennia durchreicht.

        """
        super().at_post_puppet(**kwargs)
        self.ensure_slots()
        for key in self._RECOVERY:
            self.start_recovery(key)
        self.pace_needs(True)
        self.check_needs()
        TICKER_HANDLER.add(regeln.NEED_CHECK, self.check_needs, idstring="needs", persistent=True)
        kampf.provoke(self)

    def at_post_unpuppet(self, account=None, session=None, **kwargs):
        """
        Evennia ruft das, wenn der Spieler die Figur verlässt: Hunger und
        Durst halten an.

        Args:
            account (Account, optional): Wer sie verlassen hat.
            session (Session, optional): Seine Sitzung.
            **kwargs: Was Evennia durchreicht.

        """
        super().at_post_unpuppet(account=account, session=session, **kwargs)
        if not self.sessions.count():
            if making := self.ndb.making:
                making.stop()
            # wer das Spiel verlässt, greift niemanden mehr an
            kampf.stop_attack(self)
            self.pace_needs(False)
            self._stop_need_check()

    def _stop_need_check(self):
        """Meldet die Prüfung der Vorräte beim Zeitgeber ab, falls sie läuft."""
        try:
            TICKER_HANDLER.remove(
                regeln.NEED_CHECK, self.check_needs, idstring="needs", persistent=True
            )
        except KeyError:
            pass

    def at_say(
        self,
        message,
        msg_self=None,
        msg_location=None,
        receivers=None,
        msg_receivers=None,
        **kwargs,
    ):
        """
        Evennia ruft das für alles, was die Figur sagt oder flüstert. Danach
        erfahren es die NPCs im Raum (`Npc.at_heard`): Geflüstertes nur die,
        denen es galt; wer mit `sag zu` angesprochen ist, weiß es.

        Args:
            message (str): Das Gesagte.
            msg_self (bool or str, optional): Der Satz für die Figur selbst.
            msg_location (str, optional): Der Satz für den Raum.
            receivers (Object or iterable, optional): Wem es gilt.
            msg_receivers (str, optional): Der Satz für die, denen es gilt.
            **kwargs: Was Evennia durchreicht, etwa `whisper`.

        """
        super().at_say(
            message,
            msg_self=msg_self,
            msg_location=msg_location,
            receivers=receivers,
            msg_receivers=msg_receivers,
            **kwargs,
        )
        room = self.location
        if not room or self.is_mob:
            return
        spoken_to = make_iter(receivers) if receivers else []
        for obj in list(room.contents):
            if obj is self or not hasattr(obj, "at_heard"):
                continue
            if kwargs.get("whisper") and obj not in spoken_to:
                continue
            obj.at_heard(self, message, addressed=obj in spoken_to)

    def at_post_move(self, source_location, move_type="move", **kwargs):
        """
        Evennia ruft das, nachdem die Figur einen Raum betreten und ihn
        sich angesehen hat. Gehen kostet etwas Sättigung und Wasser, und die
        neue Umgebung bestimmt, wie schnell sie weiter sinken. Angriffslustige
        Gegner dort greifen sie an.

        Args:
            source_location (Object): Woher sie kommt.
            move_type (str): Die Art der Bewegung.
            **kwargs: Was Evennia durchreicht.

        """
        super().at_post_move(source_location, move_type=move_type, **kwargs)
        # wer den Raum verlässt, ist dem Kampf entkommen und greift auch
        # selbst niemanden mehr an
        target = self.db.combat_target
        if target and target.location != self.location:
            kampf.stop_attack(self)
        # wer weggeht, lässt liegen, was er gerade herstellt
        if making := self.ndb.making:
            making.stop("Du gehst weg und brichst die Arbeit ab.")
        if not self.is_mob:
            if move_type == "move" and source_location:
                self.spend("walk")
            if self.sessions.count():
                self.pace_needs(True)
            # NPCs im neuen Raum bemerken, wer kommt
            for obj in list(self.location.contents) if self.location else ():
                if hasattr(obj, "react"):
                    obj.react(npcs.ENTERS, self)
        kampf.provoke(self)

    def at_object_delete(self):
        """
        Evennia ruft das, bevor die Figur gelöscht wird: Sie meldet sich
        vorher beim Zeitgeber ab.

        Returns:
            bool: Ob gelöscht werden darf.

        """
        for key in list(self.db.recovery or {}):
            self.stop_recovery(key)
        self._stop_need_check()
        return super().at_object_delete()
