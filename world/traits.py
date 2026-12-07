"""
Die Werte einer Figur, aufbauend auf Evennias Contrib `rpg/traits`.

Ein *Trait* ist dort ein benannter Wert, der an einer Figur gespeichert
wird; der `TraitHandler` der Figur (`figur.traits`) verwaltet sie. Die
Charakteristiken sind gewöhnliche Traits vom Typ `static`. Dieses Modul
ergänzt die Arten, die sich aus den Charakteristiken ableiten: Sie
speichern ihren Grundwert nicht, sondern lassen ihn bei jedem Zugriff von
`world/regeln.py` ausrechnen. Ändert sich eine Charakteristik, stimmen
Trefferpunkte und Fertigkeiten damit von selbst.

Evennia findet die Klassen über die Einstellung `TRAIT_CLASS_PATHS`.

"""

from evennia.contrib.rpg.traits import GaugeTrait, MandatoryTraitKey, Trait, TraitException

from . import regeln


def characteristics_of(trait):
    """
    Liest die Charakteristiken der Figur, zu der ein Trait gehört.

    Args:
        trait (Trait): Irgendein Trait der Figur.

    Returns:
        dict: Kürzel zu Wert, wie `world/regeln.py` es erwartet.

    """
    return {key: int(trait.get_trait(key).value) for key in regeln.CHARACTERISTICS}


class _DerivedGauge(GaugeTrait):
    """
    Ein Vorrat, der sich verbrauchen lässt und dessen Höchstwert sich aus
    den Charakteristiken ergibt. `current` ist der jetzige Stand, `max` der
    Höchstwert; solange nichts verbraucht wurde, ist der Vorrat voll.

    """

    # ein ganzzahliger Faktor, damit Höchstwert und Stand ganze Zahlen bleiben
    default_keys = GaugeTrait.default_keys | {"mult": 1}

    def _derive(self, characteristics):
        """Berechnet den Höchstwert; jede Unterklasse füllt das aus."""
        raise NotImplementedError

    @property
    def base(self):
        """Der Höchstwert ohne Zu- oder Abschlag, frisch berechnet."""
        return self._derive(characteristics_of(self))

    @base.setter
    def base(self, value):
        raise TraitException(f"{self.name} ergibt sich aus den Charakteristiken.")

    def _derive_rate(self, characteristics):
        """Berechnet die Erholung je Sekunde; jede Unterklasse füllt das aus."""
        raise NotImplementedError

    @property
    def rate(self):
        """
        Wie viel je Sekunde von selbst zurückkehrt. Der Contrib rechnet
        damit bei jedem Zugriff auf `current` aus, was seit dem letzten
        Zugriff dazugekommen ist; es läuft dafür kein Zeitgeber.
        """
        return self._derive_rate(characteristics_of(self))

    @rate.setter
    def rate(self, value):
        raise TraitException(f"Die Erholung von {self.name} ergibt sich aus den Charakteristiken.")


class HitPoints(_DerivedGauge):
    """Trefferpunkte: wie viel Schaden eine Figur aushält."""

    trait_type = "hp"

    def _derive(self, characteristics):
        return regeln.hit_points(characteristics["con"], characteristics["siz"])

    def _derive_rate(self, characteristics):
        return regeln.healing_rate(characteristics["con"])


class MagicPoints(_DerivedGauge):
    """Magiepunkte: der Vorrat, aus dem Zauber bezahlt werden."""

    trait_type = "mp"

    def _derive(self, characteristics):
        return regeln.magic_points(characteristics["pow"])

    def _derive_rate(self, characteristics):
        return regeln.magic_rate(characteristics["pow"])


class SkillTrait(Trait):
    """
    Eine Fertigkeit. Gespeichert werden nur die Punkte, die die Figur
    hineingesteckt hat (`points`), und ein vorübergehender Zu- oder Abschlag
    (`mod`); der Grundwert (`base`) kommt aus den Charakteristiken. Der Wert
    (`value`) ist die Summe, begrenzt auf 0 bis 100.

    Beim Anlegen muss `skill` angegeben werden: der Schlüssel der
    Fertigkeit in `regeln.SKILLS`.

    """

    trait_type = "skill"

    default_keys = {"skill": MandatoryTraitKey, "points": 0, "mod": 0}

    def __str__(self):
        return f"{self.name} {self.value}% ({self.level})"

    @property
    def base(self):
        """Der Grundwert aus den Charakteristiken, frisch berechnet."""
        return regeln.skill_base(self._data["skill"], characteristics_of(self))

    @base.setter
    def base(self, value):
        raise TraitException(f"{self.name} ergibt sich aus den Charakteristiken.")

    @property
    def value(self):
        """Der Wert, gegen den gewürfelt wird, 0 bis 100."""
        total = self.base + self._data["points"] + self._data["mod"]
        return max(0, min(regeln.SKILL_MAX, total))

    @property
    def level(self):
        """Die Stufe als Wort, etwa "Lehrling"."""
        return regeln.skill_level(self.value)
