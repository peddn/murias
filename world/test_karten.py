"""
Tests für `world/karten.py`: aus einer Kartendatei des Karteneditors wird,
was das Contrib `grid/xyzgrid` braucht.

    evennia test --settings settings.py world

"""

import copy
import json
import pickle

from django.test import SimpleTestCase

from evennia.contrib.grid.xyzgrid import xymap_legend
from evennia.contrib.grid.xyzgrid.xymap import XYMap

from . import karten


def room(x, y, **more):
    """Ein Raum, wie er in der Kartendatei steht."""
    return {"x": x, "y": y, "key": "Raum", "desc": "Text.", "details": [], **more}


def area(zcoord, rooms=(), transitions=(), links=()):
    """Eine Karte, wie sie in der Kartendatei steht."""
    return {
        "zcoord": zcoord,
        "rooms": list(rooms),
        "transitions": list(transitions),
        "links": list(links),
    }


def project(*maps):
    """Der Inhalt einer Kartendatei."""
    return {"format": karten.FORMAT, "version": karten.VERSION, "maps": list(maps)}


def stock(**more):
    """Ein Bestand, wie er in der Kartendatei steht."""
    return {"territory": "keller", "prototype": "RATTE", "count": 2, "delay": 300, **more}


def template(name, **more):
    """Eine Vorlage, wie sie in der Kartendatei steht."""
    return {"name": name, "key": "Gasse", "desc": "Eine Gasse.", "details": [], **more}


# Zwei Karten: oben zwei Räume und ein Übergang nach unten, unten ein Raum
# und der Übergang zurück.
OBEN = area(
    "oben",
    rooms=[
        room(0, 1, key="Erster"),
        room(
            1,
            1,
            key="Zweiter",
            desc="Absatz eins.\n\nAbsatz zwei.",
            details=[{"words": ["fass", "fässer"], "text": "Ein Fass."}],
        ),
    ],
    transitions=[{"x": 0, "y": 0, "symbol": "T", "target": {"zcoord": "unten", "x": 0, "y": 0}}],
    links=[{"gx": 1, "gy": 2, "symbol": "-"}, {"gx": 0, "gy": 1, "symbol": "d"}],
)
UNTEN = area(
    "unten",
    rooms=[room(0, 0, key="Tief")],
    transitions=[{"x": 0, "y": 1, "symbol": "T", "target": {"zcoord": "oben", "x": 0, "y": 1}}],
    links=[{"gx": 0, "gy": 1, "symbol": "u"}],
)


class TestCheck(SimpleTestCase):
    """Die Prüfung einer Kartendatei, ohne Datenbank."""

    def test_good_data_passes_unchanged(self):
        data = project(OBEN, UNTEN)
        before = copy.deepcopy(data)
        self.assertIs(karten.check(data), data)
        self.assertEqual(data, before)

    def test_good_data_is_accepted(self):
        # Dateien der ersten Fassung des Editors nennen je Karte eine "variable"
        old = {**copy.deepcopy(OBEN), "variable": "OBEN"}
        cases = {
            "Version 1": {**project(OBEN, UNTEN), "version": 1},
            "Version 2": {**project(OBEN, UNTEN), "version": 2},
            "Zeit bis zum Reset": project({**OBEN, "reset": 600}, {**UNTEN, "reset": 0}),
            "Bestände und feste Gegner": {
                **project(
                    {
                        **OBEN,
                        "rooms": [
                            room(0, 1, territory="keller"),
                            room(
                                1,
                                1,
                                territory="keller",
                                fixed=[{"prototype": "RIESENSPINNE", "delay": 0}],
                            ),
                        ],
                    },
                    UNTEN,
                ),
                "stocks": [stock(), stock(prototype="FLEDERMAUS", count=0)],
            },
            "Vorlagen": {
                **project(
                    {**OBEN, "rooms": [room(0, 1, key="", template="Gasse"), OBEN["rooms"][1]]},
                    UNTEN,
                ),
                "templates": [template("Gasse")],
            },
            "alte Vorsilbe für Blöcke": project(old, UNTEN),
            "Verhalten": project(
                {
                    **OBEN,
                    "rooms": [room(0, 1, typeclass="world.nereid.raeume.baumbar.Bretterraum")],
                },
                UNTEN,
            ),
            "Raummeldungen": {
                **project({**OBEN, "rooms": [room(0, 1, messages=["Es tropft."])]}, UNTEN),
                "templates": [template("Gasse", messages=["Wind."])],
            },
            "feste Dinge": project(
                {**OBEN, "rooms": [room(0, 1, items=[{"prototype": "KELLERSCHLUESSEL"}])]}, UNTEN
            ),
        }
        for name, data in cases.items():
            with self.subTest(name=name):
                self.assertIs(karten.check(data), data)

    def test_the_reset_time_of_a_map(self):
        data = project({**OBEN, "reset": 600}, {**UNTEN, "reset": 0})
        self.assertEqual(karten.resets(data), {"oben": 600, "unten": 0})
        self.assertEqual(karten.resets(project(OBEN, UNTEN)), {})

    def test_bad_data_is_refused_with_a_reason(self):
        def changed(**fields):
            return project({**copy.deepcopy(OBEN), **fields}, UNTEN)

        target = {"zcoord": "unten", "x": 0, "y": 0}
        cases = {
            "keine Kartendatei": {"format": "anders"},
            "Unbekannte Version": {**project(OBEN), "version": 9},
            "Raum (0, 1): Die Raummeldungen": changed(rooms=[room(0, 1, messages="Es tropft.")]),
            "Vorlage „Gasse“: Die Raummeldungen": {
                **project(OBEN, UNTEN),
                "templates": [template("Gasse", messages=["gut", 7])],
            },
            "Raum (0, 1): Das Verhalten": changed(rooms=[room(0, 1, typeclass="kein Pfad")]),
            "keine Karte": project(),
            "ist keine Liste": {**project(), "maps": "text"},
            "Name der Karte": changed(zcoord="Oben!"),
            "kommt doppelt vor": project(OBEN, OBEN),
            "keine Koordinate": changed(rooms=[room(20, 0)]),
            "keine Koordinate von 0 bis 38": changed(links=[{"gx": 39, "gy": 0, "symbol": "-"}]),
            "doppelt belegt": changed(rooms=[room(0, 0), room(0, 0)], transitions=[]),
            "kein Zeichen für einen Weg": changed(links=[{"gx": 1, "gy": 0, "symbol": "#"}]),
            "kein Zeichen für einen Übergang": changed(
                transitions=[{"x": 0, "y": 0, "symbol": "I", "target": target}]
            ),
            "Zeichen T kommt doppelt vor": changed(
                transitions=[
                    {"x": 0, "y": 0, "symbol": "T", "target": target},
                    {"x": 3, "y": 0, "symbol": "T", "target": target},
                ]
            ),
            "Das Ziel fehlt": changed(
                transitions=[{"x": 0, "y": 0, "symbol": "T", "target": None}]
            ),
            "steht kein Raum": changed(
                transitions=[
                    {"x": 0, "y": 0, "symbol": "T", "target": {"zcoord": "unten", "x": 5, "y": 5}}
                ]
            ),
            "muss ein Text sein": changed(rooms=[room(0, 1, key=7)]),
            "Einzelheit": changed(rooms=[room(0, 1, details=[{"words": "fass", "text": "x"}])]),
            "Vorlage „gasse“ gibt es nicht": changed(rooms=[room(0, 1, template="gasse")]),
            "Revier": changed(rooms=[room(0, 1, territory="Keller!")]),
            "fester Gegner": changed(rooms=[room(0, 1, fixed=[{"prototype": "", "delay": 1}])]),
            "Wartezeit": changed(rooms=[room(0, 1, fixed=[{"prototype": "RATTE", "delay": -1}])]),
            "Raum (0, 1): Ein festes Ding braucht einen Prototyp": changed(
                rooms=[room(0, 1, items=[{"prototype": ""}])]
            ),
            "Karte „oben“: Die Zeit bis zum Reset": changed(reset="30"),
            "Bestand": {**project(OBEN, UNTEN), "stocks": [stock(count="2")]},
            "Bestand „keller/RATTE“ kommt doppelt vor": {
                **project(OBEN, UNTEN),
                "stocks": [stock(), stock(count=5)],
            },
            "Vorlage braucht einen Namen": {**project(OBEN, UNTEN), "templates": [template("")]},
            "Vorlage „Gasse“ kommt doppelt vor": {
                **project(OBEN, UNTEN),
                "templates": [template("Gasse"), template("Gasse")],
            },
            "Vorlage „Gasse“: Die Beschreibung muss ein Text sein": {
                **project(OBEN, UNTEN),
                "templates": [template("Gasse", desc=None)],
            },
        }
        for message, data in cases.items():
            with self.subTest(message=message):
                with self.assertRaisesMessage(karten.MapError, message):
                    karten.check(data)


class TestRules(SimpleTestCase):
    """Die Regeln für den Verwalter der Bestände, aus der Kartendatei."""

    def test_rules(self):
        data = {
            **project(
                area(
                    "oben",
                    rooms=[
                        room(0, 0, territory="keller"),
                        room(
                            1,
                            0,
                            territory="keller",
                            fixed=[{"prototype": "RIESENSPINNE", "delay": 600}],
                        ),
                        room(2, 0),
                    ],
                ),
                area(
                    "unten",
                    rooms=[
                        room(0, 0, territory="keller"),
                        room(
                            1,
                            0,
                            fixed=[
                                {"prototype": "ORK", "delay": 0},
                                {"prototype": "ORK", "delay": 0},
                            ],
                        ),
                    ],
                ),
            ),
            "stocks": [stock(), stock(territory="leer", prototype="ORK", count=1)],
        }
        rules = karten.rules(data, "welt.karte")
        self.assertEqual(
            rules,
            [
                {
                    "key": "welt.karte:keller/RATTE",
                    "prototype": "RATTE",
                    "count": 2,
                    "delay": 300,
                    "territory": "keller",
                    "rooms": [],
                    "fixed": False,
                },
                # ein Revier ohne Räume: die Regel gilt, es kann nur keiner entstehen
                {
                    "key": "welt.karte:leer/ORK",
                    "prototype": "ORK",
                    "count": 1,
                    "delay": 300,
                    "territory": "leer",
                    "rooms": [],
                    "fixed": False,
                },
                {
                    "key": "welt.karte:oben(1,0)#0/RIESENSPINNE",
                    "prototype": "RIESENSPINNE",
                    "count": 1,
                    "delay": 600,
                    "territory": None,
                    "rooms": [(1, 0, "oben")],
                    "fixed": True,
                },
                {
                    "key": "welt.karte:unten(1,0)#0/ORK",
                    "prototype": "ORK",
                    "count": 1,
                    "delay": 0,
                    "territory": None,
                    "rooms": [(1, 0, "unten")],
                    "fixed": True,
                },
                {
                    "key": "welt.karte:unten(1,0)#1/ORK",
                    "prototype": "ORK",
                    "count": 1,
                    "delay": 0,
                    "territory": None,
                    "rooms": [(1, 0, "unten")],
                    "fixed": True,
                },
            ],
        )
        # ohne Bestände keine Regeln, auch bei Dateien der Version 1
        self.assertEqual(karten.rules({**project(OBEN, UNTEN), "version": 1}, "x"), [])

    def test_rooms_in_the_game_carry_their_territory(self):
        # das Revier wird ein Attribut, aus dem der Raum seine Marke macht
        # (PlaceRoom.at_object_post_spawn); ohne Revier ist es leer, damit
        # beim Aktualisieren auch eine alte Marke verschwindet. Feste Gegner
        # liest der Verwalter aus der Datei.
        entry = area(
            "oben",
            rooms=[
                room(0, 0, territory="keller", fixed=[{"prototype": "ORK", "delay": 1}]),
                room(1, 0),
            ],
        )
        self.assertEqual(
            karten.prototypes(entry),
            {
                (0, 0): {
                    "key": "Raum",
                    "desc": "Text.",
                    "territory": "keller",
                    "fixed_items": [],
                    "room_messages": [],
                },
                (1, 0): {
                    "key": "Raum",
                    "desc": "Text.",
                    "territory": "",
                    "fixed_items": [],
                    "room_messages": [],
                },
            },
        )


class TestBuild(SimpleTestCase):
    """Zeichnung, Räume und Übergänge, ohne Datenbank."""

    def test_map_text(self):
        self.assertEqual(
            karten.map_text(OBEN),
            "\n".join(["", " + 0 1", "", " 1 #-#", "   d", " 0 T", "", " + 0 1", ""]),
        )
        self.assertEqual(karten.map_text(area("leer")), "\n + 0\n\n 0\n\n + 0\n")

    def test_map_text_with_two_digit_coordinates(self):
        wide = area(
            "weit", rooms=[room(0, 0), room(12, 11)], links=[{"gx": 1, "gy": 1, "symbol": "\\"}]
        )
        lines = karten.map_text(wide).split("\n")
        self.assertEqual(lines[1], " + 0 1 2 3 4 5 6 7 8 9 0 1 2")
        self.assertEqual(lines[3], "11" + " " * 25 + "#")
        self.assertEqual(lines[-5:-1], ["    \\", " 0 #", "", lines[1]])
        # zwischen zwei Raumzeilen steht immer genau eine Zeile für Wege
        self.assertEqual(len(lines), 29)

    def test_prototypes(self):
        self.assertEqual(
            karten.prototypes(OBEN),
            {
                (0, 1): {
                    "key": "Erster",
                    "desc": "Text.",
                    "territory": "",
                    "fixed_items": [],
                    "room_messages": [],
                },
                (1, 1): {
                    "key": "Zweiter",
                    "desc": "Absatz eins.\n\nAbsatz zwei.",
                    "territory": "",
                    "fixed_items": [],
                    "room_messages": [],
                    # ein Eintrag je Wort, alle mit demselben Text
                    "attrs": [("details", {"fass": "Ein Fass.", "fässer": "Ein Fass."})],
                },
            },
        )

    def test_a_behaviour_becomes_the_typeclass_of_the_room(self):
        entry = {**OBEN, "rooms": [room(0, 1, typeclass="a.b.Raum"), room(1, 1)]}
        found = karten.prototypes(entry)
        self.assertEqual(found[(0, 1)]["typeclass"], "a.b.Raum")
        # ohne Verhalten keine Klasse: Der Raum erbt die des Eltern-Prototyps
        self.assertNotIn("typeclass", found[(1, 1)])

    def test_room_messages_come_from_the_room_or_else_its_template(self):
        gasse = template("Gasse", messages=["Wind."])
        entry = {
            **OBEN,
            "rooms": [
                room(0, 1, messages=["Es tropft."], template="Gasse"),
                room(1, 1, template="Gasse"),
                room(2, 1),
            ],
        }
        found = karten.prototypes(entry, [gasse])
        self.assertEqual(found[(0, 1)]["room_messages"], ["Es tropft."])
        self.assertEqual(found[(1, 1)]["room_messages"], ["Wind."])
        # auch ohne Meldungen steht die Liste da, damit alte verschwinden
        self.assertEqual(found[(2, 1)]["room_messages"], [])

    def test_fixed_items_become_an_attribute_of_the_room(self):
        entry = {**OBEN, "rooms": [room(0, 1, items=[{"prototype": "A"}, {"prototype": "A"}])]}
        self.assertEqual(karten.prototypes(entry)[(0, 1)]["fixed_items"], ["A", "A"])

    def test_rooms_inherit_from_their_template(self):
        gasse = template(
            "Gasse",
            details=[
                {"words": ["pflaster"], "text": "Grau."},
                {"words": ["mauer", "mauern"], "text": "Hoch."},
            ],
        )
        entry = area(
            "stadt",
            rooms=[
                # alles aus der Vorlage
                room(0, 0, key="", desc="", template="Gasse"),
                # eigener Name; die Beschreibung aus der Vorlage; eine eigene
                # Einzelheit dazu und eine, die die der Vorlage ersetzt
                room(
                    1,
                    0,
                    key="Ecke",
                    desc="  ",
                    template="Gasse",
                    details=[
                        {"words": ["laterne"], "text": "Aus."},
                        {"words": ["mauer"], "text": "Eingestürzt."},
                    ],
                ),
            ],
        )
        self.assertEqual(
            karten.prototypes(entry, [gasse]),
            {
                (0, 0): {
                    "key": "Gasse",
                    "desc": "Eine Gasse.",
                    "territory": "",
                    "fixed_items": [],
                    "room_messages": [],
                    "attrs": [
                        (
                            "details",
                            {"pflaster": "Grau.", "mauer": "Hoch.", "mauern": "Hoch."},
                        )
                    ],
                },
                (1, 0): {
                    "key": "Ecke",
                    "desc": "Eine Gasse.",
                    "territory": "",
                    "fixed_items": [],
                    "room_messages": [],
                    "attrs": [
                        (
                            "details",
                            {
                                "pflaster": "Grau.",
                                "mauer": "Eingestürzt.",
                                "mauern": "Hoch.",
                                "laterne": "Aus.",
                            },
                        )
                    ],
                },
            },
        )
        # build gibt die Vorlagen der Datei weiter
        data = {**project(entry), "templates": [gasse]}
        built = karten.build(data, __name__)
        self.assertEqual(built[0]["prototypes"][(0, 0)]["key"], "Gasse")

    def test_legend(self):
        legend = karten.legend(OBEN, __name__)
        self.assertEqual(list(legend), ["T"])
        node = legend["T"]
        self.assertTrue(issubclass(node, xymap_legend.TransitionMapNode))
        self.assertEqual((node.symbol, node.target_map_xyz), ("T", (0, 0, "unten")))
        self.assertEqual(karten.legend(area("leer"), __name__), {})

    def test_transitions_can_be_stored_in_the_database(self):
        # das XYZGrid legt die Karten in der Datenbank ab; dafür muss sich
        # eine Klasse über Modul und Namen wiederfinden lassen
        built = karten.build(project(OBEN, UNTEN), __name__)
        node = built[0]["legend"]["T"]
        self.assertEqual((node.__module__, node.__name__), (__name__, "Transition_oben_T"))
        self.assertEqual(pickle.loads(pickle.dumps(built)), built)
        # ein zweites Bauen (wie nach einem Neuladen) ergibt gleiche Karten
        self.assertEqual(
            pickle.loads(pickle.dumps(built))[0]["legend"]["T"].target_map_xyz, (0, 0, "unten")
        )

    def test_transitions_the_module_no_longer_has_can_still_be_loaded(self):
        from world.nereid import baumbar

        # ein Übergang, der aus der Datei gestrichen wurde
        gone = baumbar.Transition_baumbar_keller_Z
        self.assertTrue(issubclass(gone, xymap_legend.TransitionMapNode))
        self.assertEqual(gone.symbol, "Z")
        # die Klassen aus der Zeit, als sie von Hand im Modul standen
        for name in ("BaumbarToKeller", "KellerToBaumbar", "KellerToGaenge", "GaengeToKeller"):
            self.assertTrue(issubclass(getattr(baumbar, name), xymap_legend.TransitionMapNode))
        # wonach das XYZGrid ein Kartenmodul sonst fragt, gibt es weiter nicht
        for name in ("XYMAP_DATA", "gibt_es_nicht", "_privat", "__path__"):
            with self.subTest(name=name):
                self.assertFalse(hasattr(baumbar, name))
        with self.assertRaises(AttributeError):
            karten.missing_transition("x", "ANDERES")

    def test_maps_stored_with_the_old_classes_can_be_read(self):
        # so lagen die Karten in der Datenbank, bevor das Modul die Datei las:
        # mit einem Verweis auf world.nereid.baumbar.KellerToGaenge
        stored = (
            b"\x80\x04\x95>\x00\x00\x00\x00\x00\x00\x00}\x94\x8c\x06legend\x94}\x94\x8c\x01L\x94"
            b"\x8c\x14world.nereid.baumbar\x94\x8c\x0eKellerToGaenge\x94\x93\x94ss."
        )
        loaded = pickle.loads(stored)
        self.assertTrue(issubclass(loaded["legend"]["L"], xymap_legend.TransitionMapNode))
        # und wieder schreiben: Beim Hinzufügen der ersten Karte legt das
        # XYZGrid die übrigen, noch alten Karten unverändert wieder ab
        self.assertEqual(pickle.loads(pickle.dumps(loaded)), loaded)

    def test_build(self):
        seen = []

        def finish(prototypes):
            seen.append(prototypes)
            return {**prototypes, "fertig": True}

        options = {"map_visual_range": 1, "wildlands": {"outdoor": False}}
        built = karten.build(project(OBEN, UNTEN), __name__, finish=finish, options=options)
        self.assertEqual([entry["zcoord"] for entry in built], ["oben", "unten"])
        first = built[0]
        self.assertEqual(first["map"], karten.map_text(OBEN))
        self.assertEqual(first["prototypes"], {**karten.prototypes(OBEN), "fertig": True})
        self.assertEqual(first["legend"]["T"].target_map_xyz, (0, 0, "unten"))
        # jede Karte bekommt ihre eigene Kopie der Einstellungen
        self.assertEqual(first["options"], options)
        self.assertIsNot(first["options"]["wildlands"], built[1]["options"]["wildlands"])
        self.assertEqual(len(seen), 2)
        # ohne Zutaten: keine Einstellungen, Prototypen unverändert
        plain = karten.build(project(OBEN, UNTEN), __name__)
        self.assertEqual(plain[1]["prototypes"], karten.prototypes(UNTEN))
        self.assertNotIn("options", plain[1])
        # was die Prüfung nicht besteht, wird nicht gebaut
        with self.assertRaises(karten.MapError):
            karten.build({"format": "anders"}, __name__)

    def test_read_and_dump(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "probe.json"
            text = karten.dump(project(OBEN, UNTEN))
            path.write_text(text, encoding="utf-8")
            self.assertEqual(karten.read(path), project(OBEN, UNTEN))
            # so schreibt auch der Editor: eingerückt, Umlaute lesbar, Zeilenende
            self.assertEqual(
                text, json.dumps(project(OBEN, UNTEN), indent=2, ensure_ascii=False) + "\n"
            )
            self.assertIn("fässer", text)
            path.write_text("kein json", encoding="utf-8")
            with self.assertRaisesMessage(karten.MapError, "probe.json"):
                karten.read(path)


class TestParse(SimpleTestCase):
    """Was `build` liefert, liest das Contrib ein, ohne Datenbank."""

    def test_the_contrib_reads_the_result(self):
        links = [
            # hoch und runter zwischen zwei Räumen: oben d, dazwischen |, unten u
            {"gx": 0, "gy": 3, "symbol": "d"},
            {"gx": 0, "gy": 2, "symbol": "|"},
            {"gx": 0, "gy": 1, "symbol": "u"},
            # ein langer Weg, ein schräger, ein Einbahnweg
            {"gx": 1, "gy": 4, "symbol": "-"},
            {"gx": 2, "gy": 4, "symbol": "-"},
            {"gx": 3, "gy": 4, "symbol": "-"},
            {"gx": 3, "gy": 3, "symbol": "/"},
            {"gx": 3, "gy": 1, "symbol": "\\"},
            {"gx": 5, "gy": 0, "symbol": ">"},
        ]
        rooms = [room(0, 0), room(0, 2), room(2, 2), room(1, 1), room(2, 0), room(3, 0)]
        built = karten.build(project(area("probe", rooms=rooms, links=links)), __name__)[0]
        xymap = XYMap(built, Z="probe")
        xymap.parse()
        found = {
            (node.X, node.Y): sorted((key, (other.X, other.Y)) for key, other in node.links.items())
            for node in xymap.node_index_map.values()
        }
        self.assertEqual(
            found,
            {
                (0, 0): [("n", (0, 2))],
                (2, 0): [("e", (3, 0)), ("nw", (1, 1))],
                (3, 0): [],
                (1, 1): [("ne", (2, 2)), ("se", (2, 0))],
                (0, 2): [("e", (2, 2)), ("s", (0, 0))],
                (2, 2): [("sw", (1, 1)), ("w", (0, 2))],
            },
        )
