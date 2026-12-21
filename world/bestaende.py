"""
Bestände: Gegner wachsen nach.

Die Regeln stehen in den Kartendateien des Karteneditors
(`world/nereid/karten/*.json`, siehe `docs/karteneditor.md`):

- Ein **Bestand** sagt, wie viele Gegner einer Art in einem Revier leben
  sollen (Sollzahl) und wie lange es dauert, bis ein getöteter ersetzt ist
  (Wartezeit). Ein Revier sind alle Räume, die es als Marke in der Gruppe
  `revier` tragen; das Revier steht je Raum in der Kartendatei, die Marke
  setzt der Raum selbst (`PlaceRoom.at_object_post_spawn`). Ersatz kommt nur
  in einen Raum, in dem gerade kein Spieler steht.
- Ein **fester Gegner** steht in genau einem Raum (die Riesenspinne in ihrer
  Höhle) und kommt nach seiner Wartezeit dorthin zurück, auch wenn dort
  jemand steht.

**Bestände der Wildnis** stehen nicht in einer Kartendatei, sondern in der
Welt selbst, als `RULES` im Modul `<welt>.bestaende` (etwa
`world/nereid/bestaende.py`), gebaut mit `wild_stock`. Ihr Revier ist ein
Biom oder eine Region der Karte: „dreißig Beerenbüsche auf allen Wiesen“.
Gesetzt wird auf ein zufälliges Feld davon, auf dem gerade kein Spieler
steht. Zählen, Nachwachsen und das Melden eines Todes sind dieselben. Wer
an einem festen Feld steht (ein Gildenmeister), wird mit `wild_fixed`
beschrieben.

`world/karten.py` macht daraus Regeln (`karten.rules`); jedes Kartenmodul
stellt sie als `RULES` bereit. Ein einziges Skript für die ganze Welt
(`Bestaende`, eingerichtet über `GLOBAL_SCRIPTS` in den Einstellungen) sieht
in festen Abständen nach. Welche Kartenmodule es gibt, weiß es vom XYZGrid,
das sich zu jeder Karte ihr Modul merkt.

Gezählt wird über eine Marke: Jeder Gegner, den der Verwalter setzt, trägt
die Kennung seiner Regel in der Gruppe `bestand` (Evennia speichert sie in
Kleinbuchstaben). Stirbt er
(`Mob.at_defeat`), merkt sich der Verwalter, wann sein Ersatz fällig ist.
Fehlt ein Gegner, ohne dass sein Tod gemeldet wurde (beim ersten Start, oder
ein Builder hat ihn gelöscht), kommt der Ersatz sofort.

"""

import random
import time

from django.conf import settings

from evennia import GLOBAL_SCRIPTS
from evennia.contrib.grid.xyzgrid.xyzroom import XYZRoom
from evennia.prototypes.spawner import spawn
from evennia.utils import logger
from evennia.utils.search import search_tag
from evennia.utils.utils import variable_from_module

from typeclasses.scripts import Script
from world.wildlands.places import TERRITORY_TAG_CATEGORY

# Alle so viele Sekunden sieht der Verwalter nach.
TICK = 10
# In dieser Gruppe tragen Gegner die Kennung ihrer Regel.
TAG_CATEGORY = "bestand"
# Unter diesem Namen steht der Verwalter in GLOBAL_SCRIPTS.
MANAGER = "bestaende"

# Regeln, deren Gegner sich nicht erzeugen ließen; das steht nur einmal im Log.
_reported = set()


def plan(rule, alive, waiting, now):
    """
    Rechnet aus, wie viele Gegner einer Regel jetzt entstehen.

    Args:
        rule (dict): Die Regel, wie `karten.rules` sie liefert.
        alive (int): Wie viele ihrer Gegner gerade leben.
        waiting (list): Wann gemeldete Tode ersetzt werden dürfen
            (Zeitpunkte in Sekunden).
        now (float): Der jetzige Zeitpunkt.

    Returns:
        tuple: `(anzahl, waiting)`: wie viele jetzt entstehen, und welche
        Zeitpunkte weiter warten. Fehlen Gegner, ohne dass ein Tod gemeldet
        ist, kommen sie sofort; leben genug, ist das Warten vorbei.

    """
    missing = max(rule["count"] - alive, 0)
    queue = sorted(waiting)[:missing]
    ready = [due for due in queue if due <= now]
    later = [due for due in queue if due > now]
    return len(ready) + missing - len(queue), later


def wild_stock(key, prototype, wilderness, count, delay, biome=None, region=None):
    """
    Beschreibt einen Bestand in der Wildnis.

    Args:
        key (str): Die Kennung, eindeutig je Wildnis.
        prototype (str): Was dort lebt oder wächst, ein Prototyp.
        wilderness (str): Der Name der Wildnis, ein Schlüssel von
            `WILDLANDS_WORLDS` in den Einstellungen.
        count (int): Die Sollzahl.
        delay (int): Sekunden, bis Ersatz für ein verschwundenes Stück kommt.
        biome (str, optional): Nur auf Feldern dieses Bioms (sein `key`).
        region (str, optional): Nur in dieser Region (ihr `key`).

    Returns:
        dict: Die Regel, in der Form von `karten.rules`, mit dem Eintrag
        `wild` für die Wildnis.

    """
    return {
        "key": f"wild_{wilderness}_{key}",
        "prototype": prototype,
        "count": count,
        "delay": delay,
        "territory": None,
        "rooms": [],
        "fixed": False,
        "wild": {"name": wilderness, "biome": biome, "region": region},
    }


def wild_fixed(key, prototype, wilderness, field, delay=60):
    """
    Beschreibt jemanden, der an einem festen Feld der Wildnis steht (ein
    Gildenmeister etwa). Fehlt er, kommt er dorthin zurück, auch wenn dort
    jemand steht.

    Args:
        key (str): Die Kennung, eindeutig je Wildnis.
        prototype (str): Wer dort steht, ein Prototyp.
        wilderness (str): Der Name der Wildnis.
        field (tuple): Die Koordinate des Feldes.
        delay (int, optional): Sekunden, bis er nach seinem Tod wieder da ist.

    Returns:
        dict: Die Regel.

    """
    rule = wild_stock(key, prototype, wilderness, 1, delay)
    rule["fixed"] = True
    rule["wild"]["field"] = tuple(field)
    return rule


def wild_fields(world, biome=None, region=None):
    """
    Nennt die Felder einer Welt, auf denen ein Bestand der Wildnis stehen
    darf: begehbar, im genannten Biom und in der genannten Region. Reine
    Abfrage der Karte, ohne Datenbank.

    Args:
        world (WorldDefinition): Die Welt.
        biome (str, optional): Der Schlüssel des Bioms.
        region (str, optional): Der Schlüssel der Region.

    Returns:
        list: Die Koordinaten.

    """
    fields = []
    for coordinates in world.maps.iter_coordinates():
        here = world.get_biome(coordinates)
        if not here or here.is_portal or not world.is_valid(coordinates):
            continue
        if biome and here.key != biome:
            continue
        if region:
            area = world.get_region(coordinates)
            if not area or area.key != region:
                continue
        fields.append(coordinates)
    return fields


def has_players(room):
    """
    Sagt, ob in einem Raum gerade jemand spielt.

    Args:
        room (Object): Der Raum.

    Returns:
        bool: Wahr, wenn dort eine Figur steht, die gerade gespielt wird.

    """
    return any(getattr(obj, "has_account", False) for obj in room.contents)


def map_modules():
    """
    Die Kartenmodule, deren Karten im XYZGrid sind, jedes einmal.

    Returns:
        list: Ihre Pfade, etwa `world.nereid.baumbar`.

    """
    from evennia.contrib.grid.xyzgrid.xyzgrid import XYZGrid

    grid = XYZGrid.objects.first()
    map_data = (grid.db.map_data or {}) if grid else {}
    if not hasattr(map_data, "values"):
        # Evennia konnte die gespeicherten Kartendaten nicht lesen, meist weil
        # ein Kartenmodul beim Laden scheitert; die Ursache steht davor im Log
        logger.log_err("Bestände: Die Kartendaten des XYZGrid sind nicht lesbar.")
        return []
    modules = []
    for data in map_data.values():
        module = data.get("module_path")
        if module and module not in modules:
            modules.append(module)
    return modules


def collect_rules():
    """
    Sammelt die Regeln aller Kartenmodule, deren Karten im XYZGrid sind.

    Returns:
        list: Die Regeln, wie `karten.rules` sie liefert.

    """
    found = []
    for module in map_modules():
        found.extend(variable_from_module(module, "RULES") or [])
    # die Bestände der Wildnis stehen in der Welt selbst
    for world_path in getattr(settings, "WILDLANDS_WORLDS", {}).values():
        try:
            found.extend(variable_from_module(f"{world_path}.bestaende", "RULES") or [])
        except ImportError:
            continue
    return found


def get_manager():
    """Der Verwalter, wie ihn `GLOBAL_SCRIPTS` einrichtet; `None`, wenn es ihn nicht gibt."""
    return GLOBAL_SCRIPTS.get(MANAGER)


def _spawn(rule):
    """Erzeugt das Stück einer Regel; None, wenn der Prototyp nicht taugt."""
    try:
        return spawn(rule["prototype"])[0]
    except Exception as error:  # noqa: BLE001 – ein falscher Prototyp darf den Takt nicht anhalten
        if rule["key"] not in _reported:
            _reported.add(rule["key"])
            logger.log_err(f"Bestand {rule['key']}: nicht erzeugt: {error}")
        return None


def place_wild(rule):
    """
    Setzt ein Stück eines Bestands der Wildnis auf ein zufälliges Feld
    seines Bioms oder seiner Region, auf dem gerade kein Spieler steht.

    Args:
        rule (dict): Die Regel, wie `wild_stock` sie liefert.

    Returns:
        Object or None: Das neue Stück, oder `None`, wenn es die Wildnis
        nicht gibt, kein Feld frei ist oder es sich nicht erzeugen ließ.

    """
    from evennia.contrib.grid import wilderness

    from world.wildlands.world import get_world

    wild = rule["wild"]
    world_path = getattr(settings, "WILDLANDS_WORLDS", {}).get(wild["name"])
    script = wilderness.WildernessScript.objects.filter(db_key=wild["name"]).first()
    if not world_path or not script:
        return None
    occupied = {
        tuple(coordinates)
        for obj, coordinates in (script.itemcoordinates or {}).items()
        if getattr(obj, "has_account", False)
    }
    if wild.get("field"):
        # ein fester Platz, auch wenn dort gerade jemand steht
        fields = [wild["field"]]
    else:
        fields = [
            field
            for field in wild_fields(get_world(world_path), wild["biome"], wild["region"])
            if field not in occupied
        ]
    if not fields:
        return None
    thing = _spawn(rule)
    if not thing:
        return None
    if not wilderness.enter_wilderness(thing, coordinates=random.choice(fields), name=wild["name"]):
        # das Feld ließ sich nicht betreten; nichts ohne Ort zurücklassen
        thing.delete()
        return None
    thing.tags.add(rule["key"], category=TAG_CATEGORY)
    return thing


def place(rule):
    """
    Setzt einen Gegner einer Regel in einen ihrer Räume.

    Args:
        rule (dict): Die Regel.

    Returns:
        Object or None: Der neue Gegner, oder `None`, wenn es keinen
        passenden Raum gibt oder sich der Gegner nicht erzeugen ließ.

    """
    if rule.get("wild"):
        return place_wild(rule)
    if rule["territory"]:
        rooms = list(search_tag(rule["territory"], category=TERRITORY_TAG_CATEGORY))
    else:
        rooms = [XYZRoom.objects.filter_xyz(xyz=xyz).first() for xyz in rule["rooms"]]
        rooms = [room for room in rooms if room]
    if not rule["fixed"]:
        rooms = [room for room in rooms if not has_players(room)]
    if not rooms:
        return None
    mob = _spawn(rule)
    if not mob:
        return None
    room = random.choice(rooms)
    mob.tags.add(rule["key"], category=TAG_CATEGORY)
    mob.home = room
    mob.location = room
    return mob


def tick(manager, now=None, rules=None):
    """
    Sieht einmal nach und setzt, was fehlt und fällig ist.

    Args:
        manager (Script): Der Verwalter; er merkt sich in `db.waiting`,
            wann gemeldete Tode ersetzt werden dürfen.
        now (float, optional): Der jetzige Zeitpunkt; sonst die Uhr.
        rules (list, optional): Die Regeln; sonst `collect_rules()`.

    Returns:
        list: Die Kennungen der Regeln, für die ein Gegner entstand, je
        Gegner einmal.

    """
    now = time.time() if now is None else now
    rules = collect_rules() if rules is None else rules
    waiting = dict(manager.db.waiting or {})
    remaining = {}
    placed = []
    for rule in rules:
        alive = len(search_tag(rule["key"], category=TAG_CATEGORY))
        number, later = plan(rule, alive, waiting.get(rule["key"], []), now)
        failed = 0
        for _ in range(number):
            if place(rule):
                placed.append(rule["key"])
            else:
                failed += 1
        # was jetzt nicht ging, wird beim nächsten Mal wieder versucht
        later += [now] * failed
        if later:
            remaining[rule["key"]] = later
    manager.db.waiting = remaining
    return placed


def note_death(mob, now=None):
    """
    Meldet den Tod eines Gegners aus einem Bestand; sein Ersatz ist nach der
    Wartezeit seiner Regel fällig. Gegner ohne Bestand betrifft das nicht.

    Args:
        mob (Object): Der Gegner, kurz bevor er gelöscht wird.
        now (float, optional): Der Zeitpunkt des Todes; sonst die Uhr.

    """
    key = mob.tags.get(category=TAG_CATEGORY)
    manager = get_manager() if key else None
    if not manager:
        return
    # Evennia speichert Marken in Kleinbuchstaben
    rule = next((entry for entry in collect_rules() if entry["key"].lower() == key), None)
    if not rule:
        return
    now = time.time() if now is None else now
    waiting = dict(manager.db.waiting or {})
    waiting[rule["key"]] = [*waiting.get(rule["key"], []), now + rule["delay"]]
    manager.db.waiting = waiting


class Bestaende(Script):
    """Der Verwalter der Bestände für die ganze Welt."""

    def at_script_creation(self):
        """Stellt Namen und Takt ein."""
        self.key = MANAGER
        self.desc = "Gegner wachsen nach (Bestände aus den Kartendateien)"
        self.interval = TICK
        self.persistent = True
        self.db.waiting = {}

    def at_repeat(self, **kwargs):
        """
        Sieht einmal nach; gibt auch den Takt für den Reset der Reviere.
        Scheitert eines von beiden, kommt der Fehler ins Log, und das andere
        läuft trotzdem.
        """
        from world import reset  # reset braucht dieses Modul

        for step in (tick, reset.tick):
            try:
                step(self)
            except Exception:  # noqa: BLE001 – ein Fehler hält den Takt nicht an
                logger.log_trace(f"Verwalter der Bestände: {step.__module__}.tick")
