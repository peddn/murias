"""
Tests für die Figuren eines Kontos: die Übersicht außerhalb einer Figur, die
Befehle dazu und das Menü zur Erstellung.

    evennia test --settings settings.py world

"""

from django.conf import settings
from django.test import SimpleTestCase

from evennia.utils.test_resources import EvenniaCommandTest

from commands.default_cmdsets import AccountCmdSet, UnloggedinCmdSet
from commands.figuren import CmdErschaffe, CmdSpiele
from typeclasses.characters import Character

from . import chargen


class TestNames(SimpleTestCase):
    """Die Regeln für Namen, ohne Datenbank."""

    def test_tidy_name(self):
        self.assertEqual(chargen.tidy_name("  tom "), "Tom")
        self.assertEqual(chargen.tidy_name("jÖRG"), "Jörg")
        self.assertEqual(chargen.tidy_name("ägidius"), "Ägidius")
        self.assertEqual(chargen.tidy_name(""), "")

    def test_name_problem(self):
        for good in ("Tom", "Jörg", "Ägidius", "Weiß", "A" * 20):
            self.assertEqual(chargen.name_problem(good), "", good)
        for bad in ("Tom 2", "Tom Bombadil", "Tom-Tom", "T0m", "Tom!", "", "|rTom"):
            self.assertIn("nur aus Buchstaben", chargen.name_problem(bad), bad)
        for bad in ("Al", "A" * 21):
            self.assertEqual(chargen.name_problem(bad), "Ein Name hat 3 bis 20 Buchstaben.", bad)


class TestCharacters(EvenniaCommandTest):
    """Läuft mit den Einstellungen des Spiels, nicht mit Evennias Vorgaben."""

    def menu(self):
        """Das laufende Menü der Verbindung."""
        return self.session.ndb._evmenu

    def start(self):
        """Verlässt die Figur und beginnt eine neue; liefert die neue Figur."""
        self.account.unpuppet_all()
        # das Menü schreibt an die Verbindung, nicht an das Konto
        text = self.call(CmdErschaffe(), "", caller=self.account, receiver=self.session)
        self.assertIn("Wie soll deine Figur heißen?", text)
        self.assertIn("abbrechen: später weitermachen", text)
        return self.session.new_char

    def test_settings(self):
        self.assertFalse(settings.AUTO_PUPPET_ON_LOGIN)
        self.assertFalse(settings.AUTO_CREATE_CHARACTER_WITH_ACCOUNT)
        self.assertEqual(settings.MAX_NR_CHARACTERS, 3)
        self.assertEqual(settings.CHARGEN_MENU, "world.chargen")

    def test_commands_are_available(self):
        cmdset = AccountCmdSet()
        cmdset.at_cmdset_creation()
        for key in ("schau", "spiele", "verlasse", "erschaffe", "lösche"):
            self.assertTrue(cmdset.get(key), key)
        for key in ("look", "ic", "ooc", "charcreate", "chardelete"):
            self.assertTrue(cmdset.get(key), key)
        # die Fassungen von murias, die ins Menü führen
        self.assertIsInstance(cmdset.get("erschaffe"), CmdErschaffe)
        self.assertIsInstance(cmdset.get("spiele"), CmdSpiele)

    def test_commands_before_logging_in(self):
        cmdset = UnloggedinCmdSet()
        cmdset.at_cmdset_creation()
        for key in ("registriere", "create", "connect"):
            self.assertTrue(cmdset.get(key), key)

    def test_overview(self):
        self.account.characters.add(self.char1)
        self.account.unpuppet_all()
        text = self.account.at_look(target=self.account.characters, session=self.session)
        self.assertIn("Konto |gTestAccount|n (du spielst gerade keine Figur)", text)
        self.assertIn("|werschaffe|n - neue Figur erstellen oder die Erstellung fortsetzen", text)
        self.assertIn("(1/3, |wspiele <Name>|n zum Spielen)", text)
        self.assertNotIn("erschaffe <Name>", text)

    def test_name_taken(self):
        self.assertTrue(chargen.name_taken("Char"))
        self.assertTrue(chargen.name_taken("char"))
        self.assertFalse(chargen.name_taken("Char", self.char1))
        self.assertFalse(chargen.name_taken("Niemand"))

    def test_create_a_character(self):
        character = self.start()
        self.assertIsInstance(character, Character)
        self.assertEqual(character.db.chargen_step, "menunode_welcome")
        self.assertIn(character, self.account.characters)
        # ungültig, vergeben, dann gut
        self.menu().parse_input("T0m")
        self.assertEqual(character.db.chargen_step, "menunode_welcome")
        self.menu().parse_input("char")
        self.assertEqual(character.db.chargen_step, "menunode_welcome")
        self.menu().parse_input(" jÖRG")
        self.assertEqual(character.key, "Jörg")
        self.assertEqual(character.db.chargen_step, "menunode_confirm_name")
        # doch anders
        self.menu().parse_input("nein")
        self.assertEqual(character.db.chargen_step, "menunode_welcome")
        self.menu().parse_input("tom")
        self.menu().parse_input("ja")
        self.assertEqual(character.key, "Tom")
        self.assertIsNone(character.db.chargen_step)
        # der Contrib betritt danach mit der Figur das Spiel
        self.assertEqual(self.account.get_puppet(self.session), character)
        self.assertIsNotNone(character.location)

    def test_messages_of_the_menu(self):
        character = self.start()
        self.account.msg = self.session.msg = lambda *args, **kwargs: seen.append((args, kwargs))
        seen = []
        self.menu().parse_input("T0m")
        self.assertIn("nur aus Buchstaben", str(seen))
        self.assertIn("Gib einen anderen Namen ein.", str(seen))
        seen.clear()
        self.menu().parse_input("Char")
        self.assertIn("Der Name Char ist schon vergeben.", str(seen))
        seen.clear()
        self.menu().parse_input("Tom")
        self.assertIn("Deine Figur heißt dann |wTom|n. Bleibt es dabei?", str(seen))
        self.assertEqual(character.key, "Tom")

    def test_stop_and_resume(self):
        character = self.start()
        self.menu().parse_input("Tom")
        self.menu().parse_input("abbrechen")
        self.assertIsNone(self.session.ndb._evmenu)
        self.assertEqual(character.db.chargen_step, "menunode_confirm_name")
        # in der Übersicht steht sie als unfertig, ohne Namen
        text = self.account.at_look(target=self.account.characters, session=self.session)
        self.assertIn("|Yin Arbeit|n (|werschaffe|n zum Weitermachen)", text)
        self.assertNotIn("Tom", text)
        # `spiele Tom` führt ins Menü zurück statt mit der unfertigen Figur ins Spiel
        self.call(CmdSpiele(), "Tom", caller=self.account)
        self.assertIsNone(self.account.get_puppet(self.session))
        self.assertIs(self.session.new_char, character)
        self.menu().parse_input("ja")
        self.assertIsNone(character.db.chargen_step)
        self.assertEqual(self.account.get_puppet(self.session), character)

    def test_only_one_unfinished_character(self):
        first = self.start()
        self.menu().parse_input("abbrechen")
        second = self.start()
        self.assertIs(first, second)
