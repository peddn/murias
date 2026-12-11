"""
Tests für den Reset der Reviere (`world/reset.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase

from evennia.prototypes.spawner import batch_update_objects_with_prototype
from evennia.utils import create
from evennia.utils.test_resources import EvenniaTest

from . import karten, reset
from .testhilfe import NeutralTexts
from .wildlands.places import TERRITORY_TAG_CATEGORY, PlaceExit, PlaceRoom


class TestPlan(SimpleTestCase):
    """Wann welches Revier dran ist, ohne Datenbank."""

    def every(self, seconds):
        """Jedes Revier hat dieselbe Zeit."""
        return lambda name: seconds

    def test_a_new_territory_waits_a_full_interval(self):
        due, upcoming = reset.plan({}, ["keller"], 1000, self.every(600))
        self.assertEqual((due, upcoming), ([], {"keller": 1600}))

    def test_due_territories_start_a_new_interval(self):
        due, upcoming = reset.plan(
            {"keller": 1000, "hoehle": 1200}, ["keller", "hoehle"], 1100, self.every(600)
        )
        self.assertEqual((due, upcoming), (["keller"], {"keller": 1700, "hoehle": 1200}))

    def test_a_long_pause_resets_once_and_vanished_ones_are_forgotten(self):
        due, upcoming = reset.plan({"keller": 1000, "alt": 1}, ["keller"], 99999, self.every(600))
        self.assertEqual((due, upcoming), (["keller"], {"keller": 100599}))

    def test_never_means_no_reset_but_a_later_look(self):
        due, upcoming = reset.plan({"keller": 1000}, ["keller"], 1100, self.every(0))
        self.assertEqual((due, upcoming), ([], {"keller": 1100 + reset.INTERVAL}))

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


class TestReset(NeutralTexts, EvenniaTest):
    """Der Reset mit Räumen, Türen und Schlüsseln in der Datenbank."""

    def setUp(self):
        super().setUp()
        self.oben = PlaceRoom.create("Oben", xyz=(0, 1, "probe"))[0]
        self.unten = PlaceRoom.create("Unten", xyz=(0, 0, "probe"))[0]
        for room in (self.oben, self.unten):
            room.tags.add("keller", category=TERRITORY_TAG_CATEGORY)
        self.down = self.make_door("down", self.oben, self.unten)
        self.up = self.make_door("up", self.unten, self.oben)
        self.char1.location = self.oben
        self.manager = create.create_script("typeclasses.scripts.Script", key="reset_probe")

    def make_door(self, key, location, destination, **attrs):
        """Eine Tür, wie sie das XYZGrid aus der Kartendatei anlegt."""
        exit_obj = create.create_object(
            PlaceExit, key=key, location=location, destination=destination
        )
        prototype = {
            "prototype_key": f"probe_tuer_{key}",
            "typeclass": karten.DOOR_EXIT,
            "closed_at_start": True,
            "locked_at_start": True,
            "door_noun": "Tür",
            "door_gender": "f",
            "door_key": "kellertuer",
            **attrs,
        }
        batch_update_objects_with_prototype(prototype, objects=[exit_obj])
        return exit_obj

    def test_territories_are_the_painted_ones(self):
        self.assertIn("keller", reset.territories())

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
        gate = self.make_door("east", self.oben, self.unten, closed_at_start=False)
        gate.set_closed(True)
        reset.reset_territory("keller")
        self.assertFalse(gate.is_closed())

    def test_things_without_the_hook_stay(self):
        self.obj1.location = self.oben
        reset.reset_territory("keller")
        self.assertEqual(self.obj1.location, self.oben)

    def test_tick_resets_when_due_even_with_players(self):
        self.down.set_closed(False)
        self.down.set_locked(False)
        with patch.object(reset, "collect_resets", return_value={"probe": 600}):
            self.assertEqual(reset.tick(self.manager, now=1000), [])
            self.assertFalse(self.down.is_closed())
            self.assertIn("keller", reset.tick(self.manager, now=1600))
        self.assertTrue(self.down.is_locked())
        self.assertEqual(self.manager.db.next_reset["keller"], 2200)

    def test_the_maps_of_a_territory(self):
        self.assertEqual(reset.maps_of("keller"), {"probe"})

    def test_reset_times_come_from_the_map_modules(self):
        with patch.object(reset, "map_modules", return_value=["world.nereid.baumbar"]):
            with patch("world.nereid.baumbar.RESETS", {"baumbar": 600}):
                self.assertEqual(reset.collect_resets(), {"baumbar": 600})
