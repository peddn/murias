"""
Tests für den Verwalter der Bestände (`world/bestaende.py`).

    evennia test --settings settings.py world

"""

from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from evennia.contrib.grid.xyzgrid.xyzroom import XYZRoom
from evennia.utils import create
from evennia.utils.search import search_tag
from evennia.utils.test_resources import EvenniaTest, EvenniaTestCase

from . import bestaende
from .testhilfe import NeutralTexts
from .wildlands.places import TERRITORY_TAG_CATEGORY


def rule(**more):
    """Eine Regel, wie `karten.rules` sie liefert."""
    return {
        "key": "probe:keller/RATTE",
        "prototype": "RATTE",
        "count": 2,
        "delay": 300,
        "territory": "keller",
        "rooms": [],
        "fixed": False,
        **more,
    }


class TestPlan(SimpleTestCase):
    """Wie viele Gegner jetzt entstehen und wo gerade jemand spielt, ohne Datenbank."""

    def test_plan(self):
        # (Regel, lebend, wartend, jetzt) -> (entstehen jetzt, warten weiter)
        cases = {
            # beim ersten Start oder wenn ein Builder einen gelöscht hat
            "fehlend ohne Tod sofort": [
                ((rule(), 0, [], 100), (2, [])),
                ((rule(), 1, [], 100), (1, [])),
            ],
            # einer ist gestorben und wartet bis 400, einer lebt
            "nach einem Tod die Wartezeit": [
                ((rule(), 1, [400], 100), (0, [400])),
                ((rule(), 1, [400], 400), (1, [])),
                # zwei gestorben, zu verschiedenen Zeiten
                ((rule(), 0, [500, 400], 450), (1, [500])),
            ],
            # etwa nachdem die Sollzahl gesenkt wurde
            "genug am Leben vergisst das Warten": [
                ((rule(), 2, [400], 100), (0, [])),
                ((rule(count=1), 3, [], 100), (0, [])),
            ],
        }
        for name, rows in cases.items():
            for (entry, alive, waiting, now), expected in rows:
                with self.subTest(name=name, alive=alive, waiting=waiting, now=now):
                    self.assertEqual(
                        bestaende.plan(entry, alive=alive, waiting=waiting, now=now), expected
                    )

    def test_has_players(self):
        def thing(**more):
            return SimpleNamespace(**more)

        self.assertFalse(bestaende.has_players(thing(contents=[])))
        self.assertFalse(bestaende.has_players(thing(contents=[thing(), thing(has_account=False)])))
        self.assertTrue(bestaende.has_players(thing(contents=[thing(), thing(has_account=True)])))


class TestStocks(NeutralTexts, EvenniaTest):
    """Der Verwalter mit Räumen und Gegnern in der Datenbank."""

    def setUp(self):
        super().setUp()
        self.rooms = {}
        for x in (0, 1):
            room = XYZRoom.create(f"Keller {x}", xyz=(x, 0, "keller"))[0]
            room.tags.add("keller", category=TERRITORY_TAG_CATEGORY)
            self.rooms[(x, 0, "keller")] = room
        self.manager = create.create_script(bestaende.Bestaende, key="bestaende_probe")
        self.busy = set()
        patcher = patch.object(bestaende, "has_players", lambda room: room in self.busy)
        patcher.start()
        self.addCleanup(patcher.stop)

    def mobs(self, key="probe:keller/RATTE"):
        """Die Gegner eines Bestands."""
        return list(search_tag(key, category=bestaende.TAG_CATEGORY))

    def test_fills_up_into_rooms_of_the_territory(self):
        placed = bestaende.tick(self.manager, now=1000, rules=[rule()])
        self.assertEqual(placed, ["probe:keller/RATTE", "probe:keller/RATTE"])
        mobs = self.mobs()
        self.assertEqual(len(mobs), 2)
        for mob in mobs:
            self.assertIn(mob.location, self.rooms.values())
            self.assertEqual(mob.home, mob.location)
            self.assertTrue(mob.is_mob)
        # voll: nichts Neues
        self.assertEqual(bestaende.tick(self.manager, now=1010, rules=[rule()]), [])

    def test_not_where_a_player_stands(self):
        self.busy.add(self.rooms[(0, 0, "keller")])
        bestaende.tick(self.manager, now=1000, rules=[rule()])
        self.assertEqual({mob.location for mob in self.mobs()}, {self.rooms[(1, 0, "keller")]})
        # überall Spieler: wer fehlt, wartet und kommt, sobald ein Raum frei ist
        self.busy.add(self.rooms[(1, 0, "keller")])
        for mob in self.mobs():
            mob.delete()
        self.assertEqual(bestaende.tick(self.manager, now=1010, rules=[rule()]), [])
        self.busy.clear()
        self.assertEqual(len(bestaende.tick(self.manager, now=1020, rules=[rule()])), 2)

    def test_a_death_waits_for_the_delay(self):
        bestaende.tick(self.manager, now=1000, rules=[rule()])
        victim = self.mobs()[0]
        with (
            patch.object(bestaende, "get_manager", return_value=self.manager),
            patch.object(bestaende, "collect_rules", return_value=[rule()]),
        ):
            bestaende.note_death(victim, now=2000)
        victim.delete()
        self.assertEqual(self.manager.db.waiting, {"probe:keller/RATTE": [2300]})
        self.assertEqual(bestaende.tick(self.manager, now=2299, rules=[rule()]), [])
        self.assertEqual(len(self.mobs()), 1)
        self.assertEqual(
            bestaende.tick(self.manager, now=2300, rules=[rule()]), ["probe:keller/RATTE"]
        )
        self.assertEqual(len(self.mobs()), 2)
        self.assertEqual(self.manager.db.waiting, {})

    def test_the_defeat_of_a_mob_reports_its_death(self):
        bestaende.tick(self.manager, now=1000, rules=[rule()])
        victim = self.mobs()[0]
        with patch.object(bestaende, "note_death") as note:
            victim.at_defeat(self.char1)
        note.assert_called_once_with(victim)
        self.assertEqual(len(self.mobs()), 1)

    def test_fixed_mobs_return_even_where_players_stand(self):
        room = self.rooms[(1, 0, "keller")]
        self.busy.add(room)
        fixed = rule(
            key="probe:keller(1,0)#0/RATTE",
            count=1,
            territory=None,
            rooms=[(1, 0, "keller")],
            fixed=True,
        )
        bestaende.tick(self.manager, now=1000, rules=[fixed])
        self.assertEqual([mob.location for mob in self.mobs(fixed["key"])], [room])

    def test_rules_that_cannot_be_kept_harm_nothing(self):
        rules = [
            # ein Revier ohne Räume im Spiel, etwa vor dem ersten spawn
            rule(key="probe:leer/RATTE", territory="leer"),
            # ein fester Gegner, dessen Raum es nicht gibt
            rule(
                key="probe:fehlt(5,5)#0/RATTE",
                territory=None,
                rooms=[(5, 5, "fehlt")],
                fixed=True,
                count=1,
            ),
            # ein Prototyp, den es nicht gibt
            rule(key="probe:keller/GIBTESNICHT", prototype="GIBTESNICHT"),
            rule(),
        ]
        placed = bestaende.tick(self.manager, now=1000, rules=rules)
        self.assertEqual(placed, ["probe:keller/RATTE", "probe:keller/RATTE"])
        # sie warten und werden später wieder versucht
        self.assertEqual(
            self.manager.db.waiting,
            {
                "probe:leer/RATTE": [1000, 1000],
                "probe:fehlt(5,5)#0/RATTE": [1000],
                "probe:keller/GIBTESNICHT": [1000, 1000],
            },
        )
        # was zu keiner Regel mehr gehört, wird vergessen
        bestaende.tick(self.manager, now=1010, rules=[rule()])
        self.assertEqual(self.manager.db.waiting, {})


class TestCollect(EvenniaTestCase):
    """Woher der Verwalter seine Regeln hat."""

    def test_rules_come_from_the_map_modules_in_the_grid(self):
        from evennia.contrib.grid.xyzgrid.xyzgrid import get_xyzgrid

        grid = get_xyzgrid()
        grid.db.map_data = {
            "baumbar": {"module_path": "world.nereid.baumbar"},
            "baumbar_keller": {"module_path": "world.nereid.baumbar"},
            "furtheim": {"module_path": "world.nereid.places"},
        }
        from world.nereid import bestaende as wild

        # dazu die Bestände der Wildnis, die in der Welt selbst stehen
        with patch("world.nereid.baumbar.RULES", [rule()]):
            self.assertEqual(bestaende.collect_rules(), [rule(), *wild.RULES])


class TestTheTick(SimpleTestCase):
    """Der Takt des Verwalters: Bestände und Reset der Reviere."""

    def test_the_reset_runs_even_if_the_stocks_fail(self):
        manager = SimpleNamespace()
        with (
            patch.object(bestaende, "tick", side_effect=RuntimeError("kaputt")),
            patch("world.reset.tick") as reset_tick,
            patch("world.bestaende.logger.log_trace") as logged,
        ):
            bestaende.Bestaende.at_repeat(manager)
        reset_tick.assert_called_once_with(manager)
        logged.assert_called_once()


class TestUnreadableGrid(EvenniaTestCase):
    """
    Lässt sich ein Kartenmodul nicht laden, kann Evennia die gespeicherten
    Kartendaten des XYZGrid nicht lesen und liefert Text statt eines
    Wörterbuchs. Der Verwalter macht dann ohne Karten weiter.
    """

    def test_map_data_that_is_no_dictionary_gives_no_modules(self):
        from evennia.contrib.grid.xyzgrid.xyzgrid import get_xyzgrid

        grid = get_xyzgrid()
        grid.db.map_data = "unlesbar"
        with patch("world.bestaende.logger.log_err") as logged:
            self.assertEqual(bestaende.map_modules(), [])
        logged.assert_called_once()


class TestTerritoryTags(EvenniaTestCase):
    """Ein Kartenraum macht aus seinem Revier eine Marke, nach jedem spawn."""

    def test_spawn_tags_the_territory_and_keeps_the_coordinates(self):
        from evennia.prototypes.spawner import batch_update_objects_with_prototype

        from .wildlands.places import PlaceRoom

        room = PlaceRoom.create("Raum", xyz=(3, 4, "keller"))[0]

        def update(territory):
            prototype = {
                "prototype_key": "probe_raum",
                "typeclass": "world.wildlands.places.PlaceRoom",
                "key": "Raum",
                "territory": territory,
            }
            batch_update_objects_with_prototype(prototype, objects=[room])

        update("keller")
        self.assertEqual(
            room.tags.get(category=TERRITORY_TAG_CATEGORY, return_list=True), ["keller"]
        )
        update("gang")
        self.assertEqual(room.tags.get(category=TERRITORY_TAG_CATEGORY, return_list=True), ["gang"])
        update("")
        self.assertEqual(room.tags.get(category=TERRITORY_TAG_CATEGORY, return_list=True), [])
        # die Marken der Koordinaten sind noch da
        room = XYZRoom.objects.get_xyz(xyz=(3, 4, "keller"))
        self.assertEqual(room.key, "Raum")
