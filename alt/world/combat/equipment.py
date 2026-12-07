from dataclasses import dataclass, field
from enum import Enum

class SlotType(Enum):
    HAND = "hand"
    NATURAL = "natural"

@dataclass
class Slot:
    name: str
    slot_type: SlotType
    item: object = field(default=None)
