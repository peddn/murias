"""
Befehle zum Herstellen: `gerbe`, `fertige`, `nähe`, `schmelze`,
`schmiede`, `koche` und `braue`.

Jedes Verb gehört einer Gilde und trainiert ihr Herstellungshandwerk
(`regeln.CRAFTING`). Ohne Argument zeigt es seine Rezepte; mit dem Namen
eines Rezepts stellt es her. Die Rezepte stehen in `world/rezepte.py` und
laufen über Evennias Contrib `game_systems/crafting`: Der Befehl übergibt
alles, was die Figur trägt, und die Werkstätten im Raum; das Rezept sucht
sich Zutaten und Werkzeug heraus.

Herstellen dauert: Der Vorgang (`Making`) zeigt die Schritte des Rezepts
über dessen Dauer verteilt, dem Hersteller, den Mitgliedern seiner Gilde
im Raum genau und allen anderen nichtssagend. Erst am Ende fällt die
Probe. `abbrechen` hört vorher auf.

"""

from evennia import CmdSet
from evennia.contrib.base_systems.german.german import named
from evennia.utils.utils import delay, iter_to_str

from world import regeln, rezepte

from .command import Command


class Making:
    """
    Ein laufender Herstellungsvorgang. Er hängt an der Figur
    (`caller.ndb.making`), zeigt die Schritte des Rezepts in gleichen
    Abständen über dessen Dauer und lässt am Ende das Rezept würfeln.
    Zutaten werden erst dann verbraucht; ein Abbruch kostet nichts. Der
    Vorgang liegt nur im Speicher: Ein Neustart des Servers beendet ihn.
    """

    def __init__(self, caller, recipe_class):
        """
        Args:
            caller (Character): Wer herstellt.
            recipe_class (type): Das Rezept, eine Unterklasse von
                `rezepte.Recipe`.

        """
        self.caller = caller
        self.recipe_class = recipe_class
        self.room = caller.location
        self.steps = recipe_class.step_texts()
        self.interval = recipe_class.duration / max(len(self.steps), 1)
        self.index = 0
        self.task = None

    def recipe(self):
        """
        Baut das Rezept mit dem, was gerade da ist: allem, was die Figur
        trägt, und aus dem Raum nur den Werkstätten des Rezepts.

        Returns:
            Recipe: Das Rezept, bereit zum Prüfen oder Herstellen.

        """
        caller = self.caller
        workshops = [
            obj
            for obj in caller.location.contents
            if any(
                obj.tags.has(tag, category=regeln.TOOL_CATEGORY)
                for tag in self.recipe_class.workshops
            )
        ]
        return self.recipe_class(caller, *caller.contents, *workshops)

    def start(self):
        """Beginnt den Vorgang mit dem ersten Schritt."""
        self.caller.ndb.making = self
        self.advance()

    def advance(self):
        """
        Der nächste Schritt, oder nach dem letzten das Ergebnis. Vorher
        wird geprüft, ob die Figur noch am Platz ist, nicht kämpft und
        alles Nötige noch hat.
        """
        self.task = None
        caller = self.caller
        if caller.ndb.making is not self:
            return
        if caller.location != self.room:
            self.stop("Du bist nicht mehr an deinem Platz und brichst die Arbeit ab.")
            return
        if caller.in_combat():
            self.stop("Im Kampf brichst du die Arbeit ab.")
            return
        if missing := self.recipe().missing():
            self.stop(f"Dir fehlt jetzt: {', '.join(missing)}. Du brichst die Arbeit ab.")
            return
        if self.index < len(self.steps):
            self.tell(*self.steps[self.index])
            self.index += 1
            self.task = delay(self.interval, self.advance)
            return
        self.finish()

    def tell(self, you, member, other):
        """
        Zeigt einen Schritt: dem, der herstellt, die erste Meldung,
        Mitgliedern der Gilde des Verbs im Raum die genaue, allen anderen
        die nichtssagende.

        Args:
            you (str): Die Meldung für den, der herstellt.
            member (str): Was Mitglieder der Gilde sehen, ohne den Namen.
            other (str): Was alle anderen sehen, ohne den Namen.

        """
        caller = self.caller
        caller.msg(you)
        guild = regeln.CRAFTING[self.recipe_class.verb]["guild"]
        for watcher in self.room.contents:
            if watcher is caller or not hasattr(watcher, "in_guild"):
                continue
            name = named(caller, watcher)
            text = member if watcher.in_guild(guild) else other
            watcher.msg(f"{name[:1].upper()}{name[1:]} {text}")

    def finish(self):
        """Lässt das Rezept würfeln und rechnet Mühe und Fortschritt ab."""
        caller = self.caller
        del caller.ndb.making
        craft = regeln.CRAFTING[self.recipe_class.verb]["craft"]
        before, _xp = caller.craft_state(craft)
        recipe = self.recipe()
        recipe.craft()
        caller.spend(self.recipe_class.duration)
        after, _xp = caller.craft_state(craft)
        if after > before:
            caller.msg(f"|y{regeln.CRAFTS[craft]} steigt auf {after} %.|n")
        # ein gelungenes Stück bringt Erfahrung für die Stufe
        caller.gain_xp(
            regeln.recipe_xp(
                recipe.outcome, self.recipe_class.xp_value, self.recipe_class.level, caller.level
            )
        )

    def stop(self, text=None):
        """
        Bricht den Vorgang ab; nichts ist verbraucht.

        Args:
            text (str, optional): Was die Figur dazu liest.

        """
        if self.task:
            self.task.cancel()
            self.task = None
        if self.caller.ndb.making is self:
            del self.caller.ndb.making
        if text:
            self.caller.msg(text)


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
        """Zeigt die Rezepte des Verbs oder beginnt, eines herzustellen."""
        caller = self.caller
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
        if caller.ndb.making:
            self.msg("Du bist schon bei der Arbeit. Mit „abbrechen“ hörst du auf.")
            return
        if caller.in_combat():
            self.msg("Mitten im Kampf hast du dafür keine Hand frei.")
            return
        making = Making(caller, found[0])
        if missing := making.recipe().missing():
            self.msg(f"Dafür fehlt dir noch: {', '.join(missing)}.")
            return
        making.start()


class CmdAbbrechen(Command):
    """
    Die Arbeit abbrechen

    Verwendung:
      abbrechen

    Hört mit dem auf, was du gerade herstellst. Die Zutaten behältst du.
    Auch wer weggeht oder in einen Kampf gerät, bricht ab.
    """

    key = "abbrechen"
    aliases = ["brich ab"]
    locks = "cmd:all()"
    help_category = "Handwerk"

    def func(self):
        """Bricht den laufenden Vorgang ab, wenn es einen gibt."""
        making = self.caller.ndb.making
        if not making:
            self.msg("Du stellst gerade nichts her.")
            return
        making.stop("Du brichst die Arbeit ab.")


_COMMON = """Ohne Angabe zeigt der Befehl seine Rezepte mit Zutaten, Werkzeug und
    Werkstatt. Zutaten und Werkzeug musst du bei dir tragen, eine Werkstatt
    muss im Raum stehen. Das Herstellen dauert eine Weile; wer weggeht, in
    einen Kampf gerät oder "abbrechen" eingibt, hört auf und behält die
    Zutaten. Wie gut es gelingt, entscheidet eine Probe auf
    dein Handwerk {craft}, das bei null beginnt und mit jedem Versuch
    wächst: Ein besonders guter Wurf gibt ein erstklassiges Stück, ein
    Fehlschlag ein minderwertiges, ein Patzer gar nichts. Ein gelungenes
    Stück bringt etwas Erfahrung, einfache Rezepte auf hoher Stufe kaum noch. Wer bis zum
    Ende arbeitet, hat die Zutaten in jedem Fall verbraucht."""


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
        self.add(CmdAbbrechen)
