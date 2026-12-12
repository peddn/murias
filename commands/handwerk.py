"""
Befehle des Handwerks: Leichen verwerten und Ausrüstung zu Rohstoff
zerlegen. Die Rohstoffe tragen Marken in den Gruppen, die Evennias Contrib
`crafting` für Zutaten und Werkzeuge benutzt; ein späteres Handwerk kann
darauf aufbauen.

"""

from evennia import CmdSet
from evennia.contrib.base_systems.german.german import named
from evennia.prototypes.spawner import spawn

from typeclasses.corpse import Corpse
from typeclasses.gear import Gear
from world import regeln

from .command import Command


class CmdVerwerte(Command):
    """
    Eine Leiche verwerten

    Verwendung:
      verwerte <Leiche>

    Gewinnt aus der Leiche eines Tiers, was sie hergibt: einer Ratte etwa
    ziehst du das Fell ab. Du brauchst dafür ein Jagdmesser; ein Dolch tut
    es auch. Wie gut es gelingt, entscheidet eine Probe auf dein Handwerk
    Jagen, das bei null beginnt und mit jedem Versuch wächst. Jede Leiche
    lässt sich nur einmal verwerten. Den Befehl hat nur, wer in der
    Jägergilde ist.
    """

    key = "verwerte"
    locks = regeln.guild_lock(regeln.HUNTERS)
    help_category = "Handwerk"

    def func(self):
        """Sucht die Leiche, prüft Werkzeug und Zustand, würfelt die Probe."""
        caller = self.caller
        name = self.args.strip()
        if not name:
            self.msg("Was willst du verwerten?")
            return
        corpse = caller.search(name, location=caller.location)
        if not corpse:
            return
        if not isinstance(corpse, Corpse):
            text = named(corpse, caller)
            self.msg(f"{text[:1].upper()}{text[1:]} lässt sich nicht verwerten.")
            return
        if corpse.db.harvested:
            self.msg(f"Die Leiche ist schon {corpse.db.harvested}.")
            return
        if not corpse.db.harvest:
            self.msg("Aus dieser Leiche lässt sich nichts gewinnen.")
            return
        if caller.in_combat():
            self.msg("Mitten im Kampf hast du dafür keine Hand frei.")
            return
        tools = [
            item
            for item in caller.contents
            if item.tags.has(regeln.HUNTING_TOOL, category=regeln.TOOL_CATEGORY)
        ]
        if not tools:
            self.msg("Dafür brauchst du ein Jagdmesser oder einen Dolch.")
            return
        prototype_key, _word = corpse.db.harvest
        before, _xp = caller.craft_state("hunting")
        outcome = caller.craft_test("hunting")
        corpse.harvested()
        if outcome == regeln.FUMBLE:
            # ein Schnitt, der nie tötet
            hp = caller.traits.hp
            if hp.value > 1:
                hp.current -= 1
                caller.start_recovery("hp")
            self.msg("|yDu rutschst ab und schneidest dich; die Leiche ist verdorben.|n")
        else:
            product = spawn(prototype_key)[0]
            if quality := regeln.HARVEST_QUALITY[outcome]:
                product.adjective = quality
            product.location = caller
            won = named(product, caller, case="akk", definite=False)
            if outcome == regeln.FAILURE:
                self.msg(
                    f"Du verwertest die Leiche, aber es gerät dir schlecht: Du behältst {won}."
                )
            else:
                self.msg(f"Du verwertest die Leiche und gewinnst {won}.")
        after, _xp = caller.craft_state("hunting")
        if after > before:
            self.msg(f"|y{regeln.CRAFTS['hunting']} steigt auf {after} %.|n")
        text = named(caller, None)
        caller.location.msg_contents(
            f"{text[:1].upper()}{text[1:]} macht sich an einer Leiche zu schaffen.", exclude=caller
        )


class CmdZerlege(Command):
    """
    Ein Ausrüstungsstück zu Rohstoff zerlegen

    Verwendung:
      zerlege <Gegenstand>

    Macht aus einer Waffe, einem Schild oder einer Rüstung in deinem Besitz
    einen unbrauchbaren Rest, der als Rohstoff dient: ein Schwert gibt
    Eisen, ein Schild Holz, eine Lederrüstung Leder. Das lässt sich nicht
    rückgängig machen.

    Zerlegen darf nur, wer in der Gilde ist, die das Stück herstellt:
    Fernwaffen die Jägergilde, Rüstung aus Stoff und Leder die Schneider,
    alles andere die Schmiede.
    """

    key = "zerlege"
    locks = "cmd:all()"
    help_category = "Handwerk"

    def func(self):
        """Sucht das Stück im Besitz und macht es zum Rest."""
        caller = self.caller
        name = self.args.strip()
        if not name:
            self.msg("Was willst du zerlegen?")
            return
        item = caller.search(
            name,
            location=caller,
            nofound_string=f"Du trägst nichts bei dir, das '{name}' heißt.",
        )
        if not item:
            return
        if not isinstance(item, Gear):
            text = named(item, caller)
            self.msg(f"{text[:1].upper()}{text[1:]} lässt sich nicht zerlegen.")
            return
        guild = item.guild()
        if not caller.in_guild(guild):
            text = named(item, caller, case="akk")
            self.msg(
                f"{text[:1].upper()}{text[1:]} zu zerlegen ist Sache der"
                f" {regeln.GUILDS[guild]['name']}."
            )
            return
        before = named(item, caller, case="akk")
        rest = item.ruin()
        self.msg(f"Du zerlegst {before}. Übrig bleibt {named(rest, caller, definite=False)}.")


class HandwerkCmdSet(CmdSet):
    """Die Befehle des Handwerks."""

    key = "Handwerk"

    def at_cmdset_creation(self):
        """Füllt das Set mit den beiden Befehlen."""
        self.add(CmdVerwerte)
        self.add(CmdZerlege)
