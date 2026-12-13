"""
Tests für die Wirkungen von Essen und Tränken (`world/wirkungen.py`, die
Teile an der Figur in `typeclasses/characters.py`, die Befehle `iss` und
`trink` in `commands/versorgung.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import PropertyMock, patch

from django.test import SimpleTestCase
from evennia.utils.test_resources import EvenniaCommandTest

from commands.versorgung import CmdIss, CmdTrink
from typeclasses.characters import Character

from . import regeln
from .testhilfe import NeutralTexts, listen, spawn_at


class TestEffectRules(SimpleTestCase):
    """Die Regeln, ohne Datenbank."""

    def test_effect_mods(self):
        effects = [
            {"stats": {"str": 1, "close": 5}, "needs": {"food": 0.5}},
            {"stats": {"str": 2}, "needs": {"food": 0.5, "water": 2}},
            {"regen": {"hp": 1}},
        ]
        self.assertEqual(
            regeln.effect_mods(effects),
            ({"str": 3, "close": 5}, {"food": 0.25, "water": 2}),
        )
        self.assertEqual(regeln.effect_mods([]), ({}, {}))

    def test_is_full(self):
        self.assertTrue(regeln.is_full(40, 100))
        self.assertTrue(regeln.is_full(40, 99.5))
        self.assertFalse(regeln.is_full(40, 98))
        # was nicht füllt, geht immer
        self.assertFalse(regeln.is_full(0, 100))

    def test_three_slots(self):
        self.assertEqual(regeln.EFFECT_SLOTS, 3)


class TestEffects(NeutralTexts, EvenniaCommandTest):
    """Wirkungen an der Figur, mit Datenbank."""

    def setUp(self):
        super().setUp()
        # Der BuffHandler pausiert Wirkungen einer Figur, die niemand spielt;
        # die Testfigur gilt deshalb als gespielt.
        patcher = patch.object(Character, "has_account", new_callable=PropertyMock)
        patcher.start().return_value = True
        self.addCleanup(patcher.stop)

    def food(self, name, **effect):
        """
        Ein Ding zum Essen mit einer Wirkung, im Besitz von `char1`. Es ist
        eine umbenannte Nahrung; der Name muss also weiblich sein.
        """
        thing = spawn_at("NAHRUNG", self.char1)
        thing.key = name
        # sättigt wenig, damit mehrere nacheinander hineingehen
        thing.db.nutrition = 10
        thing.db.effect = {"name": name.lower(), "duration": 600, **effect}
        return thing

    def test_a_meal_strengthens_and_shows(self):
        from commands.werte import CmdSpielstand

        self.char1.need("food").current = 30
        self.char1.check_needs()
        strength = self.char1.traits.str
        spawn_at("KRAFTMAHLZEIT", self.char1)
        self.call(
            CmdIss(),
            "Kraftmahlzeit",
            "Du isst die Kraftmahlzeit.|Du bist nur noch hungrig.|Du spürst eine Wirkung: gestärkt.",
        )
        # der Zuschlag kommt zum Grundwert, der Hunger wirkt danach
        self.assertEqual(strength.mod, 1)
        self.assertAlmostEqual(strength.value, (strength.base + 1) * 0.9)
        self.assertIn("Wirkungen: gestärkt (noch 60 Min)", self.call(CmdSpielstand(), ""))
        # Hunger wächst halb so schnell
        self.assertAlmostEqual(self.char1._need_factor("food"), 0.5)
        self.assertAlmostEqual(self.char1._need_factor("water"), 1.0)

    def test_the_same_dish_again_only_feeds(self):
        self.char1.need("food").current = 10
        self.char1.check_needs()
        with patch("time.time", return_value=1000.0):
            first = self.food("Suppe", stats={"str": 1})
            self.char1.take_effect(first)
            first.delete()
        self.food("Suppe", stats={"str": 1})
        with patch("time.time", return_value=1300.0):
            self.call(CmdIss(), "Suppe", "Du isst die Suppe.")
            # die Wirkung läuft weiter, ihre Zeit beginnt nicht von vorn
            self.assertAlmostEqual(self.char1.buffs.get("suppe").timeleft, 300)
        self.assertEqual(self.char1.traits.str.mod, 1)
        self.assertGreater(self.char1.need("food").value, 10)

    def test_at_most_three_effects(self):
        self.char1.need("food").current = 0
        self.char1.check_needs()
        for name in ("Suppe", "Wurst", "Torte"):
            self.food(name, stats={"str": 1})
            self.call(CmdIss(), name, f"Du isst die {name}.")
        self.assertEqual(self.char1.traits.str.mod, 3)
        self.food("Brühe", stats={"str": 1})
        text = self.call(CmdIss(), "Brühe", "Du isst die Brühe.")
        self.assertTrue(text.endswith("Du spürst keine weitere Wirkung."))
        self.assertEqual(self.char1.traits.str.mod, 3)

    def test_an_effect_ends(self):
        with patch("time.time", return_value=1000.0):
            self.char1.take_effect(self.food("Suppe", stats={"close": 5}))
        self.assertEqual(self.char1.traits.close.mod, 5)
        heard = listen(self.char1)
        with patch("time.time", return_value=1000.0 + 601):
            self.char1.buffs.cleanup()
        self.assertIn("Eine Wirkung lässt nach: suppe.", "".join(heard))
        self.assertEqual(self.char1.traits.close.mod, 0)
        self.assertFalse(self.char1.buffs.has("suppe"))

    def test_a_paused_effect_does_not_count(self):
        self.char1.take_effect(self.food("Suppe", stats={"str": 1}))
        self.char1.buffs.pause("suppe")
        self.assertEqual(self.char1.traits.str.mod, 0)
        self.char1.buffs.unpause("suppe")
        self.assertEqual(self.char1.traits.str.mod, 1)

    def test_a_healing_potion(self):
        hp = self.char1.traits.hp
        hp.current = 2
        spawn_at("HEILTRANK", self.char1)
        # stillt keinen Durst, geht also auch ohne Durst
        self.call(
            CmdTrink(),
            "Heiltrank",
            "Du trinkst den Heiltrank.|Trefferpunkte +3 (5 von",
        )
        self.assertEqual(hp.value, 5)
        buff = self.char1.buffs.get("heiltrank")
        buff.at_tick(initial=False)
        self.assertEqual(hp.value, 6)

    def test_a_drink_that_quenches_needs_thirst(self):
        spawn_at("GETRAENK", self.char1)
        self.call(CmdTrink(), "Getränk", "Du hast keinen Durst.")

    def test_in_combat_a_free_hand(self):
        spawn_at("HEILTRANK", self.char1)
        rat = spawn_at("RATTE", self.room1)
        rat.db.combat_target = self.char1
        self.char1.equip(spawn_at("ZWEIHAENDER", self.char1))
        self.call(CmdTrink(), "Heiltrank", "Dafür brauchst du im Kampf eine freie Hand.")
        self.char1.unequip(self.char1.equipped("hand")[0])
        self.char1.equip(spawn_at("KURZSCHWERT", self.char1))
        self.assertEqual(self.char1.free_hands(), 1)
        self.call(CmdTrink(), "Heiltrank", "Du trinkst den Heiltrank.")

    def test_monsters_have_no_effects(self):
        rat = spawn_at("RATTE", self.room1)
        self.assertEqual(rat.active_effects(), [])
