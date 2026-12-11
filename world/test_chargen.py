"""
Tests für die Figuren eines Kontos: die Übersicht außerhalb einer Figur, die
Befehle dazu und das Menü zur Erstellung.

    evennia test --settings settings.py world

"""

from django.conf import settings
from django.test import SimpleTestCase

from evennia.utils.test_resources import EvenniaCommandTest

from commands.default_cmdsets import AccountCmdSet, CharacterCmdSet, UnloggedinCmdSet
from commands.figuren import CmdErschaffe, CmdSpiele
from typeclasses.characters import Character

from . import chargen, prototypes, regeln
from .testhilfe import NeutralTexts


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


class TestMenuParts(SimpleTestCase):
    """Eingaben, Startausrüstung und Einstellungen des Menüs, ohne Datenbank."""

    def test_read_assignment(self):
        names = {"str": "Stärke", "siz": "Statur", "con": "Konstitution"}
        current = {"str": 8, "siz": 8, "con": 8}
        self.assertEqual(chargen.read_assignment("str 14", names, current), ("str", 14))
        self.assertEqual(chargen.read_assignment(" Stärke  14 ", names, current), ("str", 14))
        self.assertEqual(chargen.read_assignment("kon +2", names, current), ("con", 10))
        self.assertEqual(chargen.read_assignment("stat -1", names, current), ("siz", 7))
        for bad in ("", "str", "14", "str viel", "str 1 4x"):
            with self.assertRaisesMessage(ValueError, "nicht verstanden"):
                chargen.read_assignment(bad, names, current)
        # "st" passt auf Stärke und Statur, "mut" auf nichts
        for bad in ("st 12", "mut 12"):
            with self.assertRaisesMessage(ValueError, "kenne ich hier nicht"):
                chargen.read_assignment(bad, names, current)

    def test_start_gear_lists_fit_the_prototypes(self):
        for key in chargen.START_ALWAYS + chargen.START_RANGED:
            self.assertIsInstance(getattr(prototypes, key), dict, key)
        for key in chargen.START_RANGED:
            self.assertEqual(getattr(prototypes, key)["skill"], "ranged", key)
        for style, hands in (("zweihand", 2), ("schild", 1)):
            for key in chargen.START_STYLES[style]["close"]:
                prototype = getattr(prototypes, key)
                self.assertEqual((prototype["slots_needed"], prototype["skill"]), (hands, "close"))
            for key in chargen.START_STYLES[style]["shield"]:
                self.assertEqual(getattr(prototypes, key)["typeclass"], "typeclasses.gear.Shield")
        self.assertEqual(chargen.gear_label("ZWEIHAENDER"), "ein Zweihänder (Schaden 2W8)")
        self.assertEqual(chargen.gear_label("STREITAXT"), "eine Streitaxt (Schaden 1W8)")

    def test_settings(self):
        self.assertFalse(settings.AUTO_PUPPET_ON_LOGIN)
        self.assertFalse(settings.AUTO_CREATE_CHARACTER_WITH_ACCOUNT)
        self.assertEqual(settings.MAX_NR_CHARACTERS, 3)
        self.assertEqual(settings.CHARGEN_MENU, "world.chargen")


class TestCommandSets(SimpleTestCase):
    """Welche Befehle es in und vor dem Spiel gibt, ohne Datenbank."""

    def test_commands_are_available(self):
        # je Befehlssatz die deutschen Befehle und die englischen, die daneben bleiben
        expected = {
            CharacterCmdSet: (
                ("schau", "nimm", "leg", "gib", "besitz", "sag", "kürzel", "hilfe", "wetter"),
                ("look", "get", "drop", "inventory", "say", "pose", "nick", "help"),
            ),
            AccountCmdSet: (
                ("wer", "ende", "hilfe", "nachricht", "passwort", "verbindungen"),
                ("schau", "spiele", "verlasse", "erschaffe", "lösche"),
                ("who", "quit", "help", "page", "password"),
                ("look", "ic", "ooc", "charcreate", "chardelete"),
            ),
            UnloggedinCmdSet: (("registriere", "create", "connect"),),
        }
        for cmdset_class, groups in expected.items():
            cmdset = cmdset_class()
            cmdset.at_cmdset_creation()
            for key in (key for group in groups for key in group):
                with self.subTest(cmdset=cmdset_class.__name__, key=key):
                    self.assertTrue(cmdset.get(key))
        # die Fassungen von murias, die ins Menü führen
        cmdset = AccountCmdSet()
        cmdset.at_cmdset_creation()
        self.assertIsInstance(cmdset.get("erschaffe"), CmdErschaffe)
        self.assertIsInstance(cmdset.get("spiele"), CmdSpiele)


class TestCharacters(NeutralTexts, EvenniaCommandTest):
    """Läuft mit den Einstellungen des Spiels, nicht mit Evennias Vorgaben."""

    def menu(self):
        """Das laufende Menü der Verbindung."""
        return self.session.ndb._evmenu

    def start(self):
        """Verlässt die Figur und beginnt eine neue; liefert die neue Figur."""
        self.account.unpuppet_all()
        # das Menü schreibt an die Verbindung, nicht an das Konto
        text = self.call(CmdErschaffe(), "", caller=self.account, receiver=self.session)
        self.assertIn("Eine neue Figur", text)
        self.assertIn("abbrechen: später weitermachen", text)
        return self.session.new_char

    def enter(self, *inputs):
        """Gibt im Menü nacheinander ein und liefert, was die letzte Eingabe ausgab."""
        seen = []
        original = self.session.msg
        self.session.msg = lambda *args, **kwargs: seen.append(str((args, kwargs)))
        try:
            for text in inputs:
                seen.clear()
                self.menu().parse_input(text)
        finally:
            self.session.msg = original
        return "".join(seen)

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
        text = self.enter("weiter")
        self.assertEqual(character.db.chargen_step, "menunode_folk")
        # die Auswahl zeigt je Volk seinen Namen und seine Beschreibung
        for folk in regeln.FOLKS.values():
            self.assertIn(folk.name.lower(), text)
            self.assertIn(folk.desc, text)
        # Volk: Die Werte beginnen bei denen des Volks
        text = self.enter("elf")
        self.assertEqual(character.db.chargen_step, "menunode_characteristics")
        self.assertEqual(character.db.folk, "elf")
        self.assertEqual(character.characteristics["dex"], 17)
        self.assertIn("Charakteristiken|n (Elf)", text)
        self.assertIn("Punkte übrig: |w10|n", text)
        self.assertIn("(9 bis 24)", text)
        # Charakteristiken
        text = self.enter("gewandtheit 21")
        self.assertEqual(character.characteristics["dex"], 21)
        self.assertIn("Punkte übrig: |w6|n", text)
        text = self.enter("str 16")
        self.assertIn("Stärke liegt bei Elfen zwischen 5 und 15.", text)
        text = self.enter("int +7")
        self.assertIn("Dafür fehlt dir 1 Punkt.", text)
        text = self.enter("unsinn")
        self.assertIn("Das habe ich nicht verstanden.", text)
        self.assertEqual(character.characteristics["str"], 10)
        self.assertEqual(character.characteristics["int"], 17)
        self.assertEqual(character.db.chargen_step, "menunode_characteristics")
        # Abwehr: Grundwert Ausweichen ist Gewandtheit + 10
        text = self.enter("weiter")
        self.assertEqual(character.db.chargen_step, "menunode_resistance")
        self.assertIn("zum nächsten Schritt (du hast noch 50 Punkte übrig)", text)
        text = self.enter("ausweichen 30")
        self.assertEqual(character.traits.dodge.points, 30)
        self.assertEqual(character.traits.dodge.value, 61)
        self.assertIn("Ausweichen                31 +     30 =   61   Veteran", text)
        self.assertIn("Punkte übrig: |w20|n", text)
        text = self.enter("zäh 25")
        self.assertIn("Dafür fehlen dir 5 Punkte.", text)
        text = self.enter("ausweichen 31")
        self.assertIn("In eine Fertigkeit gehen 0 bis 30 Punkte.", text)
        text = self.enter("nahkampf 10")
        self.assertIn("„nahkampf“ kenne ich hier nicht.", text)
        self.enter("seelen +20")
        self.assertEqual(character.traits.persistence.points, 20)
        # Kampf
        text = self.enter("weiter")
        self.assertEqual(character.db.chargen_step, "menunode_combat")
        self.assertIn("Fernkampf", text)
        self.enter("fern 30", "nah 20")
        self.assertEqual(character.traits.ranged.value, 21 + 17 + 30)
        self.assertEqual(character.traits.close.points, 20)
        # zurück und wieder vor: nichts geht verloren, und ohne übrige Punkte
        # mahnt "weiter" nicht
        text = self.enter("zurück")
        self.assertEqual(character.db.chargen_step, "menunode_resistance")
        self.assertIn("Punkte übrig: |w0|n", text)
        self.assertNotIn("du hast noch", text)
        text = self.enter("weiter", "weiter")
        self.assertEqual(character.db.chargen_step, "menunode_gear")
        # Startausrüstung: Stil, Waffe, Schild, Fernwaffe
        self.assertIn("eine Waffe für beide Hände", text)
        text = self.enter("schild")
        self.assertIn("Welche Waffe führst du im Nahkampf?", text)
        self.assertIn("ein Langschwert (Schaden 1W8)", text)
        self.assertNotIn("Zweihänder", text)
        text = self.enter("4")
        self.assertIn("ein kleiner Schild (Schaden 1W4)", text)
        text = self.enter("2")
        self.assertIn("ein Kurzbogen (Schaden 1W8)", text)
        text = self.enter("2")
        self.assertEqual(
            dict(character.db.chargen_gear),
            {
                "style": "schild",
                "close": "LANGSCHWERT",
                "shield": "MITTLERER_SCHILD",
                "ranged": "KURZBOGEN",
            },
        )
        self.assertEqual(character.contents, [])
        self.assertEqual(character.db.chargen_step, "menunode_name")
        # Name: ungültig, vergeben, dann gut
        self.assertIn("Wie soll deine Figur heißen?", text)
        text = self.enter("T0m")
        self.assertIn("nur aus Buchstaben", text)
        self.assertIn("Gib einen anderen Namen ein.", text)
        self.assertEqual(character.db.chargen_step, "menunode_name")
        text = self.enter("char")
        self.assertIn("Der Name Char ist schon vergeben.", text)
        self.assertEqual(character.db.chargen_step, "menunode_name")
        text = self.enter(" jÖRG")
        self.assertIn("Deine Figur heißt dann |wJörg|n. Bleibt es dabei?", text)
        self.assertEqual(character.key, "Jörg")
        self.assertEqual(character.db.chargen_step, "menunode_confirm_name")
        # doch anders
        self.enter("nein")
        self.assertEqual(character.db.chargen_step, "menunode_name")
        self.enter("tom", "ja")
        self.assertEqual(character.key, "Tom")
        self.assertIsNone(character.db.chargen_step)
        self.assertEqual(character.traits.dodge.value, 61)
        self.assertEqual(character.traits.hp.value, character.traits.hp.max)
        # die Startausrüstung ist da, Rüstung, Waffe und Schild sind angelegt
        leather = [vars(prototypes)[key]["key"] for key in regeln.armour_set("LEDER")]
        self.assertEqual(
            sorted(item.key for item in character.contents),
            sorted(["Dolch", "Kurzbogen", "Langschwert", "Schild", *leather]),
        )
        self.assertEqual(
            {name: slot["item"].key for name, slot in character.db.slots.items()},
            {
                "haupthand": "Langschwert",
                "nebenhand": "Schild",
                **dict(zip(regeln.ZONES, leather)),
            },
        )
        self.assertEqual([character.armour_at(zone) for zone in regeln.ZONES], [2, 2, 2, 2])
        self.assertIsNone(character.db.chargen_gear)
        # der Contrib betritt danach mit der Figur das Spiel
        self.assertEqual(self.account.get_puppet(self.session), character)
        self.assertIsNotNone(character.location)

    def test_changing_folk_resets_characteristics(self):
        character = self.start()
        self.enter("weiter", "mensch", "str 18", "zurück")
        self.assertEqual(character.db.chargen_step, "menunode_folk")
        # dasselbe Volk noch einmal: Die Werte bleiben
        self.enter("mensch")
        self.assertEqual(character.characteristics["str"], 18)
        self.enter("zurück", "elf")
        self.assertEqual(character.characteristics, regeln.FOLKS["elf"].start)
        self.enter("zurück", "mensch")
        self.assertEqual(character.characteristics, regeln.FOLKS["mensch"].start)

    def test_stop_and_resume(self):
        character = self.start()
        self.enter("weiter", "elf", "dex 20", "abbrechen")
        self.assertIsNone(self.session.ndb._evmenu)
        self.assertEqual(character.db.chargen_step, "menunode_characteristics")
        # in der Übersicht steht sie als unfertig, ohne Namen
        text = self.account.at_look(target=self.account.characters, session=self.session)
        self.assertIn("|Yin Arbeit|n (|werschaffe|n zum Weitermachen)", text)
        # `erschaffe` macht an derselben Stelle mit denselben Werten weiter
        text = self.call(CmdErschaffe(), "", caller=self.account, receiver=self.session)
        self.assertIn("Charakteristiken", text)
        self.assertIs(self.session.new_char, character)
        self.assertEqual(character.characteristics["dex"], 20)
        self.enter("weiter", "weiter", "weiter", "schild", "abbrechen")
        self.assertEqual(character.db.chargen_step, "menunode_gear")
        # mitten in der Ausrüstung unterbrochen: Es geht beim Kampfstil weiter
        text = self.call(CmdErschaffe(), "", caller=self.account, receiver=self.session)
        self.assertIn("Wie kämpfst du im Nahkampf?", text)
        self.enter("zweihand", "4", "3", "Tom", "abbrechen")
        self.assertEqual(
            dict(character.db.chargen_gear),
            {"style": "zweihand", "close": "ZWEIHAENDER", "ranged": "LANGBOGEN"},
        )
        self.assertEqual(character.db.chargen_step, "menunode_confirm_name")
        text = self.account.at_look(target=self.account.characters, session=self.session)
        self.assertNotIn("Tom", text)
        # `spiele Tom` führt ins Menü zurück statt mit der unfertigen Figur ins Spiel
        self.call(CmdSpiele(), "Tom", caller=self.account)
        self.assertIsNone(self.account.get_puppet(self.session))
        self.assertIs(self.session.new_char, character)
        self.enter("ja")
        self.assertIsNone(character.db.chargen_step)
        self.assertEqual(self.account.get_puppet(self.session), character)
        # der Zweihänder liegt in beiden Händen
        self.assertEqual(
            character.slots_of(character.db.slots["haupthand"]["item"]), ["haupthand", "nebenhand"]
        )
        self.assertEqual(character.db.slots["haupthand"]["item"].key, "Zweihänder")

    def test_character_without_gear_choice_gets_nothing(self):
        self.assertEqual(chargen.create_start_gear(self.char1), [])

    def test_only_one_unfinished_character(self):
        first = self.start()
        self.menu().parse_input("abbrechen")
        second = self.start()
        self.assertIs(first, second)
