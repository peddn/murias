"""
Tests für den Reset der Reviere (`world/reset.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase

from evennia.prototypes.spawner import batch_update_objects_with_prototype
from evennia.utils import create
from evennia.utils.test_resources import EvenniaTest

from . import reset
from .testhilfe import NeutralTexts, make_door
from .wildlands.places import TERRITORY_TAG_CATEGORY, PlaceRoom


class TestPlan(SimpleTestCase):
    """Wann welches Revier dran ist und woher seine Zeit kommt, ohne Datenbank."""

    def test_plan(self):
        # Reviere bis zum nächsten Reset, vorhandene Reviere, jetzt, Zeit je Revier
        # -> fällige Reviere, neue Zeitpunkte
        cases = {
            "ein neues Revier wartet eine volle Runde": (
                ({}, ["keller"], 1000, 600),
                ([], {"keller": 1600}),
            ),
            "fällige Reviere beginnen eine neue Runde": (
                ({"keller": 1000, "hoehle": 1200}, ["keller", "hoehle"], 1100, 600),
                (["keller"], {"keller": 1700, "hoehle": 1200}),
            ),
            "nach langer Pause ein Reset, verschwundene vergessen": (
                ({"keller": 1000, "alt": 1}, ["keller"], 99999, 600),
                (["keller"], {"keller": 100599}),
            ),
            "nie heißt kein Reset, aber später wieder nachsehen": (
                ({"keller": 1000}, ["keller"], 1100, 0),
                ([], {"keller": 1100 + reset.INTERVAL}),
            ),
            "eine kürzere Zeit gilt sofort": (
                ({"keller": 1000 + 1800}, ["keller"], 1000, 60),
                ([], {"keller": 1060}),
            ),
            "eine längere Zeit gilt ab dem nächsten Reset": (
                ({"keller": 1060}, ["keller"], 1000, 1800),
                ([], {"keller": 1060}),
            ),
        }
        for name, ((next_reset, names, now, seconds), expected) in cases.items():
            with self.subTest(name=name):
                self.assertEqual(
                    reset.plan(next_reset, names, now, lambda territory: seconds), expected
                )

    def test_the_time_of_a_territory_comes_from_its_maps(self):
        resets = {"oben": 600, "unten": 1200, "nie": 0}
        cases = [
            ({"oben"}, 600),
            ({"oben", "unten"}, 600),
            ({"ohne_angabe"}, reset.INTERVAL),
            ({"nie"}, 0),
            ({"nie", "unten"}, 1200),
            (set(), 0),
        ]
        for maps, expected in cases:
            with self.subTest(maps=maps):
                self.assertEqual(reset.interval_for(maps, resets), expected)

    def test_reset_times_come_from_the_map_modules(self):
        with patch.object(reset, "map_modules", return_value=["world.nereid.baumbar"]):
            with patch("world.nereid.baumbar.RESETS", {"baumbar": 600}):
                self.assertEqual(reset.collect_resets(), {"baumbar": 600})


class TestReset(NeutralTexts, EvenniaTest):
    """Der Reset mit Räumen, Türen und Schlüsseln in der Datenbank."""

    def setUp(self):
        super().setUp()
        self.oben = PlaceRoom.create("Oben", xyz=(0, 1, "probe"))[0]
        self.unten = PlaceRoom.create("Unten", xyz=(0, 0, "probe"))[0]
        for room in (self.oben, self.unten):
            room.tags.add("keller", category=TERRITORY_TAG_CATEGORY)
        self.down = make_door("down", self.oben, self.unten, locked_at_start=True)
        self.up = make_door("up", self.unten, self.oben, locked_at_start=True)
        self.char1.location = self.oben
        self.manager = create.create_script("typeclasses.scripts.Script", key="reset_probe")

    def keys_in(self, holder):
        """Die Kellerschlüssel, die jemand oder ein Raum hat."""
        return [
            obj
            for obj in holder.contents
            if obj.tags.has("kellerschluessel", category="from_prototype")
        ]

    def test_fixed_items_come_back_into_their_room(self):
        self.oben.db.fixed_items = ["KELLERSCHLUESSEL", "KELLERSCHLUESSEL"]
        reset.reset_territory("keller")
        self.assertEqual(len(self.keys_in(self.oben)), 2)
        # wer eines mitnimmt, behält es; der Raum bekommt beim Reset ein neues
        self.keys_in(self.oben)[0].location = self.char1
        reset.reset_territory("keller")
        self.assertEqual(len(self.keys_in(self.oben)), 2)
        self.assertEqual(len(self.keys_in(self.char1)), 1)
        # was da ist, wird nicht verdoppelt
        reset.reset_territory("keller")
        self.assertEqual(len(self.keys_in(self.oben)), 2)

    def test_spawn_puts_the_fixed_items_in_at_once(self):
        batch_update_objects_with_prototype(
            {
                "prototype_key": "probe_raum",
                "typeclass": "world.wildlands.places.PlaceRoom",
                "fixed_items": ["KELLERSCHLUESSEL"],
            },
            objects=[self.unten],
        )
        self.assertEqual(len(self.keys_in(self.unten)), 1)

    def test_an_unknown_prototype_harms_nothing(self):
        self.oben.db.fixed_items = ["GIBT_ES_NICHT", "KELLERSCHLUESSEL"]
        with patch("world.wildlands.places.logger.log_err") as logged:
            reset.reset_territory("keller")
        self.assertEqual(len(self.keys_in(self.oben)), 1)
        self.assertIn("GIBT_ES_NICHT", logged.call_args[0][0])

    def test_the_door_returns_to_its_start_on_both_sides(self):
        self.down.set_locked(False)
        self.down.set_closed(False)
        with patch.object(self.unten, "msg_contents") as heard:
            reset.reset_territory("keller")
        self.assertTrue(self.down.is_closed())
        self.assertTrue(self.down.is_locked())
        self.assertTrue(self.up.is_closed())
        self.assertTrue(self.up.is_locked())
        self.assertIn("Die Tür schließt sich.", heard.call_args_list[0][0][0])

    def test_a_door_in_its_start_state_says_nothing(self):
        with patch.object(self.oben, "msg_contents") as heard:
            reset.reset_territory("keller")
        heard.assert_not_called()

    def test_a_door_that_starts_open_opens_again(self):
        gate = make_door("east", self.oben, self.unten, closed_at_start=False)
        gate.set_closed(True)
        reset.reset_territory("keller")
        self.assertFalse(gate.is_closed())

    def test_things_without_the_hook_stay(self):
        self.obj1.location = self.oben
        reset.reset_territory("keller")
        self.assertEqual(self.obj1.location, self.oben)

    def test_tick_resets_when_due_even_with_players(self):
        # die Reviere sind die gemalten (`territories`), die Zeit kommt über die
        # Karten des Reviers (`maps_of`: "probe") aus den Kartenmodulen
        self.down.set_closed(False)
        self.down.set_locked(False)
        with patch.object(reset, "collect_resets", return_value={"probe": 600}):
            self.assertEqual(reset.tick(self.manager, now=1000), [])
            self.assertFalse(self.down.is_closed())
            self.assertIn("keller", reset.tick(self.manager, now=1600))
        self.assertTrue(self.down.is_locked())
        self.assertEqual(self.manager.db.next_reset["keller"], 2200)
