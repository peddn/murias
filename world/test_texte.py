"""
Tests für das Gerüst, in das der Besitzer seine Inhalte schreibt: die Texte
der Gegner (`world/gegnertexte.py`), die zufälligen Raummeldungen
(`world/ambient.py`) und die Karten der Baumbar (`world/nereid/baumbar.py`).

Geprüft wird die Form, nicht der Wortlaut: Die Texte dürfen sich jederzeit
ändern, ohne dass ein Test bricht.

    evennia test --settings settings.py world

"""

from unittest.mock import MagicMock, patch

from django.conf import settings
from django.test import SimpleTestCase

from evennia.prototypes.spawner import spawn
from evennia.utils.test_resources import EvenniaCommandTest

from typeclasses import mobs
from world.nereid import baumbar
from world.wildlands.places import area_problems

from . import ambient, prototypes, regeln
from .gegnertexte import GEGNER


class TestTexts(SimpleTestCase):
    """Die Textdatei der Gegner, ohne Datenbank."""

    def mob_classes(self):
        """Alle Gegnerklassen."""
        return [
            cls
            for cls in vars(mobs).values()
            if isinstance(cls, type) and issubclass(cls, mobs.Mob) and cls is not mobs.Mob
        ]

    def test_every_mob_has_its_texts(self):
        classes = self.mob_classes()
        self.assertEqual(len(classes), 8)
        for cls in classes:
            with self.subTest(mob=cls.__name__):
                entry = GEGNER[cls.text_key]
                self.assertIsInstance(entry["desc"], str)
                self.assertTrue(entry["desc"])
                self.assertIsInstance(entry["ambient"], list)

    def test_no_texts_without_a_mob(self):
        self.assertEqual(set(GEGNER), {cls.text_key for cls in self.mob_classes()})

    def test_sentences_use_only_known_placeholders(self):
        forms = dict.fromkeys(ambient._FORMS, "x")
        for key, entry in GEGNER.items():
            for sentence in entry["ambient"]:
                with self.subTest(mob=key, sentence=sentence):
                    sentence.format(**forms)

    def test_things_and_folks_have_a_description(self):
        for folk in regeln.FOLKS.values():
            self.assertTrue(folk.desc)
        for key in ("EDELSTEIN", "RATTENFELL", "FLEDERMAUSFLUEGEL", "CHITINPLATTE", "SPINNENSEIDE"):
            self.assertTrue(getattr(prototypes, key)["desc"], key)


class TestMaps(SimpleTestCase):
    """Die Karten der Baumbar, ohne Datenbank."""

    def rooms(self, area):
        """Die Koordinaten aller `#` einer Karte, die unterste Zeile ist y = 0."""
        lines = [line for line in area["map"].split("\n") if line.strip()]
        body = lines[1:-1]  # ohne die beiden Zeilen mit den x-Koordinaten
        columns = [index for index, char in enumerate(lines[0]) if char.isdigit()]
        found = set()
        for row, line in enumerate(reversed(body)):
            for index, char in enumerate(line):
                if char == "#":
                    self.assertEqual(row % 2, 0, "Räume stehen nur in jeder zweiten Zeile")
                    found.add((columns.index(index), row // 2))
        return found

    def test_three_levels(self):
        self.assertEqual(
            [area["zcoord"] for area in baumbar.XYMAP_DATA_LIST],
            ["baumbar", "baumbar_keller", "baumbar_gaenge"],
        )

    def test_every_room_on_a_map_has_an_entry(self):
        for area in baumbar.XYMAP_DATA_LIST:
            entries = {key for key in area["prototypes"] if len(key) == 2}
            with self.subTest(area=area["zcoord"]):
                self.assertEqual(self.rooms(area), entries)
                for key in entries:
                    self.assertTrue(area["prototypes"][key]["key"])
                    self.assertTrue(area["prototypes"][key]["desc"])

    def test_transitions_lead_to_rooms_and_back(self):
        rooms = {area["zcoord"]: self.rooms(area) for area in baumbar.XYMAP_DATA_LIST}
        targets = {}
        for area in baumbar.XYMAP_DATA_LIST:
            for symbol, node in area["legend"].items():
                x, y, zcoord = node.target_map_xyz
                with self.subTest(area=area["zcoord"], symbol=symbol):
                    self.assertEqual(node.symbol, symbol)
                    self.assertIn(symbol, area["map"])
                    self.assertIn((x, y), rooms[zcoord])
                targets.setdefault(area["zcoord"], set()).add(zcoord)
        # jeder Übergang hat sein Gegenstück
        for origin, destinations in targets.items():
            for destination in destinations:
                self.assertIn(origin, targets[destination], f"{destination} -> {origin}")

    def test_area_settings(self):
        for area in baumbar.XYMAP_DATA_LIST:
            self.assertEqual(area_problems(area["zcoord"], area["options"]["wildlands"]), [])
            self.assertFalse(area["options"]["wildlands"]["outdoor"])


class TestAmbient(EvenniaCommandTest):
    """Beschreibungen und Raummeldungen an lebenden Gegnern."""

    def mob(self, prototype_key):
        """Erzeugt einen Gegner im Raum von `char1`."""
        mob = spawn(prototype_key)[0]
        mob.location = self.room1
        return mob

    def sessions(self, *characters):
        """Ein Ersatz für die Liste der Verbindungen: Diese Figuren werden gespielt."""
        handler = MagicMock()
        handler.get_sessions.return_value = [
            MagicMock(**{"get_puppet.return_value": character}) for character in characters
        ]
        return patch("world.ambient.SESSION_HANDLER", handler)

    def test_global_script_is_configured(self):
        self.assertEqual(settings.GLOBAL_SCRIPTS["ambient"]["typeclass"], "world.ambient.Ambient")

    def test_description_comes_from_the_file(self):
        rat = self.mob("RIESENRATTE")
        self.assertIsNone(rat.db.desc)
        with patch.dict(GEGNER["Riesenratte"], {"desc": "Ein Probetext."}):
            self.assertEqual(rat.get_display_desc(self.char1), "Ein Probetext.")
            # was ein Builder diesem einen Gegner gibt, geht vor
            rat.db.desc = "Von Hand."
            self.assertEqual(rat.get_display_desc(self.char1), "Von Hand.")
        with patch.dict(GEGNER["Riesenratte"], {"desc": ""}):
            rat.db.desc = None
            self.assertEqual(rat.get_display_desc(self.char1), rat.default_description)

    def test_render(self):
        soldier = self.mob("RATTENSOLDAT")
        expected = {
            "{Wer} regt sich.": "Der Rattensoldat regt sich.",
            "Da ist {wer}.": "Da ist der Rattensoldat.",
            "Du siehst {wen}.": "Du siehst den Rattensoldaten.",
            "Du weichst {wem} aus.": "Du weichst dem Rattensoldaten aus.",
            "Die Augen {wessen} glimmen.": "Die Augen des Rattensoldaten glimmen.",
            "Ohne Platzhalter.": "Ohne Platzhalter.",
            # ein Tippfehler im Platzhalter lässt den Satz stehen, statt abzubrechen
            "{Wehr} regt sich.": "{Wehr} regt sich.",
        }
        for sentence, text in expected.items():
            self.assertEqual(ambient.render(sentence, soldier), text)
        self.assertEqual(
            ambient.render("{Wer} regt sich.", self.mob("RIESENASSEL")),
            "Die Riesenassel regt sich.",
        )

    def test_candidates(self):
        rat, silent = self.mob("RIESENRATTE"), self.mob("RATTE")
        with patch.dict(GEGNER["Riesenratte"], {"ambient": ["{Wer} A."]}), patch.dict(
            GEGNER["Ratte"], {"ambient": []}
        ):
            self.assertEqual(ambient.candidates(self.room1), [rat])
            # wer kämpft, meldet sich nicht
            rat.db.combat_target = self.char1
            self.assertEqual(ambient.candidates(self.room1), [])
        self.assertNotIn(silent, ambient.candidates(self.room1))

    def test_tick(self):
        self.mob("RIESENRATTE")
        seen = []
        self.char1.msg = lambda text=None, **kwargs: seen.append(
            str(text[0] if isinstance(text, tuple) else text)
        )
        with patch.dict(GEGNER["Riesenratte"], {"ambient": ["{Wer} A.", "{Wer} B."]}):
            with self.sessions(self.char1, self.char2):
                # zwei Figuren im selben Raum: trotzdem nur eine Meldung
                shown = ambient.tick(chance=1)
                self.assertEqual(len(shown), 1)
                self.assertIn(shown[0], ("Die Riesenratte A.", "Die Riesenratte B."))
                self.assertEqual(seen, shown)
                self.assertEqual(ambient.tick(chance=0), [])
            # niemand da: nichts
            with self.sessions():
                self.assertEqual(ambient.tick(chance=1), [])
            # ein Spieler in einem Raum ohne Gegner: nichts
            self.char2.location = self.room2
            with self.sessions(self.char2):
                self.assertEqual(ambient.tick(chance=1), [])

    def test_script(self):
        from evennia import create_script

        script = create_script(ambient.Ambient)
        self.assertEqual((script.key, script.interval), ("ambient", ambient.AMBIENT_TICK))
        with patch("world.ambient.tick") as tick:
            script.at_repeat()
            tick.assert_called_once_with()
        script.delete()
