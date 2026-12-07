from collections import Counter
import re

from evennia import CmdSet, search_object
from typing_extensions import Optional

from commands.command import Command
from typeclasses.objects import Gear, Object


class CmdAttack(Command):
    """
    Greife etwas an.
    """

    key = "attackiere"
    aliases = ["atta"]
    locks = "cmd:all()"

    def parse(self):
        args = self.args
        assert args is not None
        targets = re.sub(r"\s+", " ", args).strip().split()
        self.target = targets[0] if targets else None

    def func(self):
        caller = self.caller
        assert caller is not None

        # prüfe, ob `target` gesetzt wurde
        if not self.target:
            caller.msg("Wen oder was willst du attakieren?")
            return

        # der Raum in dem das Kommando ausgelöst wurde
        room = self.obj
        if room is None:
            caller.msg("Du bist gerade nicht in einem Raum (OOC oder ohne Location).")
            return

        victims = search_object(self.target.lower(), candidates=room.contents)
        assert isinstance(victims, list)
        if not victims:
            caller.msg(
                f"'{self.target}' gibt es hier wohl nicht. Such dir ein anderes Opfer."
            )
            return
        elif len(victims) > 1:
            # TODO: mehrere Opfer behandeln
            caller.msg("Mehr als ein Opfer gefunden... Problem.")
            return
        else:
            victim = victims[0]
            # assert isinstance(victim, Object)
            if victim is caller:
                caller.msg("Dich selbst angreifen? Das wäre doch ziemlich unklug...")
                return

            # CombatManager
            combat_manager = room.scripts.get("combat_manager")
            if not combat_manager:
                combat_manager = room.scripts.add("world.combat.combat.CombatManager")

            assert combat_manager is not None
            combat_manager.register_attack(caller, victim)
            room.db.combat_messages = []

            combat_messenger = room.scripts.get("combat_messenger")
            if not combat_messenger:
                combat_messenger = room.scripts.add(
                    "world.combat.combat.CombatMessenger"
                )


class CmdDesist(Command):
    """
    Beende eine Attacke.
    """

    key = "aufgeben"
    aliases = ["aufg"]
    locks = "cmd:all()"

    def parse(self):
        pass

    def func(self):
        attacker = self.caller
        room = self.obj

        combat_manager = room.scripts.get("combat_manager")

        victim = combat_manager.db.attacks[attacker]

        attacker.msg(f"Du hörst auf, {victim.key} zu attackieren.")
        victim.msg(f"{attacker.key} hört auf, dich zu attackieren.")
        room.msg_contents(
            f"{attacker.key} hört auf {victim.key} zu attackieren.",
            exclude=[attacker, victim],
        )
        combat_manager.unregister_attack(attacker)


class CmdEquipItem(Command):
    """
    Rüste Gegenstände in Slots aus.
    Syntax:
        rüste <gegenstand> in <slot> aus
        rüste <gegenstand> in <slot> und <slot> aus
    """
    key = "rüste"
    aliases = ["rueste", "rü", "rue"]
    locks = "cmd:all()"
    help_category = "Ausrüstung"

    def parse(self):
        self.item = None
        self.slot_names = []

        # replace all non characters with whitespace
        args = re.sub(r'\W+', ' ', self.args)
        # replace multiple whitespace with single whitespace, strip and split
        args_list = re.sub(r'\s+', ' ', args).strip().split()

        if not args_list:
            self.caller.msg("Syntax: rüste <gegenstand> in <slot> [und <slot>] aus")
            return

        # Item suchen
        item = self.caller.search(args_list[0], candidates=self.caller.contents)
        if item is None:
            return  # Fehlermeldung kommt automatisch von search()

        # Gear-Prüfung
        if not isinstance(item, Gear):
            assert isinstance(item, Object)
            self.caller.msg(f"'{item.key}' ist kein Ausrüstungsgegenstand.")
            return

        # Argumentanzahl prüfen
        if len(args_list) not in (4, 6):
            self.caller.msg("Syntax: rüste <gegenstand> in <slot> [und <slot>] aus")
            return

        # "in" prüfen
        if args_list[1] != "in":
            self.caller.msg("Syntax: rüste <gegenstand> IN <slot> aus")
            return

        # "aus" prüfen
        if args_list[-1] != "aus":
            self.caller.msg("Syntax: rüste <gegenstand> in <slot> AUS")
            return

        if len(args_list) == 4:
            slot_name = args_list[2]
            if self.caller.get_slot(slot_name) is None:
                self.caller.msg(f"Den Slot '{slot_name}' gibt es nicht.")
                return
            self.slot_names.append(slot_name)

        elif len(args_list) == 6:
            if args_list[3] != "und":
                self.caller.msg("Syntax: rüste <gegenstand> in <slot> UND <slot> aus")
                return
            slot1_name = args_list[2]
            slot2_name = args_list[4]
            if self.caller.get_slot(slot1_name) is None:
                self.caller.msg(f"Den Slot '{slot1_name}' gibt es nicht.")
                return
            if self.caller.get_slot(slot2_name) is None:
                self.caller.msg(f"Den Slot '{slot2_name}' gibt es nicht.")
                return
            self.slot_names.append(slot1_name)
            self.slot_names.append(slot2_name)

        self.item = item

    def func(self):
        caller = self.caller
        item = self.item

        if item is None:
            return

        # bereits ausgerüstet?
        if item in caller.equipped_items():
            caller.msg(f"'{item.key}' ist bereits ausgerüstet.")
            return

        # Slots auf Belegung prüfen
        errors = []
        for slot_name in self.slot_names:
            if not caller.is_empty(slot_name):
                errors.append(f"Slot '{slot_name}' ist bereits belegt.")
        if errors:
            for error in errors:
                caller.msg(error)
            return

        # Slot-Anforderungen des Items prüfen
        errors = caller.check_slot_requirements(item.db.slot_requirements or {})
        if errors:
            for error in errors:
                caller.msg(error)
            return

        # Ausrüsten
        try:
            for slot_name in self.slot_names:
                caller.equip(slot_name, item)
        except ValueError as e:
            caller.msg(str(e))
            return

        caller.msg(f"Du hast '{item.key}' ausgerüstet.")

class CmdClearSlot(Command):
    """
    Leere einen Slot.

    Syntax:
        leere <slot>
    """

    key = "leere"
    aliases = ["unequip"]
    locks = "cmd:all()"
    help_category = "Ausrüstung"

    def parse(self):
        self.slot_name = None

        arg = re.sub(r'\s+', ' ', self.args).strip()

        if not arg:
            self.caller.msg("Syntax: leere <slot>")
            return

        self.slot_name = arg

    def func(self):
        caller = self.caller
        slot_name = self.slot_name

        if slot_name is None:
            return

        # Slot prüfen
        slot = caller.get_slot(slot_name)
        if slot is None:
            caller.msg(f"Den Slot '{slot_name}' gibt es nicht.")
            return

        # Slot bereits leer?
        if caller.is_empty(slot_name):
            caller.msg(f"Slot '{slot_name}' ist bereits leer.")
            return

        item = slot["item"]

        # prüfen ob das Item mehrere Slots belegt
        belegte_slots = [
            name for name, s in caller.all_slots().items()
            if s["item"] is item
        ]

        # alle belegten Slots leeren
        for belegter_slot in belegte_slots:
            caller.unequip(belegter_slot)

        if len(belegte_slots) > 1:
            slot_namen = ", ".join(belegte_slots)
            caller.msg(
                f"Du hast '{item.key}' abgelegt. "
                f"Geleerte Slots: {slot_namen}."
            )
        else:
            caller.msg(f"Du hast '{item.key}' aus '{slot_name}' abgelegt.")

class CmdUnequipItem(Command):
    """
    Entferne ein ausgerüstetes Item.

    Syntax:
        entferne <gegenstand>
    """

    key = "entferne"
    aliases = ["unequip"]
    locks = "cmd:all()"
    help_category = "Ausrüstung"

    def parse(self):
        self.item = None

        arg = re.sub(r'\s+', ' ', self.args).strip()

        if not arg:
            self.caller.msg("Syntax: entferne <gegenstand>")
            return

        item = self.caller.search(arg, candidates=self.caller.contents)
        if item is None:
            return

        self.item = item

    def func(self):
        caller = self.caller
        item = self.item

        if item is None:
            return

        if not isinstance(item, Gear):
            caller.msg(f"'{item.key}' ist kein Ausrüstungsgegenstand.")
            return

        if item not in caller.equipped_items():
            caller.msg(f"'{item.key}' ist nicht ausgerüstet.")
            return

        # find all slots referencing this item
        occupied_slots = [
            name for name, slot in caller.all_slots().items()
            if slot["item"] is item
        ]

        # clear all occupied slots
        for slot_name in occupied_slots:
            caller.unequip(slot_name)

        if len(occupied_slots) > 1:
            slot_names = ", ".join(occupied_slots)
            caller.msg(f"Du hast '{item.key}' entfernt. Geleerte Slots: {slot_names}.")
        else:
            caller.msg(f"Du hast '{item.key}' entfernt.")

class CmdListGear(Command):
    """

    """

    key = "ausrüstung"
    aliases = ["ausr", "gear"]
    locks = "cmd:all()"
    help_category = "Ausrüstung"

    def func(self):
        slots = self.caller.all_slots()
        gear_list = []
        for name, slot in slots.items():
            if slot["item"]:
                gear_list.append(f"{name} [{slot["slot_type"].value}] -> {slot["item"].key}")
            else:
                gear_list.append(f"{name} [{slot["slot_type"].value}] -> leer")
        for gear in gear_list:
            self.caller.msg(gear)

class CombatCmdSet(CmdSet):
    """
    Kommandos zum Kämpfen
    """

    def at_cmdset_creation(self):
        self.add(CmdEquipItem)
        self.add(CmdUnequipItem)
        self.add(CmdListGear)
