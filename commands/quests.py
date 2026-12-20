"""
Der Befehl `quests`: zeigt, welche Quests eine Figur angenommen und welche
sie abgeschlossen hat. Angenommen und abgeschlossen werden Quests im
Gespräch mit NPCs (`world/quests.py`).

"""

from evennia import CmdSet

from world import quests

from .command import Command


class CmdQuests(Command):
    """
    Deine Quests ansehen

    Verwendung:
      quests

    Zeigt die Quests, die du angenommen hast, mit dem, was zu tun ist, und
    darunter die abgeschlossenen. Quests bekommst du im Gespräch: Sprich
    die Leute an ("sag zu <wem> <was>"). Ist das Ziel einer Quest erreicht,
    geh zu dem zurück, der sie dir gegeben hat; den Lohn gibt es einmal.
    """

    key = "quests"
    aliases = ["quest"]
    locks = "cmd:all()"
    help_category = "Allgemein"

    def func(self):
        """Zeigt laufende und abgeschlossene Quests."""
        running, finished = quests.overview(self.caller)
        if not running and not finished:
            self.msg("Du hast noch keine Quest angenommen.")
            return
        lines = []
        if running:
            lines.append("|wLaufende Quests|n")
            lines += [f"  {line}" for line in running]
        if finished:
            lines.append("|wAbgeschlossen|n")
            lines += [f"  {title}" for title in finished]
        self.msg("\n".join(lines))


class QuestsCmdSet(CmdSet):
    """Der Befehl für die Quests."""

    key = "Quests"

    def at_cmdset_creation(self):
        """Füllt das Set mit dem Befehl."""
        self.add(CmdQuests)
