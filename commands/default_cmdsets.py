"""
Command sets

All commands in the game must be grouped in a cmdset.  A given command
can be part of any number of cmdsets and cmdsets can be added/removed
and merged onto entities at runtime.

To create new commands to populate the cmdset, see
`commands/command.py`.

This module wraps the default command sets of Evennia; overloads them
to add/remove commands from the default lineup. You can create your
own cmdsets by inheriting from them or directly from `evennia.CmdSet`.

"""

from evennia import default_cmds

from evennia.contrib.base_systems.german import (
    GermanAccountCmdSet,
    GermanCmdSet,
    GermanUnloggedinCmdSet,
)
from evennia.contrib.grid.xyzgrid.commands import XYZGridCmdSet
from evennia.contrib.rpg.character_creator.character_creator import ContribChargenCmdSet

from world.wildlands.commands import WildlandsCmdSet

from .ausruestung import AusruestungCmdSet
from .durchgaenge import DurchgaengeCmdSet
from .figuren import CmdErschaffe, CmdSpiele
from .handwerk import HandwerkCmdSet
from .herstellen import HerstellenCmdSet
from .kampf import KampfCmdSet
from .quests import QuestsCmdSet
from .versorgung import VersorgungCmdSet
from .werte import WerteCmdSet


class CharacterCmdSet(default_cmds.CharacterCmdSet):
    """
    The `CharacterCmdSet` contains general in-game commands like `look`,
    `get`, etc available on in-game Character objects. It is merged with
    the `AccountCmdSet` when an Account puppets a Character.
    """

    key = "DefaultCharacter"

    def at_cmdset_creation(self):
        """
        Populates the cmdset
        """
        super().at_cmdset_creation()
        #
        # any commands you add below will overload the default ones.
        #
        self.add(XYZGridCmdSet)
        self.add(WildlandsCmdSet)
        # deutsche Befehle (schau, grammatik) neben den englischen
        self.add(GermanCmdSet)
        self.add(WerteCmdSet)
        self.add(AusruestungCmdSet)
        self.add(KampfCmdSet)
        self.add(HandwerkCmdSet)
        self.add(HerstellenCmdSet)
        self.add(DurchgaengeCmdSet)
        self.add(VersorgungCmdSet)
        self.add(QuestsCmdSet)


class AccountCmdSet(default_cmds.AccountCmdSet):
    """
    This is the cmdset available to the Account at all times. It is
    combined with the `CharacterCmdSet` when the Account puppets a
    Character. It holds game-account-specific commands, channel
    commands, etc.
    """

    key = "DefaultAccount"

    def at_cmdset_creation(self):
        """
        Populates the cmdset
        """
        super().at_cmdset_creation()
        #
        # any commands you add below will overload the default ones.
        #
        # deutsche Befehle des Kontos (wer, ende) neben den englischen
        # Figuren entstehen in einem Menü: erst die englischen Befehle des
        # Contribs dafür, dann die deutschen, zuletzt die beiden, die
        # *murias* wegen des Menüs anders braucht.
        self.add(ContribChargenCmdSet)
        self.add(GermanAccountCmdSet)
        self.add(CmdErschaffe)
        self.add(CmdSpiele)


class UnloggedinCmdSet(default_cmds.UnloggedinCmdSet):
    """
    Command set available to the Session before being logged in.  This
    holds commands like creating a new account, logging in, etc.
    """

    key = "DefaultUnloggedin"

    def at_cmdset_creation(self):
        """
        Populates the cmdset
        """
        super().at_cmdset_creation()
        self.add(GermanUnloggedinCmdSet)
        #
        # any commands you add below will overload the default ones.
        #


class SessionCmdSet(default_cmds.SessionCmdSet):
    """
    This cmdset is made available on Session level once logged in. It
    is empty by default.
    """

    key = "DefaultSession"

    def at_cmdset_creation(self):
        """
        This is the only method defined in a cmdset, called during
        its creation. It should populate the set with command instances.

        As and example we just add the empty base `Command` object.
        It prints some info.
        """
        super().at_cmdset_creation()
        #
        # any commands you add below will overload the default ones.
        #
