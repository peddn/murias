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
    return found


def get_manager():
    """Der Verwalter, wie ihn `GLOBAL_SCRIPTS` einrichtet; `None`, wenn es ihn nicht gibt."""
    return GLOBAL_SCRIPTS.get(MANAGER)


def place(rule):
    """
    Setzt einen Gegner einer Regel in einen ihrer Räume.

    Args:
        rule (dict): Die Regel.

    Returns:
        Object or None: Der neue Gegner, oder `None`, wenn es keinen
        passenden Raum gibt oder sich der Gegner nicht erzeugen ließ.

    """
    if rule["territory"]:
        rooms = list(search_tag(rule["territory"], category=TERRITORY_TAG_CATEGORY))
    else:
        rooms = [XYZRoom.objects.filter_xyz(xyz=xyz).first() for xyz in rule["rooms"]]
        rooms = [room for room in rooms if room]
    if not rule["fixed"]:
        rooms = [room for room in rooms if not has_players(room)]
    if not rooms:
        return None
    try:
        mob = spawn(rule["prototype"])[0]
    except Exception as error:  # noqa: BLE001 – ein falscher Prototyp darf den Takt nicht anhalten
        if rule["key"] not in _reported:
            _reported.add(rule["key"])
            logger.log_err(f"Bestand {rule['key']}: Gegner nicht erzeugt: {error}")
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
