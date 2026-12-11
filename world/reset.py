"""
Reset der Reviere: Was Spieler verändert haben, kehrt nach einer Weile in
den Anfangszustand zurück, damit auch andere es noch vorfinden.

Ein **Revier** sind alle Räume, die es als Marke in der Gruppe `revier`
tragen (gemalt im Karteneditor, siehe `docs/karteneditor.md`). Es wird
zurückgesetzt, auch wenn dort gerade Spieler stehen (Entscheidung des
Besitzers, 10.12.2026). Gegner betrifft das nicht; sie wachsen weiter nach
ihren Beständen nach (`world/bestaende.py`).

Wie oft, steht je Karte in der Kartendatei (`reset`, in Sekunden; 0 heißt
nie; ohne Angabe `INTERVAL`). Die Kartenmodule stellen die Zeiten als
`RESETS` bereit. Geht ein Revier über mehrere Karten, gilt die kürzeste
Zeit, die nicht 0 ist. Eine kürzere Zeit gilt sofort, eine längere ab
dem nächsten Reset.

Was ein Reset für ein Ding bedeutet, entscheidet das Ding selbst in seinem
Hook `at_revier_reset`. Aufgerufen wird er für alles, was in einem Raum
des Reviers liegt oder steht, Ausgänge eingeschlossen; wer den Hook nicht
hat, bleibt, wie er ist; ebenso für jeden Raum selbst. Bisher haben ihn
die Tür (`DoorExit` in `typeclasses/exits.py`), die in ihren
Anfangszustand zurückgeht, und der Raum (`PlaceRoom` in
`world/wildlands/places.py`), der seine festen Dinge wieder hineinlegt,
soweit sie fehlen.

Den Takt gibt der Verwalter der Bestände (`Bestaende.at_repeat`); wann
welches Revier dran ist, merkt er sich in `db.next_reset`.

"""

import time

from evennia.typeclasses.tags import Tag
from evennia.utils import logger
from evennia.utils.search import search_tag

from evennia.utils.utils import variable_from_module

from world.bestaende import map_modules
from world.wildlands.places import TERRITORY_TAG_CATEGORY

# So viele Sekunden liegen zwischen zwei Resets eines Reviers, wenn die
# Karte nichts anderes sagt.
INTERVAL = 30 * 60


def plan(next_reset, names, now, interval_of):
    """
    Rechnet aus, welche Reviere jetzt zurückgesetzt werden.

    Args:
        next_reset (dict): Revier zu dem Zeitpunkt, an dem es wieder dran ist.
        names (list): Die Reviere, die es gerade gibt.
        now (float): Der jetzige Zeitpunkt.
        interval_of (callable): Bekommt ein Revier, liefert seine Sekunden
            zwischen zwei Resets (0 heißt nie).

    Returns:
        tuple: `(fällig, nächste)`: die Reviere, die jetzt zurückgesetzt
        werden, und die neuen Zeitpunkte aller Reviere. Ein neues Revier
        wartet erst eine volle Runde; nach einer langen Pause gibt es nur
        einen Reset. Eine kürzere Zeit gilt sofort (das Revier ist spätestens
        nach der neuen Zeit dran), eine längere ab dem nächsten Reset. Ein
        Revier ohne Reset wird nach `INTERVAL` wieder gefragt, falls sich
        seine Zeit geändert hat. Reviere, die es nicht mehr gibt, fallen
        heraus.

    """
    due, upcoming = [], {}
    for name in names:
        interval = interval_of(name)
        if name in next_reset and next_reset[name] > now:
            # eingeplant mit einer Zeit, die inzwischen kürzer ist: gilt sofort
            later = now + interval if interval else next_reset[name]
            upcoming[name] = min(next_reset[name], later)
            continue
        if name in next_reset and interval:
            due.append(name)
        upcoming[name] = now + (interval or INTERVAL)
    return sorted(due), upcoming


def interval_for(maps, resets, default=INTERVAL):
    """
    Die Sekunden zwischen zwei Resets eines Reviers.

    Args:
        maps (set): Die Karten, auf denen Räume des Reviers liegen.
        resets (dict): Karte zu ihrer Zeit, wie `collect_resets` sie liefert.
        default (int): Die Zeit einer Karte ohne Angabe.

    Returns:
        int: Die kürzeste Zeit seiner Karten, die nicht 0 ist; 0 (nie),
        wenn alle 0 sagen oder das Revier auf keiner Karte liegt.

    """
    times = [resets.get(name, default) for name in maps]
    return min((seconds for seconds in times if seconds), default=0)


def collect_resets():
    """
    Sammelt die Reset-Zeiten aller Kartenmodule, deren Karten im XYZGrid sind.

    Returns:
        dict: Karte zu Sekunden, nur für Karten, die eine Zeit angeben.

    """
    found = {}
    for module in map_modules():
        found.update(variable_from_module(module, "RESETS") or {})
    return found


def maps_of(name):
    """
    Die Karten, auf denen Räume eines Reviers liegen.

    Args:
        name (str): Das Revier.

    Returns:
        set: Die Namen der Karten (Z-Koordinaten des XYZGrid).

    """
    return {
        room.xyz[2]
        for room in search_tag(name, category=TERRITORY_TAG_CATEGORY)
        if getattr(room, "xyz", None)
    }


def territories():
    """
    Die Reviere, die gerade Räumen gegeben sind.

    Returns:
        list: Ihre Namen (Evennia speichert Marken in Kleinbuchstaben).

    """
    return sorted(
        set(
            Tag.objects.filter(
                db_category=TERRITORY_TAG_CATEGORY, db_tagtype=None, objectdb__isnull=False
            ).values_list("db_key", flat=True)
        )
    )


def reset_territory(name):
    """
    Setzt ein Revier zurück: ruft `at_revier_reset` an seinen Räumen und an
    allem in ihnen.

    Args:
        name (str): Das Revier.

    """
    rooms = list(search_tag(name, category=TERRITORY_TAG_CATEGORY))
    for obj in rooms + [obj for room in rooms for obj in room.contents]:
        hook = getattr(obj, "at_revier_reset", None)
        if not hook or not obj.pk:
            continue
        try:
            hook(name)
        except Exception as error:  # noqa: BLE001 – ein Ding darf den Reset nicht anhalten
            logger.log_err(f"Reset {name}: {obj} (#{obj.id}): {error}")


def tick(manager, now=None):
    """
    Sieht einmal nach und setzt die Reviere zurück, die dran sind.

    Args:
        manager (Script): Der Verwalter; er merkt sich in `db.next_reset`,
            wann welches Revier wieder dran ist.
        now (float, optional): Der jetzige Zeitpunkt; sonst die Uhr.

    Returns:
        list: Die Reviere, die zurückgesetzt wurden.

    """
    now = time.time() if now is None else now
    resets = None

    def interval_of(name):
        nonlocal resets
        if resets is None:
            resets = collect_resets()
        return interval_for(maps_of(name), resets)

    due, upcoming = plan(dict(manager.db.next_reset or {}), territories(), now, interval_of)
    for name in due:
        reset_territory(name)
    manager.db.next_reset = upcoming
    return due
