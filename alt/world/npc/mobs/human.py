from typeclasses.characters import MuriasNPCMobHuman


class Orc(MuriasNPCMobHuman):
    """
    Ein böser Ork.
    """

    def at_object_creation(self, **kwargs):
        super().at_object_creation(**kwargs)
        self.key = "Ork"
        self.db.desc = "Ein hässlicher, schmutziger und böser Vertreter der geschundenen Rasse der Orks."
