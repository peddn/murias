"""
Befehle zum Essen und Trinken: `iss` und `trink`.

Essbar ist, was das Attribut `nutrition` hat, trinkbar, was `hydration`
hat: wie viel es Hunger oder Durst stillt (der Vorrat reicht von 0 bis
`regeln.NEED_MAX`). Ist der Vorrat voll, geht nichts mehr, was ihn füllen
würde; was ihn nicht füllt (Wert 0, etwa ein Trank), geht immer. Dazu kann
ein Ding sofort Punkte zurückgeben (`restores`, etwa `{"hp": 3}`) und eine
Wirkung haben (`effect`, siehe `world/wirkungen.py`). Im Kampf braucht man
eine freie Hand.

"""

from evennia import CmdSet
from evennia.contrib.base_systems.german.german import named

from world import regeln

from .command import Command


class ConsumeCommand(Command):
    """
    Gemeinsame Grundlage von `iss` und `trink`; die Unterklassen nennen nur
    den Vorrat, das Attribut und ihre Wörter.
    """

    locks = "cmd:all()"
    help_category = "Allgemein"
    auto_help = False
    # der Vorrat und das Attribut, das sagt, wie viel ein Ding ihn auffüllt
    need = "food"
    attribute = "nutrition"
    # die Wörter für Meldungen
    infinitive = "essen"
    you = "isst"
    they = "isst"
    full = "Du bist satt; mehr bekommst du nicht hinunter."

    def func(self):
        """Sucht das Ding, prüft Lage und Vorrat, verbraucht es."""
        caller = self.caller
        name = self.args.strip()
        if not name:
            self.msg(f"Was willst du {self.infinitive}?")
            return
        thing = caller.search(name)
        if not thing:
            return
        if not thing.attributes.has(self.attribute):
            text = named(thing, caller, case="akk")
            self.msg(f"{text[:1].upper()}{text[1:]} kannst du nicht {self.infinitive}.")
            return
        if caller.in_combat() and not caller.free_hands():
            self.msg("Dafür brauchst du im Kampf eine freie Hand.")
            return
        amount = thing.attributes.get(self.attribute) or 0
        if regeln.is_full(amount, caller.need(self.need).value):
            self.msg(self.full)
            return
        self.msg(f"Du {self.you} {named(thing, caller, case='akk')}.")
        if amount:
            caller.nourish(self.need, amount)
        for pool, points in (thing.attributes.get("restores") or {}).items():
            trait = caller.traits.get(pool)
            if trait and trait.value < trait.max:
                trait.current = min(trait.current + points, trait.max)
                self.msg(f"{trait.name} +{points} ({trait.value} von {trait.max})")
        if caller.take_effect(thing) == "full":
            self.msg("Du spürst keine weitere Wirkung.")
        thing.delete()
        text = named(caller, None)
        caller.location.msg_contents(
            f"{text[:1].upper()}{text[1:]} {self.they} etwas.", exclude=caller
        )


class CmdIss(ConsumeCommand):
    """
    Etwas essen

    Verwendung:
      iss <Speise>

    Isst etwas aus deinem Besitz oder vom Boden. Wie hungrig du bist,
    zeigt "spielstand". Hunger senkt Stärke, Konstitution und Gewandtheit,
    ganz ausgehungert bis auf die Hälfte. Wer satt ist, bekommt nichts
    mehr hinunter.

    Manches Essen hat eine Wirkung, die eine Weile anhält. Du kannst
    höchstens drei Wirkungen zugleich haben, aus Essen und Tränken
    zusammen; isst du dasselbe noch einmal, läuft seine Wirkung einfach
    weiter. Im Kampf brauchst du dafür eine freie Hand.
    """

    key = "iss"
    aliases = ["esse"]
    auto_help = True


class CmdTrink(ConsumeCommand):
    """
    Etwas trinken

    Verwendung:
      trink <Getränk>

    Trinkt etwas aus deinem Besitz oder vom Boden. Wie durstig du bist,
    zeigt "spielstand". Durst senkt Intelligenz, Seelenkraft und Charisma,
    ganz ausgedörrt bis auf die Hälfte. Wer keinen Durst hat, kann nichts
    trinken, das den Durst stillt; ein Trank, der das nicht tut, geht immer.

    Tränke haben Wirkungen. Du kannst höchstens drei Wirkungen zugleich
    haben, aus Essen und Tränken zusammen; trinkst du denselben Trank noch
    einmal, läuft seine Wirkung einfach weiter. Im Kampf brauchst du dafür
    eine freie Hand.
    """

    key = "trink"
    aliases = ["trinke"]
    auto_help = True
    need = "water"
    attribute = "hydration"
    infinitive = "trinken"
    you = "trinkst"
    they = "trinkt"
    full = "Du hast keinen Durst."


class VersorgungCmdSet(CmdSet):
    """Essen und Trinken."""

    key = "Versorgung"

    def at_cmdset_creation(self):
        """Füllt das Set mit den beiden Befehlen."""
        self.add(CmdIss)
        self.add(CmdTrink)
