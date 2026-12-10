"""
Tests für den Reset der Reviere (`world/reset.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase

from evennia.prototypes.spawner import batch_update_objects_with_prototype, spawn
from evennia.utils import create
from evennia.utils.test_resources import EvenniaTest

from . import karten, reset
from .testhilfe import NeutralTexts
from .wildlands.places import TERRITORY_TAG_CATEGORY, PlaceExit, PlaceRoom


class TestPlan(SimpleTestCase):
    """Wann welches Revier dran ist, ohne Datenbank."""

    def test_a_new_territory_waits_a_full_interval(self):
        due, upcoming = reset.plan({}, ["keller"], now=1000, interval=600)
        self.assertEqual(due, [])
        self.assertEqual(upcoming, {"keller": 1600})

    def test_due_territories_start_a_new_interval(self):
        due, upcoming = reset.plan(
            {"keller": 1000, "hoehle": 1200}, ["keller", "hoehle"], now=1100, interval=600
        )
        self.assertEqual(due, ["keller"])
        self.assertEqual(upcoming, {"keller": 1700, "hoehle": 1200})

    def test_a_long_pause_resets_once(self):
        due, upcoming = reset.plan({"keller": 1000}, ["keller"], now=99999, interval=600)
        self.assertEqual(due, ["keller"])
        self.assertEqual(upcoming, {"keller": 100599})

    def test_vanished_territories_are_forgotten(self):
        due, upcoming = reset.plan({"alt": 1000}, ["keller"], now=1100, interval=600)
        self.assertEqual(due, [])
        self.assertEqual(upcoming, {"keller": 1700})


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

    def key(self, **more):
        """Ein Schlüssel aus dem Prototyp, der zur Tür passt."""
        from world.prototypes import _schluessel

        return spawn(_schluessel("kellertuer", **more))[0]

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

    def test_keys_of_the_territory_expire_wherever_they_are(self):
        carried = self.key(revier="keller")
        carried.location = self.char1
        elsewhere = self.key(revier="keller")
        elsewhere.location = self.room2
        with patch.object(self.char1, "msg") as told:
            reset.reset_territory("keller")
        self.assertIsNone(carried.pk)
        self.assertIsNone(elsewhere.pk)
        self.assertIn("Der Schlüssel verfällt.", told.call_args[0][0])

    def test_other_keys_stay(self):
        lasting = self.key()
        lasting.location = self.oben
        foreign = self.key(revier="hoehle")
        foreign.location = self.oben
        reset.reset_territory("keller")
        self.assertIsNotNone(lasting.pk)
        self.assertIsNotNone(foreign.pk)

    def test_tick_resets_when_due_even_with_players(self):
        self.down.set_closed(False)
        self.down.set_locked(False)
        self.assertEqual(reset.tick(self.manager, now=1000, interval=600), [])
        self.assertFalse(self.down.is_closed())
        self.assertIn("keller", reset.tick(self.manager, now=1600, interval=600))
        self.assertTrue(self.down.is_locked())
        self.assertEqual(self.manager.db.next_reset["keller"], 2200)
