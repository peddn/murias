"""
Befehle für den Kampf: angreifen und vom Gegner ablassen. Was im Kampf
geschieht, steht in `world/kampf.py`.

"""

from evennia import CmdSet
from evennia.contrib.base_systems.german.german import named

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


class KampfCmdSet(CmdSet):
    """Die Befehle für den Kampf."""

    key = "Kampf"

    def at_cmdset_creation(self):
        """Füllt das Set mit den beiden Befehlen."""
        self.add(CmdAttackiere)
        self.add(CmdAufgeben)
