import random

from typeclasses.characters import MuriasNPCMob
from typeclasses.scripts import Script


class Move(Script):
    """
    A timer script that causes the object to move.
    """

    def at_script_creation(self):
        self.key = "move_script"
        self.desc = "Moves the object around."
        self.interval = 10  # every 5 minutes

    def at_repeat(self, **kwargs):
        obj = self.obj
        exits = obj.location.exits
        if exits:
            target_exit = random.choice(exits)
            obj.move_to(target_exit.destination)


class Ratte(MuriasNPCMob):
    """
    Eine fiese Ratte.
    """

    def at_object_creation(self, **kwargs):
        super().at_object_creation(**kwargs)
        self.key = "Ratte"
        self.db.desc = "Eine flinke, stinkende Ratte. Sie sieht mit ihren scharfen Zähnen nicht ganz ungefährlich aus."
        # self.scripts.add(Move)
