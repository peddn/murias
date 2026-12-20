"""
Befehle des Handwerks: Leichen verwerten, Vorkommen sammeln und
Ausrüstung zu Rohstoff zerlegen. Die Rohstoffe tragen Marken in den
Gruppen, die Evennias Contrib `crafting` für Zutaten und Werkzeuge
benutzt; ein späteres Handwerk kann darauf aufbauen.

"""

from evennia import CmdSet
from evennia.contrib.base_systems.german.german import named, numbered_names
from evennia.prototypes.spawner import spawn
from evennia.utils.utils import iter_to_str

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
        corpse = self.find(name, location=caller.location)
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
        caller.spend("gather")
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
        item = self.find(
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


class GatherCommand(Command):
    """
    Gemeinsame Grundlage der Sammelbefehle: Jede Unterklasse ist ein Verb
    aus `regeln.GATHERING` und hat nur seinen Schlüssel, die Sperre seiner
    Gilde, die Hilfe und, wenn es ein Werkzeug braucht, wie die Meldung es
    nennt.
    """

    locks = "cmd:false()"
    help_category = "Handwerk"
    auto_help = False
    # wie die Meldung das Werkzeug nennt, etwa "eine Axt"
    tool_text = ""

    def func(self):
        """Sucht das Vorkommen, prüft Werkzeug und Lage, würfelt die Probe."""
        from typeclasses.deposits import Deposit
        from world import bestaende

        caller = self.caller
        rule = regeln.GATHERING[self.key]
        name = self.args.strip()
        if not name:
            self.msg(f"Was willst du {rule['infinitive']}?")
            return
        deposit = self.find(name, location=caller.location)
        if not deposit:
            return
        if not isinstance(deposit, Deposit):
            text = named(deposit, caller, case="akk")
            self.msg(f"{text[:1].upper()}{text[1:]} kannst du nicht {rule['infinitive']}.")
            return
        if caller.in_combat():
            self.msg("Mitten im Kampf hast du dafür keine Hand frei.")
            return
        if rule["tool"] and not any(
            item.tags.has(rule["tool"], category=regeln.TOOL_CATEGORY) for item in caller.contents
        ):
            self.msg(f"Dafür brauchst du {self.tool_text}.")
            return
        craft = rule["craft"]
        before, _xp = caller.craft_state(craft)
        outcome = caller.craft_test(craft)
        caller.spend("gather")
        product_key = deposit.yields
        # erst melden, dann löschen: Der Verwalter liest die Marke des Bestands
        bestaende.note_death(deposit)
        deposit.delete()
        if outcome == regeln.FUMBLE:
            self.msg("Es misslingt dir; es bleibt nichts Brauchbares.")
        else:
            product = spawn(product_key)[0]
            if quality := regeln.GATHER_QUALITY[outcome]:
                product.adjective = quality
            product.location = caller
            won = named(product, caller, case="akk", definite=False)
            self.msg(f"Du {rule['you']} und gewinnst {won}.")
        after, _xp = caller.craft_state(craft)
        if after > before:
            self.msg(f"|y{regeln.CRAFTS[craft]} steigt auf {after} %.|n")
        text = named(caller, None)
        caller.location.msg_contents(
            f"{text[:1].upper()}{text[1:]} macht sich hier zu schaffen.", exclude=caller
        )


class CmdSammle(Command):
    """
    Beeren, Pilze und anderes Freie sammeln

    Verwendung:
      sammle <was>

    Sammelt, was frei wächst und keiner Gilde gehört: Beeren von einem
    Busch, Pilze im Wald. Das kann jeder, ohne Werkzeug, und es gelingt
    immer. Danach ist die Stelle leer; anderswo wächst Neues nach.

    Beispiele:
      sammle beeren
      sammle pilze
    """

    key = "sammle"
    aliases = ["sammel"]
    locks = "cmd:all()"
    help_category = "Allgemein"

    def func(self):
        """Sucht das freie Vorkommen und gibt seinen Ertrag."""
        from typeclasses.deposits import Deposit
        from world import bestaende

        caller = self.caller
        name = self.args.strip()
        if not name:
            self.msg("Was willst du sammeln?")
            return
        deposit = self.find(name, location=caller.location)
        if not deposit:
            return
        if not isinstance(deposit, Deposit) or not deposit.is_free:
            text = named(deposit, caller, case="akk")
            self.msg(f"{text[:1].upper()}{text[1:]} kannst du nicht einfach sammeln.")
            return
        if caller.in_combat():
            self.msg("Mitten im Kampf hast du dafür keine Hand frei.")
            return
        caller.spend("gather")
        products = [spawn(deposit.yields)[0] for _ in range(max(deposit.amount, 1))]
        # erst melden, dann löschen: Der Verwalter liest die Marke des Bestands
        bestaende.note_death(deposit)
        deposit.delete()
        won = iter_to_str(numbered_names(products, caller, case="akk"), endsep=" und")
        for product in products:
            product.location = caller
        self.msg(f"Du sammelst und erhältst {won}.")
        text = named(caller, None)
        caller.location.msg_contents(f"{text[:1].upper()}{text[1:]} sammelt etwas.", exclude=caller)


class CmdHacke(GatherCommand):
    """
    Holz schlagen

    Verwendung:
      hacke <Vorkommen>

    Schlägt Holz aus einem Vorkommen, das du als Mitglied der Jägergilde
    erkennst. Du brauchst eine Axt; eine Streitaxt tut es auch. Wie gut
    es gelingt, entscheidet eine Probe auf dein Handwerk Holzfällen, das
    bei null beginnt und mit jedem Versuch wächst. Danach ist das
    Vorkommen erschöpft; anderswo im Gebiet wächst ein neues nach.
    """

    key = "hacke"
    locks = regeln.guild_lock(regeln.HUNTERS)
    auto_help = True
    tool_text = "eine Axt"


class CmdSchuerfe(GatherCommand):
    """
    Erz und Salz schürfen

    Verwendung:
      schürfe <Vorkommen>

    Schürft aus einem Vorkommen, das du als Mitglied der Schmiede
    erkennst. Du brauchst eine Spitzhacke. Wie gut es gelingt, entscheidet
    eine Probe auf dein Handwerk Bergbau, das bei null beginnt und mit
    jedem Versuch wächst. Danach ist das Vorkommen erschöpft; anderswo im
    Gebiet wächst ein neues nach.
    """

    key = "schürfe"
    locks = regeln.guild_lock(regeln.SMITHS)
    auto_help = True
    tool_text = "eine Spitzhacke"


class CmdPfluecke(GatherCommand):
    """
    Kräuter pflücken

    Verwendung:
      pflücke <Vorkommen>

    Pflückt aus einem Vorkommen, das du als Mitglied der Alchemisten
    erkennst. Wie gut es gelingt, entscheidet eine Probe auf dein Handwerk
    Kräuterkunde, das bei null beginnt und mit jedem Versuch wächst.
    Danach ist das Vorkommen erschöpft; anderswo im Gebiet wächst ein neues
    nach.
    """

    key = "pflücke"
    locks = regeln.guild_lock(regeln.ALCHEMISTS)
    auto_help = True


class CmdErnte(GatherCommand):
    """
    Gemüse, Beeren und Kräuter ernten

    Verwendung:
      ernte <Vorkommen>

    Erntet aus einem Vorkommen, das du als Mitglied der Köche erkennst. Wie
    gut es gelingt, entscheidet eine Probe auf dein Handwerk Ernten, das
    bei null beginnt und mit jedem Versuch wächst. Danach ist das
    Vorkommen erschöpft; anderswo im Gebiet wächst ein neues nach.
    """

    key = "ernte"
    locks = regeln.guild_lock(regeln.COOKS)
    auto_help = True


class HandwerkCmdSet(CmdSet):
    """Die Befehle des Handwerks."""

    key = "Handwerk"

    def at_cmdset_creation(self):
        """Füllt das Set mit den Befehlen."""
        for cmd in (
            CmdVerwerte,
            CmdZerlege,
            CmdSammle,
            CmdHacke,
            CmdSchuerfe,
            CmdPfluecke,
            CmdErnte,
        ):
            self.add(cmd)
