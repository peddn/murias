"""
Tests für die Vorkommen (`typeclasses/deposits.py`, `world/vorkommen.py`)
und die Sammelbefehle `hacke`, `schürfe`, `pflücke` und `ernte`
(`commands/handwerk.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase
from evennia.utils.test_resources import EvenniaCommandTest

from commands.handwerk import CmdErnte, CmdHacke, CmdPfluecke, CmdSchuerfe
from typeclasses.deposits import Deposit

from . import regeln, vorkommen
from .testhilfe import NeutralTexts, listen, spawn_at
from .wildlands.places import PlaceRoom


class TestKinds(SimpleTestCase):
    """Die Sätze je Art, ohne Datenbank."""

    def test_group_by_kind(self):
        # je Art in der Reihenfolge des ersten Vorkommens: die erkannten
        # Namen (jeder einmal) und ob etwas nicht erkannt wurde
        entries = [
            ("kraut", True, "Dost"),
            ("erz", False, "Erzader"),
            ("kraut", False, "Sanguon"),
            ("kraut", True, "Dost"),
            ("kraut", True, "Winterreu"),
        ]
        self.assertEqual(
            vorkommen.group_by_kind(entries),
            [("kraut", ["Dost", "Winterreu"], True), ("erz", [], True)],
        )
        self.assertEqual(vorkommen.group_by_kind([]), [])

    def test_sentences(self):
        kinds = {
            "kraut": {
                "known": "Hier wachsen ein paar Büschel {liste}.",
                "unknown": "Hier wächst etwas Unkraut.",
            }
        }
        # Kenner lesen die Aufzählung, wer nichts erkennt, den nichtssagenden
        # Satz; beides darf nebeneinander stehen
        self.assertEqual(
            vorkommen.sentences([("kraut", ["Dost", "Sanguon", "Winterreu"], False)], kinds),
            ["Hier wachsen ein paar Büschel Dost, Sanguon und Winterreu."],
        )
        self.assertEqual(
            vorkommen.sentences([("kraut", [], True)], kinds), ["Hier wächst etwas Unkraut."]
        )
        self.assertEqual(
            vorkommen.sentences([("kraut", ["Dost"], True)], kinds),
            ["Hier wachsen ein paar Büschel Dost.", "Hier wächst etwas Unkraut."],
        )
        # eine Art ohne Sätze verrät nichts, sagt dem Builder aber, was fehlt
        self.assertEqual(
            vorkommen.sentences([("pilz", ["Morchel"], True)], kinds),
            ["(Art „pilz“ fehlt in world/vorkommen.py.)"],
        )

    def test_placeholder_kinds_are_complete(self):
        for kind, texts in vorkommen.ARTEN.items():
            with self.subTest(kind=kind):
                self.assertIn("{liste}", texts["known"])
                self.assertNotIn("{liste}", texts["unknown"])


class TestGatherRules(SimpleTestCase):
    """Die Sammelverben in `regeln.GATHERING`, ohne Datenbank."""

    def test_each_verb_trains_a_craft_of_its_guild(self):
        self.assertEqual(sorted(regeln.GATHERING), ["ernte", "hacke", "pflücke", "schürfe"])
        for verb, rule in regeln.GATHERING.items():
            with self.subTest(verb=verb):
                self.assertIn(rule["craft"], regeln.GUILDS[rule["guild"]]["crafts"])
        self.assertEqual(regeln.GATHERING["hacke"]["tool"], "axt")
        self.assertEqual(regeln.GATHERING["schürfe"]["tool"], "spitzhacke")
        self.assertIsNone(regeln.GATHERING["pflücke"]["tool"])
        self.assertIsNone(regeln.GATHERING["ernte"]["tool"])

    def test_crafts_of_the_guilds(self):
        self.assertEqual(regeln.crafts_of(["jäger"])[:2], ["hunting", "woodcutting"])
        self.assertEqual(regeln.crafts_of(["schmiede"])[:1], ["mining"])
        self.assertEqual(regeln.crafts_of(["alchemisten"])[:1], ["herbalism"])
        self.assertEqual(regeln.crafts_of(["köche"])[:1], ["harvesting"])
        self.assertEqual(
            {
                key: regeln.CRAFTS[key]
                for key in ("woodcutting", "mining", "herbalism", "harvesting")
            },
            {
                "woodcutting": "Holzfällen",
                "mining": "Bergbau",
                "herbalism": "Kräuterkunde",
                "harvesting": "Ernten",
            },
        )


class TestDeposits(NeutralTexts, EvenniaCommandTest):
    """Vorkommen im Raum und das Sammeln, mit Datenbank."""

    def setUp(self):
        super().setUp()
        self.place = PlaceRoom.create("Lichtung", xyz=(0, 0, "probe"))[0]
        self.char1.location = self.place
        self.char2.location = self.place

    def join(self, *guilds, who=None):
        """Setzt eine Figur in Gilden, wie `tag me = <gilde>:gilde` im Spiel."""
        for guild in guilds:
            (who or self.char1).tags.add(guild, category="gilde")

    def deposit(self, prototype_key):
        """Ein Vorkommen in der Lichtung."""
        return spawn_at(prototype_key, self.place)

    def names(self):
        """Was `char1` bei sich trägt, mit Artikel, sortiert."""
        return sorted(
            obj.get_numbered_name(1, self.char1, return_string=True) for obj in self.char1.contents
        )

    # Sehen

    def test_only_its_guilds_see_and_find_it(self):
        herb = self.deposit("KRAEUTERVORKOMMEN")
        self.assertIsInstance(herb, Deposit)
        self.assertEqual(herb.db.guilds, ["alchemisten"])
        self.assertFalse(herb.access(self.char1, "view"))
        self.assertFalse(self.char1.search("Kräutervorkommen", quiet=True))
        self.join("alchemisten")
        self.assertTrue(herb.access(self.char1, "view"))
        self.assertEqual(self.char1.search("Kräutervorkommen", quiet=True), [herb])
        # mitnehmen kann es niemand
        self.assertFalse(herb.access(self.char1, "get"))

    @patch.dict(
        vorkommen.ARTEN,
        {
            "kraut": {"known": "Hier wachsen {liste}.", "unknown": "Hier wächst Unkraut."},
            "erz": {"known": "Hier glänzt {liste}.", "unknown": "Die Wand ist rau."},
        },
    )
    def test_the_room_shows_one_sentence_per_kind(self):
        self.deposit("KRAEUTERVORKOMMEN")
        self.deposit("ERZVORKOMMEN")
        spawn_at("DOLCH", self.place)
        known = "Hier wachsen Kräutervorkommen."
        unknown_herb = "Hier wächst Unkraut."
        unknown_ore = "Die Wand ist rau."
        # wer nichts erkennt, liest die nichtssagenden Sätze; die Vorkommen
        # stehen nicht unter "Du siehst"
        text = self.place.get_display_things(self.char1)
        self.assertIn(unknown_herb, text)
        self.assertIn(unknown_ore, text)
        self.assertNotIn("Kräutervorkommen", text)
        self.assertIn("Dolch", text)
        # wer in der Gilde ist, erkennt die Kräuter
        self.join("alchemisten")
        text = self.place.get_display_things(self.char1)
        self.assertIn(known, text)
        self.assertNotIn(unknown_herb, text)
        self.assertIn(unknown_ore, text)

    # Sammeln

    def test_only_members_have_the_command(self):
        for cmd, guild in (
            (CmdHacke, "jäger"),
            (CmdSchuerfe, "schmiede"),
            (CmdPfluecke, "alchemisten"),
            (CmdErnte, "köche"),
        ):
            with self.subTest(command=cmd.key):
                self.assertFalse(cmd().access(self.char1, "cmd"))
                self.join(guild)
                self.assertTrue(cmd().access(self.char1, "cmd"))

    def test_what_cannot_be_gathered(self):
        self.join("alchemisten")
        self.call(CmdPfluecke(), "", "Was willst du pflücken?")
        self.call(CmdPfluecke(), "Char2", "Char2 kannst du nicht pflücken.")
        self.call(CmdPfluecke(), "Gemüsevorkommen", "Kann 'Gemüsevorkommen' nicht finden.")

    def test_gather_succeeds_trains_and_the_deposit_is_gone(self):
        self.join("alchemisten")
        herb = self.deposit("KRAEUTERVORKOMMEN")
        seen = listen(self.char2)
        with patch("typeclasses.characters.roll", return_value=5):
            self.call(
                CmdPfluecke(),
                "Kräutervorkommen",
                "Du pflückst und gewinnst ein minderwertiges Kraut.|Kräuterkunde steigt auf 1 %.",
            )
        self.assertFalse(herb.pk)
        self.assertEqual(self.names(), ["ein minderwertiges Kraut"])
        kraut = self.char1.contents[0]
        self.assertTrue(kraut.tags.has("kraut", category="crafting_material"))
        self.assertEqual(self.char1.craft_state("herbalism"), (1, 0))
        self.assertIn("Char macht sich hier zu schaffen.", "".join(seen))

    def test_of_several_alike_the_first_is_taken(self):
        # zwei gleiche Vorkommen im Raum: keine Rückfrage nach einer Nummer
        self.join("köche")
        self.char1.db.crafts = {"harvesting": (50, 0)}
        self.deposit("GEMUESEVORKOMMEN")
        self.deposit("GEMUESEVORKOMMEN")
        with patch("typeclasses.characters.roll", return_value=40):
            self.call(CmdErnte(), "Gemüsevorkommen", "Du erntest und gewinnst ein Gemüse.")
            self.call(CmdErnte(), "Gemüsevorkommen", "Du erntest und gewinnst ein Gemüse.")
        self.assertEqual(self.names(), ["ein Gemüse", "ein Gemüse"])

    def test_quality_follows_the_outcome(self):
        self.join("köche")
        self.char1.db.crafts = {"harvesting": (50, 0)}
        self.deposit("GEMUESEVORKOMMEN")
        with patch("typeclasses.characters.roll", return_value=40):
            self.call(CmdErnte(), "Gemüsevorkommen", "Du erntest und gewinnst ein Gemüse.")
        self.deposit("GEMUESEVORKOMMEN")
        with patch("typeclasses.characters.roll", return_value=44):
            self.call(
                CmdErnte(), "Gemüsevorkommen", "Du erntest und gewinnst ein erstklassiges Gemüse."
            )
        self.deposit("GEMUESEVORKOMMEN")
        with patch("typeclasses.characters.roll", return_value=99):
            self.call(
                CmdErnte(), "Gemüsevorkommen", "Es misslingt dir; es bleibt nichts Brauchbares."
            )
        self.assertEqual(self.names(), ["ein Gemüse", "ein erstklassiges Gemüse"])
        self.assertFalse([obj for obj in self.place.contents if isinstance(obj, Deposit)])

    def test_tools(self):
        self.join("jäger", "schmiede")
        self.deposit("HOLZVORKOMMEN")
        self.deposit("ERZVORKOMMEN")
        self.call(CmdHacke(), "Holzvorkommen", "Dafür brauchst du eine Axt.")
        self.call(CmdSchuerfe(), "Erzvorkommen", "Dafür brauchst du eine Spitzhacke.")
        spawn_at("AXT", self.char1)
        spawn_at("SPITZHACKE", self.char1)
        with patch("typeclasses.characters.roll", return_value=50):
            self.call(CmdHacke(), "Holzvorkommen", "Du hackst und gewinnst")
            self.call(CmdSchuerfe(), "Erzvorkommen", "Du schürfst und gewinnst")
        # bei 0 % misslingt jeder Wurf: minderwertig, aber gelernt
        self.assertEqual(
            self.names(),
            [
                "ein minderwertiges Eisenerz",
                "ein minderwertiges Holz",
                "eine Axt",
                "eine Spitzhacke",
            ],
        )
        self.assertEqual(self.char1.craft_state("woodcutting"), (1, 0))
        self.assertEqual(self.char1.craft_state("mining"), (1, 0))

    def test_a_battleaxe_counts_as_an_axe(self):
        # wie der Dolch als Jagdmesser (Entscheidung des Besitzers, 12.12.2026)
        self.join("jäger")
        self.deposit("HOLZVORKOMMEN")
        spawn_at("STREITAXT", self.char1)
        with patch("typeclasses.characters.roll", return_value=50):
            self.call(CmdHacke(), "Holzvorkommen", "Du hackst und gewinnst")

    def test_the_verb_decides_what_is_trained(self):
        # Ein Kraut für Köche und Alchemisten; wer in beiden ist und `ernte`
        # sagt, trainiert Ernten, nicht Kräuterkunde
        self.join("köche", "alchemisten")
        herb = self.deposit("KRAEUTERVORKOMMEN")
        herb.db.guilds = ["alchemisten", "köche"]
        with patch("typeclasses.characters.roll", return_value=50):
            self.call(CmdErnte(), "Kräutervorkommen", "Du erntest und gewinnst")
        self.assertEqual(self.char1.craft_state("harvesting"), (1, 0))
        self.assertEqual(self.char1.craft_state("herbalism"), (0, 0))

    def test_not_while_fighting(self):
        self.join("alchemisten")
        self.deposit("KRAEUTERVORKOMMEN")
        rat = spawn_at("RATTE", self.place)
        rat.db.combat_target = self.char1
        self.call(
            CmdPfluecke(), "Kräutervorkommen", "Mitten im Kampf hast du dafür keine Hand frei."
        )

    def test_a_gathered_deposit_grows_back_through_the_stocks(self):
        self.join("alchemisten")
        herb = self.deposit("KRAEUTERVORKOMMEN")
        herb.tags.add("probe:wald/kraeutervorkommen", category="bestand")
        noted = []
        with patch("world.bestaende.note_death", side_effect=lambda obj: noted.append(obj.key)):
            with patch("typeclasses.characters.roll", return_value=50):
                self.call(CmdPfluecke(), "Kräutervorkommen", "Du pflückst")
        # gemeldet, bevor es verschwindet; der Verwalter setzt nach der
        # Wartezeit ein neues in einen Raum des Reviers
        self.assertEqual(noted, ["Kräutervorkommen"])
