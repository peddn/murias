"""
Tests für das Leben in der Wildnis: Bestände auf Feldern der Karte
(`world/bestaende.py`, `world/nereid/bestaende.py`), freie Vorkommen und
der Befehl `sammle` (`commands/handwerk.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase
from evennia.contrib.grid import wilderness
from evennia.utils import create
from evennia.utils.search import search_tag
from evennia.utils.test_resources import EvenniaCommandTest
from evennia.utils.utils import class_from_module

from commands.handwerk import CmdSammle
from commands.versorgung import CmdIss, CmdTrink
from typeclasses.deposits import Deposit

from . import bestaende, prototypes, vorkommen
from .nereid import bestaende as nereid_bestaende
from .testhilfe import NeutralTexts, spawn_at
from .wildlands.rooms import WildlandsMapProvider
from .wildlands.world import get_world

WORLD_PATH = "world.nereid"


class TestWildRules(SimpleTestCase):
    """Regeln und Felder, ohne Datenbank."""

    def test_wild_stock(self):
        self.assertEqual(
            bestaende.wild_stock("beeren", "BEERENBUSCH", "nereid", 30, 600, biome="grass"),
            {
                "key": "wild_nereid_beeren",
                "prototype": "BEERENBUSCH",
                "count": 30,
                "delay": 600,
                "territory": None,
                "rooms": [],
                "fixed": False,
                "wild": {"name": "nereid", "biome": "grass", "region": None},
            },
        )

    def test_wild_fields_follow_biome_and_region(self):
        world = get_world(WORLD_PATH)
        grass = bestaende.wild_fields(world, biome="grass")
        forest = bestaende.wild_fields(world, biome="forest")
        self.assertTrue(grass and forest)
        self.assertFalse(set(grass) & set(forest))
        for field in grass:
            self.assertEqual(world.get_biome(field).key, "grass")
        dark = bestaende.wild_fields(world, region="duesterwald")
        self.assertTrue(dark)
        for field in dark:
            self.assertEqual(world.get_region(field).key, "duesterwald")
        # beides zusammen: nur der Wald in der Region
        both = bestaende.wild_fields(world, biome="forest", region="duesterwald")
        self.assertEqual(set(both), set(forest) & set(dark))
        # nie auf Mauern, Toren oder Feldern, die es nicht gibt
        for field in bestaende.wild_fields(world):
            self.assertTrue(world.is_valid(field))
            self.assertFalse(world.get_biome(field).is_portal)
        self.assertEqual(bestaende.wild_fields(world, biome="gibt_es_nicht"), [])

    def test_water_is_in_reach_at_a_lake(self):
        world = get_world(WORLD_PATH)
        lake = next(
            field
            for field in world.maps.iter_coordinates()
            if world.get_biome(field) and world.get_biome(field).key == "lake"
        )
        self.assertTrue(world.get_biome(lake).drinkable)
        self.assertTrue(world.has_water(lake))
        # auf allen acht Nachbarfeldern eines Seefelds, auch schräg daneben
        x, y = lake
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                self.assertTrue(world.has_water((x + dx, y + dy)))
        dry = [
            field
            for field in bestaende.wild_fields(world, biome="forest")
            if not world.has_water(field)
        ]
        self.assertTrue(dry)
        # nur der See ist trinkbar
        self.assertEqual([b.key for b in world.biomes.values() if b.drinkable], ["lake"])

    def test_the_stocks_of_nereid(self):
        world = get_world(WORLD_PATH)
        # ohne die Gildenmeister an ihren festen Feldern (world/test_gilden.py)
        stocks = [rule for rule in nereid_bestaende.RULES if not rule["wild"].get("field")]
        keys = [rule["key"] for rule in stocks]
        self.assertEqual(
            keys,
            [
                "wild_nereid_beeren",
                "wild_nereid_pilze",
                "wild_nereid_kobolde",
                "wild_nereid_holz",
                "wild_nereid_erz",
                "wild_nereid_kraeuter",
                "wild_nereid_gemuese",
                "wild_nereid_hasen",
                "wild_nereid_wildschweine",
            ],
        )
        for rule in stocks:
            fields = bestaende.wild_fields(
                world, **{key: value for key, value in rule["wild"].items() if key != "name"}
            )
            self.assertGreater(len(fields), rule["count"], rule["key"])
        for rule in nereid_bestaende.RULES[:2]:
            with self.subTest(rule=rule["key"]):
                prototype = getattr(prototypes, rule["prototype"])
                # freie Vorkommen: keine Gilde, ein essbarer Ertrag, eine Art mit Sätzen
                self.assertEqual(prototype["guilds"], [])
                self.assertIn(prototype["kind"], vorkommen.ARTEN)
                self.assertGreater(getattr(prototypes, prototype["yields"])["nutrition"], 0)

    def test_the_deposits_of_the_guilds_and_the_animals(self):
        rules = {rule["key"]: rule for rule in nereid_bestaende.RULES}
        expected = {
            # Kennung: Prototyp, Biom, Sollzahl, Wartezeit
            "holz": ("HOLZVORKOMMEN", "forest", 12, 600),
            "erz": ("ERZVORKOMMEN", "rock", 10, 600),
            "kraeuter": ("KRAEUTERVORKOMMEN", "swamp", 6, 600),
            "gemuese": ("GEMUESEVORKOMMEN", "grass", 20, 600),
            "hasen": ("HASE", "grass", 20, 300),
            "wildschweine": ("WILDSCHWEIN", "forest", 6, 600),
        }
        for key, values in expected.items():
            rule = rules[f"wild_nereid_{key}"]
            self.assertEqual(
                (rule["prototype"], rule["wild"]["biome"], rule["count"], rule["delay"]),
                values,
                key,
            )
            self.assertFalse(rule["fixed"])
        # die Vorkommen gehören je einer Gilde, ihr Ertrag ist ein Rohstoff
        for key in ("holz", "erz", "kraeuter", "gemuese"):
            prototype = getattr(prototypes, rules[f"wild_nereid_{key}"]["prototype"])
            self.assertEqual(len(prototype["guilds"]), 1, key)
            self.assertIn(prototype["kind"], vorkommen.ARTEN)
        # Tiere tragen kein Lapis, lassen sich aber verwerten
        for key in ("hasen", "wildschweine"):
            prototype = getattr(prototypes, rules[f"wild_nereid_{key}"]["prototype"])
            cls = class_from_module(prototype["typeclass"])
            self.assertEqual((cls.kind, cls.loot, cls.gear), ("tier", (), ()), key)
            self.assertTrue(cls.harvest, key)

    def test_the_weak_kobold_can_be_beaten_with_fists(self):
        from typeclasses.mobs import Kobold

        from . import regeln

        # er lebt im Wald und trägt als Einziger dort etwas Geld
        rule = nereid_bestaende.RULES[2]
        self.assertEqual((rule["prototype"], rule["wild"]["biome"]), ("KOBOLD", "forest"))
        self.assertEqual(prototypes.KOBOLD["typeclass"], "typeclasses.mobs.Kobold")
        self.assertEqual(Kobold.loot, (("LAPIS", 100, (3, 8)),))
        self.assertFalse(Kobold.aggressive)
        # vier Trefferpunkte: zwei Treffer mit der Faust (1W4) reichen im Schnitt
        hp = regeln.hit_points(Kobold.stats["con"], Kobold.stats["siz"])
        self.assertEqual(hp, 4)
        count, sides, _plus = regeln.parse_dice(regeln.UNARMED_DAMAGE)
        self.assertGreaterEqual(count * sides, hp)
        # er trifft selten und schwach
        self.assertLessEqual(Kobold.skill_values["close"], 20)
        self.assertEqual(Kobold.natural_weapon[1], "1W2")

    def test_the_manager_reads_the_stocks_of_the_wilderness(self):
        with patch("world.bestaende.map_modules", return_value=[]):
            rules = bestaende.collect_rules()
        self.assertEqual(rules, nereid_bestaende.RULES)


class TestWildStocks(NeutralTexts, EvenniaCommandTest):
    """Bestände, freie Vorkommen und `sammle` in der Wildnis, mit Datenbank."""

    def setUp(self):
        super().setUp()
        wilderness.create_wilderness(name="nereid", mapprovider=WildlandsMapProvider(WORLD_PATH))
        self.world = get_world(WORLD_PATH)
        # der Verwalter sieht gleich beim Anlegen einmal nach; hier soll er
        # dabei die Bestände von Nereid nicht setzen
        with patch("world.bestaende.collect_rules", return_value=[]):
            self.manager = create.create_script(bestaende.Bestaende, key="bestaende_probe")
        self.grass = bestaende.wild_fields(self.world, biome="grass")[0]

    def field_of(self, obj):
        """Das Feld der Wildnis, auf dem etwas steht."""
        script = wilderness.WildernessScript.objects.get(db_key="nereid")
        return tuple(script.itemcoordinates[obj])

    def enter(self, coordinates, who=None):
        """Stellt eine Figur auf ein Feld der Wildnis."""
        wilderness.enter_wilderness(who or self.char1, coordinates=coordinates, name="nereid")

    def bush(self):
        """Ein Beerenbusch auf dem Feld von `char1`."""
        self.enter(self.grass)
        bush = spawn_at("BEERENBUSCH", None)
        wilderness.enter_wilderness(bush, coordinates=self.grass, name="nereid")
        return bush

    def test_the_manager_fills_the_wilderness(self):
        rule = bestaende.wild_stock("probe", "BEERENBUSCH", "nereid", 5, 600, biome="grass")
        placed = bestaende.tick(self.manager, now=100, rules=[rule])
        self.assertEqual(placed, [rule["key"]] * 5)
        bushes = search_tag(rule["key"], category=bestaende.TAG_CATEGORY)
        self.assertEqual(len(bushes), 5)
        for bush in bushes:
            self.assertIsInstance(bush, Deposit)
            self.assertEqual(self.world.get_biome(self.field_of(bush)).key, "grass")
        # die Sollzahl ist erreicht
        self.assertEqual(bestaende.tick(self.manager, now=200, rules=[rule]), [])

    def test_nothing_grows_where_a_player_stands(self):
        rule = bestaende.wild_stock("probe", "BEERENBUSCH", "nereid", 1, 600, biome="grass")
        here, there = bestaende.wild_fields(self.world, biome="grass")[:2]
        self.enter(here)
        with patch("world.bestaende.wild_fields", return_value=[here, there]):
            with patch.object(type(self.char1), "has_account", True):
                for _ in range(5):
                    bush = bestaende.place_wild(rule)
                    self.assertEqual(self.field_of(bush), there)
                    bush.delete()
                # steht überall jemand, wächst nichts
                with patch("world.bestaende.wild_fields", return_value=[here]):
                    self.assertIsNone(bestaende.place_wild(rule))

    def test_a_field_that_cannot_be_entered_leaves_nothing_behind(self):
        rule = bestaende.wild_stock("probe", "BEERENBUSCH", "nereid", 1, 600)
        before = Deposit.objects.count()
        with patch("world.bestaende.wild_fields", return_value=[(-5, -5)]):
            self.assertIsNone(bestaende.place_wild(rule))
        self.assertEqual(Deposit.objects.count(), before)

    def test_without_the_wilderness_nothing_is_placed(self):
        rule = bestaende.wild_stock("beeren", "BEERENBUSCH", "gibt_es_nicht", 1, 600)
        self.assertIsNone(bestaende.place_wild(rule))

    def test_the_field_shows_what_grows_there(self):
        self.bush()
        text = self.char1.location.return_appearance(self.char1)
        self.assertIn("Hier wachsen Beeren: Beerenbusch.", text)
        # das Vorkommen steht nicht noch einmal unter "Du siehst"
        self.assertNotIn("Du siehst", text)
        self.assertNotIn("You see", text)

    def test_sammle(self):
        bush = self.bush()
        self.manager.key = bestaende.MANAGER
        self.call(CmdSammle(), "", "Was willst du sammeln?")
        self.call(CmdSammle(), "beeren", "Du sammelst und erhältst drei Beeren.")
        self.assertFalse(bush.pk)
        self.assertEqual([obj.key for obj in self.char1.contents], ["Beere"] * 3)
        self.call(CmdSammle(), "beeren", "Kann 'beeren' nicht finden.")
        # essbar, ohne Gilde
        self.char1.need("food").current = 10
        self.call(CmdIss(), "beere", "Du isst die Beere.")
        self.assertEqual(len(self.char1.contents), 2)

    def test_sammle_regrows_through_the_manager(self):
        rule = bestaende.wild_stock("probe", "BEERENBUSCH", "nereid", 1, 600, biome="grass")
        self.enter(self.grass)
        with patch("world.bestaende.wild_fields", return_value=[self.grass]):
            bestaende.tick(self.manager, now=100, rules=[rule])
        with patch("world.bestaende.get_manager", return_value=self.manager):
            with patch("world.bestaende.collect_rules", return_value=[rule]):
                with patch("world.bestaende.time.time", return_value=100):
                    self.call(CmdSammle(), "beerenbusch", "Du sammelst und erhältst drei Beeren.")
        self.assertEqual(self.manager.db.waiting, {rule["key"]: [700]})
        # vor der Wartezeit wächst nichts nach, danach schon
        self.assertEqual(bestaende.tick(self.manager, now=600, rules=[rule]), [])
        self.assertEqual(bestaende.tick(self.manager, now=700, rules=[rule]), [rule["key"]])

    def test_mushrooms(self):
        self.enter(self.grass)
        patch_field = wilderness.enter_wilderness
        mushrooms = spawn_at("PILZE", None)
        patch_field(mushrooms, coordinates=self.grass, name="nereid")
        self.assertIn(
            "Hier wachsen Pilze: Pilze.", self.char1.location.return_appearance(self.char1)
        )
        self.call(CmdSammle(), "pilze", "Du sammelst und erhältst zwei Pilze.")

    def test_a_kobold_in_the_forest_leaves_its_money_in_a_corpse_there(self):
        from commands.kampf import CmdPluendere
        from typeclasses.money import money_of

        from . import kampf

        forest = bestaende.wild_fields(self.world, biome="forest")[0]
        rule = bestaende.wild_stock("probe", "KOBOLD", "nereid", 1, 300, biome="forest")
        with patch("world.bestaende.wild_fields", return_value=[forest]):
            self.assertEqual(bestaende.tick(self.manager, now=100, rules=[rule]), [rule["key"]])
        (kobold,) = search_tag(rule["key"], category=bestaende.TAG_CATEGORY)
        self.assertEqual(kobold.traits.hp.max, 4)
        self.enter(forest)
        self.assertEqual(kobold.location, self.char1.location)
        # er lässt sich angreifen; nach dem Sieg liegt seine Leiche auf dem Feld
        with patch("world.kampf.CombatManager"):
            self.assertEqual(kampf.start_attack(self.char1, kobold), "")
        with patch("typeclasses.mobs.random.randint", return_value=5):
            kampf._defeat(kobold, self.char1, self.char1.location)
        self.assertEqual(self.char1.xp, 3)
        self.call(CmdPluendere(), "leiche", "Du plünderst die Leiche und nimmst 5 Lapis.")
        self.assertEqual(money_of(self.char1), 5)
        # die Leiche bleibt auf dem Feld, auch wenn die Figur weggeht und wiederkommt
        (corpse,) = [obj for obj in self.char1.location.contents if obj.key == "Leiche"]
        self.assertEqual(self.field_of(corpse), forest)

    def test_a_guild_gathers_its_deposit_in_the_wilderness(self):
        from commands.handwerk import CmdHacke

        forest = bestaende.wild_fields(self.world, biome="forest")[0]
        rule = bestaende.wild_stock("probe", "HOLZVORKOMMEN", "nereid", 1, 600, biome="forest")
        with patch("world.bestaende.wild_fields", return_value=[forest]):
            self.assertEqual(bestaende.tick(self.manager, now=100, rules=[rule]), [rule["key"]])
        self.enter(forest)
        # wer nicht in der Gilde ist, erkennt es nicht
        text = self.char1.location.return_appearance(self.char1)
        self.assertNotIn("Holzvorkommen", text)
        self.char1.tags.add("jäger", category="gilde")
        text = self.char1.location.return_appearance(self.char1)
        self.assertIn("Holzvorkommen", text)
        spawn_at("AXT", self.char1)
        with patch("typeclasses.characters.roll", return_value=5):
            with patch("world.bestaende.get_manager", return_value=self.manager):
                with patch("world.bestaende.collect_rules", return_value=[rule]):
                    with patch("world.bestaende.time.time", return_value=100):
                        self.call(
                            CmdHacke(), "holzvorkommen", "Du hackst und gewinnst ein minderwertiges"
                        )
        self.assertIn("Holz", [obj.key for obj in self.char1.contents])
        # es wächst über den Verwalter nach
        self.assertEqual(self.manager.db.waiting, {rule["key"]: [700]})

    def test_an_animal_of_the_wilderness_is_skinned_where_it_fell(self):
        from commands.handwerk import CmdVerwerte
        from typeclasses.money import money_of

        from . import kampf

        grass = self.grass
        rule = bestaende.wild_stock("probe", "HASE", "nereid", 1, 300, biome="grass")
        with patch("world.bestaende.wild_fields", return_value=[grass]):
            self.assertEqual(bestaende.tick(self.manager, now=100, rules=[rule]), [rule["key"]])
        (hare,) = search_tag(rule["key"], category=bestaende.TAG_CATEGORY)
        self.enter(grass)
        self.assertEqual(hare.location, self.char1.location)
        kampf._defeat(hare, self.char1, self.char1.location)
        self.assertEqual(self.char1.xp, 2)
        (corpse,) = [obj for obj in self.char1.location.contents if obj.key == "Leiche"]
        # kein Lapis, aber ein Fell für die Jägergilde
        self.assertEqual(corpse.contents, [])
        self.assertEqual(money_of(self.char1), 0)
        spawn_at("DOLCH", self.char1)
        with patch("typeclasses.characters.roll", return_value=5):
            self.call(
                CmdVerwerte(),
                "leiche",
                "Du verwertest die Leiche, aber es gerät dir schlecht: Du behältst ein"
                " zerschnittenes Hasenfell.",
            )
        fur = [obj for obj in self.char1.contents if obj.key == "Hasenfell"]
        self.assertEqual(len(fur), 1)

    def shore_and_dry(self):
        """Ein Feld Wiese am See und eines fern vom Wasser."""
        grass = bestaende.wild_fields(self.world, biome="grass")
        shore = next(field for field in grass if self.world.has_water(field))
        dry = next(field for field in grass if not self.world.has_water(field))
        return shore, dry

    def test_trink_wasser_at_a_lake(self):
        shore, dry = self.shore_and_dry()
        self.enter(dry)
        self.char1.need("water").current = 30
        self.call(CmdTrink(), "wasser", "Hier gibt es kein Wasser zum Trinken.")
        self.enter(shore)
        self.assertTrue(self.char1.location.has_drinking_water())
        self.call(CmdTrink(), "wasser", "Du trinkst Wasser.")
        self.assertGreaterEqual(self.char1.need("water").value, 99)
        self.call(CmdTrink(), "wasser", "Du hast keinen Durst.")
        # andere sehen es
        self.enter(shore, who=self.char2)
        self.char1.need("water").current = 30
        self.call(CmdTrink(), "Wasser", "Char trinkt Wasser.", receiver=self.char2)

    def test_trink_wasser_in_a_room_with_a_well(self):
        self.char1.need("water").current = 30
        self.call(CmdTrink(), "wasser", "Hier gibt es kein Wasser zum Trinken.")
        self.room1.db.drinking_water = True
        self.call(CmdTrink(), "wasser", "Du trinkst Wasser.")

    def test_a_thing_called_wasser_goes_first(self):
        shore, _dry = self.shore_and_dry()
        self.enter(shore)
        self.char1.need("water").current = 30
        bottle = spawn_at("GETRAENK", self.char1)
        bottle.key = "Wasser"
        self.call(CmdTrink(), "wasser", "Du trinkst")
        self.assertFalse(bottle.pk)
        self.assertLess(self.char1.need("water").value, 99)

    def test_only_free_deposits_can_be_gathered_like_that(self):
        self.enter(self.grass)
        herbs = spawn_at("KRAEUTERVORKOMMEN", None)
        wilderness.enter_wilderness(herbs, coordinates=self.grass, name="nereid")
        # wer nicht in der Gilde ist, findet es gar nicht
        self.call(CmdSammle(), "kräutervorkommen", "Kann 'kräutervorkommen' nicht finden.")
        self.char1.tags.add("alchemisten", category="gilde")
        self.call(
            CmdSammle(),
            "kräutervorkommen",
            "Das Kräutervorkommen kannst du nicht einfach sammeln.",
        )
        stone = spawn_at("EDELSTEIN", None)
        wilderness.enter_wilderness(stone, coordinates=self.grass, name="nereid")
        self.call(CmdSammle(), "edelstein", "Den Edelstein kannst du nicht einfach sammeln.")

    def test_everyone_sees_a_free_deposit(self):
        bush = self.bush()
        self.assertTrue(bush.is_free)
        self.assertTrue(bush.access(self.char1, "view"))
        self.assertTrue(bush.access(self.char1, "search"))
        self.assertFalse(bush.access(self.char1, "get"))
