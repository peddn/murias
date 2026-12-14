"""
Tests für die Werte einer Figur (`typeclasses/characters.py`,
`world/traits.py`) und die Befehle, die sie anzeigen (`commands/werte.py`).
Dazu, ohne Datenbank, ob die Befehle von Werten, Ausrüstung, Kampf und
Handwerk im Befehlssatz der Figur stecken (`TestCommands`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase

from evennia.contrib.rpg.traits import TraitException
from evennia.utils.test_resources import EvenniaCommandTest

from commands.ausruestung import CmdAusruestung, CmdEntferne, CmdRueste
from commands.default_cmdsets import CharacterCmdSet
from commands.handwerk import CmdVerwerte, CmdZerlege
from commands.kampf import CmdAttackiere, CmdAufgeben
from commands.versorgung import CmdIss, CmdTrink
from commands.werte import (
    CmdAttribute,
    CmdCharakteristiken,
    CmdFertigkeiten,
    CmdSpielstand,
    CmdSteigere,
)

from . import regeln
from .testhilfe import NeutralTexts, listen


class TestCommands(SimpleTestCase):
    """
    Ob die Befehle von Werten, Ausrüstung, Kampf und Handwerk im Befehlssatz
    der Figur stecken, mit ihren Kurzformen. Ohne Datenbank: Der Satz wird
    nur gebaut, nicht an eine Figur gehängt.
    """

    def test_commands_are_available(self):
        cmdset = CharacterCmdSet()
        cmdset.at_cmdset_creation()
        expected = {
            # Befehlswort: Klasse, Kurzformen (None: nicht geprüft)
            "spielstand": (CmdSpielstand, ["sp"]),
            "charakteristiken": (CmdCharakteristiken, ["char"]),
            "attribute": (CmdAttribute, ["attr"]),
            "fertigkeiten": (CmdFertigkeiten, ["fert"]),
            "steigere": (CmdSteigere, None),
            "rüste": (CmdRueste, None),
            "entferne": (CmdEntferne, None),
            "ausrüstung": (CmdAusruestung, None),
            "attackiere": (CmdAttackiere, ["atta"]),
            "aufgeben": (CmdAufgeben, ["aufg"]),
            "verwerte": (CmdVerwerte, None),
            "zerlege": (CmdZerlege, None),
            "iss": (CmdIss, ["esse"]),
            "trink": (CmdTrink, ["trinke"]),
        }
        for key, (cls, aliases) in expected.items():
            with self.subTest(command=key):
                self.assertIsInstance(cmdset.get(key), cls)
                if aliases is not None:
                    self.assertEqual(cls.aliases, aliases)
        # `besitz` kommt aus dem Contrib `german`
        self.assertTrue(cmdset.get("besitz"))


class TestValues(NeutralTexts, EvenniaCommandTest):
    """Läuft mit den Einstellungen des Spiels: `char1` ist eine Figur von murias."""

    def set_values(self, **values):
        """Setzt Charakteristiken von `char1`."""
        for key, value in values.items():
            self.char1.traits.get(key).base = value

    def test_new_character_is_an_average_human(self):
        self.assertEqual(self.char1.db.folk, "mensch")
        self.assertEqual(self.char1.characteristics, regeln.FOLKS["mensch"].start)
        self.assertEqual(self.char1.traits.hp.max, 8)
        self.assertEqual(self.char1.traits.hp.value, 8)
        self.assertEqual(self.char1.traits.mp.value, 8)
        self.assertEqual(self.char1.traits.dodge.value, 18)
        self.assertEqual(self.char1.traits.personal_magic.value, 24)
        self.assertEqual(self.char1.damage_modifier, (0, 0))
        # alle Werte sind ganze Zahlen
        for key in ("str", "hp", "mp", "dodge"):
            self.assertIsInstance(self.char1.traits.get(key).value, int, key)
        self.assertIsInstance(self.char1.traits.hp.max, int)
        # Stufe 1, noch ohne Erfahrung; eine Spielerfigur ist als Sieg nichts wert
        self.assertEqual((self.char1.level, self.char1.xp, self.char1.growth_points), (1, 0, 0))
        self.assertEqual(self.char1.xp_value, 0)
        # alle Plätze für Ausrüstung sind da und leer
        self.assertEqual(list(self.char1.db.slots), list(regeln.DEFAULT_SLOTS))
        self.assertEqual({slot["item"] for slot in self.char1.db.slots.values()}, {None})
        self.assertEqual(self.char1.equipped(), [])

    def test_derived_values_follow_the_characteristics(self):
        self.set_values(con=13, siz=14, pow=15, dex=12, str=17)
        self.assertEqual(self.char1.traits.hp.max, 14)  # 13,5 aufgerundet
        self.assertEqual(self.char1.traits.hp.value, 14)
        self.assertEqual(self.char1.traits.mp.max, 15)
        self.assertEqual(self.char1.traits.dodge.value, 22)
        self.assertEqual(self.char1.traits.resilience.value, 28)
        self.assertEqual(self.char1.traits.close.value, 29)
        self.assertEqual(self.char1.damage_modifier, (1, 6))

    def test_hit_points_can_be_lost_and_restored(self):
        self.char1.traits.hp.current -= 5
        self.assertEqual(self.char1.traits.hp.value, 3)
        self.assertEqual(self.char1.traits.hp.max, 8)
        self.char1.traits.hp.current -= 10
        self.assertEqual(self.char1.traits.hp.value, 0)
        self.char1.traits.hp.current += 100
        self.assertEqual(self.char1.traits.hp.value, 8)
        self.char1.traits.hp.current = 2
        self.char1.traits.hp.reset()
        self.assertEqual(self.char1.traits.hp.value, 8)

    def test_skill_points_and_limits(self):
        skill = self.char1.traits.dodge
        self.assertEqual((skill.base, skill.points, skill.level), (18, 0, "Anfänger"))
        skill.points = 30
        self.assertEqual((skill.value, skill.level), (48, "Lehrling"))
        # die Probe würfelt einen W100 gegen den Wert; ausgewertet wird in
        # `regeln.skill_test`, der Zuschlag wird durchgereicht
        with patch("typeclasses.characters.roll", return_value=44) as roll:
            self.assertEqual(self.char1.skill_test("dodge"), regeln.CRITICAL)
            roll.assert_called_once_with(1, 100)
        with patch("typeclasses.characters.roll", return_value=49):
            self.assertEqual(self.char1.skill_test("dodge"), regeln.FAILURE)
        with patch("typeclasses.characters.roll", return_value=60):
            self.assertEqual(self.char1.skill_test("dodge", modifier=20), regeln.SUCCESS)
        skill.mod = 20
        self.assertEqual(skill.value, 68)
        skill.mod = 90
        self.assertEqual((skill.value, skill.level), (100, "Meister"))
        skill.mod = -90
        self.assertEqual(skill.value, 0)
        self.assertEqual(str(self.char1.traits.close), "Nahkampf 16% (Anfänger)")

    def test_derived_bases_cannot_be_set(self):
        for key in ("hp", "mp", "dodge"):
            with self.assertRaises(TraitException, msg=key):
                self.char1.traits.get(key).base = 50

    def test_charakteristiken(self):
        self.set_values(str=17, cha=5)
        text = self.call(CmdCharakteristiken(), "")
        for line in (
            "Stärke          STR    17",
            "Charisma        CHA     5",
            "Statur          SIZ     8",
        ):
            self.assertIn(line, text)

    def test_attribute(self):
        self.set_values(str=17, siz=14)
        self.char1.traits.hp.current = 6
        text = self.call(CmdAttribute(), "")
        self.assertIn("Trefferpunkte  6 von 11", text)
        self.assertIn("Magiepunkte    8 von 8", text)
        self.assertIn("Schadensbonus  +1W6", text)

    def test_fertigkeiten(self):
        self.char1.traits.dodge.points = 30
        text = self.call(CmdFertigkeiten(), "")
        self.assertIn("Ausweichen         48 %  Lehrling", text)
        self.assertIn("Persönliche Magie  24 %  Anfänger", text)
        # ohne Gilde kein Handwerk
        self.assertEqual(text.count("%"), len(regeln.SKILLS))
        self.assertIn("Gilden: keine", text)
        self.assertNotIn("Handwerk", text)
        # darunter die Handwerke der eigenen Gilden, die bei null beginnen
        self.char1.tags.add("schmiede", category="gilde")
        self.char1.tags.add("jäger", category="gilde")
        text = self.call(CmdFertigkeiten(), "")
        self.assertEqual(text.count("%"), len(regeln.SKILLS) + 5)
        self.assertIn("Gilden: Jägergilde und Schmiede", text)
        self.assertIn("Handwerk      Wert  Erfahrung", text)
        self.assertIn("Jagen          0 %  0 von 1", text)
        self.assertIn("Holzfällen     0 %  0 von 1", text)
        self.assertIn("Bergbau        0 %  0 von 1", text)
        # auch die Herstellungshandwerke
        self.assertIn("Jagdhandwerk   0 %  0 von 1", text)
        self.assertIn("Schmieden      0 %  0 von 1", text)
        self.char1.db.crafts = {"hunting": (23, 2)}
        self.assertIn("Jagen         23 %  2 von 3", self.call(CmdFertigkeiten(), ""))

    def test_spielstand(self):
        from evennia.prototypes.spawner import spawn

        text = self.call(CmdSpielstand(), "")
        self.assertIn("Char (Mensch, Stufe 1)", text)
        self.assertIn("Erfahrung: 0 von 100   Wachstumspunkte: 0", text)
        self.assertIn("Trefferpunkte: 8 von 8   Magiepunkte: 8 von 8", text)
        self.assertIn("In den Händen: nichts", text)
        self.assertIn("Am Körper:     nichts", text)
        self.assertNotIn("Du greifst", text)
        worn = {}
        for key in ("LANGSCHWERT", "KLEINER_SCHILD", "LEDER_TORSO", "LEDER_KOPF", "DOLCH"):
            item = spawn(key)[0]
            item.location = self.char1
            worn[key] = item.get_numbered_name(1, self.char1, return_string=True)
            if key != "DOLCH":
                self.char1.equip(item)
        self.char1.traits.hp.current = 3
        rat = spawn("RATTE")[0]
        rat.location = self.room1
        self.char1.db.combat_target = rat
        text = self.call(CmdSpielstand(), "")
        self.assertIn("Trefferpunkte: 3 von 8", text)
        self.assertIn("In den Händen: ein Langschwert und ein kleiner Schild", text)
        self.assertIn(f"Am Körper:     {worn['LEDER_KOPF']} und {worn['LEDER_TORSO']}", text)
        self.assertNotIn("Dolch", text)
        self.assertIn("Du greifst die Ratte an.", text)
        # ein Zweihänder steht nur einmal da; ein Gegner, der fort ist, gar nicht
        for item in self.char1.equipped("hand"):
            self.char1.unequip(item)
        great = spawn("ZWEIHAENDER")[0]
        great.location = self.char1
        self.char1.equip(great)
        rat.location = self.room2
        text = self.call(CmdSpielstand(), "")
        self.assertIn("In den Händen: ein Zweihänder\n", text + "\n")
        self.assertNotIn("Du greifst", text)

    # Erfahrung, Stufen, Steigern

    def test_gain_xp_and_level_up(self):
        self.assertEqual(self.char1.gain_xp(0), 0)
        text = self.call(CmdSpielstand(), "")
        self.assertIn("Erfahrung: 0 von 100", text)
        self.assertEqual(self.char1.gain_xp(60), 0)
        self.assertEqual((self.char1.level, self.char1.xp), (1, 60))
        self.assertEqual(self.char1.gain_xp(60), 1)
        self.assertEqual((self.char1.level, self.char1.xp, self.char1.growth_points), (2, 20, 5))
        # mehrere Stufen auf einmal: 130 fehlen bis Stufe 3, 225 bis Stufe 4
        self.assertEqual(self.char1.gain_xp(130 + 225 + 7), 2)
        self.assertEqual((self.char1.level, self.char1.xp, self.char1.growth_points), (4, 7, 15))
        text = self.call(CmdSpielstand(), "")
        self.assertIn("Char (Mensch, Stufe 4)", text)
        self.assertIn("Erfahrung: 7 von 338   Wachstumspunkte: 15", text)

    def test_level_up_tells_the_player_and_starts_recovery(self):
        seen = listen(self.char1)
        self.char1.traits.hp.current = 5
        self.char1.gain_xp(100)
        self.assertEqual(seen[0], "Du gewinnst 100 Erfahrung.")
        self.assertIn("|yDu erreichst Stufe 2!|n Du bekommst 5 Wachstumspunkte", seen[1])
        # 5 von jetzt 10 Trefferpunkten: Die Erholung läuft an
        self.assertEqual((self.char1.traits.hp.value, self.char1.traits.hp.max), (5, 10))
        self.assertIn("hp", self.char1.db.recovery)
        # wer unverletzt aufsteigt, ist gleich wieder voll
        self.assertEqual((self.char1.traits.mp.value, self.char1.traits.mp.max), (10, 10))
        self.char1.stop_recovery("hp")

    def test_growth_options(self):
        options = self.char1.growth_options()
        self.assertEqual(options["dodge"], ("Ausweichen", 18, 23, 1))
        self.assertEqual(options["personal_magic"], ("Persönliche Magie", 24, 29, 1))
        self.assertEqual(options["str"], ("Stärke", 8, 9, 5))
        self.assertNotIn("siz", options)  # die Statur wächst nie
        self.char1.traits.dodge.points = 82
        self.char1.traits.get("str").base = 21
        options = self.char1.growth_options()
        self.assertNotIn("dodge", options)
        self.assertNotIn("str", options)
        self.char1.traits.dodge.points = 78  # 96
        self.assertEqual(self.char1.growth_options()["dodge"], ("Ausweichen", 96, 100, 10))

    def test_steigere(self):
        text = self.call(CmdSteigere(), "")
        self.assertIn("Du hast 0 Wachstumspunkte. Steigern kannst du:", text)
        self.assertIn("Ausweichen            18      23       1", text)
        self.assertIn("Stärke                 8       9       5", text)
        self.assertNotIn("Statur", text)
        self.call(CmdSteigere(), "nahkampf", "Das kostet 1 Wachstumspunkte, du hast 0.")
        self.char1.growth_points = 10
        self.call(CmdSteigere(), "nah", "Nahkampf steigt auf 21. Dir bleiben 9 Wachstumspunkte.")
        self.call(CmdSteigere(), "kon", "Konstitution steigt auf 9. Dir bleiben 4 Wachstumspunkte.")
        # das Kürzel geht auch groß geschrieben; die Punkte reichen nicht mehr
        self.call(CmdSteigere(), "CON", "Das kostet 5 Wachstumspunkte, du hast 4.")
        self.call(CmdSteigere(), "mut", "„mut“ kenne ich nicht.")
        self.call(CmdSteigere(), "st", "„st“ kenne ich nicht.")  # Stärke oder Statur
        self.call(CmdSteigere(), "statur", "Das lässt sich nicht weiter steigern.")
        self.assertEqual(self.char1.traits.close.value, 21)
        # `grow` direkt: eine gesteigerte Fertigkeit und eine Charakteristik,
        # an der Ausweichen und die Kampffertigkeiten mitziehen
        self.char1.growth_points = 6
        self.assertEqual(self.char1.grow("dodge"), "")
        self.assertEqual((self.char1.traits.dodge.value, self.char1.growth_points), (23, 5))
        self.assertEqual(self.char1.grow("dex"), "")
        self.assertEqual(self.char1.characteristics["dex"], 9)
        self.assertEqual((self.char1.traits.dodge.value, self.char1.growth_points), (24, 0))
        self.assertEqual(self.char1.traits.close.value, 22)
        self.assertEqual(self.char1.grow("unsinn"), "Das lässt sich nicht weiter steigern.")

    def test_steigere_not_in_combat(self):
        from evennia.prototypes.spawner import spawn

        rat = spawn("RATTE")[0]
        rat.location = self.room1
        self.char1.growth_points = 5
        self.char1.db.combat_target = rat
        self.call(CmdSteigere(), "nahkampf", "Mitten im Kampf kannst du nichts steigern.")
        self.assertEqual(self.char1.growth_points, 5)
