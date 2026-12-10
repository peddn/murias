"""
Tests für Türen und Löcher in den Karten der Orte: das Dateiformat
(`world/karten.py`), die Ausgänge (`typeclasses/exits.py`) und die Befehle
`öffne`, `schließe` (`commands/durchgaenge.py`) und `klettere`
(`world/wildlands/commands.py`).

    evennia test --settings settings.py world

"""

import copy
from unittest.mock import patch

from django.test import SimpleTestCase

from evennia.contrib.grid.xyzgrid.xymap import XYMap
from evennia.utils import create
from evennia.utils.test_resources import EvenniaCommandTest, EvenniaTest

from commands.durchgaenge import CmdOeffne, CmdSchliesse
from typeclasses.exits import DoorExit, HoleExit
from world.wildlands.commands import CmdClimb
from world.wildlands.places import PlaceExit, PlaceRoom

from . import karten
from .test_karten import OBEN, UNTEN, area, project, room
from .testhilfe import NeutralTexts


def with_links(*links):
    """Die Probedatei mit anderen Wegen auf der oberen Karte."""
    return project({**copy.deepcopy(OBEN), "links": list(links)}, UNTEN)


class TestFormat(SimpleTestCase):
    """Türen und Löcher in der Kartendatei, ohne Datenbank."""

    def test_doors_and_holes_pass(self):
        data = with_links(
            {"gx": 1, "gy": 2, "symbol": "-", "feature": "door"},
            {"gx": 0, "gy": 1, "symbol": "d", "feature": "hole"},
        )
        self.assertIs(karten.check(data), data)
        karten.check(
            with_links({"gx": 1, "gy": 2, "symbol": "-", "feature": "door", "closed": False})
        )
        # Dateien der Version 3 kannten keine Zusätze
        karten.check({**project(OBEN, UNTEN), "version": 3})

    def test_bad_features_are_refused(self):
        cases = {
            "kein Zusatz": with_links({"gx": 1, "gy": 2, "symbol": "-", "feature": "fenster"}),
            "Kreuzung": with_links({"gx": 1, "gy": 1, "symbol": "+", "feature": "door"}),
            "geschlossen": with_links(
                {"gx": 1, "gy": 2, "symbol": "-", "feature": "door", "closed": "ja"}
            ),
            "nur bei einer Tür": with_links(
                {"gx": 1, "gy": 2, "symbol": "-", "feature": "hole", "closed": True}
            ),
        }
        for message, data in cases.items():
            with self.subTest(message=message):
                with self.assertRaisesMessage(karten.MapError, message):
                    karten.check(data)

    def test_exits(self):
        entry = area(
            "probe",
            rooms=[room(0, 1), room(1, 1), room(0, 0), room(1, 0)],
            transitions=[],
            links=[
                # eine Tür zwischen zwei Räumen: beide Ausgänge werden Türen
                {"gx": 1, "gy": 2, "symbol": "-", "feature": "door"},
                # eine offene Tür, schräg: nur die beiden Räume an ihren Enden
                {"gx": 1, "gy": 1, "symbol": "/", "feature": "door", "closed": False},
                # ein Loch, von (1, 0) nach unten
                {"gx": 3, "gy": 0, "symbol": "d", "feature": "hole"},
                # ein gewöhnlicher Weg bleibt, wie er ist
                {"gx": 0, "gy": 1, "symbol": "|"},
            ],
        )
        door = {"typeclass": karten.DOOR_EXIT, "closed_at_start": True}
        self.assertEqual(
            karten.exits(entry),
            {
                (0, 1, "e"): door,
                (1, 1, "w"): door,
                (0, 0, "ne"): {**door, "closed_at_start": False},
                (1, 1, "sw"): {**door, "closed_at_start": False},
                (1, 0, "e"): {"typeclass": karten.HOLE_EXIT},
            },
        )

    def test_build_puts_the_exits_with_the_rooms(self):
        data = with_links(
            {"gx": 1, "gy": 2, "symbol": "-", "feature": "door"},
            {"gx": 0, "gy": 1, "symbol": "d"},
        )
        built = karten.build(data, __name__)[0]
        self.assertEqual(built["prototypes"][(0, 1, "e")]["typeclass"], karten.DOOR_EXIT)
        self.assertIn((0, 1), built["prototypes"])


class TestParse(EvenniaTest):
    """Das XYZGrid gibt dem richtigen Ausgang die Klasse der Tür."""

    def test_the_contrib_finds_the_exit_prototypes(self):
        links = [
            {"gx": 1, "gy": 2, "symbol": "-", "feature": "door"},
            {"gx": 0, "gy": 1, "symbol": "d", "feature": "hole"},
            {"gx": 0, "gy": 3, "symbol": "|"},
        ]
        rooms = [room(0, 1), room(1, 1), room(0, 0), room(0, 2)]
        built = karten.build(project(area("probe", rooms=rooms, links=links)), __name__)[0]
        xymap = XYMap(built, Z="probe")
        xymap.parse()
        node = xymap.get_node_from_coord((0, 1))
        self.assertEqual(node.first_links["e"].prototype["typeclass"], karten.DOOR_EXIT)
        self.assertEqual(node.first_links["s"].prototype["typeclass"], karten.HOLE_EXIT)
        self.assertNotEqual(node.first_links["n"].prototype.get("typeclass"), karten.DOOR_EXIT)


class TestPassages(NeutralTexts, EvenniaCommandTest):
    """Türen und Löcher im Spiel, mit Räumen, Figuren und Befehlen."""

    def setUp(self):
        super().setUp()
        self.oben = PlaceRoom.create("Oben", xyz=(0, 1, "probe"))[0]
        self.unten = PlaceRoom.create("Unten", xyz=(0, 0, "probe"))[0]
        self.down = create.create_object(
            DoorExit, key="down", location=self.oben, destination=self.unten
        )
        self.up = create.create_object(
            DoorExit, key="up", location=self.unten, destination=self.oben
        )
        for door in (self.down, self.up):
            door.db.closed_at_start = True
        self.char1.location = self.oben
        self.char2.location = self.unten
        self.obj1.location = self.oben

    def test_a_door_starts_as_the_file_says_and_has_its_word(self):
        self.assertTrue(self.down.is_closed())
        self.assertIn("tür", self.down.aliases.all())
        # deutsche Richtungen bleiben
        self.assertIn("runter", self.down.aliases.all())
        self.assertEqual(self.down.partner(), self.up)
        self.assertEqual(self.down.get_display_name(self.char1), "Unten (geschlossene Tür)")
        other = create.create_object(DoorExit, key="down", location=self.unten)
        other.db.closed_at_start = False
        self.assertFalse(other.is_closed())

    def test_a_closed_door_stops_everyone(self):
        self.down.at_traverse(self.char1, self.unten)
        self.assertEqual(self.char1.location, self.oben)
        # auch Gegner
        from evennia.prototypes.spawner import spawn

        rat = spawn("RATTE")[0]
        rat.location = self.oben
        self.down.at_traverse(rat, self.unten)
        self.assertEqual(rat.location, self.oben)

    def test_open_and_close(self):
        self.call(CmdOeffne(), "", "Was willst du öffnen?")
        self.call(CmdOeffne(), "Obj", "Das lässt sich nicht öffnen.")
        self.call(CmdOeffne(), "tür", "Du öffnest die Tür.")
        # beide Seiten sind offen
        self.assertFalse(self.down.is_closed())
        self.assertFalse(self.up.is_closed())
        self.assertEqual(self.down.get_display_name(self.char1), "Unten (Tür)")
        self.call(CmdOeffne(), "tür", "Die Tür ist schon offen.")
        self.down.at_traverse(self.char1, self.unten)
        self.assertEqual(self.char1.location, self.unten)
        # von der anderen Seite, über die Richtung
        self.call(CmdSchliesse(), "hoch", "Du schließt die Tür.")
        self.assertTrue(self.down.is_closed())
        self.call(CmdSchliesse(), "tür", "Die Tür ist schon zu.")

    def test_the_other_side_hears_it(self):
        with patch.object(self.unten, "msg_contents") as heard:
            self.call(CmdOeffne(), "tür", "Du öffnest die Tür.")
        self.assertIn("Die Tür öffnet sich.", heard.call_args[0][0])

    def test_climbing_through_a_hole(self):
        hole_down = create.create_object(
            HoleExit, key="down", location=self.oben, destination=self.unten
        )
        hole_up = create.create_object(
            HoleExit, key="up", location=self.unten, destination=self.oben
        )
        self.down.delete()
        self.assertIn("loch", hole_down.aliases.all())
        self.assertEqual(hole_down.get_display_name(self.char1), "Unten (Loch)")
        # einfach hindurchgehen geht nicht; es gibt einen Hinweis
        with patch.object(self.char1, "msg") as told:
            hole_down.at_traverse(self.char1, self.unten)
        self.assertEqual(self.char1.location, self.oben)
        self.assertIn("klettere loch runter", str(told.call_args))
        self.call(CmdClimb(), "loch runter", "Du kletterst durch das Loch nach unten.")
        self.assertEqual(self.char1.location, self.unten)
        self.call(CmdClimb(), "loch hoch", "Du kletterst durch das Loch nach oben.")
        self.assertEqual(self.char1.location, self.oben)
        # ohne das Wort „loch“ geht es auch
        self.call(CmdClimb(), "runter", "Du kletterst durch das Loch nach unten.")
        self.assertEqual(self.char1.location, self.unten)

    def test_climbing_where_there_is_nothing_to_climb(self):
        create.create_object(PlaceExit, key="north", location=self.oben, destination=self.unten)
        self.call(CmdClimb(), "norden", "Dorthin musst du nicht klettern.")
        self.call(CmdClimb(), "loch westen", "In diese Richtung geht es nicht weiter.")
        self.call(CmdClimb(), "", "Wohin? (klettere <richtung>)")


class TestSpawnChangesTheClass(EvenniaTest):
    """Ein vorhandener Ausgang wird beim `spawn` zur Tür, und wieder zurück."""

    def test_the_exit_swaps_its_class_at_once(self):
        from evennia.prototypes.spawner import batch_update_objects_with_prototype

        oben = PlaceRoom.create("Oben", xyz=(0, 1, "probe"))[0]
        unten = PlaceRoom.create("Unten", xyz=(0, 0, "probe"))[0]
        exit_obj = create.create_object(PlaceExit, key="down", location=oben, destination=unten)

        def update(typeclass, **more):
            prototype = {"prototype_key": "probe_ausgang", "typeclass": typeclass, **more}
            batch_update_objects_with_prototype(prototype, objects=[exit_obj])

        update(karten.DOOR_EXIT, closed_at_start=False)
        self.assertIsInstance(exit_obj, DoorExit)
        self.assertIn("tür", exit_obj.aliases.all())
        self.assertIn("runter", exit_obj.aliases.all())
        self.assertFalse(exit_obj.is_closed())
        # wieder ein gewöhnlicher Ausgang: die Wörter der Tür sind weg
        update("world.wildlands.places.PlaceExit")
        self.assertNotIsInstance(exit_obj, DoorExit)
        self.assertNotIn("tür", exit_obj.aliases.all())
        self.assertIn("runter", exit_obj.aliases.all())
        update(karten.HOLE_EXIT)
        self.assertIsInstance(exit_obj, HoleExit)
        self.assertIn("loch", exit_obj.aliases.all())
