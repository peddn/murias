"""
Tests für Hunger und Durst: die Regeln (`world/regeln.py`), die Vorräte an
der Figur (`typeclasses/characters.py`) und die Befehle `iss` und `trink`
(`commands/versorgung.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase
from evennia.prototypes.spawner import spawn
from evennia.utils.test_resources import EvenniaCommandTest

from commands.versorgung import CmdIss, CmdTrink

from . import regeln
from .testhilfe import NeutralTexts, listen, spawn_at

# Die Uhr der Traits: Damit lässt sich die Zeit vorstellen.
CLOCK = "evennia.contrib.rpg.traits.traits.time"


class TestNeedRules(SimpleTestCase):
    """Die Zahlen, ohne Datenbank."""

    def test_stages(self):
        names = [stage[1] for stage in regeln.NEEDS["food"]["stages"]]
        self.assertEqual(names, ["satt", "hungrig", "sehr hungrig", "ausgehungert"])
        names = [stage[1] for stage in regeln.NEEDS["water"]["stages"]]
        self.assertEqual(names, ["kein Durst", "durstig", "sehr durstig", "ausgedörrt"])
        for key in regeln.NEEDS:
            with self.subTest(key=key):
                self.assertEqual(
                    [stage[2] for stage in regeln.NEEDS[key]["stages"]], [1.0, 0.9, 0.75, 0.5]
                )
                self.assertEqual(regeln.need_stage(key, 100), 0)
                self.assertEqual(regeln.need_stage(key, 75), 0)
                self.assertEqual(regeln.need_stage(key, 74.9), 1)
                self.assertEqual(regeln.need_stage(key, 40), 1)
                self.assertEqual(regeln.need_stage(key, 39), 2)
                self.assertEqual(regeln.need_stage(key, 1), 2)
                self.assertEqual(regeln.need_stage(key, 0.5), 3)
                self.assertEqual(regeln.need_stage(key, 0), 3)

    def test_satt_lasts_thirty_minutes(self):
        # von voll bis zum Ende von "satt"
        full_to_hungry = (100 - 75) / -regeln.need_rate("food")
        self.assertEqual(round(full_to_hungry), 30 * 60)
        self.assertEqual(round(100 / -regeln.need_rate("food")), 2 * 3600)
        # Durst anderthalbmal so schnell
        self.assertEqual(round((100 - 75) / -regeln.need_rate("water")), 20 * 60)
        # die Umgebung verdoppelt
        self.assertEqual(regeln.need_rate("water", 2), 2 * regeln.need_rate("water"))

    def test_deeds_cost_little_fighting_more(self):
        self.assertAlmostEqual(regeln.need_cost("food", "walk"), 5 * 100 / 7200)
        self.assertAlmostEqual(regeln.need_cost("food", "gather"), 60 * 100 / 7200)
        # Dauerkampf zehrt dreimal so schnell wie Herumstehen
        per_round = regeln.need_cost("food", "combat_round")
        per_round_of_time = regeln.COMBAT_ROUND * -regeln.need_rate("food")
        self.assertAlmostEqual((per_round + per_round_of_time) / per_round_of_time, 3)

    def test_hunger_hits_the_body_thirst_the_mind(self):
        self.assertEqual(regeln.NEEDS["food"]["characteristics"], ("str", "con", "dex"))
        self.assertEqual(regeln.NEEDS["water"]["characteristics"], ("int", "pow", "cha"))


class TestNeeds(NeutralTexts, EvenniaCommandTest):
    """Die Vorräte an der Figur, mit Datenbank."""

    def test_a_new_character_is_full(self):
        self.assertEqual(self.char1.need("food").value, 100)
        self.assertEqual(self.char1.need("water").value, 100)
        self.assertEqual(self.char1.need_stages(), {"food": "satt", "water": "kein Durst"})

    def test_time_only_counts_while_playing(self):
        with patch(CLOCK, return_value=1000.0):
            self.char1.pace_needs(True)
        # 30 Minuten gespielt
        with patch(CLOCK, return_value=1000.0 + 1800):
            self.assertAlmostEqual(self.char1.need("food").value, 75)
            self.assertAlmostEqual(self.char1.need("water").value, 62.5)
            self.char1.pace_needs(False)
        # einen Tag abgemeldet: nichts verbraucht
        with patch(CLOCK, return_value=1000.0 + 1800 + 86400):
            self.assertAlmostEqual(self.char1.need("food").value, 75)
            self.char1.pace_needs(True)
        with patch(CLOCK, return_value=1000.0 + 1800 + 86400 + 360):
            self.assertAlmostEqual(self.char1.need("food").value, 70)

    def test_the_surroundings_change_the_pace(self):
        self.room1.db.need_factors = {"water": 2}
        with patch(CLOCK, return_value=1000.0):
            self.char1.pace_needs(True)
        with patch(CLOCK, return_value=1000.0 + 600):
            self.assertAlmostEqual(self.char1.need("water").value, 75)
            self.assertAlmostEqual(self.char1.need("food").value, 100 - 600 / 72)

    def test_stages_lower_the_characteristics_and_tell_the_player(self):
        strength = self.char1.traits.str.value
        intelligence = self.char1.traits.int.value
        hp_max = self.char1.traits.hp.max
        close = self.char1.traits.close.value
        self.char1.need("food").current = 50
        text = self.call_check()
        self.assertEqual(text, "Du wirst hungrig.")
        self.assertAlmostEqual(self.char1.traits.str.value, strength * 0.9)
        self.assertEqual(self.char1.traits.int.value, intelligence)
        # was aus den Charakteristiken folgt, sinkt mit
        self.assertLess(self.char1.traits.close.value, close)
        self.char1.need("food").current = 0
        self.assertEqual(self.call_check(), "Du bist ausgehungert.")
        self.assertAlmostEqual(self.char1.traits.str.value, strength * 0.5)
        self.assertLess(self.char1.traits.hp.max, hp_max)
        # keine Meldung, solange die Stufe bleibt
        self.assertEqual(self.call_check(), "")
        self.char1.need("water").current = 10
        self.assertEqual(self.call_check(), "Du bist sehr durstig.")
        self.assertAlmostEqual(self.char1.traits.int.value, intelligence * 0.75)
        self.char1.need("food").current = 100
        self.assertEqual(self.call_check(), "Du bist satt.")
        self.assertEqual(self.char1.traits.str.value, strength)

    def call_check(self):
        """Lässt die Figur nachsehen und gibt zurück, was sie dabei hört."""
        heard = listen(self.char1)
        self.char1.check_needs()
        return "".join(heard).replace("|y", "").replace("|n", "").strip()

    def test_spielstand_shows_the_stages(self):
        from commands.werte import CmdSpielstand

        self.char1.need("water").current = 30
        self.assertIn("Hunger: satt   Durst: sehr durstig", self.call(CmdSpielstand(), ""))

    def test_walking_costs_a_little(self):
        self.char1.move_to(self.room2)
        self.assertAlmostEqual(self.char1.need("food").value, 100 - 5 * 100 / 7200, places=3)

    def test_monsters_have_no_needs(self):
        rat = spawn("RATTE")[0]
        rat.location = self.room1
        rat.move_to(self.room2)
        self.assertFalse(rat.traits.get("food"))
        self.assertIsNone(rat.need_stages())


class TestEating(NeutralTexts, EvenniaCommandTest):
    """`iss` und `trink`."""

    def test_of_several_alike_one_is_eaten(self):
        # zwei Brote: keine Rückfrage nach einer Nummer
        from .testhilfe import spawn_at

        for _ in range(2):
            spawn_at("BROT", self.char1)
        self.char1.need("food").current = 10
        self.call(CmdIss(), "Brot", "Du isst das Brot.")
        self.assertEqual([obj.key for obj in self.char1.contents], ["Brot"])

    def test_eat(self):
        self.call(CmdIss(), "", "Was willst du essen?")
        self.call(CmdIss(), "Char2", "Char2 kannst du nicht essen.")
        food = spawn_at("NAHRUNG", self.char1)
        self.call(CmdIss(), "Nahrung", "Du bist satt; mehr bekommst du nicht hinunter.")
        self.assertTrue(food.pk)
        self.char1.need("food").current = 30
        self.char1.check_needs()
        seen = listen(self.char2)
        self.call(CmdIss(), "Nahrung", "Du isst die Nahrung.|Du bist nur noch hungrig.")
        self.assertFalse(food.pk)
        self.assertAlmostEqual(self.char1.need("food").value, 30 + food_value(), places=1)
        self.assertIn("Char isst etwas.", "".join(seen))

    def test_drink(self):
        self.call(CmdTrink(), "", "Was willst du trinken?")
        spawn_at("GETRAENK", self.char1)
        self.call(CmdTrink(), "Getränk", "Du hast keinen Durst.")
        self.char1.need("water").current = 50
        self.char1.check_needs()
        self.call(CmdTrink(), "Getränk", "Du trinkst das Getränk.|Dein Durst ist gestillt.")
        # nicht über voll
        self.char1.need("water").current = 98
        spawn_at("GETRAENK", self.char1)
        self.call(CmdTrink(), "Getränk", "Du trinkst das Getränk.")
        self.assertEqual(self.char1.need("water").value, 100)

    def test_in_combat_with_a_free_hand(self):
        # mit freier Hand geht es (die Regel prüft `test_wirkungen`)
        spawn_at("NAHRUNG", self.char1)
        self.char1.need("food").current = 30
        self.char1.check_needs()
        rat = spawn_at("RATTE", self.room1)
        rat.db.combat_target = self.char1
        self.call(CmdIss(), "Nahrung", "Du isst die Nahrung.")


def food_value():
    """Wie viel die Platzhalter-Nahrung sättigt."""
    from world import prototypes

    return prototypes.NAHRUNG["nutrition"]
