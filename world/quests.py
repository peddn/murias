"""
Quests: Aufträge, die eine Figur annimmt, erfüllt und für die sie einmal
belohnt wird.

Eine Quest wird einmal beschrieben, mit `quest(...)` in einer Datei unter
`world/nereid/quests/` (welche Dateien es gibt, steht in den Einstellungen
unter `QUEST_MODULES`):

    KELLER = quest(
        "keller",
        title="…",                      # die Zeile im Befehl `quests`
        goal=defeat("RIESENSPINNE"),
        xp=50,
        lapis=300,
        items=["BALSAMICO"],
        texts={"accepted": "…", "done": "…", "rewarded": "…"},
    )

Die Wörter dieser Beschreibung sind englisch wie die der Auslöser
(`world/npcs.py`); Titel und Texte sind deutsch und stammen vom Besitzer.

Für jede Figur hat eine Quest einen **Stand**:

- `None`: nie angenommen
- "accepted": angenommen, das Ziel ist offen
- "done": das Ziel ist erreicht, der Lohn noch nicht abgeholt
- "rewarded": abgeschlossen; den Lohn gibt es nur einmal

Angenommen und abgeschlossen wird bei einem NPC, über die Schritte
`accepts` und `completes` in seinen Auslösern; die Bedingung `quest_is`
lässt ihn je nach Stand anderes sagen. Das Ziel erfüllt sich von selbst:

- `defeat(prototype, count=1)`: So viele Gegner dieser Art besiegen. Es
  zählt für jeden, der am Sieg beteiligt war und die Quest angenommen hat.

Etwas zu bringen braucht kein eigenes Ziel: Der NPC hat dafür den Auslöser
`receives` und schließt mit `completes` ab.

Der Stand steht an der Figur (`db.quests`), je Quest mit dem Fortschritt.

"""

from collections import namedtuple
from importlib import import_module

from django.conf import settings

ACCEPTED = "accepted"
DONE = "done"
REWARDED = "rewarded"
STATES = (ACCEPTED, DONE, REWARDED)

Quest = namedtuple("Quest", "key title goal xp lapis items texts")
Goal = namedtuple("Goal", "kind target count")

DEFEAT = "defeat"

# Alle Quests, Schlüssel zu Beschreibung.
QUESTS = {}
_loaded = False


def quest(key, title, goal=None, xp=0, lapis=0, items=(), texts=None):
    """
    Beschreibt eine Quest und meldet sie an.

    Args:
        key (str): Der Schlüssel, unter dem Auslöser sie nennen.
        title (str): Wie sie im Befehl `quests` heißt.
        goal (Goal, optional): Das Ziel, etwa `defeat("RIESENSPINNE")`.
            Ohne Ziel ist sie mit dem Annehmen schon erfüllt.
        xp (int): Die Erfahrung als Lohn; jede Quest gibt welche.
        lapis (int, optional): Geld als Lohn.
        items (iterable, optional): Prototypen von Dingen als Lohn.
        texts (dict, optional): Was `quests` je Stand dazu zeigt, mit den
            Schlüsseln "accepted", "done" und "rewarded".

    Returns:
        Quest: Die Beschreibung.

    """
    entry = Quest(key, title, goal, xp, lapis, tuple(items), dict(texts or {}))
    QUESTS[key] = entry
    return entry


def defeat(prototype, count=1):
    """
    Ziel: Gegner einer Art besiegen.

    Args:
        prototype (str): Der Prototyp des Gegners, etwa "RIESENSPINNE".
        count (int, optional): Wie viele.

    Returns:
        Goal: Das Ziel.

    """
    return Goal(DEFEAT, prototype.lower(), count)


def load():
    """Liest die Dateien mit den Quests ein, einmal je Start des Servers."""
    global _loaded
    if not _loaded:
        _loaded = True
        for path in getattr(settings, "QUEST_MODULES", ()):
            import_module(path)


def get(key):
    """
    Sucht die Beschreibung einer Quest.

    Args:
        key (str): Der Schlüssel.

    Returns:
        Quest or None: Die Beschreibung.

    """
    load()
    return QUESTS.get(key)


def advance(entry, count, defeated):
    """
    Rechnet aus, wie weit ein Sieg eine angenommene Quest bringt. Reine
    Funktion, ohne Datenbank.

    Args:
        entry (Quest): Die Quest.
        count (int): Der bisherige Fortschritt.
        defeated (iterable): Die Prototypen des besiegten Gegners,
            kleingeschrieben.

    Returns:
        tuple: Der neue Fortschritt und ob das Ziel damit erreicht ist. Zählt
        der Gegner nicht für diese Quest, bleibt alles, wie es war.

    """
    goal = entry.goal
    if not goal or goal.kind != DEFEAT or goal.target not in defeated:
        return count, False
    count += 1
    return count, count >= goal.count


def _record(character, key):
    """Der Eintrag einer Quest an der Figur, oder None."""
    return (character.db.quests or {}).get(key)


def _store(character, key, state, count=0):
    """Schreibt den Stand einer Quest an die Figur."""
    records = dict(character.db.quests or {})
    records[key] = {"state": state, "count": count}
    character.db.quests = records


def state(character, key):
    """
    Nennt den Stand einer Quest für eine Figur.

    Args:
        character (Object): Die Figur.
        key (str): Der Schlüssel der Quest.

    Returns:
        str or None: "accepted", "done", "rewarded" oder None.

    """
    record = _record(character, key)
    return record["state"] if record else None


def progress(character, key):
    """
    Nennt den Fortschritt einer Quest für eine Figur.

    Args:
        character (Object): Die Figur.
        key (str): Der Schlüssel der Quest.

    Returns:
        int: Wie viele Gegner schon zählen.

    """
    record = _record(character, key)
    return record["count"] if record else 0


def accept(character, key):
    """
    Lässt eine Figur eine Quest annehmen. Wer sie schon angenommen oder
    abgeschlossen hat, behält seinen Stand.

    Args:
        character (Object): Die Figur.
        key (str): Der Schlüssel der Quest.

    Returns:
        bool: Ob sie jetzt neu angenommen ist.

    """
    entry = get(key)
    if not entry or state(character, key):
        return False
    _store(character, key, ACCEPTED if entry.goal else DONE)
    character.msg(f"|yNeue Quest: {entry.title}|n")
    return True


def note_defeat(character, victim):
    """
    Schreibt einer Figur einen Sieg gut: Jede angenommene Quest, für die
    dieser Gegner zählt, kommt voran. `world/kampf.py` ruft das für jeden,
    der am Sieg beteiligt war.

    Args:
        character (Object): Die Figur.
        victim (Object): Der besiegte Gegner.

    """
    records = character.db.quests
    if not records:
        return
    defeated = victim.tags.get(category="from_prototype", return_list=True)
    for key, record in list(records.items()):
        entry = get(key)
        if not entry or record["state"] != ACCEPTED:
            continue
        count, reached = advance(entry, record["count"], defeated)
        if count == record["count"]:
            continue
        _store(character, key, DONE if reached else ACCEPTED, count)
        if reached:
            character.msg(f"|yQuest erfüllt: {entry.title}|n")
        else:
            character.msg(f"|yQuest {entry.title}: {count} von {entry.goal.count}|n")


def reward(character, key):
    """
    Gibt einer Figur den Lohn einer Quest, deren Ziel erreicht ist, und
    schließt sie ab. Den Lohn gibt es nur einmal.

    Args:
        character (Object): Die Figur.
        key (str): Der Schlüssel der Quest.

    Returns:
        bool: Ob es Lohn gab.

    """
    from evennia.contrib.base_systems.german.german import named
    from evennia.prototypes.spawner import spawn

    from typeclasses.money import create_money

    entry = get(key)
    if not entry or state(character, key) != DONE:
        return False
    _store(character, key, REWARDED, progress(character, key))
    character.msg(f"|yQuest abgeschlossen: {entry.title}|n")
    if entry.lapis:
        pile = create_money(entry.lapis, None)
        character.msg(f"Du erhältst {named(pile, character, case='akk')}.")
        pile.move_to(character, quiet=True)
    for prototype in entry.items:
        thing = spawn(prototype)[0]
        thing.location = character
        character.msg(f"Du erhältst {named(thing, character, case='akk', definite=False)}.")
    character.gain_xp(entry.xp)
    return True


def overview(character):
    """
    Stellt zusammen, was der Befehl `quests` zeigt.

    Args:
        character (Object): Die Figur.

    Returns:
        tuple: Zwei Listen von Zeilen: die laufenden Quests (mit dem Text
        zum Stand und, bei mehreren Gegnern, dem Fortschritt) und die Titel
        der abgeschlossenen.

    """
    running, finished = [], []
    for key, record in (character.db.quests or {}).items():
        entry = get(key)
        if not entry:
            continue
        if record["state"] == REWARDED:
            finished.append(entry.title)
            continue
        line = entry.title
        if text := entry.texts.get(record["state"]):
            line += f": {text}"
        goal = entry.goal
        if record["state"] == ACCEPTED and goal and goal.count > 1:
            line += f" ({record['count']} von {goal.count})"
        running.append(line)
    return running, finished
