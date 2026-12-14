"""
Befehle zum Herstellen: `gerbe`, `fertige`, `nähe`, `schmelze`,
`schmiede`, `koche` und `braue`.

Jedes Verb gehört einer Gilde und trainiert ihr Herstellungshandwerk
(`regeln.CRAFTING`). Ohne Argument zeigt es seine Rezepte; mit dem Namen
eines Rezepts stellt es her. Die Rezepte stehen in `world/rezepte.py` und
laufen über Evennias Contrib `game_systems/crafting`: Der Befehl übergibt
alles, was die Figur trägt, und die Werkstätten im Raum; das Rezept sucht
sich Zutaten und Werkzeug heraus.

"""

from evennia import CmdSet
from evennia.contrib.base_systems.german.german import named
from evennia.utils.utils import iter_to_str

from world import regeln, rezepte

from .command import Command


class CraftCommand(Command):
    """
    Gemeinsame Grundlage der Herstellungsbefehle: Jede Unterklasse ist ein
    Verb aus `regeln.CRAFTING` und hat nur seinen Schlüssel, die Sperre
    seiner Gilde und die Hilfe.
    """

    locks = "cmd:false()"
    help_category = "Handwerk"
    auto_help = False

    def func(self):
        """Zeigt die Rezepte des Verbs oder stellt eines her."""
        caller = self.caller
        rule = regeln.CRAFTING[self.key]
        recipes = rezepte.recipes_of(self.key)
        name = self.args.strip()
        if not name:
            lines = "\n".join(f"  {recipe.summary()}" for recipe in recipes)
            self.msg(f"Mit „{self.key}“ kannst du herstellen:\n{lines}")
            return
        found = rezepte.find(recipes, name)
        if not found:
            self.msg(f"Ein Rezept '{name}' gibt es für „{self.key}“ nicht.")
            return
        if len(found) > 1:
            labels = iter_to_str([recipe.label() for recipe in found], endsep=" oder")
            self.msg(f"Welches Rezept meinst du: {labels}?")
            return
        if caller.in_combat():
            self.msg("Mitten im Kampf hast du dafür keine Hand frei.")
            return
        recipe_class = found[0]
        # Werkzeug und Zutaten trägt man bei sich; aus dem Raum zählen nur
        # die Werkstätten des Rezepts
        workshops = [
            obj
            for obj in caller.location.contents
            if any(
                obj.tags.has(tag, category=regeln.TOOL_CATEGORY) for tag in recipe_class.workshops
            )
        ]
        craft = rule["craft"]
        before, _xp = caller.craft_state(craft)
        recipe = recipe_class(caller, *caller.contents, *workshops)
        recipe.craft()
        if recipe.outcome is None:
            # es fehlte etwas; das Rezept hat es gemeldet
            return
        caller.spend("gather")
        after, _xp = caller.craft_state(craft)
        if after > before:
            self.msg(f"|y{regeln.CRAFTS[craft]} steigt auf {after} %.|n")
        text = named(caller, None)
        caller.location.msg_contents(
            f"{text[:1].upper()}{text[1:]} macht sich hier zu schaffen.", exclude=caller
        )


_COMMON = """Ohne Angabe zeigt der Befehl seine Rezepte mit Zutaten, Werkzeug und
    Werkstatt. Zutaten und Werkzeug musst du bei dir tragen, eine Werkstatt
    muss im Raum stehen. Wie gut es gelingt, entscheidet eine Probe auf
    dein Handwerk {craft}, das bei null beginnt und mit jedem Versuch
    wächst: Ein besonders guter Wurf gibt ein erstklassiges Stück, ein
    Fehlschlag ein minderwertiges, ein Patzer gar nichts. Die Zutaten sind
    in jedem Fall verbraucht."""


def _help(title, usage, body, craft):
    """Baut den Hilfetext eines Herstellungsbefehls."""
    return (
        f"\n    {title}\n\n    Verwendung:\n      {usage}\n      {usage} <Rezept>\n\n"
        f"    {body}\n\n    {_COMMON.format(craft=craft)}\n    "
    )


class CmdGerbe(CraftCommand):
    __doc__ = _help(
        "Fell zu Leder gerben",
        "gerbe",
        "Macht als Mitglied der Jägergilde aus Fell Leder.",
        "Jagdhandwerk",
    )
    key = "gerbe"
    locks = regeln.guild_lock(regeln.HUNTERS)
    auto_help = True


class CmdFertige(CraftCommand):
    __doc__ = _help(
        "Bögen und Schleudern fertigen",
        "fertige",
        "Fertigt als Mitglied der Jägergilde Fernwaffen.",
        "Jagdhandwerk",
    )
    key = "fertige"
    locks = regeln.guild_lock(regeln.HUNTERS)
    auto_help = True


class CmdNaehe(CraftCommand):
    __doc__ = _help(
        "Rüstung und Kleidung nähen",
        "nähe",
        "Näht als Mitglied der Schneider Rüstung aus Stoff und Leder.",
        "Schneidern",
    )
    key = "nähe"
    locks = regeln.guild_lock(regeln.TAILORS)
    auto_help = True


class CmdSchmelze(CraftCommand):
    __doc__ = _help(
        "Erz zu Eisen schmelzen",
        "schmelze",
        "Schmilzt als Mitglied der Schmiede Eisenerz zu Eisen.",
        "Schmieden",
    )
    key = "schmelze"
    locks = regeln.guild_lock(regeln.SMITHS)
    auto_help = True


class CmdSchmiede(CraftCommand):
    __doc__ = _help(
        "Waffen und Rüstung schmieden",
        "schmiede",
        "Schmiedet als Mitglied der Schmiede Waffen und Rüstung.",
        "Schmieden",
    )
    key = "schmiede"
    locks = regeln.guild_lock(regeln.SMITHS)
    auto_help = True


class CmdKoche(CraftCommand):
    __doc__ = _help(
        "Speisen kochen",
        "koche",
        "Kocht als Mitglied der Köche Speisen. Bei Speisen wirkt die Güte: Eine"
        " erstklassige\n    sättigt anderthalbmal so stark und wirkt so viel länger, eine"
        " minderwertige halb.",
        "Kochen",
    )
    key = "koche"
    locks = regeln.guild_lock(regeln.COOKS)
    auto_help = True


class CmdBraue(CraftCommand):
    __doc__ = _help(
        "Tränke brauen",
        "braue",
        "Braut als Mitglied der Alchemisten Tränke. Bei Tränken wirkt die Güte: Ein"
        " erstklassiger\n    wirkt anderthalbmal so stark und so viel länger, ein"
        " minderwertiger halb.",
        "Alchemie",
    )
    key = "braue"
    locks = regeln.guild_lock(regeln.ALCHEMISTS)
    auto_help = True


class HerstellenCmdSet(CmdSet):
    """Die Befehle zum Herstellen."""

    key = "Herstellen"

    def at_cmdset_creation(self):
        """Füllt das Set mit den Befehlen."""
        for cmd in (CmdGerbe, CmdFertige, CmdNaehe, CmdSchmelze, CmdSchmiede, CmdKoche, CmdBraue):
            self.add(cmd)
