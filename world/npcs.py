"""
Auslöser und Abläufe für NPCs (`typeclasses/npcs.py`).

Ein NPC hat eine Liste von **Auslösern** (`triggers`). Jeder nennt ein
Ereignis, bei Bedarf Stichwörter, und einen **Ablauf**: eine Folge
einfacher Schritte, die nacheinander geschehen. So schreibt man einen NPC,
ohne zu programmieren:

    class Wirt(Npc):
        triggers = [
            betritt(ablauf=[sagt("Willkommen.")]),
            angesprochen("keller", "problem", ablauf=[
                sagt("…"), pause(3), sagt("…"),
            ]),
            gesagt("ratte", ablauf=[tut("verzieht das Gesicht.")]),
            angesprochen(ablauf=[sagt("Dazu weiß ich nichts.")]),
        ]

Die Ereignisse:

- `angesprochen(*wörter, ablauf=…)`: Jemand spricht den NPC an
  (`sag zu wirt …`, auch `flüster`).
- `gesagt(*wörter, ablauf=…)`: Jemand sagt etwas im Raum, gleich zu wem.
- `betritt(ablauf=…)`: Jemand betritt den Raum.
- `bekommt(*prototypen, ablauf=…)`: Jemand gibt dem NPC etwas.
- `angegriffen(ablauf=…)`: Jemand greift den NPC an.

Mit Stichwörtern greift ein Auslöser, wenn eines davon als ganzes Wort im
Gesagten vorkommt, ohne Rücksicht auf Groß und Klein; ohne Stichwörter
greift er immer. Es gilt der erste passende in der Liste: Ein Auslöser
ohne Stichwörter am Ende ist die Ausweichantwort. Wer angesprochen wird
und dafür keinen Auslöser hat, hört trotzdem wie alle im Raum (`gesagt`).
Bei `bekommt` stehen statt Wörtern die Namen von Prototypen
("KELLERSCHLUESSEL").

Die Schritte:

- `sagt(text)`: Der NPC sagt etwas.
- `tut(text)`: Der Raum liest den Namen des NPCs und den Text ("verzieht
  das Gesicht.").
- `pause(sekunden)`: Wartet; aus mehreren Sätzen wird so ein Monolog.
- `gibt(prototyp)`: Gibt dem, der den Ablauf ausgelöst hat, ein neues Ding.
- `greift_an()`: Greift den an, der den Ablauf ausgelöst hat; von da an
  lässt sich der NPC auch angreifen.
- `ruft(funktion)`: Ruft `funktion(npc, wer)` auf, für alles andere.

In den Texten von `sagt` und `tut` wird `{name}` zum Namen dessen, der den
Ablauf ausgelöst hat.

Ein NPC führt nur einen Ablauf zur Zeit aus; was währenddessen auslöst,
verfällt. Nur ein Angriff unterbricht. Geht der, der den Ablauf ausgelöst
hat, aus dem Raum, bricht der Ablauf ab.

"""

import re
from collections import namedtuple

from evennia.contrib.base_systems.german.german import named
from evennia.prototypes.spawner import spawn
from evennia.utils.utils import delay

# Die Ereignisse.
ADDRESSED = "angesprochen"
SAID = "gesagt"
ENTERS = "betritt"
RECEIVES = "bekommt"
ATTACKED = "angegriffen"

# Die Arten von Schritten.
SAY = "sagt"
DO = "tut"
PAUSE = "pause"
GIVE = "gibt"
ATTACK = "greift_an"
CALL = "ruft"

Trigger = namedtuple("Trigger", "event words steps")
Step = namedtuple("Step", "kind value")


def _trigger(event, words, ablauf):
    """Baut einen Auslöser; Stichwörter zählen kleingeschrieben."""
    return Trigger(event, tuple(word.lower() for word in words), tuple(ablauf or ()))


def angesprochen(*woerter, ablauf=None):
    """
    Auslöser: Jemand spricht den NPC an.

    Args:
        *woerter (str): Stichwörter; ohne greift er bei jeder Ansprache.
        ablauf (list): Die Schritte.

    Returns:
        Trigger: Der Auslöser.

    """
    return _trigger(ADDRESSED, woerter, ablauf)


def gesagt(*woerter, ablauf=None):
    """
    Auslöser: Jemand sagt etwas im Raum.

    Args:
        *woerter (str): Stichwörter; ohne greift er bei allem Gesagten.
        ablauf (list): Die Schritte.

    Returns:
        Trigger: Der Auslöser.

    """
    return _trigger(SAID, woerter, ablauf)


def betritt(ablauf=None):
    """
    Auslöser: Jemand betritt den Raum.

    Args:
        ablauf (list): Die Schritte.

    Returns:
        Trigger: Der Auslöser.

    """
    return _trigger(ENTERS, (), ablauf)


def bekommt(*prototypen, ablauf=None):
    """
    Auslöser: Jemand gibt dem NPC etwas.

    Args:
        *prototypen (str): Namen von Prototypen, etwa "KELLERSCHLUESSEL";
            ohne greift er bei jedem Ding.
        ablauf (list): Die Schritte.

    Returns:
        Trigger: Der Auslöser.

    """
    return _trigger(RECEIVES, prototypen, ablauf)


def angegriffen(ablauf=None):
    """
    Auslöser: Jemand greift den NPC an.

    Args:
        ablauf (list): Die Schritte.

    Returns:
        Trigger: Der Auslöser.

    """
    return _trigger(ATTACKED, (), ablauf)


def sagt(text):
    """
    Schritt: Der NPC sagt etwas.

    Args:
        text (str): Was er sagt; `{name}` wird zum Namen des Gegenübers.

    Returns:
        Step: Der Schritt.

    """
    return Step(SAY, text)


def tut(text):
    """
    Schritt: Der NPC tut etwas, das der Raum liest.

    Args:
        text (str): Der Satz ohne den Namen, etwa "verzieht das Gesicht."

    Returns:
        Step: Der Schritt.

    """
    return Step(DO, text)


def pause(sekunden):
    """
    Schritt: Der NPC wartet.

    Args:
        sekunden (float): Wie lange.

    Returns:
        Step: Der Schritt.

    """
    return Step(PAUSE, sekunden)


def gibt(prototyp):
    """
    Schritt: Der NPC gibt dem Gegenüber ein neues Ding.

    Args:
        prototyp (str): Der Name des Prototyps.

    Returns:
        Step: Der Schritt.

    """
    return Step(GIVE, prototyp)


def greift_an():
    """
    Schritt: Der NPC greift das Gegenüber an.

    Returns:
        Step: Der Schritt.

    """
    return Step(ATTACK, None)


def ruft(funktion):
    """
    Schritt: Ruft eine eigene Funktion auf.

    Args:
        funktion (callable): Wird als `funktion(npc, wer)` gerufen; `wer`
            ist das Gegenüber.

    Returns:
        Step: Der Schritt.

    """
    return Step(CALL, funktion)


def words_of(text):
    """
    Zerlegt Gesagtes in Wörter.

    Args:
        text (str): Der Text.

    Returns:
        set: Die Wörter, kleingeschrieben, ohne Satzzeichen.

    """
    return set(re.findall(r"\w+", (text or "").lower()))


def matching(triggers, event, words=()):
    """
    Sucht den Auslöser, der zu einem Ereignis passt.

    Args:
        triggers (iterable): Die Auslöser des NPCs, in ihrer Reihenfolge.
        event (str): Das Ereignis.
        words (iterable, optional): Die Wörter des Gesagten oder die Namen
            der Prototypen des gegebenen Dings, kleingeschrieben.

    Returns:
        Trigger or None: Der erste Auslöser des Ereignisses, der keine
        Stichwörter hat oder von dem eines vorkommt.

    """
    words = set(words)
    for trigger in triggers:
        if trigger.event == event and (not trigger.words or words.intersection(trigger.words)):
            return trigger
    return None


def _cap(text):
    """Schreibt den ersten Buchstaben groß."""
    return text[:1].upper() + text[1:]


def perform(npc, step, actor):
    """
    Führt einen Schritt aus (alle außer `pause`).

    Args:
        npc (Npc): Wer handelt.
        step (Step): Der Schritt.
        actor (Object or None): Wer den Ablauf ausgelöst hat.

    """
    from world import kampf

    room = npc.location
    name = _cap(named(npc, None))
    if step.kind in (SAY, DO):
        text = step.value.replace("{name}", named(actor, None) if actor else "")
        if step.kind == SAY:
            room.msg_contents(text=(f'{name} sagt: "{text}"', {"type": "say"}), from_obj=npc)
        else:
            room.msg_contents(f"{name} {text}", from_obj=npc)
    elif step.kind == GIVE and actor:
        thing = spawn(step.value)[0]
        thing.location = actor
        actor.msg(f"{name} gibt dir {named(thing, actor, case='akk', definite=False)}.")
        room.msg_contents(
            f"{name} gibt {named(actor, None, case='dat')}"
            f" {named(thing, None, case='akk', definite=False)}.",
            exclude=[actor],
        )
    elif step.kind == ATTACK and actor:
        # wer angreift, lässt sich von da an auch angreifen
        npc.locks.add("attack:all()")
        kampf.start_attack(npc, actor)
    elif step.kind == CALL:
        step.value(npc, actor)


class Routine:
    """
    Ein laufender Ablauf eines NPCs. Er hängt am NPC (`npc.ndb.routine`),
    führt die Schritte nacheinander aus und wartet bei einer `pause` über
    Evennias `delay`. Er liegt nur im Speicher: Ein Neustart des Servers
    beendet ihn.
    """

    def __init__(self, npc, steps, actor=None):
        """
        Args:
            npc (Npc): Wer handelt.
            steps (iterable): Die Schritte.
            actor (Object, optional): Wer den Ablauf ausgelöst hat.

        """
        self.npc = npc
        self.steps = tuple(steps)
        self.actor = actor
        self.index = 0
        self.task = None

    def start(self):
        """Beginnt den Ablauf."""
        self.npc.ndb.routine = self
        self.advance()

    def advance(self):
        """
        Führt Schritte aus bis zur nächsten Pause oder zum Ende. Vor jedem
        Schritt wird geprüft, ob es den NPC noch gibt und ob das Gegenüber
        noch im Raum ist.
        """
        self.task = None
        npc, actor = self.npc, self.actor
        if not npc.pk or npc.ndb.routine is not self:
            return
        while self.index < len(self.steps):
            if not npc.pk:
                return
            if actor is not None and (not actor.pk or actor.location != npc.location):
                break
            step = self.steps[self.index]
            self.index += 1
            if step.kind == PAUSE:
                self.task = delay(step.value, self.advance)
                return
            perform(npc, step, actor)
        self.stop()

    def stop(self):
        """Beendet den Ablauf."""
        if self.task:
            self.task.cancel()
            self.task = None
        npc = self.npc
        if npc.pk and npc.ndb.routine is self:
            del npc.ndb.routine
