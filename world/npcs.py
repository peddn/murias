"""
Auslöser und Abläufe für NPCs (`typeclasses/npcs.py`).

Ein NPC hat eine Liste von **Auslösern** (`triggers`). Jeder nennt ein
Ereignis, bei Bedarf Stichwörter und Bedingungen, und einen **Ablauf**:
eine Folge einfacher Schritte, die nacheinander geschehen. So schreibt man
einen NPC, ohne zu programmieren. Die Wörter dieser kleinen Sprache sind
englisch (Entscheidung des Besitzers, 20.12.2026); was der NPC sagt und
worauf er hört, bleibt deutsch:

    class Wirt(Npc):
        triggers = [
            enters(steps=[says("Willkommen.")]),
            addressed("keller", "problem", steps=[
                says("…"), wait(3), says("…"),
            ]),
            said("ratte", steps=[does("verzieht das Gesicht.")]),
            addressed(steps=[says("Dazu weiß ich nichts.")]),
        ]

Die Ereignisse:

- `addressed(*words, steps=…)`: Jemand spricht den NPC an
  (`sag zu wirt …`, auch `flüster`).
- `said(*words, steps=…)`: Jemand sagt etwas im Raum, gleich zu wem.
- `enters(steps=…)`: Jemand betritt den Raum.
- `receives(*keys, steps=…)`: Jemand gibt dem NPC etwas.
- `attacked(steps=…)`: Jemand greift den NPC an.

Mit Stichwörtern greift ein Auslöser, wenn eines davon als ganzes Wort im
Gesagten vorkommt, ohne Rücksicht auf Groß und Klein; ohne Stichwörter
greift er immer. Es gilt der erste passende in der Liste: Ein Auslöser
ohne Stichwörter am Ende ist die Ausweichantwort. Wer angesprochen wird
und dafür keinen Auslöser hat, hört trotzdem wie alle im Raum (`said`).
Bei `receives` stehen statt Wörtern die Namen von Prototypen
("KELLERSCHLUESSEL").

Jeder Auslöser kann **Bedingungen** haben (`when=…`, eine oder eine Liste;
alle müssen zutreffen). Sie fragen nach dem, der das Ereignis auslöst:

- `quest_is("keller", None, "accepted")`: Seine Quest steht auf einem der
  genannten Stände (`None`: nie angenommen; sonst "accepted", "done",
  "rewarded"; siehe `world/quests.py`).
- `lacks("KELLERSCHLUESSEL")`: Er trägt kein solches Ding bei sich.
- `has("KELLERSCHLUESSEL")`: Er trägt eines bei sich.
- `member_of("köche")`: Er ist in dieser Gilde.
- `can_join("köche")`: Er könnte ihr beitreten (ist noch nicht drin und
  hat noch keine zwei Gilden).

Die Schritte:

- `says(text)`: Der NPC sagt etwas.
- `does(text)`: Der Raum liest den Namen des NPCs und den Text ("verzieht
  das Gesicht.").
- `wait(seconds)`: Wartet; aus mehreren Sätzen wird so ein Monolog.
- `gives(prototype)`: Gibt dem, der den Ablauf ausgelöst hat, ein neues
  Ding.
- `attacks()`: Greift den an, der den Ablauf ausgelöst hat; von da an
  lässt sich der NPC auch angreifen.
- `joins(guild)`: Der, der den Ablauf ausgelöst hat, tritt der Gilde bei,
  wenn die Regeln es erlauben.
- `accepts(quest)`: Der, der den Ablauf ausgelöst hat, hat die Quest
  angenommen.
- `completes(quest)`: Er bekommt den Lohn der Quest, wenn ihr Ziel
  erreicht ist; danach ist sie abgeschlossen.
- `calls(function)`: Ruft `function(npc, who)` auf, für alles andere.

In den Texten von `says` und `does` wird `{name}` zum Namen dessen, der
den Ablauf ausgelöst hat.

Ein NPC führt nur einen Ablauf zur Zeit aus; was währenddessen auslöst,
verfällt. Nur ein Angriff unterbricht. Geht der, der den Ablauf ausgelöst
hat, aus dem Raum, bricht der Ablauf ab.

"""

import re
from collections import namedtuple

from evennia.contrib.base_systems.german.german import named
from evennia.prototypes.spawner import spawn
from evennia.utils.utils import delay, make_iter

# Die Ereignisse.
ADDRESSED = "addressed"
SAID = "said"
ENTERS = "enters"
RECEIVES = "receives"
ATTACKED = "attacked"

# Die Arten von Schritten.
SAY = "says"
DO = "does"
PAUSE = "wait"
GIVE = "gives"
ATTACK = "attacks"
JOIN = "joins"
ACCEPT = "accepts"
COMPLETE = "completes"
CALL = "calls"

Trigger = namedtuple("Trigger", "event words steps conditions")
Step = namedtuple("Step", "kind value")


def _trigger(event, words, steps, when):
    """Baut einen Auslöser; Stichwörter zählen kleingeschrieben."""
    return Trigger(
        event,
        tuple(word.lower() for word in words),
        tuple(steps or ()),
        tuple(make_iter(when)) if when else (),
    )


def addressed(*words, steps=None, when=None):
    """
    Auslöser: Jemand spricht den NPC an.

    Args:
        *words (str): Stichwörter; ohne greift er bei jeder Ansprache.
        steps (list): Die Schritte.
        when (callable or list, optional): Bedingungen, siehe oben.

    Returns:
        Trigger: Der Auslöser.

    """
    return _trigger(ADDRESSED, words, steps, when)


def said(*words, steps=None, when=None):
    """
    Auslöser: Jemand sagt etwas im Raum.

    Args:
        *words (str): Stichwörter; ohne greift er bei allem Gesagten.
        steps (list): Die Schritte.
        when (callable or list, optional): Bedingungen, siehe oben.

    Returns:
        Trigger: Der Auslöser.

    """
    return _trigger(SAID, words, steps, when)


def enters(steps=None, when=None):
    """
    Auslöser: Jemand betritt den Raum.

    Args:
        steps (list): Die Schritte.
        when (callable or list, optional): Bedingungen, siehe oben.

    Returns:
        Trigger: Der Auslöser.

    """
    return _trigger(ENTERS, (), steps, when)


def receives(*keys, steps=None, when=None):
    """
    Auslöser: Jemand gibt dem NPC etwas.

    Args:
        *keys (str): Namen von Prototypen, etwa "KELLERSCHLUESSEL"; ohne
            greift er bei jedem Ding.
        steps (list): Die Schritte.
        when (callable or list, optional): Bedingungen, siehe oben.

    Returns:
        Trigger: Der Auslöser.

    """
    return _trigger(RECEIVES, keys, steps, when)


def attacked(steps=None, when=None):
    """
    Auslöser: Jemand greift den NPC an.

    Args:
        steps (list): Die Schritte.
        when (callable or list, optional): Bedingungen, siehe oben.

    Returns:
        Trigger: Der Auslöser.

    """
    return _trigger(ATTACKED, (), steps, when)


def quest_is(key, *states):
    """
    Bedingung: Die Quest dessen, der auslöst, steht auf einem der Stände.

    Args:
        key (str): Der Schlüssel der Quest.
        *states (str or None): Die Stände: `None` (nie angenommen),
            "accepted", "done" oder "rewarded".

    Returns:
        callable: Die Bedingung, gerufen mit dem, der auslöst.

    """
    from world import quests

    return lambda actor: quests.state(actor, key) in states


def _carries(actor, prototype):
    """Ob jemand ein Ding aus einem Prototyp bei sich trägt."""
    return any(obj.tags.has(prototype.lower(), category="from_prototype") for obj in actor.contents)


def has(prototype):
    """
    Bedingung: Der, der auslöst, trägt ein Ding aus diesem Prototyp.

    Args:
        prototype (str): Der Name des Prototyps.

    Returns:
        callable: Die Bedingung.

    """
    return lambda actor: _carries(actor, prototype)


def lacks(prototype):
    """
    Bedingung: Der, der auslöst, trägt kein Ding aus diesem Prototyp.

    Args:
        prototype (str): Der Name des Prototyps.

    Returns:
        callable: Die Bedingung.

    """
    return lambda actor: not _carries(actor, prototype)


def member_of(guild):
    """
    Bedingung: Der, der auslöst, ist in dieser Gilde.

    Args:
        guild (str): Ein Schlüssel von `regeln.GUILDS`.

    Returns:
        callable: Die Bedingung.

    """
    return lambda actor: actor.in_guild(guild)


def can_join(guild):
    """
    Bedingung: Der, der auslöst, könnte dieser Gilde beitreten.

    Args:
        guild (str): Ein Schlüssel von `regeln.GUILDS`.

    Returns:
        callable: Die Bedingung.

    """
    from world import regeln

    return lambda actor: not regeln.join_problem(actor.guilds(), guild)


def says(text):
    """
    Schritt: Der NPC sagt etwas.

    Args:
        text (str): Was er sagt; `{name}` wird zum Namen des Gegenübers.

    Returns:
        Step: Der Schritt.

    """
    return Step(SAY, text)


def does(text):
    """
    Schritt: Der NPC tut etwas, das der Raum liest.

    Args:
        text (str): Der Satz ohne den Namen, etwa "verzieht das Gesicht."

    Returns:
        Step: Der Schritt.

    """
    return Step(DO, text)


def wait(seconds):
    """
    Schritt: Der NPC wartet.

    Args:
        seconds (float): Wie lange.

    Returns:
        Step: Der Schritt.

    """
    return Step(PAUSE, seconds)


def gives(prototype):
    """
    Schritt: Der NPC gibt dem Gegenüber ein neues Ding.

    Args:
        prototype (str): Der Name des Prototyps.

    Returns:
        Step: Der Schritt.

    """
    return Step(GIVE, prototype)


def attacks():
    """
    Schritt: Der NPC greift das Gegenüber an.

    Returns:
        Step: Der Schritt.

    """
    return Step(ATTACK, None)


def joins(guild):
    """
    Schritt: Das Gegenüber tritt einer Gilde bei.

    Args:
        guild (str): Ein Schlüssel von `regeln.GUILDS`.

    Returns:
        Step: Der Schritt.

    """
    return Step(JOIN, guild)


def accepts(quest):
    """
    Schritt: Das Gegenüber hat eine Quest angenommen.

    Args:
        quest (str): Der Schlüssel der Quest.

    Returns:
        Step: Der Schritt.

    """
    return Step(ACCEPT, quest)


def completes(quest):
    """
    Schritt: Das Gegenüber bekommt den Lohn einer Quest, deren Ziel
    erreicht ist.

    Args:
        quest (str): Der Schlüssel der Quest.

    Returns:
        Step: Der Schritt.

    """
    return Step(COMPLETE, quest)


def calls(function):
    """
    Schritt: Ruft eine eigene Funktion auf.

    Args:
        function (callable): Wird als `function(npc, who)` gerufen; `who`
            ist das Gegenüber.

    Returns:
        Step: Der Schritt.

    """
    return Step(CALL, function)


def words_of(text):
    """
    Zerlegt Gesagtes in Wörter.

    Args:
        text (str): Der Text.

    Returns:
        set: Die Wörter, kleingeschrieben, ohne Satzzeichen.

    """
    return set(re.findall(r"\w+", (text or "").lower()))


def matching(triggers, event, words=(), actor=None):
    """
    Sucht den Auslöser, der zu einem Ereignis passt.

    Args:
        triggers (iterable): Die Auslöser des NPCs, in ihrer Reihenfolge.
        event (str): Das Ereignis.
        words (iterable, optional): Die Wörter des Gesagten oder die Namen
            der Prototypen des gegebenen Dings, kleingeschrieben.
        actor (Object, optional): Wer das Ereignis auslöst; ihn fragen die
            Bedingungen. Ohne ihn greift kein Auslöser mit Bedingung.

    Returns:
        Trigger or None: Der erste Auslöser des Ereignisses, der keine
        Stichwörter hat oder von dem eines vorkommt, und dessen
        Bedingungen alle zutreffen.

    """
    words = set(words)
    for trigger in triggers:
        if trigger.event != event:
            continue
        if trigger.words and not words.intersection(trigger.words):
            continue
        if trigger.conditions and (
            actor is None or not all(condition(actor) for condition in trigger.conditions)
        ):
            continue
        return trigger
    return None


def _cap(text):
    """Schreibt den ersten Buchstaben groß."""
    return text[:1].upper() + text[1:]


def perform(npc, step, actor):
    """
    Führt einen Schritt aus (alle außer `wait`).

    Args:
        npc (Npc): Wer handelt.
        step (Step): Der Schritt.
        actor (Object or None): Wer den Ablauf ausgelöst hat.

    """
    from world import kampf, quests, regeln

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
    elif step.kind == JOIN and actor:
        problem = actor.join_guild(step.value)
        if problem:
            actor.msg(problem)
        else:
            actor.msg(f"|yDu bist jetzt Mitglied der {regeln.GUILDS[step.value]['name']}.|n")
    elif step.kind == ACCEPT and actor:
        quests.accept(actor, step.value)
    elif step.kind == COMPLETE and actor:
        quests.reward(actor, step.value)
    elif step.kind == CALL:
        step.value(npc, actor)


class Routine:
    """
    Ein laufender Ablauf eines NPCs. Er hängt am NPC (`npc.ndb.routine`),
    führt die Schritte nacheinander aus und wartet bei `wait` über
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
