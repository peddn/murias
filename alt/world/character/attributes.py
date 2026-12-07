import math
from evennia.contrib.rpg.traits import GaugeTrait, TraitException

class HitPoints(GaugeTrait):
    trait_type = "attribute_hp"

    def _raw_sum(self):
        con = self.get_trait("characteristic_con")
        siz = self.get_trait("characteristic_siz")
        return (con.value if con else 0) + (siz.value if siz else 0)

    @property
    def base(self):
        # immer con + siz
        return math.ceil(self._raw_sum() / 2)

    @base.setter
    def base(self, value):
        # no-op: Setzen ignorieren
        raise TraitException("HitPoints.base ist abgeleitet (con+siz) und nicht setzbar.")

    @property
    def rate(self):
        return self.get_trait("attribute_hp_regen_rate").value

    @rate.setter
    def rate(self, value):
        attribute_hp_regen_rate = self.get_trait("attribute_hp_regen_rate")
        if not attribute_hp_regen_rate:
            raise TraitException("Trefferpunkte Regenerationsrate nicht gefunden.")
        try:
            attribute_hp_regen_rate.base = float(value)
        except ValueError:
            raise TraitException("Kann Regenerationsrate nicht setzen. Kein Float übergeben.")


class MagicPoints(GaugeTrait):
    trait_type = "attribute_mp"

    @property
    def base(self):
        return self.get_trait("characteristic_pow")

    @base.setter
    def base(self, value):
        # no-op: Setzen ignorieren
        raise TraitException("HitPoints.base ist abgeleitet (con+siz) und nicht setzbar.")
