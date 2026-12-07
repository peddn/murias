"""
Die Spielregeln von *murias* als reine Funktionen: Sie rechnen nur mit
Zahlen und wissen nichts von Evennia oder der Datenbank. Figuren, Menüs und
Befehle rufen sie auf, statt selbst zu rechnen.

Die Regeln folgen einem frei lizenzierten Regelwerk (CC BY 4.0); der
vorgeschriebene Quellenvermerk steht im `README.md`.

Begriffe:

- **Charakteristiken** sind die sieben Grundwerte einer Figur, im Code mit
  den Kürzeln `str`, `con`, `dex`, `siz`, `int`, `pow`, `cha`.
- **Attribute** leiten sich daraus ab: Trefferpunkte, Magiepunkte,
  Schadensbonus.
- **Fertigkeiten** sind Prozentwerte von 0 bis 100. Ihr Grundwert ergibt
  sich aus den Charakteristiken; eine Probe ist ein Wurf mit dem W100
  (1 bis 100), der höchstens so hoch sein darf wie der Wert.

"""

import math
from collections import namedtuple

CHARACTERISTICS = {
    "str": "Stärke",
    "con": "Konstitution",
    "dex": "Gewandtheit",
    "siz": "Statur",
    "int": "Intelligenz",
    "pow": "Seelenkraft",
    "cha": "Charisma",
}

Skill = namedtuple("Skill", "name group base")

# Der Grundwert jeder Fertigkeit ist eine Funktion der Charakteristiken;
# `c` ist ein Wörterbuch von Kürzel zu Wert.
SKILLS = {
    "dodge": Skill("Ausweichen", "resistance", lambda c: c["dex"] + 10),
    "persistence": Skill("Seelenstärke", "resistance", lambda c: c["pow"] + 10),
    "resilience": Skill("Zähigkeit", "resistance", lambda c: c["con"] + c["pow"]),
    "close": Skill("Nahkampf", "combat", lambda c: c["dex"] + c["str"]),
    "ranged": Skill("Fernkampf", "combat", lambda c: c["dex"] + c["int"]),
    "unarmed": Skill("Waffenloser Kampf", "combat", lambda c: c["dex"] + c["str"]),
    "personal_magic": Skill("Persönliche Magie", "magic", lambda c: c["pow"] * 3),
}

SKILL_MAX = 100

# Ab welchem Wert eine Stufe gilt, von oben nach unten.
_SKILL_LEVELS = (
    (100, "Meister"),
    (76, "Experte"),
    (51, "Veteran"),
    (26, "Lehrling"),
    (0, "Anfänger"),
)

# Die vier Ausgänge einer Probe.
CRITICAL = "kritischer Erfolg"
SUCCESS = "Erfolg"
FAILURE = "Fehlschlag"
FUMBLE = "Patzer"


def hit_points(constitution, size):
    """
    Berechnet die Trefferpunkte: die Hälfte von Konstitution plus Statur,
    aufgerundet.

    Args:
        constitution (int): Konstitution.
        size (int): Statur.

    Returns:
        int: Die Trefferpunkte bei voller Gesundheit.

    """
    return math.ceil((constitution + size) / 2)


def magic_points(power):
    """
    Berechnet die Magiepunkte: so viele wie die Seelenkraft.

    Args:
        power (int): Seelenkraft.

    Returns:
        int: Die Magiepunkte, wenn nichts verbraucht ist.

    """
    return power


def damage_modifier(strength, size):
    """
    Bestimmt den Schadensbonus aus Stärke und Statur. Er wird bei Nahkampf-
    und Wurfwaffen zum Schaden gewürfelt; schwache, kleine Figuren ziehen
    stattdessen etwas ab.

    Args:
        strength (int): Stärke.
        size (int): Statur.

    Returns:
        tuple: Anzahl und Seitenzahl der Würfel, etwa `(2, 6)` für +2W6.
        Eine negative Anzahl wird abgezogen: `(-1, 4)` ist −1W4. Ohne
        Bonus `(0, 0)`.

    """
    total = strength + size
    if total <= 10:
        return (-1, 6)
    if total <= 15:
        return (-1, 4)
    if total <= 25:
        return (0, 0)
    if total <= 30:
        return (1, 4)
    # ab 31 ein W6, je weitere 15 Punkte einer mehr
    return (1 + (total - 31) // 15, 6)


def dice_text(dice):
    """
    Schreibt Würfel so, wie sie der Spieler liest.

    Args:
        dice (tuple): Anzahl und Seitenzahl wie von `damage_modifier`.

    Returns:
        str: Etwa "+2W6", "-1W4" oder "+0".

    """
    count, sides = dice
    if not count:
        return "+0"
    return f"{count:+d}W{sides}"


def skill_base(key, characteristics):
    """
    Berechnet den Grundwert einer Fertigkeit.

    Args:
        key (str): Der Schlüssel der Fertigkeit in `SKILLS`, etwa "dodge".
        characteristics (dict): Die Charakteristiken, Kürzel zu Wert.

    Returns:
        int: Der Grundwert in Prozent.

    """
    return SKILLS[key].base(characteristics)


def skills_in_group(group):
    """
    Nennt die Fertigkeiten einer Gruppe.

    Args:
        group (str): "resistance" (Abwehr), "combat" (Kampf) oder "magic"
            (Magie).

    Returns:
        list: Die Schlüssel der Fertigkeiten, in der Reihenfolge von
        `SKILLS`.

    """
    return [key for key, skill in SKILLS.items() if skill.group == group]


def skill_level(value):
    """
    Nennt die Stufe, die einem Fertigkeitswert entspricht.

    Args:
        value (int): Der Wert in Prozent.

    Returns:
        str: "Anfänger" (bis 25), "Lehrling" (bis 50), "Veteran" (bis 75),
        "Experte" (bis 99) oder "Meister" (100).

    """
    for minimum, level in _SKILL_LEVELS:
        if value >= minimum:
            return level
    return _SKILL_LEVELS[-1][1]


def skill_test(skill, roll, modifier=0):
    """
    Wertet eine Probe aus. Sie gelingt, wenn der Wurf höchstens so hoch ist
    wie der Wert samt Zu- oder Abschlag. Zeigen beide Würfel dieselbe
    Ziffer (11, 22, … und 100, die als 00 zählt), wird aus dem Erfolg ein
    kritischer Erfolg und aus dem Fehlschlag ein Patzer.

    Sonderfälle: Ein Meister (Wert 100 ohne Zuschlag) hat immer einen
    kritischen Erfolg. Wer nur durch einen Zuschlag auf 100 kommt, schafft
    alles außer der 100, die ein Patzer bleibt. Bei 0 oder weniger gelingt
    nichts.

    Args:
        skill (int): Der Fertigkeitswert der Figur.
        roll (int): Der Wurf, 1 bis 100.
        modifier (int, optional): Zu- oder Abschlag für die Umstände.

    Returns:
        str: `CRITICAL`, `SUCCESS`, `FAILURE` oder `FUMBLE`.

    Raises:
        ValueError: Wenn der Wurf nicht zwischen 1 und 100 liegt.

    """
    if not 1 <= roll <= 100:
        raise ValueError(f"Ein W100 zeigt 1 bis 100, nicht {roll}.")
    if skill >= SKILL_MAX:
        return CRITICAL
    doubles = roll % 11 == 0 or roll == 100
    if roll <= skill + modifier and roll != 100:
        return CRITICAL if doubles else SUCCESS
    return FUMBLE if doubles else FAILURE
