"""
Der Kampf: wer wen angreift und was in einer Kampfrunde geschieht.

Gekämpft wird im Takt. Solange in einem Raum jemand angreift, hängt an dem
Raum ein Skript (`CombatManager`), das alle paar Sekunden eine Runde
auslöst. In einer Runde greift jeder Kämpfer einmal sein Ziel an, in der
Reihenfolge der Fertigkeitswerte; der Angegriffene pariert oder weicht von
selbst aus, je nachdem, was er besser kann. Ein Gegner, der angegriffen
wird, schlägt von da an zurück. Kämpft niemand mehr, löscht
sich das Skript.

Wen eine Figur angreift, steht an ihr im Attribut `combat_target`. Die
Würfe und ihre Auswertung liegen in `world/regeln.py`, Waffen, Abwehr und
Niederlage in `typeclasses/characters.py`.

Vereinfachungen gegenüber dem Regelwerk, weil ein Raum keine Entfernungen
kennt: Mit einer Fernwaffe schießt man nur, solange einen niemand im
Nahkampf bedrängt; einem Geschoss kann man weder ausweichen noch es
parieren. Wer den Raum verlässt, ist dem Kampf entkommen.

"""

from evennia.contrib.base_systems.german.german import named
from evennia.contrib.rpg.dice import roll

from typeclasses.scripts import Script

from . import npcs, quests, regeln

MANAGER_KEY = "combat_manager"


def cap(text):
    """
    Schreibt den ersten Buchstaben groß, für Namen am Satzanfang.

    Args:
        text (str): Etwa "die Ratte".

    Returns:
        str: "Die Ratte".

    """
    return text[:1].upper() + text[1:]


def fighters(room):
    """
    Nennt, wer in einem Raum gerade jemanden angreift.

    Args:
        room (Object): Der Raum.

    Returns:
        list: Die Angreifer.

    """
    return [obj for obj in room.contents if obj.db.combat_target]


def stop_attack(attacker):
    """
    Lässt jemanden von seinem Ziel ablassen.

    Args:
        attacker (Object): Der Angreifer.

    Returns:
        Object or None: Das bisherige Ziel.

    """
    target = attacker.db.combat_target
    attacker.attributes.remove("combat_target")
    return target


def start_attack(attacker, victim):
    """
    Beginnt einen Angriff. Wer angegriffen wird und selbst niemanden
    angreift, wehrt sich. Der Raum bekommt den Takt, wenn er noch keinen
    hat; die erste Runde folgt sofort.

    Args:
        attacker (Character): Wer angreift.
        victim (Object): Das Ziel.

    Returns:
        str: Was dagegen spricht, oder ein leerer Text, wenn der Angriff
        läuft.

    """
    if victim == attacker:
        return "Dich selbst angreifen? Das wäre doch ziemlich unklug."
    if not hasattr(victim, "traits") or not victim.attributes.has("slots"):
        return "Das kannst du nicht angreifen."
    # die Sperre schützt Spielerfiguren voreinander, nicht vor Gegnern
    if not attacker.is_mob and not victim.access(
        attacker, "attack", default=False, no_superuser_bypass=True
    ):
        return f"{cap(named(victim, attacker, case='akk'))} kannst du nicht angreifen."
    room = attacker.location
    # nur wenn der Kampf wirklich läuft; ein Ziel ohne Takt ist ein Rest
    # (der Server hat inzwischen neu geladen, oder der Takt ist ausgelaufen)
    if attacker.db.combat_target == victim and room.scripts.get(MANAGER_KEY):
        return f"Du greifst {named(victim, attacker, case='akk')} schon an."
    attacker.db.combat_target = victim
    attacker.msg(f"Du greifst {named(victim, attacker, case='akk')} an.")
    victim.msg(f"{cap(named(attacker, victim))} greift dich an!")
    room.msg_contents(
        f"{cap(named(attacker, None))} greift {named(victim, None, case='akk')} an.",
        exclude=[attacker, victim],
    )
    if not victim.db.combat_target:
        victim.db.combat_target = attacker
    # ein NPC kann auf den Angriff mit einem Ablauf antworten
    if hasattr(victim, "react"):
        victim.react(npcs.ATTACKED, attacker)
    _rally(victim, attacker, room)
    if not room.scripts.get(MANAGER_KEY):
        room.scripts.add(CombatManager)
    return ""


def provoke(character):
    """
    Lässt die angriffslustigen Gegner im Raum einer Spielerfigur auf sie
    losgehen. Wird gerufen, wenn sie einen Raum betritt.

    Args:
        character (Character): Die Figur. Für Gegner geschieht nichts.

    """
    room = character.location
    if not room or character.is_mob or not character.is_prey():
        return
    for mob in list(room.contents):
        if getattr(mob, "is_mob", False) and mob.is_aggressive() and not mob.db.combat_target:
            start_attack(mob, character)


def _rally(victim, attacker, room):
    """
    Ruft den Trupp eines angegriffenen Gegners zu Hilfe: Wer im Raum zum
    selben Trupp gehört, seinem Trupp beisteht und niemanden angreift,
    greift den Angreifer an.
    """
    pack = victim.get_pack() if getattr(victim, "is_mob", False) else None
    if not pack:
        return
    for mob in room.contents:
        if (
            mob != victim
            and getattr(mob, "is_mob", False)
            and mob.get_pack() == pack
            and mob.stands_by_pack()
            and not mob.db.combat_target
        ):
            mob.db.combat_target = attacker
            attacker.msg(f"{cap(named(mob, attacker))} eilt zu Hilfe und greift dich an!")
            room.msg_contents(f"{cap(named(mob, None))} eilt zu Hilfe.", exclude=[attacker, mob])


def _seek_target(mob, room):
    """
    Lässt einen angriffslustigen Gegner, der kein Ziel mehr hat, auf die
    nächste Spielerfigur im Raum losgehen.
    """
    if not getattr(mob, "is_mob", False) or not mob.is_aggressive() or mob.db.combat_target:
        return
    for obj in room.contents:
        if not getattr(obj, "is_mob", True) and obj.is_prey():
            start_attack(mob, obj)
            return


def _engaged(attacker, room):
    """Ob jemand im Raum den Angreifer im Nahkampf bedrängt."""
    close = attacker.ndb.combat_pressed_by or set()
    return any(obj in close and obj.db.combat_target == attacker for obj in room.contents)


def _defeat(victim, attacker, room):
    """
    Beendet alle Kämpfe um einen Besiegten, meldet die Niederlage und
    verteilt die Erfahrung zu gleichen Teilen an alle, die ihn angegriffen
    haben.
    """
    winners = [attacker]
    for other in fighters(room):
        if other.db.combat_target == victim:
            stop_attack(other)
            if other not in winners:
                winners.append(other)
    stop_attack(victim)
    victim.ndb.combat_stunned = False
    attacker.msg(f"|gDu hast {named(victim, attacker, case='akk')} besiegt.|n")
    victim.msg(f"|r{cap(named(attacker, victim))} hat dich besiegt.|n")
    room.msg_contents(f"{cap(named(victim, None))} bricht zusammen.", exclude=[attacker, victim])
    for winner in winners:
        winner.gain_xp(regeln.xp_award(victim.xp_value, victim.level, winner.level, len(winners)))
        # der Sieg zählt für die Quests aller, die beteiligt waren
        if not winner.is_mob:
            quests.note_defeat(winner, victim)
    victim.at_defeat(attacker)
    # wer den Besiegten angegriffen hat und angriffslustig ist, sucht weiter
    for winner in winners:
        if winner.location == room:
            _seek_target(winner, room)


def _attack(attacker, victim, room, defences):
    """
    Führt den Angriff eines Kämpfers in dieser Runde aus.

    Args:
        attacker (Character): Wer angreift.
        victim (Character): Das Ziel, im selben Raum.
        room (Object): Der Raum.
        defences (dict): Wie oft sich jeder in dieser Runde schon gewehrt
            hat; wird fortgeschrieben.

    """
    a_own, a_seen, a_any = "Du", cap(named(attacker, victim)), cap(named(attacker, None))
    v_own = named(victim, attacker, case="akk")
    v_any = named(victim, None, case="akk")
    others = [attacker, victim]

    skill = attacker.attack_skill()
    ranged = skill == "ranged"
    if ranged and _engaged(attacker, room):
        attacker.msg(
            f"Im Nahkampf kannst du mit {attacker.attack_phrase(attacker)} nichts ausrichten."
        )
        return
    attack = attacker.skill_test(skill)

    defence, kind = None, None
    if attack in (regeln.SUCCESS, regeln.CRITICAL) and not ranged:
        parry_skill = victim.parry_skill()
        kind, _value = regeln.best_defence(
            victim.traits.dodge.value, victim.traits.get(parry_skill).value
        )
        earlier = defences.get(victim, 0)
        defences[victim] = earlier + 1
        defence = victim.skill_test(
            parry_skill if kind == "parry" else "dodge",
            modifier=-regeln.DEFENCE_PENALTY * earlier,
        )
    if not ranged:
        victim.ndb.combat_pressed_by = (victim.ndb.combat_pressed_by or set()) | {attacker}

    result, attacker_fumbles, victim_fumbles = regeln.resolve_attack(
        attack, defence, parry=kind == "parry"
    )
    if result == regeln.MISS:
        attacker.msg(f"Du verfehlst {v_own}.")
        victim.msg(f"{a_seen} verfehlt dich.")
        room.msg_contents(f"{a_any} verfehlt {v_any}.", exclude=others)
    elif result == regeln.BLOCKED:
        how = "wird pariert" if kind == "parry" else "geht ins Leere"
        mine = "du parierst" if kind == "parry" else "du weichst aus"
        attacker.msg(f"Du greifst {v_own} an, doch dein Angriff {how}.")
        victim.msg(f"{a_seen} greift dich an, doch {mine}.")
        room.msg_contents(f"{a_any} greift {v_any} an, doch der Angriff {how}.", exclude=others)
    else:
        # Jeder Treffer landet in einer Zone; nur die Rüstung dort schützt.
        # Genannt wird die Zone nur bei Wesen, die Rüstungsteile tragen.
        zone = regeln.hit_zone(roll(1, 100))
        where = f" {regeln.ZONE_PHRASES[zone]}" if victim.has_zones else ""
        if result == regeln.HIT_MAX:
            damage, mark = attacker.max_damage(), "|rVolltreffer!|n "
        else:
            damage = regeln.damage_taken(*attacker.roll_damage(), victim.armour_at(zone))
            mark = ""
        victim.traits.hp.current -= damage
        victim.start_recovery("hp")
        if damage:
            attacker.msg(
                f"{mark}Du triffst {v_own} mit {attacker.attack_phrase(attacker)}{where}: "
                f"{damage} Schaden."
            )
            victim.msg(
                f"{mark}{a_seen} trifft dich mit {attacker.attack_phrase(victim)}{where}: "
                f"{damage} Schaden."
            )
            room.msg_contents(
                f"{mark}{a_any} trifft {v_any} mit {attacker.attack_phrase(None)}{where}.",
                exclude=others,
            )
        else:
            attacker.msg(f"Du triffst {v_own}{where}, doch die Rüstung fängt den Treffer ab.")
            victim.msg(f"{a_seen} trifft dich{where}, doch deine Rüstung fängt den Treffer ab.")
            room.msg_contents(
                f"{a_any} trifft {v_any}{where}, doch die Rüstung fängt den Treffer ab.",
                exclude=others,
            )

    for fumbler, fumbles in ((attacker, attacker_fumbles), (victim, victim_fumbles)):
        if fumbles:
            fumbler.ndb.combat_stunned = True
            fumbler.msg("|yDu patzt und gerätst ins Straucheln.|n")
            room.msg_contents(f"{cap(named(fumbler, None))} gerät ins Straucheln.", exclude=fumbler)

    if victim.traits.hp.value <= 0:
        _defeat(victim, attacker, room)
    elif victim.retaliates and not victim.db.combat_target:
        victim.db.combat_target = attacker
        _rally(victim, attacker, room)


def run_round(room):
    """
    Spielt eine Kampfrunde in einem Raum: Jeder Kämpfer handelt einmal, der
    mit dem höchsten Wert in seiner Angriffsfertigkeit zuerst.

    Args:
        room (Object): Der Raum.

    Returns:
        bool: Ob danach noch jemand kämpft.

    """
    order = sorted(
        fighters(room),
        key=lambda obj: obj.traits.get(obj.attack_skill()).value,
        reverse=True,
    )
    defences = {}
    for attacker in order:
        victim = attacker.db.combat_target
        if not victim or attacker.location != room:
            # in dieser Runde besiegt oder aus dem Kampf genommen
            continue
        if victim.location != room:
            stop_attack(attacker)
            attacker.msg("Dein Gegner ist nicht mehr hier.")
            _seek_target(attacker, room)
            continue
        if attacker.ndb.combat_stunned:
            attacker.ndb.combat_stunned = False
            attacker.msg("Du fängst dich wieder.")
            continue
        # eine Kampfrunde zehrt an Sättigung und Wasser (nur bei Spielerfiguren)
        attacker.spend("combat_round")
        _attack(attacker, victim, room, defences)
    return bool(fighters(room))


class CombatManager(Script):
    """
    Der Takt des Kampfs in einem Raum. Das Skript hängt am Raum (`self.obj`)
    und löst alle `regeln.COMBAT_ROUND` Sekunden eine Runde aus; die erste
    sofort. Es übersteht einen Neustart des Servers und löscht sich, sobald
    im Raum niemand mehr kämpft.

    """

    def at_script_creation(self):
        """Stellt Namen und Takt ein."""
        self.key = MANAGER_KEY
        self.desc = "Kampf in diesem Raum"
        self.interval = regeln.COMBAT_ROUND
        self.start_delay = False
        self.persistent = True

    def at_repeat(self, **kwargs):
        """Spielt eine Runde und räumt auf, wenn der Kampf vorbei ist."""
        if not run_round(self.obj):
            self.delete()
