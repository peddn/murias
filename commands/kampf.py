"""
Befehle für den Kampf: angreifen, vom Gegner ablassen, Leichen plündern. Was im Kampf
geschieht, steht in `world/kampf.py`.

"""

from evennia import CmdSet
from evennia.contrib.base_systems.german.german import named, numbered_names
from evennia.utils.utils import iter_to_str

from typeclasses.corpse import Corpse
from world import kampf

from .command import Command


class CmdAttackiere(Command):
    """
    Jemanden angreifen

    Verwendung:
      attackiere <Ziel>

    Du greifst das Ziel an und kämpfst von da an von selbst weiter: alle
    paar Sekunden ein Angriff mit dem, was du in der Hand führst, sonst mit
    der Faust. Angriffe auf dich parierst du oder weichst ihnen aus, je
    nachdem, was du besser kannst. Mit "aufgeben" lässt du vom Gegner ab.

    Stehen mehrere gleiche Gegner da, trifft es den ersten, den du noch
    nicht angreifst; mit "attackiere 2. Riesenratte" wählst du einen bestimmten.
    """

    key = "attackiere"
    aliases = ["atta"]
    locks = "cmd:all()"
    help_category = "Kampf"

    def func(self):
        """Sucht das Ziel im Raum und beginnt den Angriff."""
        caller = self.caller
        name = self.args.strip()
        if not name:
            self.msg("Wen willst du angreifen?")
            return
        if not caller.location:
            self.msg("Hier gibt es niemanden, den du angreifen könntest.")
            return
        # Stehen mehrere da, die so heißen, soll niemand erst wählen müssen:
        # Gemeint ist der erste, den man noch nicht angreift. Mit "2. Riesenratte"
        # lässt sich weiterhin ein bestimmter nennen.
        matches = caller.search(name, location=caller.location, quiet=True)
        fresh = [obj for obj in matches if obj != caller.db.combat_target]
        if len(matches) > 1 and fresh:
            victim = fresh[0]
        else:
            victim = caller.search(name, location=caller.location)
        if not victim:
            return
        if problem := kampf.start_attack(caller, victim):
            self.msg(problem)


class CmdAufgeben(Command):
    """
    Vom Gegner ablassen

    Verwendung:
      aufgeben

    Du hörst auf anzugreifen. Dein Gegner muss das nicht ebenso halten:
    Greift er weiter an, wehrst du dich noch, schlägst aber nicht zurück.
    Wer den Ort verlässt, ist dem Kampf entkommen.
    """

    key = "aufgeben"
    aliases = ["aufg"]
    locks = "cmd:all()"
    help_category = "Kampf"

    def func(self):
        """Nimmt dem Rufer sein Ziel."""
        caller = self.caller
        victim = kampf.stop_attack(caller)
        if not victim:
            self.msg("Du greifst niemanden an.")
            return
        self.msg(f"Du lässt von {named(victim, caller, case='dat')} ab.")
        victim.msg(f"{kampf.cap(named(caller, victim))} lässt von dir ab.")
        if caller.location:
            caller.location.msg_contents(
                f"{kampf.cap(named(caller, None))} lässt von "
                f"{named(victim, None, case='dat')} ab.",
                exclude=[caller, victim],
            )


class CmdPluendere(Command):
    """
    Eine Leiche plündern

    Verwendung:
      plündere <Leiche>

    Nimmt alles, was in einer Leiche liegt, in deinen Besitz. Was darin
    ist, zeigt dir vorher "schau <Leiche>". Eine Leiche zerfällt nach
    einigen Minuten; was dann noch in ihr lag, liegt offen am Boden.
    """

    key = "plündere"
    aliases = ["plü", "pluendere"]
    locks = "cmd:all()"
    help_category = "Kampf"

    def func(self):
        """Sucht die Leiche im Raum und räumt sie aus."""
        caller = self.caller
        name = self.args.strip()
        if not name:
            self.msg("Was willst du plündern?")
            return
        corpse = self.find(name, location=caller.location)
        if not corpse:
            return
        if not isinstance(corpse, Corpse):
            self.msg(f"{kampf.cap(named(corpse, caller))} lässt sich nicht plündern.")
            return
        if not corpse.contents and not name[:1].isdigit():
            # von mehreren Leichen die erste, in der etwas liegt
            others = caller.search(name, location=caller.location, quiet=True)
            full = [obj for obj in others if isinstance(obj, Corpse) and obj.contents]
            corpse = full[0] if full else corpse
        # benannt vor dem Nehmen: Geld verschmilzt mit dem, das man schon hat
        found = list(corpse.contents)
        names = iter_to_str(numbered_names(found, caller, case="akk"), endsep=" und")
        taken = [item for item in found if item.move_to(caller, quiet=True, move_type="get")]
        if not taken:
            self.msg("Die Leiche hat nichts bei sich.")
            return
        if len(taken) != len(found):
            names = iter_to_str(numbered_names(taken, caller, case="akk"), endsep=" und")
        self.msg(f"Du plünderst die Leiche und nimmst {names}.")
        caller.location.msg_contents(
            f"{kampf.cap(named(caller, None))} plündert eine Leiche.", exclude=caller
        )


class KampfCmdSet(CmdSet):
    """Die Befehle für den Kampf."""

    key = "Kampf"

    def at_cmdset_creation(self):
        """Füllt das Set mit den drei Befehlen."""
        self.add(CmdAttackiere)
        self.add(CmdAufgeben)
        self.add(CmdPluendere)
