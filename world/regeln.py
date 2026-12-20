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
import re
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

Folk = namedtuple("Folk", "name plural desc start points minimum maximum")


def _values(*numbers):
    """Ordnet sieben Zahlen den Charakteristiken in ihrer Reihenfolge zu."""
    return dict(zip(CHARACTERISTICS, numbers))


# Die spielbaren Völker. `desc` ist der Satz, den das Menü der Erschaffung
# bei der Wahl zeigt; ein einfacher, sachlicher Text, den der Besitzer
# überschreibt. `start` sind die Werte, mit denen die Erschaffung
# beginnt, `points` die Punkte, die der Spieler darauf verteilt, `minimum`
# und `maximum` die Grenzen bei der Erschaffung. Menschen beginnen überall
# niedrig und formen sich frei; Elfen beginnen bei ihren Durchschnittswerten
# und haben wenig Spielraum.
FOLKS = {
    "mensch": Folk(
        name="Mensch",
        plural="Menschen",
        desc="Menschen beginnen überall gleich und verteilen viele Punkte frei.",
        start=_values(8, 8, 8, 8, 8, 8, 8),
        points=40,
        minimum=_values(3, 3, 3, 8, 8, 3, 3),
        maximum=_values(18, 18, 18, 18, 18, 18, 18),
    ),
    "elf": Folk(
        name="Elf",
        plural="Elfen",
        desc="Elfen sind gewandt und haben viel Seelenkraft, aber wenig Spielraum bei der"
        " Erschaffung.",
        start=_values(10, 11, 17, 10, 17, 13, 11),
        points=10,
        minimum=_values(5, 3, 9, 5, 9, 8, 3),
        maximum=_values(15, 18, 24, 15, 24, 18, 18),
    ),
}

DEFAULT_FOLK = "mensch"

# Punkte, die bei der Erschaffung auf die Fertigkeiten einer Gruppe verteilt
# werden, und wie viele davon höchstens in eine einzelne Fertigkeit gehen.
SKILL_POINTS = {"resistance": 50, "combat": 50}
SKILL_POINTS_EACH = 30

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

# Die Zonen des Körpers. Jede ist ein Platz für ein Rüstungsteil, und jeder
# Treffer landet in genau einer: Nur das Teil dort schützt (Entscheidung des
# Besitzers, 09.12.2026). Das Regelwerk kennt keine Zonen, nur eine Rüstung
# für den ganzen Körper; die Werte eines Teils liegen auf derselben Skala.
ZONES = {"kopf": "Kopf", "torso": "Torso", "arme": "Arme", "beine": "Beine"}
# Wie oft ein Treffer in welcher Zone landet, in Prozent; zusammen 100.
ZONE_CHANCES = (("torso", 40), ("beine", 30), ("arme", 20), ("kopf", 10))
# Wie eine Kampfmeldung die Zone nennt: "trifft dich am Arm".
ZONE_PHRASES = {"kopf": "am Kopf", "torso": "am Torso", "arme": "am Arm", "beine": "am Bein"}
# Die Stufen der Rüstung: Vorsilbe der Prototypen zu dem Wert, mit dem ein
# Teil dieser Stufe schützt. Bisher 1 bis 6, nach oben offen. Die Werte ab
# Leder sind die des Regelwerks für die ganze Rüstung; Stoff ist neu.
ARMOUR_GRADES = {"STOFF": 1, "LEDER": 2, "RING": 3, "SCHUPPEN": 4, "KETTEN": 5, "PLATTEN": 6}

# Wo eine Figur Ausrüstung führt oder trägt: Name des Platzes zu seiner Art.
# Eine Waffe oder ein Schild braucht einen oder zwei Plätze der Art "hand",
# ein Rüstungsteil den Platz seiner Zone.
# Kleidung und Schmuck sind etwas anderes als Rüstung (Entscheidung des
# Besitzers, 20.12.2026): Man trägt sie zusätzlich, an eigenen Plätzen. Je
# Platz seine Art und wie `ausrüstung` ihn nennt. Von einer Art kann es
# mehrere Plätze geben: zwei Kleidungsstücke am Torso (Hemd und Jacke),
# zwei Ringe, zwei Bänder. Ein Stück nimmt den ersten freien Platz seiner
# Art. Die Art eines Kleidungsstücks ist CLOTHING_PREFIX und die Zone.
CLOTHING_PREFIX = "kleidung_"
WEAR_SLOTS = {
    "kleidung_kopf": ("kleidung_kopf", "Kleidung Kopf"),
    "kleidung_torso": ("kleidung_torso", "Kleidung Torso"),
    "kleidung_torso_2": ("kleidung_torso", "Kleidung Torso, darüber"),
    "kleidung_arme": ("kleidung_arme", "Kleidung Arme"),
    "kleidung_beine": ("kleidung_beine", "Kleidung Beine"),
    "hals": ("hals", "Hals"),
    "finger_1": ("finger", "Finger"),
    "finger_2": ("finger", "Finger"),
    "handgelenk_1": ("handgelenk", "Handgelenk"),
    "handgelenk_2": ("handgelenk", "Handgelenk"),
}
# Die Arten: Kleidung je Zone, und Schmuck.
CLOTHING_TYPES = {f"{CLOTHING_PREFIX}{zone}": f"Kleidung {name}" for zone, name in ZONES.items()}
JEWELLERY_TYPES = {"hals": "Hals", "finger": "Finger", "handgelenk": "Handgelenk"}
SLOT_TYPES = {"hand": "Hand", **ZONES, **CLOTHING_TYPES, **JEWELLERY_TYPES}
DEFAULT_SLOTS = {
    "haupthand": "hand",
    "nebenhand": "hand",
    **{zone: zone for zone in ZONES},
    **{name: slot_type for name, (slot_type, _label) in WEAR_SLOTS.items()},
}

# Kampf. Eine Kampfrunde dauert COMBAT_ROUND Sekunden (das Regelwerk nennt
# fünf; drei spielen sich flüssiger). Jede weitere Abwehr in derselben
# Runde ist um DEFENCE_PENALTY schwerer.
COMBAT_ROUND = 3
DEFENCE_PENALTY = 20
# Wer waffenlos kämpft, schlägt mit der Faust.
UNARMED_DAMAGE = "1W4"

# Wer gestorben und zurückgekehrt ist, wird so viele Sekunden lang von
# keinem Gegner von selbst angegriffen.
REVIVE_GRACE = 60

# Die Ausgänge eines Angriffs.
MISS = "verfehlt"
BLOCKED = "abgewehrt"
HIT = "Treffer"
HIT_MAX = "Volltreffer"

# Erholung. Außerhalb eines Kampfs kehren Trefferpunkte und Magiepunkte
# von selbst zurück, immer ein Punkt auf einmal. RECOVERY_BASE geteilt durch
# ein Viertel der Charakteristik (Konstitution oder Seelenkraft) ergibt die
# Sekunden bis zum nächsten Punkt.
# Mit 120 wartet eine Figur mit Konstitution 12 genau 40 Sekunden je Punkt
# und ist von null nach etwa acht Minuten wieder voll (Entscheidung des
# Besitzers, 09.12.2026; vorher 60, das war beim Spielen viel zu schnell).
RECOVERY_BASE = 120

# Rohstoffe für das Handwerk: Schlüssel zu Namen. Der Schlüssel ist zugleich
# die Marke, die ein Rohstoff in der Gruppe MATERIAL_CATEGORY trägt; das ist
# die Gruppe, in der Evennias Contrib `crafting` Zutaten sucht.
MATERIALS = {
    "eisen": "Eisen",
    "holz": "Holz",
    "leder": "Leder",
    "stoff": "Stoff",
    "fell": "Fell",
    "chitin": "Chitin",
    "seide": "Seide",
    "eisenerz": "Eisenerz",
    "kraut": "Kräuter",
    "gemuese": "Gemüse",
    "edelstein": "Edelstein",
}
MATERIAL_CATEGORY = "crafting_material"
TOOL_CATEGORY = "crafting_tool"
# Das Wort für ein unbrauchbar gewordenes Stück, wenn sein Prototyp keines nennt.
RUINED_DEFAULT = "zerstört"

# Leichen. Nach so vielen Sekunden zerfällt eine Leiche; was in ihr lag,
# liegt dann offen am Boden.
CORPSE_DECAY = 300

# Erfahrung und Stufen. Die erste Stufe kostet XP_FIRST Erfahrung, jede
# weitere das XP_FACTOR-fache der vorigen (als Bruch, damit mit ganzen
# Zahlen gerechnet wird); eine Obergrenze gibt es nicht. Jede Stufe bringt
# GROWTH_PER_LEVEL Wachstumspunkte und LEVEL_BONUS Fünftel des Grundwerts
# an Trefferpunkten und Magiepunkten dazu.
XP_FIRST = 100
XP_FACTOR = (3, 2)
GROWTH_PER_LEVEL = 5
LEVEL_BONUS = 1
# Ein Gegner ist je Stufe, die er unter dem Sieger liegt, so viele Zehntel
# weniger Erfahrung wert, mindestens aber ein Zehntel.
XP_DROP_PER_LEVEL = 2
# Eine Niederlage kostet diesen Teil der Erfahrung der laufenden Stufe.
XP_LOSS_DIVISOR = 4

# Steigern. Was +5 % in einer Fertigkeit kosten, je nach ihrem Wert (bis
# einschließlich), und was der letzte Schritt auf 100 kostet.
SKILL_STEP = 5
SKILL_COSTS = ((25, 1), (50, 2), (75, 3), (99, 5))
SKILL_MASTER_COST = 10
CHARACTERISTIC_COST = 5
# So weit darf eine Charakteristik über die Grenze der Erschaffung steigen.
CHARACTERISTIC_GROWTH = 3
# Die Statur wächst nie.
FIXED_CHARACTERISTICS = ("siz",)

_DICE = re.compile(r"([0-9]+)W([0-9]+)([+-][0-9]+)?")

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

# Handwerk: Fertigkeiten, die nicht aus den Charakteristiken kommen und nicht
# mit Wachstumspunkten steigen, sondern bei null beginnen und durch Gebrauch
# wachsen. Schlüssel zu Namen.
CRAFTS = {
    "hunting": "Jagen",
    "woodcutting": "Holzfällen",
    "mining": "Bergbau",
    "herbalism": "Kräuterkunde",
    "harvesting": "Ernten",
    "huntcraft": "Jagdhandwerk",
    "tailoring": "Schneidern",
    "smithing": "Schmieden",
    "cooking": "Kochen",
    "alchemy": "Alchemie",
}
# Erfahrung im Handwerk je Versuch, nach dem Ausgang der Probe. Ein Prozent
# mehr kostet 1 Erfahrung, je volle CRAFT_COST_STEP Prozent des Werts 1 mehr.
CRAFT_XP = {CRITICAL: 3, SUCCESS: 2, FAILURE: 1, FUMBLE: 0}
CRAFT_COST_STEP = 10
# Welches Eigenschaftswort ein gewonnenes Stück nach dem Ausgang der Probe
# bekommt; bei einem Patzer gibt es nichts.
HARVEST_QUALITY = {CRITICAL: "makellos", SUCCESS: "", FAILURE: "zerschnitten"}
# Die Marke des Werkzeugs zum Verwerten, in der Gruppe TOOL_CATEGORY.
HUNTING_TOOL = "jagdmesser"

# Gilden. Jedes Handwerk gehört zu einer Gilde; eine Gilde hat ein oder
# mehrere Sammelhandwerke und ein Herstellungshandwerk (docs/rohstoffe.md). Mitglied ist, wer den Schlüssel der Gilde als Marke in
# der Gruppe GUILD_CATEGORY trägt, im Spiel gesetzt mit
# `tag me = <gilde>:gilde`. Evennia schreibt Marken klein, deshalb sind es
# die Schlüssel auch. Je Gilde der Name, wie Spieler ihn lesen, und die
# Handwerke, die es schon gibt (Schlüssel von CRAFTS).
GUILD_CATEGORY = "gilde"
HUNTERS = "jäger"
TAILORS = "schneider"
SMITHS = "schmiede"
COOKS = "köche"
ALCHEMISTS = "alchemisten"
GUILDS = {
    HUNTERS: {"name": "Jägergilde", "crafts": ("hunting", "woodcutting", "huntcraft")},
    TAILORS: {"name": "Schneider", "crafts": ("tailoring",)},
    SMITHS: {"name": "Schmiede", "crafts": ("mining", "smithing")},
    COOKS: {"name": "Köche", "crafts": ("harvesting", "cooking")},
    ALCHEMISTS: {"name": "Alchemisten", "crafts": ("herbalism", "alchemy")},
}
# So vielen Gilden kann eine Figur höchstens angehören (Entscheidung des
# Besitzers). Beigetreten wird im Gespräch mit einem Gildenmeister.
MAX_GUILDS = 2
# Woraus die Schneider ihre Rüstung machen.
TAILOR_MATERIALS = ("stoff", "leder")

# Die Sammelbefehle an Vorkommen (`commands/handwerk.py`). Je Verb das
# Handwerk, das die Probe prüft und das wächst, die Gilde, die den Befehl
# hat, das Werkzeug (eine Marke in der Gruppe TOOL_CATEGORY, oder None) und
# zwei Formen des Verbs für Meldungen. Welche Gilden ein Vorkommen sehen und
# sammeln dürfen, sagt das Vorkommen selbst; das Verb sagt nur, was trainiert
# wird.
GATHERING = {
    "hacke": {
        "craft": "woodcutting",
        "guild": HUNTERS,
        "tool": "axt",
        "infinitive": "hacken",
        "you": "hackst",
    },
    "schürfe": {
        "craft": "mining",
        "guild": SMITHS,
        "tool": "spitzhacke",
        "infinitive": "schürfen",
        "you": "schürfst",
    },
    "pflücke": {
        "craft": "herbalism",
        "guild": ALCHEMISTS,
        "tool": None,
        "infinitive": "pflücken",
        "you": "pflückst",
    },
    "ernte": {
        "craft": "harvesting",
        "guild": COOKS,
        "tool": None,
        "infinitive": "ernten",
        "you": "erntest",
    },
}
# Welches Eigenschaftswort ein gesammeltes Stück nach dem Ausgang der Probe
# bekommt; bei einem Patzer gibt es nichts.
GATHER_QUALITY = {CRITICAL: "erstklassig", SUCCESS: "", FAILURE: "minderwertig"}

# Herstellen (`commands/herstellen.py`, Rezepte in `world/rezepte.py`). Je
# Verb das Herstellungshandwerk, das die Probe prüft und das wächst, die
# Gilde, die den Befehl hat, und zwei Formen des Verbs für Meldungen. Eine
# Gilde hat ein Herstellungshandwerk, aber womöglich mehrere Verben; jedes
# Rezept gehört zu einem Verb. Die Güte des Erzeugnisses folgt dem Ausgang
# der Probe wie beim Sammeln (GATHER_QUALITY).
# Herstellen dauert: Ein Rezept läuft in Schritten ab, über CRAFT_DURATION
# Sekunden verteilt, wenn es keine eigene Dauer nennt.
CRAFT_DURATION = 10
# Herstellen bringt Erfahrung für die Stufe der Figur, Sammeln und
# Verwerten nicht (Entscheidung des Besitzers, 14.12.2026). Jedes Rezept
# hat einen Wert und eine Stufe wie ein Gegner; ohne Angabe diese. Die
# Werte liegen unter denen passender Gegner (eine Ratte ist 5 wert), damit
# Kämpfen der schnellere Weg bleibt.
RECIPE_XP = 2
RECIPE_LEVEL = 1
CRAFTING = {
    "gerbe": {"craft": "huntcraft", "guild": HUNTERS, "infinitive": "gerben", "you": "gerbst"},
    "fertige": {
        "craft": "huntcraft",
        "guild": HUNTERS,
        "infinitive": "fertigen",
        "you": "fertigst",
    },
    "nähe": {"craft": "tailoring", "guild": TAILORS, "infinitive": "nähen", "you": "nähst"},
    "schmelze": {
        "craft": "smithing",
        "guild": SMITHS,
        "infinitive": "schmelzen",
        "you": "schmilzt",
    },
    "schmiede": {
        "craft": "smithing",
        "guild": SMITHS,
        "infinitive": "schmieden",
        "you": "schmiedest",
    },
    "koche": {"craft": "cooking", "guild": COOKS, "infinitive": "kochen", "you": "kochst"},
    "braue": {"craft": "alchemy", "guild": ALCHEMISTS, "infinitive": "brauen", "you": "braust"},
}
# Werkzeug zum Herstellen trägt man bei sich, eine Werkstatt steht im Raum.
# Beides sind Marken in der Gruppe TOOL_CATEGORY; hier ihre Namen für
# Meldungen und die Liste der Rezepte.
CRAFT_TOOLS = {
    "jagdmesser": "Jagdmesser",
    "kochtopf": "Kochtopf",
    "kessel": "Kessel",
    "naehnadel": "Nähnadel",
    "schmiedehammer": "Schmiedehammer",
}
WORKSHOPS = {"feuerstelle": "Feuerstelle", "esse": "Esse", "gerbbottich": "Gerbbottich"}
# Bei Essen und Tränken wirkt die Güte: Mit diesem Faktor ändern sich
# `nutrition`, `hydration`, `restores` und die Dauer von `effect`
# (`with_quality`). Bei Ausrüstung ändert die Güte vorerst nur den Namen.
QUALITY_FACTORS = {"erstklassig": 1.5, "minderwertig": 0.5}


def _with_level(base, level):
    """Hebt einen Grundwert um den Zuschlag der Stufen an, aufgerundet."""
    return -(-base * (5 + LEVEL_BONUS * (level - 1)) // 5)


def hit_points(constitution, size, level=1):
    """
    Berechnet die Trefferpunkte: die Hälfte von Konstitution plus Statur,
    aufgerundet, und je Stufe über der ersten ein Fünftel davon dazu.

    Args:
        constitution (int): Konstitution.
        size (int): Statur.
        level (int, optional): Die Stufe der Figur.

    Returns:
        int: Die Trefferpunkte bei voller Gesundheit.

    """
    return _with_level(math.ceil((constitution + size) / 2), level)


def magic_points(power, level=1):
    """
    Berechnet die Magiepunkte: so viele wie die Seelenkraft, und je Stufe
    über der ersten ein Fünftel davon dazu.

    Args:
        power (int): Seelenkraft.
        level (int, optional): Die Stufe der Figur.

    Returns:
        int: Die Magiepunkte, wenn nichts verbraucht ist.

    """
    return _with_level(power, level)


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

    Sonderfälle: Ein Meister (Wert 100 ohne Zuschlag) scheitert nie, auch
    nicht mit der 100; kritisch ist sein Erfolg aber wie bei allen nur mit
    einem Pasch. (Das Regelwerk gibt ihm immer einen kritischen Erfolg; im
    Kampf ohne Spielleiter wäre das jeder Schlag ein Volltreffer.) Wer nur
    durch einen Zuschlag auf 100 kommt, schafft alles außer der 100, die
    ein Patzer bleibt. Bei 0 oder weniger gelingt nichts.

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
    doubles = roll % 11 == 0 or roll == 100
    if skill >= SKILL_MAX or (roll <= skill + modifier and roll != 100):
        return CRITICAL if doubles else SUCCESS
    return FUMBLE if doubles else FAILURE


def _missing_points(missing):
    """Sagt dem Spieler, wie viele Punkte für seinen Wunsch fehlen."""
    if missing == 1:
        return "Dafür fehlt dir 1 Punkt."
    return f"Dafür fehlen dir {missing} Punkte."


def characteristic_points_left(folk, values):
    """
    Zählt, wie viele Punkte bei der Erschaffung noch zu verteilen sind.

    Args:
        folk (str): Der Schlüssel des Volks in `FOLKS`.
        values (dict): Die jetzigen Charakteristiken, Kürzel zu Wert.

    Returns:
        int: Die übrigen Punkte. Wer einen Wert unter den Startwert senkt,
        bekommt die Punkte dafür zurück.

    """
    start = FOLKS[folk].start
    return FOLKS[folk].points - sum(values[key] - start[key] for key in CHARACTERISTICS)


def characteristic_problem(folk, values, key, new_value):
    """
    Prüft, ob eine Charakteristik bei der Erschaffung auf einen Wert
    gesetzt werden darf.

    Args:
        folk (str): Der Schlüssel des Volks in `FOLKS`.
        values (dict): Die jetzigen Charakteristiken, Kürzel zu Wert.
        key (str): Das Kürzel der Charakteristik, die sich ändern soll.
        new_value (int): Der gewünschte Wert.

    Returns:
        str: Was dagegen spricht, oder ein leerer Text, wenn es geht.

    """
    name = CHARACTERISTICS[key]
    minimum, maximum = FOLKS[folk].minimum[key], FOLKS[folk].maximum[key]
    if not minimum <= new_value <= maximum:
        return f"{name} liegt bei {FOLKS[folk].plural} zwischen {minimum} und {maximum}."
    missing = (new_value - values[key]) - characteristic_points_left(folk, values)
    if missing > 0:
        return _missing_points(missing)
    return ""


def skill_points_left(group, points):
    """
    Zählt, wie viele Punkte einer Fertigkeitsgruppe noch zu verteilen sind.

    Args:
        group (str): Die Gruppe, ein Schlüssel von `SKILL_POINTS`.
        points (dict): Die schon verteilten Punkte, Fertigkeit zu Punkten.

    Returns:
        int: Die übrigen Punkte.

    """
    return SKILL_POINTS[group] - sum(points[key] for key in skills_in_group(group))


def skill_points_problem(points, key, new_points):
    """
    Prüft, ob bei der Erschaffung so viele Punkte in eine Fertigkeit gehen
    dürfen.

    Args:
        points (dict): Die schon verteilten Punkte, Fertigkeit zu Punkten.
        key (str): Der Schlüssel der Fertigkeit, die sich ändern soll.
        new_points (int): Die gewünschten Punkte in dieser Fertigkeit.

    Returns:
        str: Was dagegen spricht, oder ein leerer Text, wenn es geht.

    """
    if not 0 <= new_points <= SKILL_POINTS_EACH:
        return f"In eine Fertigkeit gehen 0 bis {SKILL_POINTS_EACH} Punkte."
    missing = (new_points - points[key]) - skill_points_left(SKILLS[key].group, points)
    if missing > 0:
        return _missing_points(missing)
    return ""


def parse_dice(text):
    """
    Liest eine Würfelangabe, wie sie an Waffen steht.

    Args:
        text (str): Etwa "1W8", "2W8" oder "1W4+1".

    Returns:
        tuple: Anzahl, Seitenzahl und fester Zuschlag, etwa `(1, 4, 1)`.

    Raises:
        ValueError: Wenn der Text keine Würfelangabe ist.

    """
    match = _DICE.fullmatch(text.strip().upper())
    if not match:
        raise ValueError(f"„{text}“ ist keine Würfelangabe wie 1W8 oder 1W4+1.")
    count, sides, bonus = match.groups()
    return int(count), int(sides), int(bonus or 0)


def choose_slots(slots, slot_type, needed, wanted=None):
    """
    Bestimmt, an welche Plätze ein Ausrüstungsstück kommt.

    Args:
        slots (dict): Die Plätze der Figur in ihrer Reihenfolge: Name zu
            einem Paar aus Art und Belegung, etwa
            `{"haupthand": ("hand", False), …}`; die Belegung ist wahr,
            wenn dort schon etwas ist.
        slot_type (str): Die Art von Platz, die das Stück braucht.
        needed (int): Wie viele Plätze es braucht.
        wanted (list, optional): Vom Spieler genannte Plätze. Ohne Angabe
            werden die ersten freien der passenden Art genommen.

    Returns:
        tuple: Die Liste der Plätze und ein Text. Geht es nicht, ist die
        Liste leer und der Text sagt, warum; sonst ist der Text leer.

    """
    kind = SLOT_TYPES.get(slot_type, slot_type)
    fitting = [name for name, (type_, _used) in slots.items() if type_ == slot_type]
    if len(fitting) < needed:
        return [], "Dafür fehlt dir der passende Platz am Körper."
    if wanted:
        for name in wanted:
            if name not in slots:
                return [], f"Einen Platz „{name}“ hast du nicht."
            if name not in fitting:
                return [], f"Das gehört nicht an den Platz {name.capitalize()}."
            if slots[name][1]:
                return [], f"Der Platz {name.capitalize()} ist schon belegt."
        if len(set(wanted)) != needed:
            return [], f"Dafür brauchst du genau {needed} Plätze der Art {kind}."
        return list(wanted), ""
    free = [name for name in fitting if not slots[name][1]]
    if len(free) >= needed:
        return free[:needed], ""
    if slot_type != "hand":
        return [], "Dort trägst du schon etwas."
    if needed > 1:
        return [], "Dafür brauchst du beide Hände frei."
    return [], "Du hast keine Hand frei."


def armour_set(grade):
    """
    Nennt die Prototypen einer vollen Rüstung einer Stufe, ein Teil je Zone.

    Args:
        grade (str): Die Stufe, ein Schlüssel von `ARMOUR_GRADES`.

    Returns:
        tuple: Die Namen der Prototypen in `world/prototypes.py`, etwa
        `("LEDER_KOPF", "LEDER_TORSO", "LEDER_ARME", "LEDER_BEINE")`.

    """
    return tuple(f"{grade}_{zone.upper()}" for zone in ZONES)


def hit_zone(rolled):
    """
    Bestimmt, in welcher Zone ein Treffer landet.

    Args:
        rolled (int): Ein Wurf mit dem W100.

    Returns:
        str: Die Zone, ein Schlüssel von `ZONES`, nach den Häufigkeiten in
        `ZONE_CHANCES`.

    """
    limit = 0
    for zone, chance in ZONE_CHANCES:
        limit += chance
        if rolled <= limit:
            return zone
    return ZONE_CHANCES[-1][0]


def recovery_interval(characteristic):
    """
    Berechnet, wie lange eine Figur auf den nächsten Punkt wartet, wenn sie
    sich erholt. Zähe Figuren erholen sich schneller.

    Args:
        characteristic (int): Konstitution für Trefferpunkte, Seelenkraft
            für Magiepunkte.

    Returns:
        int: Die Sekunden bis zum nächsten Punkt, mindestens 1.

    """
    return max(1, round(RECOVERY_BASE / max(1, math.ceil(characteristic / 4))))


def best_defence(dodge, parry):
    """
    Wählt die Abwehr gegen einen Angriff: die mit dem höheren Wert, bei
    Gleichstand die Parade.

    Args:
        dodge (int): Der Wert im Ausweichen.
        parry (int): Der Wert, mit dem die Figur pariert.

    Returns:
        tuple: Die Art ("parry" oder "dodge") und ihr Wert.

    """
    return ("parry", parry) if parry >= dodge else ("dodge", dodge)


def resolve_attack(attack, defence=None, parry=False):
    """
    Wertet einen Angriff gegen eine Abwehr aus.

    Args:
        attack (str): Der Ausgang der Probe des Angreifers, eine der
            Konstanten `CRITICAL`, `SUCCESS`, `FAILURE`, `FUMBLE`.
        defence (str, optional): Der Ausgang der Probe des Verteidigers.
            `None`, wenn er sich nicht wehrt oder nicht wehren kann.
        parry (bool, optional): Ob die Abwehr eine Parade ist (sonst
            Ausweichen). Nur eine kritische Parade bringt den Angreifer
            aus dem Tritt.

    Returns:
        tuple: Der Ausgang (`MISS`, `BLOCKED`, `HIT` oder `HIT_MAX`), ob
        der Angreifer patzt und ob der Verteidiger patzt. `HIT_MAX` heißt
        höchster Schaden, und die Rüstung zählt nicht.

    """
    if attack in (FAILURE, FUMBLE):
        return MISS, attack == FUMBLE, False
    defender_fumbles = defence == FUMBLE
    if attack == CRITICAL:
        return (HIT if defence == CRITICAL else HIT_MAX), False, defender_fumbles
    if defence in (SUCCESS, CRITICAL):
        return BLOCKED, parry and defence == CRITICAL, False
    return HIT, False, defender_fumbles


def max_damage(weapon, modifier):
    """
    Berechnet den höchsten Schaden eines Angriffs, wie ihn ein Volltreffer
    anrichtet.

    Args:
        weapon (tuple): Die Würfel der Waffe wie von `parse_dice`.
        modifier (tuple): Der Schadensbonus wie von `damage_modifier`.

    Returns:
        int: Der Schaden vor Abzug der Rüstung, mindestens 1.

    """
    count, sides, bonus = weapon
    modifier_count, modifier_sides = modifier
    # der günstigste Wurf: alle Würfel oben, ein Abzug nur 1 je Würfel
    best_modifier = modifier_count * modifier_sides if modifier_count > 0 else modifier_count
    return max(1, count * sides + bonus + best_modifier)


def damage_taken(weapon_roll, modifier_roll, armour):
    """
    Berechnet, wie viele Trefferpunkte ein Treffer kostet.

    Args:
        weapon_roll (int): Der gewürfelte Schaden der Waffe.
        modifier_roll (int): Der gewürfelte Schadensbonus; negativ bei
            schwachen Figuren.
        armour (int): Die Rüstungspunkte des Getroffenen.

    Returns:
        int: Der Schaden. Ein Treffer richtet vor der Rüstung mindestens
        1 an; die Rüstung kann ihn ganz abfangen.

    """
    return max(0, max(1, weapon_roll + modifier_roll) - armour)


def xp_for_next(level):
    """
    Nennt, wie viel Erfahrung eine Figur für die nächste Stufe sammeln muss.

    Args:
        level (int): Ihre jetzige Stufe.

    Returns:
        int: Die Erfahrung von dieser Stufe bis zur nächsten.

    """
    up, down = XP_FACTOR
    need = XP_FIRST * up ** (level - 1)
    return (2 * need + down ** (level - 1)) // (2 * down ** (level - 1))


def xp_award(value, opponent_level, level, sharers=1):
    """
    Berechnet, wie viel Erfahrung ein Sieg bringt.

    Args:
        value (int): Was der Gegner wert ist.
        opponent_level (int): Die Stufe des Gegners.
        level (int): Die Stufe dessen, der die Erfahrung bekommt.
        sharers (int, optional): Wie viele sich den Sieg teilen.

    Returns:
        int: Die Erfahrung, mindestens 1, wenn der Gegner etwas wert ist.

    """
    if value <= 0:
        return 0
    tenths = max(1, 10 - XP_DROP_PER_LEVEL * max(0, level - opponent_level))
    return max(1, round(value * tenths / (10 * sharers)))


def recipe_xp(outcome, value, recipe_level, level):
    """
    Berechnet, wie viel Erfahrung für die Stufe ein hergestelltes Stück
    bringt. Es zählt nur, was gelungen ist; ein minderwertiges Stück oder
    ein Patzer bringt nichts. Wie bei Gegnern ist ein Rezept je Stufe, die
    es unter der Figur liegt, weniger wert, mindestens ein Zehntel.

    Args:
        outcome (str): Der Ausgang der Probe.
        value (int): Was das Rezept wert ist.
        recipe_level (int): Die Stufe des Rezepts.
        level (int): Die Stufe der Figur.

    Returns:
        int: Die Erfahrung.

    """
    if outcome not in (CRITICAL, SUCCESS):
        return 0
    return xp_award(value, recipe_level, level)


def xp_loss(xp):
    """
    Berechnet, wie viel Erfahrung eine Niederlage kostet.

    Args:
        xp (int): Die in der laufenden Stufe gesammelte Erfahrung.

    Returns:
        int: Der Verlust; eine Stufe geht nie verloren.

    """
    return xp // XP_LOSS_DIVISOR


def skill_step(value):
    """
    Nennt den nächsten Schritt beim Steigern einer Fertigkeit.

    Args:
        value (int): Ihr jetziger Wert.

    Returns:
        tuple: Der neue Wert und was er an Wachstumspunkten kostet; `None`,
        wenn die Fertigkeit schon auf dem Höchstwert steht.

    """
    if value >= SKILL_MAX:
        return None
    new_value = min(SKILL_MAX, value + SKILL_STEP)
    if new_value == SKILL_MAX:
        return new_value, SKILL_MASTER_COST
    return new_value, next(cost for limit, cost in SKILL_COSTS if value <= limit)


def characteristic_cap(folk, key):
    """
    Nennt, wie hoch eine Charakteristik durch Steigern werden kann.

    Args:
        folk (str): Der Schlüssel des Volks in `FOLKS`.
        key (str): Das Kürzel der Charakteristik.

    Returns:
        int: Die Grenze; für eine Charakteristik, die nie wächst, 0.

    """
    if key in FIXED_CHARACTERISTICS:
        return 0
    return FOLKS[folk].maximum[key] + CHARACTERISTIC_GROWTH


def craft_cost(value):
    """
    Nennt, wie viel Erfahrung das nächste Prozent in einem Handwerk kostet.

    Args:
        value (int): Der jetzige Wert in Prozent.

    Returns:
        int: Die Erfahrung für ein Prozent mehr.

    """
    return 1 + value // CRAFT_COST_STEP


def craft_progress(value, xp, gained):
    """
    Schreibt einem Handwerk Erfahrung gut und rechnet aus, wie weit es
    dadurch steigt.

    Args:
        value (int): Der jetzige Wert in Prozent.
        xp (int): Die schon für das nächste Prozent gesammelte Erfahrung.
        gained (int): Die neue Erfahrung.

    Returns:
        tuple: Der neue Wert und die für das nächste Prozent gesammelte
        Erfahrung. Bei 100 ist Schluss, überzählige Erfahrung verfällt.

    """
    xp += gained
    while value < SKILL_MAX and xp >= craft_cost(value):
        xp -= craft_cost(value)
        value += 1
    return (value, xp) if value < SKILL_MAX else (SKILL_MAX, 0)


def crafts_of(guilds):
    """
    Nennt die Handwerke, die zu den gegebenen Gilden gehören.

    Args:
        guilds (list): Schlüssel von GUILDS.

    Returns:
        list: Schlüssel von CRAFTS, in der Reihenfolge der Gilden.

    """
    return [craft for guild in guilds for craft in GUILDS[guild]["crafts"]]


def join_problem(guilds, guild):
    """
    Sagt, was dagegen spricht, dass eine Figur einer Gilde beitritt.

    Args:
        guilds (list): Die Gilden, in denen sie schon ist.
        guild (str): Die Gilde, der sie beitreten will, ein Schlüssel von
            GUILDS.

    Returns:
        str: Der Grund, oder ein leerer Text, wenn nichts dagegen spricht.

    """
    if guild not in GUILDS:
        return "Diese Gilde gibt es nicht."
    if guild in guilds:
        return f"Du bist schon Mitglied der {GUILDS[guild]['name']}."
    if len(guilds) >= MAX_GUILDS:
        return f"Du gehörst schon {MAX_GUILDS} Gilden an; mehr geht nicht."
    return ""


def guild_lock(guild):
    """
    Baut die Sperre für einen Befehl, den nur Mitglieder einer Gilde haben.
    Evennias Sperrfunktion `tag` prüft dafür die Marke an der Figur.

    Args:
        guild (str): Ein Schlüssel von GUILDS.

    Returns:
        str: Die Sperre, etwa "cmd:tag(jäger, gilde)".

    """
    return f"cmd:tag({guild}, {GUILD_CATEGORY})"


def gear_guild(material, ranged=False):
    """
    Nennt die Gilde, die ein Ausrüstungsstück herstellt; nur ihre
    Mitglieder dürfen es zerlegen. Fernwaffen macht die Jägergilde, Rüstung
    aus Stoff und Leder die Schneider, alles andere die Schmiede: Metall,
    Nahkampfwaffen aus Holz und Schilde.

    Args:
        material (str or None): Der Rohstoff des Stücks, ein Schlüssel von
            MATERIALS.
        ranged (bool, optional): Ob es eine Fernwaffe ist.

    Returns:
        str: Ein Schlüssel von GUILDS.

    """
    if ranged:
        return HUNTERS
    if material in TAILOR_MATERIALS:
        return TAILORS
    return SMITHS


# Wie die Güte eines Rohstoffs seinen Preis beim Ankauf ändert: die Wörter
# aus GATHER_QUALITY und HARVEST_QUALITY zu ihrem Faktor.
PRICE_FACTORS = {"erstklassig": 1.5, "makellos": 1.5, "minderwertig": 0.5, "zerschnitten": 0.5}


def purchase_price(price, adjective=None):
    """
    Was ein Händler für ein Stück zahlt, nach seiner Güte: für
    Erstklassiges das Anderthalbfache, für Minderwertiges die Hälfte.

    Args:
        price (int): Der Preis für normale Güte.
        adjective (str, optional): Die Eigenschaftswörter des Stücks, etwa
            "erstklassig" oder "zerbrochen alt".

    Returns:
        int: Der Preis, kaufmännisch gerundet, mindestens 1.

    """
    factor = 1.0
    for word in (adjective or "").split():
        factor = PRICE_FACTORS.get(word, factor)
    return max(1, _scaled(price, factor))


def missing_inputs(needed, carried):
    """
    Nennt, was für ein Rezept fehlt. Jedes Ding deckt höchstens einen
    Bedarf, auch wenn es mehrere Marken trägt; so zählt auch Evennias
    Contrib `crafting`.

    Args:
        needed (list): Die verlangten Marken; was mehrfach gebraucht wird,
            steht mehrfach darin.
        carried (list): Je vorhandenem Ding die Liste seiner Marken.

    Returns:
        list: Paare aus Marke und fehlender Anzahl, in der Reihenfolge von
        `needed`; leer, wenn nichts fehlt.

    """
    left = [list(tags) for tags in carried]
    missing = {}
    for tag in needed:
        for tags in left:
            if tag in tags:
                left.remove(tags)
                break
        else:
            missing[tag] = missing.get(tag, 0) + 1
    return list(missing.items())


def _scaled(value, factor):
    """Ändert eine Zahl um einen Faktor, kaufmännisch gerundet."""
    return int(value * factor + 0.5)


def with_quality(values, quality):
    """
    Rechnet aus, wie die Güte die Werte von Essen oder einem Trank ändert:
    `nutrition`, `hydration`, die Punkte in `restores` und die Dauer von
    `effect`. Was die Wirkung tut, bleibt gleich; sie hält nur länger oder
    kürzer.

    Args:
        values (dict): Die Werte des Dings; was fehlt oder None ist, bleibt
            unberührt.
        quality (str): Das Eigenschaftswort der Güte, ein Schlüssel von
            QUALITY_FACTORS; alles andere ändert nichts.

    Returns:
        dict: Nur die geänderten Werte, als neue Wörterbücher.

    """
    factor = QUALITY_FACTORS.get(quality)
    if not factor:
        return {}
    changed = {}
    for key in ("nutrition", "hydration"):
        if values.get(key) is not None:
            changed[key] = _scaled(values[key], factor)
    if values.get("restores"):
        changed["restores"] = {
            pool: _scaled(points, factor) for pool, points in values["restores"].items()
        }
    effect = values.get("effect")
    if effect and effect.get("duration"):
        changed["effect"] = {**effect, "duration": _scaled(effect["duration"], factor)}
    return changed


# Hunger und Durst. Zwei Vorräte an der Spielerfigur, Sättigung ("food")
# und Wasser ("water"), je von NEED_MAX (voll) bis 0. Sie sinken mit der
# Zeit, solange jemand die Figur spielt, und mit jeder Tat. Je Stufe sinken
# die Charakteristiken des Vorrats auf einen Anteil (Multiplikator):
# Hunger trifft die körperlichen, Durst die geistigen; die Größe bleibt.
# Je Stufe: ab welchem Stand sie gilt, ihr Name, der Anteil, die Meldung,
# wenn man in sie abrutscht, und die, wenn man aus einer schlechteren in
# sie zurückkommt (None: kommt nicht vor).
NEED_MAX = 100
NEEDS = {
    "food": {
        "name": "Hunger",
        # in so vielen Sekunden Spielzeit von voll auf leer: satt hält
        # 30 Minuten, ausgehungert nach 2 Stunden
        "seconds": 7200,
        "characteristics": ("str", "con", "dex"),
        "stages": (
            (75, "satt", 1.0, None, "Du bist satt."),
            (40, "hungrig", 0.9, "Du wirst hungrig.", "Du bist nur noch hungrig."),
            (1, "sehr hungrig", 0.75, "Du bist sehr hungrig.", "Du bist nur noch sehr hungrig."),
            (0, "ausgehungert", 0.5, "Du bist ausgehungert.", None),
        ),
    },
    "water": {
        "name": "Durst",
        # anderthalbmal so schnell: durstig nach 20 Minuten, ausgedörrt nach 80
        "seconds": 4800,
        "characteristics": ("int", "pow", "cha"),
        "stages": (
            (75, "kein Durst", 1.0, None, "Dein Durst ist gestillt."),
            (40, "durstig", 0.9, "Du wirst durstig.", "Du bist nur noch durstig."),
            (1, "sehr durstig", 0.75, "Du bist sehr durstig.", "Du bist nur noch sehr durstig."),
            (0, "ausgedörrt", 0.5, "Du bist ausgedörrt.", None),
        ),
    },
}
# Was eine Tat zusätzlich kostet, in Sekunden Grundverbrauch: Gehen kaum
# etwas, Sammeln etwas, jede Kampfrunde (alle COMBAT_ROUND Sekunden) so
# viel, dass Dauerkampf dreimal so schnell zehrt.
NEED_ACTIONS = {"walk": 5, "gather": 60, "combat_round": 6}
# Alle so viele Sekunden prüft die Figur, ob sich eine Stufe geändert hat.
NEED_CHECK = 30


def need_rate(key, factor=1.0):
    """
    Wie schnell ein Vorrat sinkt, solange jemand die Figur spielt.

    Args:
        key (str): "food" oder "water".
        factor (float, optional): Der Faktor der Umgebung; 2 heißt doppelt
            so schnell.

    Returns:
        float: Die Änderung je Sekunde, negativ.

    """
    return -NEED_MAX / NEEDS[key]["seconds"] * factor


def need_cost(key, action, factor=1.0):
    """
    Was eine Tat von einem Vorrat abzieht.

    Args:
        key (str): "food" oder "water".
        action (str or float): Ein Schlüssel von NEED_ACTIONS, oder gleich
            die Sekunden, denen die Tat entspricht (etwa die Dauer eines
            Rezepts).
        factor (float, optional): Der Faktor der Umgebung.

    Returns:
        float: Der Abzug, positiv.

    """
    return NEED_ACTIONS.get(action, action) * -need_rate(key, factor)


def need_stage(key, value):
    """
    Die Stufe eines Vorrats bei einem Stand.

    Args:
        key (str): "food" oder "water".
        value (float): Der Stand, 0 bis NEED_MAX.

    Returns:
        int: Die Nummer der Stufe in `NEEDS[key]["stages"]`, 0 ist die
        beste.

    """
    stages = NEEDS[key]["stages"]
    for index, stage in enumerate(stages):
        if value >= stage[0]:
            return index
    return len(stages) - 1


# Wirkungen von Essen und Tränken (Paket 7). Ein Ding kann im Attribut
# `effect` eine Wirkung tragen, etwa
#     {"name": "gestärkt", "duration": 3600, "stats": {"str": 1},
#      "needs": {"food": 0.5}, "regen": {"hp": 1}}
# `stats` erhöht Charakteristiken oder Fertigkeiten um eine feste Zahl,
# `needs` ändert das Tempo von Hunger oder Durst (0.5 heißt halb so
# schnell), `regen` gibt alle EFFECT_TICK Sekunden Trefferpunkte ("hp")
# oder Magiepunkte ("mp"). Die Dauer zählt nur in Spielzeit. Eine Figur hat
# höchstens EFFECT_SLOTS Wirkungen zugleich.
EFFECT_SLOTS = 3
EFFECT_TICK = 10


def effect_mods(effects):
    """
    Fasst zusammen, was laufende Wirkungen an den Werten ändern.

    Args:
        effects (list): Die Wirkungen, je ein Wörterbuch wie oben.

    Returns:
        tuple: `(stats, needs)`: je Wert die Summe der Zuschläge, je Vorrat
        das Produkt der Faktoren.

    """
    stats, needs = {}, {}
    for effect in effects:
        for key, amount in (effect.get("stats") or {}).items():
            stats[key] = stats.get(key, 0) + amount
        for key, factor in (effect.get("needs") or {}).items():
            needs[key] = needs.get(key, 1.0) * factor
    return stats, needs


def is_full(amount, current):
    """
    Sagt, ob man etwas nicht mehr essen oder trinken kann, weil der Vorrat
    voll ist. Was den Vorrat gar nicht füllt (Menge 0, etwa ein Trank ohne
    Durstwert), geht immer.

    Args:
        amount (float): Wie viel das Ding den Vorrat füllt.
        current (float): Der jetzige Stand des Vorrats.

    Returns:
        bool: Ob es nicht mehr hineingeht.

    """
    return amount > 0 and current >= NEED_MAX - 1
