"""
Wirkungen von Essen und Tränken, gebaut mit Evennias Contrib `rpg/buffs`.

Ein Ding mit dem Attribut `effect` (Aufbau in `regeln.py` bei
EFFECT_SLOTS) gibt beim Essen oder Trinken eine Wirkung. Jede Wirkung ist
ein Buff an der Figur, mit dem kleingeschriebenen Namen des Dings als
Schlüssel; so belegt dasselbe Ding nie zwei Plätze. Die Wirkung selbst
liegt im Speicher des Buffs (`cache["effect"]`).

Buffs ändern von sich aus keinen Wert. Die Figur rechnet deshalb bei jedem
Beginn, Ende und jeder Pause einer Wirkung die Zuschläge neu aus und
schreibt sie in das Feld `mod` der Charakteristiken und Fertigkeiten
(`Character.refresh_effects`). Die Dauer zählt nur in Spielzeit
(`playtime`): Beim Abmelden pausiert der BuffHandler die Wirkung.

"""

from evennia.contrib.rpg.buffs.buff import BaseBuff

from world import regeln


class ItemEffect(BaseBuff):
    """Die Wirkung eines Dings, ohne Takt."""

    key = "wirkung"
    name = "Wirkung"
    flavor = ""
    playtime = True
    unique = True

    @property
    def effect(self):
        """Die Wirkung, wie sie am Ding stand."""
        return self.cache.get("effect") or {}

    @property
    def label(self):
        """Der Name der Wirkung für Meldungen."""
        return self.effect.get("name") or self.buffkey

    def at_apply(self, *args, **kwargs):
        """Meldet den Beginn und rechnet die Zuschläge neu."""
        self.owner.msg(f"Du spürst eine Wirkung: {self.label}.")
        self.owner.refresh_effects()

    def at_expire(self, *args, **kwargs):
        """Meldet das Ende."""
        self.owner.msg(f"Eine Wirkung lässt nach: {self.label}.")

    def at_remove(self, *args, **kwargs):
        """Rechnet die Zuschläge neu; die Wirkung selbst zählt nicht mehr mit."""
        self.owner.refresh_effects(exclude=self.buffkey)

    def at_pause(self, *args, **kwargs):
        """Beim Abmelden: Zuschläge neu, ohne die pausierten Wirkungen."""
        self.owner.refresh_effects()

    def at_unpause(self, *args, **kwargs):
        """Beim Anmelden: Zuschläge neu, mit den Wirkungen."""
        self.owner.refresh_effects()


class RegenEffect(ItemEffect):
    """Eine Wirkung, die alle `regeln.EFFECT_TICK` Sekunden Punkte zurückgibt."""

    tickrate = regeln.EFFECT_TICK

    def at_tick(self, initial=True, *args, **kwargs):
        """
        Gibt die Punkte aus `regen`, höchstens bis zum Höchstwert. Beim
        ersten Takt, gleich beim Trinken, noch nicht.

        Args:
            initial (bool): Ob es der Takt beim Hinzufügen ist.

        """
        if initial:
            return
        owner = self.owner
        for pool, amount in (self.effect.get("regen") or {}).items():
            trait = owner.traits.get(pool)
            if trait and trait.value < trait.max:
                trait.current = min(trait.current + amount, trait.max)
                owner.msg(f"{trait.name} +{amount} ({trait.value} von {trait.max})")
