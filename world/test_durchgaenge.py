"""
Tests für Türen und Durchgänge in den Karten der Orte: das Dateiformat
(`world/karten.py`), die Ausgänge (`typeclasses/exits.py`) und die Befehle
(`commands/durchgaenge.py`).

    evennia test --settings settings.py world

"""

import copy
from unittest.mock import patch

from django.test import SimpleTestCase

from evennia.commands.cmdset import CmdSet
from evennia.contrib.grid.xyzgrid.xymap import XYMap
from evennia.prototypes.spawner import batch_update_objects_with_prototype, spawn
from evennia.utils import create
from evennia.utils.test_resources import EvenniaCommandTest, EvenniaTestCase

from commands.durchgaenge import CmdOeffne, CmdSchliesse
from commands.parser import cmdparser
from typeclasses.exits import DoorExit, PassageExit
from world.wildlands.places import PlaceExit, PlaceRoom

from . import karten
from .test_karten import OBEN, UNTEN, area, project, room
from .testhilfe import NeutralTexts, make_door


def with_links(*links):
    """Die Probedatei mit anderen Wegen auf der oberen Karte."""
    return project({**copy.deepcopy(OBEN), "links": list(links)}, UNTEN)


def door(**more):
    """Ein Weg mit einer Tür."""
    return {"gx": 1, "gy": 2, "symbol": "-", "feature": "door", **more}


def passage(**more):
    """Ein Weg mit einem Durchgang."""
    return {
        "gx": 1,
        "gy": 2,
        "symbol": "-",
        "feature": "passage",
        "commands": ["zwänge durch spalt"],
        **more,
    }


class TestFormat(SimpleTestCase):
    """Türen und Durchgänge in der Kartendatei, ohne Datenbank."""

    def test_doors_and_passages_pass(self):
        for link in (
            door(),
            door(closed=False, noun="Gitter", gender="n", desc="Text."),
            door(key="kellertuer", locked=True),
            passage(),
            passage(mobs=True, text_self="Du.", text_others="{Wer}.", text_arrive="{Wer}."),
        ):
            with self.subTest(link=link):
                data = with_links(link)
                self.assertIs(karten.check(data), data)
        # Dateien der Version 3 kannten keine Zusätze
        karten.check({**project(OBEN, UNTEN), "version": 3})

    def test_bad_features_are_refused(self):
        cases = {
            "kein Zusatz": door(feature="loch"),
            "Kreuzung": door(gx=1, gy=1, symbol="+"),
            "geschlossen": door(closed="ja"),
            "nur bei einer Tür": passage(closed=True),
            "Geschlecht": door(gender="x"),
            "Wort der Tür": door(noun=""),
            "Schlüssel": door(key=7),
            "Beschreibung": door(desc=None),
            "„desc“ gibt es nur bei einer Tür": passage(desc="Text."),
            "sein kann nur eine geschlossene Tür": door(closed=False, locked=True),
            "mindestens eine Eingabe": passage(commands=[]),
            "Eingaben": passage(commands="zwänge durch spalt"),
            "Gegner": passage(mobs="ja"),
            "muss ein Text sein": passage(text_self=None),
        }
        for message, link in cases.items():
            with self.subTest(message=message):
                with self.assertRaisesMessage(karten.MapError, message):
                    karten.check(with_links(link))

    def test_exits(self):
        entry = area(
            "probe",
            rooms=[room(0, 1), room(1, 1), room(0, 0), room(1, 0)],
            transitions=[],
            links=[
                # eine Tür zwischen zwei Räumen: beide Ausgänge werden Türen
                door(),
                # ein offenes Gitter mit Schlüssel, schräg: nur die Räume an den Enden
                door(
                    gx=1,
                    gy=1,
                    symbol="/",
                    closed=False,
                    noun="Gitter",
                    gender="n",
                    key="k",
                    desc="Text.",
                ),
                # ein Durchgang, von (1, 0) nach unten
                {
                    "gx": 3,
                    "gy": 0,
                    "symbol": "d",
                    "feature": "passage",
                    "commands": ["Klettere  Loch runter"],
                    "text_self": "Du kletterst.",
                },
                # ein gewöhnlicher Weg bleibt, wie er ist
                {"gx": 0, "gy": 1, "symbol": "|"},
            ],
        )
        tuer = {
            "typeclass": karten.DOOR_EXIT,
            "closed_at_start": True,
            "locked_at_start": False,
            "door_noun": "Tür",
            "door_gender": "f",
            "door_key": "",
            "desc": "",
        }
        gitter = {
            **tuer,
            "closed_at_start": False,
            "door_noun": "Gitter",
            "door_gender": "n",
            "door_key": "k",
            "desc": "Text.",
        }
        self.assertEqual(
            karten.exits(entry),
            {
                (0, 1, "e"): tuer,
                (1, 1, "w"): tuer,
                (0, 0, "ne"): gitter,
                (1, 1, "sw"): gitter,
                (1, 0, "e"): {
                    "typeclass": karten.PASSAGE_EXIT,
                    # Eingaben in der Form, in der das Spiel vergleicht
                    "commands": ["klettere loch runter"],
                    "mobs": False,
                    "text_self": "Du kletterst.",
                    "text_others": "",
                    "text_arrive": "",
                },
            },
        )

    def test_build_puts_the_exits_with_the_rooms(self):
        built = karten.build(with_links(door(), {"gx": 0, "gy": 1, "symbol": "d"}), __name__)[0]
        self.assertEqual(built["prototypes"][(0, 1, "e")]["typeclass"], karten.DOOR_EXIT)
        self.assertIn((0, 1), built["prototypes"])


class TestParse(SimpleTestCase):
    """Das XYZGrid gibt dem richtigen Ausgang die richtige Klasse, ohne Datenbank."""

    def test_the_contrib_finds_the_exit_prototypes(self):
        links = [
            door(),
            {
                "gx": 0,
                "gy": 1,
                "symbol": "d",
                "feature": "passage",
                "commands": ["klettere loch runter"],
            },
            {"gx": 0, "gy": 3, "symbol": "|"},
        ]
        rooms = [room(0, 1), room(1, 1), room(0, 0), room(0, 2)]
        built = karten.build(project(area("probe", rooms=rooms, links=links)), __name__)[0]
        xymap = XYMap(built, Z="probe")
        xymap.parse()
        node = xymap.get_node_from_coord((0, 1))
        self.assertEqual(node.first_links["e"].prototype["typeclass"], karten.DOOR_EXIT)
        self.assertEqual(node.first_links["s"].prototype["typeclass"], karten.PASSAGE_EXIT)
        self.assertNotEqual(node.first_links["n"].prototype.get("typeclass"), karten.DOOR_EXIT)


class TestDoors(NeutralTexts, EvenniaCommandTest):
    """Türen im Spiel: öffnen, schließen, abschließen."""

    def setUp(self):
        super().setUp()
        self.oben = PlaceRoom.create("Oben", xyz=(0, 1, "probe"))[0]
        self.unten = PlaceRoom.create("Unten", xyz=(0, 0, "probe"))[0]
        self.down = make_door("down", self.oben, self.unten)
        self.up = make_door("up", self.unten, self.oben)
        self.char1.location = self.oben
        self.char2.location = self.unten
        self.obj1.location = self.oben

    def give_key(self, fits="kellertuer"):
        """Gibt Char1 einen Schlüssel, der zu dieser Tür passt."""
        key = create.create_object(
            "typeclasses.objects.Object", key="Schlüssel", location=self.char1
        )
        key.tags.add(fits, category="schluessel")
        return key

    def test_a_door_starts_as_the_file_says_and_has_its_word(self):
        self.assertIsInstance(self.down, DoorExit)
        self.assertTrue(self.down.is_closed())
        self.assertFalse(self.down.is_locked())
        self.assertIn("tür", self.down.aliases.all())
        self.assertIn("runter", self.down.aliases.all())
        self.assertEqual(self.down.partner(), self.up)
        self.assertEqual(self.down.get_display_name(self.char1), "Unten (geschlossene Tür)")
        # das Contrib german liest `gender` als Grammatik des Namens; die Tür
        # darf es nicht mit einer Methode überdecken
        self.assertEqual(self.char1.search("Holztür", quiet=True), [])

    def test_a_closed_door_stops_everyone(self):
        self.down.at_traverse(self.char1, self.unten)
        self.assertEqual(self.char1.location, self.oben)
        rat = spawn("RATTE")[0]
        rat.location = self.oben
        self.down.at_traverse(rat, self.unten)
        self.assertEqual(rat.location, self.oben)

    def test_open_and_close(self):
        self.call(CmdOeffne(), "", "Was willst du öffnen?")
        self.call(CmdOeffne(), "Obj", "Das lässt sich nicht öffnen.")
        self.call(CmdOeffne(), "tür", "Du öffnest die Tür.")
        self.assertFalse(self.down.is_closed())
        self.assertFalse(self.up.is_closed())
        self.assertEqual(self.down.get_display_name(self.char1), "Unten (Tür)")
        self.call(CmdOeffne(), "tür", "Die Tür ist schon offen.")
        self.down.at_traverse(self.char1, self.unten)
        self.assertEqual(self.char1.location, self.unten)
        self.call(CmdSchliesse(), "hoch", "Du schließt die Tür.")
        self.assertTrue(self.down.is_closed())
        self.call(CmdSchliesse(), "tür", "Die Tür ist schon zu.")

    def test_the_other_side_hears_it(self):
        with patch.object(self.unten, "msg_contents") as heard:
            self.call(CmdOeffne(), "tür", "Du öffnest die Tür.")
        self.assertIn("Die Tür öffnet sich.", heard.call_args[0][0])

    def test_any_word_and_gender(self):
        gate = make_door("east", self.oben, self.unten, door_noun="Gitter", door_gender="n")
        self.assertIn("gitter", gate.aliases.all())
        self.assertNotIn("tür", gate.aliases.all())
        self.assertEqual(gate.get_display_name(self.char1), "Osten (geschlossenes Gitter)")
        self.call(CmdOeffne(), "gitter", "Du öffnest das Gitter.")
        self.call(CmdOeffne(), "gitter", "Das Gitter ist schon offen.")
        hatch = make_door("west", self.oben, self.unten, door_noun="Riegel", door_gender="m")
        self.assertEqual(hatch.get_display_name(self.char1), "Westen (geschlossener Riegel)")
        self.call(CmdOeffne(), "riegel", "Du öffnest den Riegel.")
        # ein anderes Wort beim nächsten spawn: das alte Stichwort verschwindet
        batch_update_objects_with_prototype(
            {
                "prototype_key": "probe_tuer_east",
                "typeclass": karten.DOOR_EXIT,
                "door_noun": "Luke",
            },
            objects=[gate],
        )
        self.assertIn("luke", gate.aliases.all())
        self.assertNotIn("gitter", gate.aliases.all())

    def test_lock_and_unlock(self):
        self.call(CmdSchliesse(), "tür ab", "Dafür brauchst du den passenden Schlüssel.")
        self.give_key(fits="anders")
        self.call(CmdSchliesse(), "tür ab", "Dafür brauchst du den passenden Schlüssel.")
        self.give_key()
        self.call(CmdSchliesse(), "tür ab", "Du schließt die Tür ab.")
        self.assertTrue(self.down.is_locked())
        self.assertTrue(self.up.is_locked())
        self.call(CmdSchliesse(), "tür ab", "Die Tür ist schon abgeschlossen.")
        self.call(CmdOeffne(), "tür", "Die Tür ist abgeschlossen.")
        self.call(CmdSchliesse(), "tür auf", "Du schließt die Tür auf.")
        self.call(CmdSchliesse(), "tür auf", "Die Tür ist nicht abgeschlossen.")
        self.call(CmdOeffne(), "tür", "Du öffnest die Tür.")
        self.call(CmdSchliesse(), "tür ab", "Erst musst du die Tür schließen.")

    def test_a_key_from_the_prototype_works_only_once(self):
        from world.prototypes import _schluessel

        key = spawn(_schluessel("kellertuer"))[0]
        key.location = self.char1
        self.call(CmdSchliesse(), "tür ab", "Du schließt die Tür ab.|Der Schlüssel ist verbraucht.")
        self.assertIsNone(key.pk)
        self.call(CmdSchliesse(), "tür auf", "Dafür brauchst du den passenden Schlüssel.")

    def test_a_lasting_key_is_used_first(self):
        from world.prototypes import _schluessel

        once = spawn(_schluessel("kellertuer"))[0]
        once.location = self.char1
        lasting = spawn(_schluessel("kellertuer", single_use=False))[0]
        lasting.location = self.char1
        self.call(CmdSchliesse(), "tür ab", "Du schließt die Tür ab.")
        self.call(CmdSchliesse(), "tür auf", "Du schließt die Tür auf.")
        self.assertIsNotNone(once.pk)
        self.assertIsNotNone(lasting.pk)

    def test_a_door_without_a_lock_and_one_locked_at_start(self):
        plain = make_door("north", self.oben, self.unten, door_key="", door_noun="Luke")
        self.call(CmdSchliesse(), "luke ab", "Die Luke hat kein Schloss.")
        self.assertFalse(plain.is_locked())
        locked = make_door(
            "south",
            self.oben,
            self.unten,
            door_noun="Gitter",
            door_gender="n",
            locked_at_start=True,
        )
        self.assertTrue(locked.is_locked())
        self.call(CmdOeffne(), "gitter", "Das Gitter ist abgeschlossen.")

    def test_a_door_has_its_description_and_state(self):
        self.assertIn("Die Tür ist geschlossen.", self.down.return_appearance(self.char1))
        described = make_door("east", self.oben, self.unten, desc="Text A.")
        appearance = described.return_appearance(self.char1)
        self.assertIn("Text A. Die Tür ist geschlossen.", appearance)


class TestPassages(NeutralTexts, EvenniaCommandTest):
    """Durchgänge: nur über ihre Eingaben, nicht über die Richtung."""

    def setUp(self):
        super().setUp()
        self.oben = PlaceRoom.create("Oben", xyz=(0, 1, "probe"))[0]
        self.unten = PlaceRoom.create("Unten", xyz=(0, 0, "probe"))[0]
        self.hole = create.create_object(
            PlaceExit, key="down", location=self.oben, destination=self.unten
        )
        batch_update_objects_with_prototype(
            {
                "prototype_key": "probe_loch",
                "typeclass": karten.PASSAGE_EXIT,
                "commands": ["klettere loch runter", "steige ins loch"],
                "mobs": False,
                "text_self": "Du kletterst hinunter.",
                "text_others": "{Wer} klettert hinunter.",
                "text_arrive": "{Wer} kommt von oben.",
            },
            objects=[self.hole],
        )
        self.char1.location = self.oben
        self.char2.location = self.unten

    def parse(self, text):
        """Was die Befehlserkennung aus einer Eingabe macht."""
        return cmdparser(text, CmdSet(), self.char1)

    def test_a_passage_is_no_ordinary_exit(self):
        self.assertIsInstance(self.hole, PassageExit)
        # nicht unter den Ausgängen, und keine Richtung führt hindurch
        self.assertNotIn("Unten", self.oben.get_display_exits(self.char1))
        self.assertEqual(len(self.hole.create_exit_cmdset(self.hole).commands), 0)

    def test_nothing_finds_it(self):
        # weder die Richtung noch ihr interner Name, auch nicht für Superuser
        for word in ("runter", "unten", "down", "d"):
            with self.subTest(word=word):
                self.assertEqual(self.char1.search(word, quiet=True), [])
        with patch.object(type(self.char1.account), "is_superuser", True):
            self.assertFalse(self.hole.access(self.char1, "search"))

    def test_its_inputs_are_recognised(self):
        for text in ("klettere loch runter", "  Klettere   LOCH runter ", "steige ins loch"):
            with self.subTest(text=text):
                matches = self.parse(text)
                self.assertEqual(len(matches), 1)
                self.assertIs(matches[0][2].passage, self.hole)
        # andere Eingaben gehen an Evennias eigene Erkennung
        self.assertEqual(self.parse("klettere loch hoch"), [])
        self.char1.location = self.unten
        self.assertEqual(self.parse("klettere loch runter"), [])

    def test_going_through(self):
        cmd = self.parse("klettere loch runter")[0][2]
        with patch.object(self.oben, "msg_contents") as left, patch.object(
            self.unten, "msg_contents"
        ) as arrived:
            self.call(cmd, "", "Du kletterst hinunter.")
        self.assertEqual(self.char1.location, self.unten)
        self.assertIn("Char klettert hinunter.", left.call_args[0][0])
        self.assertIn("Char kommt von oben.", arrived.call_args[0][0])

    def test_without_texts_it_is_an_ordinary_move(self):
        batch_update_objects_with_prototype(
            {
                "prototype_key": "probe_loch",
                "typeclass": karten.PASSAGE_EXIT,
                "text_self": "",
                "text_others": "",
                "text_arrive": "",
            },
            objects=[self.hole],
        )
        cmd = self.parse("klettere loch runter")[0][2]
        self.call(cmd, "")
        self.assertEqual(self.char1.location, self.unten)

    def test_mobs_only_if_allowed(self):
        rat = spawn("RATTE")[0]
        rat.location = self.oben
        self.hole.at_traverse(rat, self.unten)
        self.assertEqual(rat.location, self.oben)
        self.hole.db.mobs = True
        self.hole.at_traverse(rat, self.unten)
        self.assertEqual(rat.location, self.unten)


class TestSpawnChangesTheClass(EvenniaTestCase):
    """Ein vorhandener Ausgang wird beim `spawn` zur Tür, zum Durchgang, und wieder zurück."""

    def test_the_exit_swaps_its_class_at_once(self):
        oben = PlaceRoom.create("Oben", xyz=(0, 1, "probe"))[0]
        unten = PlaceRoom.create("Unten", xyz=(0, 0, "probe"))[0]
        exit_obj = create.create_object(PlaceExit, key="down", location=oben, destination=unten)

        def update(typeclass, **more):
            prototype = {"prototype_key": "probe_ausgang", "typeclass": typeclass, **more}
            batch_update_objects_with_prototype(prototype, objects=[exit_obj])

        update(karten.DOOR_EXIT, closed_at_start=False, door_noun="Tür")
        self.assertIsInstance(exit_obj, DoorExit)
        self.assertIn("tür", exit_obj.aliases.all())
        self.assertIn("runter", exit_obj.aliases.all())
        self.assertFalse(exit_obj.is_closed())
        update(karten.PASSAGE_EXIT, commands=["klettere loch runter"])
        self.assertIsInstance(exit_obj, PassageExit)
        self.assertNotIn("tür", exit_obj.aliases.all())
        update("world.wildlands.places.PlaceExit")
        self.assertNotIsInstance(exit_obj, (DoorExit, PassageExit))
        self.assertIn("runter", exit_obj.aliases.all())

    def test_a_room_takes_its_behaviour_at_once_and_gives_it_back(self):
        from world.testhilfe_raeume.probe import Probenraum

        room_obj = PlaceRoom.create("Raum", xyz=(5, 5, "probe"))[0]

        def update(typeclass):
            prototype = {"prototype_key": "probe_raum", "typeclass": typeclass, "key": "Raum"}
            batch_update_objects_with_prototype(prototype, objects=[room_obj])

        update("world.testhilfe_raeume.probe.Probenraum")
        self.assertIsInstance(room_obj, Probenraum)
        self.assertEqual(room_obj.xyz, (5, 5, "probe"))
        # at_object_creation der neuen Klasse ist gelaufen: Der Raum hat ihre Befehle
        self.assertTrue(room_obj.cmdset.has("ProbenCmdSet"))
        update("world.wildlands.places.PlaceRoom")
        self.assertNotIsInstance(room_obj, Probenraum)
        # zurück beim gewöhnlichen Raum bleibt kein Befehl hängen
        self.assertFalse(room_obj.cmdset.has("ProbenCmdSet"))


class TestClassesAreLoaded(SimpleTestCase):
    """
    Das XYZGrid erkennt vorhandene Ausgänge nur unter den Unterklassen von
    XYZExit, die Python schon geladen hat. `evennia xyzgrid spawn` läuft als
    eigener Prozess; lädt dort niemand die Klassen der Türen und Durchgänge,
    legt es neben jeder vorhandenen Tür eine zweite an.
    """

    def test_reading_a_map_file_loads_the_exit_classes(self):
        import sys

        module = karten.DOOR_EXIT.rsplit(".", 1)[0]
        loaded = sys.modules.pop(module)
        try:
            karten.build(with_links(door()), __name__)
            self.assertIn(module, sys.modules)
        finally:
            sys.modules[module] = loaded

    def test_reading_a_map_file_loads_the_room_classes(self):
        import sys

        data = project(
            {**OBEN, "rooms": [room(0, 1, typeclass="world.testhilfe_raeume.probe.Probenraum")]},
            UNTEN,
        )
        sys.modules.pop("world.testhilfe_raeume.probe", None)
        karten.build(data, __name__)
        self.assertIn("world.testhilfe_raeume.probe", sys.modules)

    def test_a_room_class_that_fails_to_load_harms_only_its_room(self):
        # ein Fehler in raeume.py darf nicht die ganze Karte unlesbar machen
        data = project({**OBEN, "rooms": [room(0, 1, typeclass="world.gibt_es_nicht.Raum")]}, UNTEN)
        with patch("world.karten.logger.log_err") as logged:
            built = karten.build(data, __name__)
        self.assertEqual(len(built), 2)
        self.assertIn("world.gibt_es_nicht", logged.call_args[0][0])
