"""
Reset der Reviere: Was Spieler verändert haben, kehrt nach einer Weile in
den Anfangszustand zurück, damit auch andere es noch vorfinden.

Ein **Revier** sind alle Räume, die es als Marke in der Gruppe `revier`
tragen (gemalt im Karteneditor, siehe `docs/karteneditor.md`). Jedes Revier
wird alle `INTERVAL` Sekunden zurückgesetzt, auch wenn dort gerade Spieler
stehen (Entscheidung des Besitzers, 10.12.2026). Gegner betrifft das nicht;
sie wachsen weiter nach ihren Beständen nach (`world/bestaende.py`).

Was ein Reset für ein Ding bedeutet, entscheidet das Ding selbst in seinem
Hook `at_revier_reset` (`typeclasses/objects.py`). Aufgerufen wird er

- für alles, was in einem Raum des Reviers liegt oder steht, Ausgänge
  eingeschlossen: Eine Tür geht in ihren Anfangszustand zurück;
- für alles, was die Marke des Reviers in der Gruppe `verfall` trägt, wo
  immer es gerade ist: So ein Ding verfällt, etwa ein Schlüssel, den ein
  Spieler mitgenommen hat.

Den Takt gibt der Verwalter der Bestände (`Bestaende.at_repeat`); wann
welches Revier dran ist, merkt er sich in `db.next_reset`.

"""

import time

from evennia.typeclasses.tags import Tag
from evennia.utils import logger
from evennia.utils.search import search_tag

from world.wildlands.places import TERRITORY_TAG_CATEGORY

# So viele Sekunden liegen zwischen zwei Resets eines Reviers.
INTERVAL = 30 * 60
# In dieser Gruppe tragen Dinge das Revier, mit dessen Reset sie verfallen.
EXPIRY_TAG_CATEGORY = "verfall"


def plan(next_reset, names, now, interval=INTERVAL):
    """
    Rechnet aus, welche Reviere jetzt zurückgesetzt werden.

    Args:
        next_reset (dict): Revier zu dem Zeitpunkt seines nächsten Resets.
        names (list): Die Reviere, die es gerade gibt.
        now (float): Der jetzige Zeitpunkt.
        interval (int): Sekunden zwischen zwei Resets.

    Returns:
        tuple: `(fällig, nächste)`: die Reviere, die jetzt dran sind, und
        die neuen Zeitpunkte aller Reviere. Ein neues Revier wartet erst
        eine volle Runde; nach einer langen Pause gibt es nur einen Reset.
        Reviere, die es nicht mehr gibt, fallen heraus.

    """
    due = sorted(name for name in names if name in next_reset and next_reset[name] <= now)
    upcoming = {
        name: next_reset[name] if name in next_reset and name not in due else now + interval
        for name in names
    }
    return due, upcoming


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
    Setzt ein Revier zurück: ruft `at_revier_reset` an allem in seinen
    Räumen und an allem, was mit ihm verfällt, je Ding einmal.

    Args:
        name (str): Das Revier.

    """
    things = {}
    for room in search_tag(name, category=TERRITORY_TAG_CATEGORY):
        for obj in room.contents:
            things[obj.id] = obj
    for obj in search_tag(name, category=EXPIRY_TAG_CATEGORY):
        things[obj.id] = obj
    for obj in things.values():
        hook = getattr(obj, "at_revier_reset", None)
        if not hook or not obj.pk:
            continue
        try:
            hook(name)
        except Exception as error:  # noqa: BLE001 – ein Ding darf den Reset nicht anhalten
            logger.log_err(f"Reset {name}: {obj} (#{obj.id}): {error}")


def tick(manager, now=None, interval=INTERVAL):
    """
    Sieht einmal nach und setzt die Reviere zurück, die dran sind.

    Args:
        manager (Script): Der Verwalter; er merkt sich in `db.next_reset`,
            wann welches Revier dran ist.
        now (float, optional): Der jetzige Zeitpunkt; sonst die Uhr.
        interval (int, optional): Sekunden zwischen zwei Resets.

    Returns:
        list: Die Reviere, die zurückgesetzt wurden.

    """
    now = time.time() if now is None else now
    due, upcoming = plan(dict(manager.db.next_reset or {}), territories(), now, interval)
    for name in due:
        reset_territory(name)
    manager.db.next_reset = upcoming
    return due
