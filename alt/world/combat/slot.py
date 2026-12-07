from enum import Enum

from evennia.utils import dbserialize  # important

class SlotType(Enum):
    HUMAN_WEAPON = "human_weapon"
    NATURAL_WEAPON = "natural_weapon"


class Slot:
    """
    Equipment-Slot mit Typ-Unterscheidung.
    """
    def __init__(self, name: str, slot_type: SlotType, item=None):
        self.name = name              # z.B. "Haupthand" oder "Biss"
        self.slot_type = slot_type    # SlotType Enum
        self.item = item              # Evennia Object oder None

    def is_empty(self):
        return self.item is None

    def equip(self, item):
        self.item = item

    def unequip(self):
        old_item = self.item
        self.item = None
        return old_item

    def __serialize_dbobjs__(self):
        """This is called before serialization and allows
        us to custom-handle those 'hidden' dbobjs"""
        self.item = dbserialize.dbserialize(self.item)

    def __deserialize_dbobjs__(self):
        """This is called after deserialization and allows you to
        restore the 'hidden' dbobjs you serialized before"""
        if isinstance(self.item, bytes):
            # make sure to check if it's bytes before trying dbunserialize
            self.item = dbserialize.dbunserialize(self.item)
