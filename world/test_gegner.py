"""
Tests für die Gegner des ersten Dungeons (`typeclasses/mobs.py`) und ihr
Verhalten: von selbst angreifen und im Trupp zusammenhalten
(`world/kampf.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import PropertyMock, patch

from evennia import TICKER_HANDLER
from evennia.prototypes.spawner import spawn
from evennia.utils.test_resources import EvenniaCommandTest

from commands.kampf import CmdAttackiere
from typeclasses.characters import Character
from typeclasses.corpse import Corpse
from typeclasses.mobs import (
    Fledermaus,
    Hase,
    Kobold,
    Rattensoldat,
    Riesenassel,
    Riesenratte,
    Riesenspinne,
    Riesentausendfuessler,
    Wildschwein,
)

from . import kampf, regeln
from .testhilfe import NeutralTexts, listen, spawn_at


class TestMobs(NeutralTexts, EvenniaCommandTest):
    """`char1` und `char2` sind Spielerfiguren mit den Startwerten eines Menschen."""

    def setUp(self):
        super().setUp()
        TICKER_HANDLER.clear()
        self.addCleanup(TICKER_HANDLER.clear)
        # die erste Runde folgt sonst sofort auf jeden Angriff und würfelt
        self.round_patcher = patch("world.kampf.run_round", return_value=True)
        self.round_patcher.start()
        self.addCleanup(patch.stopall)
        # die Figuren des Tests haben keine echte Verbindung; für Gegner
        # sollen sie als gespielt gelten
        self.played = patch.object(
            Character, "has_account", new_callable=PropertyMock, return_value=True
        )
        self.played.start()
        self.seen = listen(self.char1)

    def mob(self, prototype_key, room=None):
        """Erzeugt einen Gegner, ohne dass er dabei jemanden sieht."""
        return spawn_at(prototype_key, room or self.room2)

    def enter(self, character=None):
        """Lässt eine Figur von `room1` nach `room2` gehen."""
        character = character or self.char1
        character.move_to(self.room2, quiet=True)
        return character

    # Werte

    def test_values(self):
        expected = {
            # Prototyp: Klasse, Stufe, Trefferpunkte, Nahkampf, Ausweichen, Rüstung, Erfahrung,
            # angriffslustig
            "RIESENRATTE": (Riesenratte, 1, 10, 55, 45, 0, 12, True),
            "FLEDERMAUS": (Fledermaus, 1, 4, 45, 65, 0, 4, False),
            "RIESENASSEL": (Riesenassel, 1, 10, 45, 20, 3, 8, False),
            "RIESENTAUSENDFUESSLER": (Riesentausendfuessler, 2, 11, 40, 50, 2, 18, True),
            "RATTENSOLDAT": (Rattensoldat, 3, 14, 55, 45, 2, 30, False),
            "RIESENSPINNE": (Riesenspinne, 5, 24, 75, 50, 5, 120, False),
        }
        for key, (cls, level, hp, close, dodge, armour, xp, aggressive) in expected.items():
            mob = self.mob(key)
            with self.subTest(prototype=key):
                self.assertIsInstance(mob, cls)
                self.assertEqual(
                    (
                        mob.level,
                        mob.traits.hp.max,
                        mob.traits.close.value,
                        mob.traits.dodge.value,
                        # von Natur aus oder als Rüstung, in jeder Zone gleich
                        mob.armour_at("torso"),
                        mob.xp_value,
                        mob.is_aggressive(),
                    ),
                    (level, hp, close, dodge, armour, xp, aggressive),
                )
                self.assertTrue(mob.is_mob)
                self.assertTrue(mob.tags.has("tier", category="art"))

    def test_bites(self):
        rat, bat = self.mob("RIESENRATTE"), self.mob("FLEDERMAUS")
        self.assertEqual(rat.damage_modifier, (0, 0))
        self.assertEqual((rat.max_damage(), bat.max_damage()), (7, 4))
        self.assertEqual(self.mob("RIESENASSEL").max_damage(), 6)
        # die Spinne ist kräftig: Stärke 16 und Statur 12 geben +1W4
        spider = self.mob("RIESENSPINNE")
        self.assertEqual(spider.damage_modifier, (1, 4))
        self.assertEqual(spider.max_damage(), 12)
        self.assertEqual(spider.attack_skill(), "close")

    def test_rat_soldier_carries_spear_and_leather(self):
        soldier = self.mob("RATTENSOLDAT")
        self.assertEqual(
            [soldier.db.slots[name]["item"].key for name in ("haupthand", "nebenhand")],
            ["Langspeer", "Langspeer"],
        )
        self.assertEqual(soldier.attack_phrase(), "dem Langspeer")
        self.assertEqual(soldier.max_damage(), 8)
        # Leder in jeder Zone, und die Meldungen nennen bei ihm die Zone
        self.assertEqual([soldier.armour_at(zone) for zone in regeln.ZONES], [2, 2, 2, 2])
        self.assertEqual(len(soldier.contents), 5)
        self.assertTrue(soldier.has_zones)
        self.assertFalse(self.mob("RIESENRATTE").has_zones)
        # die anderen Schädlinge tragen nichts
        for key in ("RIESENRATTE", "FLEDERMAUS", "RIESENASSEL", "RIESENTAUSENDFUESSLER"):
            self.assertEqual(self.mob(key).contents, [], key)
        # in seiner Leiche liegen Speer und Rüstung, heil oder als Rest
        with patch("typeclasses.mobs.roll", return_value=60):
            soldier.at_defeat(self.char1)
        corpse = [obj for obj in self.room2.contents if isinstance(obj, Corpse)][0]
        # der Speer blieb heil, die vier Teile aus Leder sind zerfetzt
        self.assertEqual(
            sorted(obj.adjective or obj.key for obj in corpse.contents),
            # dazu etwas Geld
            ["Langspeer", "Lapis", "zerfetzt", "zerfetzt", "zerfetzt", "zerfetzt"],
        )

    def test_names(self):
        soldier = self.mob("RATTENSOLDAT")
        self.assertEqual(
            soldier.get_numbered_name(1, None, case="akk", return_string=True),
            "einen Rattensoldaten",
        )
        self.assertEqual(
            self.mob("RIESENSPINNE").get_numbered_name(
                1, None, case="gen", definite=True, return_string=True
            ),
            "der Riesenspinne",
        )
        self.assertEqual(
            self.mob("FLEDERMAUS").get_numbered_name(3, None, return_string=True),
            "drei Fledermäuse",
        )
        self.assertEqual(
            self.mob("RIESENTAUSENDFUESSLER").get_numbered_name(
                1, None, case="dat", definite=True, return_string=True
            ),
            "dem Riesentausendfüßler",
        )

    def test_the_kobold_is_weak_and_no_animal(self):
        kobold = self.mob("KOBOLD")
        self.assertIsInstance(kobold, Kobold)
        self.assertEqual((kobold.level, kobold.traits.hp.max, kobold.xp_value), (1, 4, 3))
        self.assertEqual((kobold.traits.close.value, kobold.traits.dodge.value), (20, 10))
        self.assertFalse(kobold.is_aggressive())
        self.assertTrue(kobold.tags.has("humanoid", category="art"))
        # kein Tier: Es gibt nichts zu verwerten, aber er trägt Geld
        self.assertIsNone(kobold.harvest)

    def test_the_animals_of_the_wilderness(self):
        hare = self.mob("HASE")
        self.assertIsInstance(hare, Hase)
        self.assertEqual((hare.level, hare.traits.hp.max, hare.xp_value), (1, 3, 2))
        self.assertEqual((hare.traits.close.value, hare.traits.dodge.value), (15, 40))
        self.assertEqual(hare.natural_weapon, ("einem Biss", "1W2"))
        boar = self.mob("WILDSCHWEIN")
        self.assertIsInstance(boar, Wildschwein)
        self.assertEqual((boar.level, boar.traits.hp.max, boar.xp_value), (2, 11, 14))
        self.assertEqual((boar.traits.close.value, boar.traits.dodge.value), (45, 30))
        self.assertEqual(boar.natural_weapon, ("seinen Hauern", "1W6"))
        for animal in (hare, boar):
            # Tiere: greifen nicht von selbst an und tragen kein Lapis
            self.assertTrue(animal.tags.has("tier", category="art"))
            self.assertFalse(animal.is_aggressive())
            self.assertEqual(animal.loot, ())
            self.assertEqual(animal.contents, [])
        self.assertEqual(hare.get_numbered_name(1, self.char1, case="akk")[0], "einen Hasen")
        self.assertEqual(
            boar.get_numbered_name(2, self.char1, return_string=True), "zwei Wildschweine"
        )
        boar.at_defeat(self.char1)
        corpse = [obj for obj in self.room2.contents if isinstance(obj, Corpse)][0]
        self.assertEqual(corpse.contents, [])
        self.assertEqual(tuple(corpse.db.harvest), ("WILDSCHWEINFELL", "abgezogen"))

    def test_what_they_leave_behind(self):
        expected = {
            "HASE": ("HASENFELL", "abgezogen"),
            "WILDSCHWEIN": ("WILDSCHWEINFELL", "abgezogen"),
            "RIESENRATTE": ("RATTENFELL", "abgezogen"),
            "RATTENSOLDAT": ("RATTENFELL", "abgezogen"),
            "RIESENASSEL": ("CHITINPLATTE", "aufgebrochen"),
            "RIESENTAUSENDFUESSLER": ("CHITINPLATTE", "aufgebrochen"),
            "RIESENSPINNE": ("SPINNENSEIDE", "ausgeweidet"),
            "FLEDERMAUS": ("FLEDERMAUSFLUEGEL", "zerlegt"),
        }
        for key, harvest in expected.items():
            self.assertEqual(self.mob(key).harvest, harvest, key)
        for key, material in (
            ("CHITINPLATTE", "chitin"),
            ("SPINNENSEIDE", "seide"),
            ("FLEDERMAUSFLUEGEL", "fell"),
            ("HASENFELL", "fell"),
            ("WILDSCHWEINFELL", "fell"),
        ):
            thing = spawn(key)[0]
            self.assertTrue(thing.tags.has(material, category="crafting_material"), key)
            self.assertIn(material, regeln.MATERIALS)

    def test_spider_corpse(self):
        spider = self.mob("RIESENSPINNE")
        with patch("typeclasses.mobs.roll", return_value=50):
            spider.at_defeat(self.char1)
        corpse = [obj for obj in self.room2.contents if isinstance(obj, Corpse)][0]
        self.assertEqual(sorted(obj.key for obj in corpse.contents), ["Edelstein"])
        # den Edelstein kaufen Händler; den Schlüssel gibt der Wirt
        gem = corpse.contents[0]
        self.assertTrue(gem.tags.has("edelstein", category="crafting_material"))
        self.assertEqual(tuple(corpse.db.harvest), ("SPINNENSEIDE", "ausgeweidet"))
        self.assertEqual(corpse.db.desc, "Die übel zugerichtete Leiche einer Riesenspinne.")

    # von selbst angreifen

    def test_aggressive_mob_attacks_who_enters(self):
        rat = self.mob("RIESENTAUSENDFUESSLER")
        self.enter()
        self.assertEqual(rat.db.combat_target, self.char1)
        # die Figur wehrt sich, und der Raum hat seinen Takt
        self.assertEqual(self.char1.db.combat_target, rat)
        self.assertTrue(self.room2.scripts.get(kampf.MANAGER_KEY))
        # der Angriff kommt erst, nachdem die Figur sich umgesehen hat
        attack = self.seen.index("Der Riesentausendfüßler greift dich an!")
        self.assertTrue(any("Room2" in line for line in self.seen[:attack]))

    def test_all_aggressive_mobs_attack_at_once(self):
        bats = [self.mob("FLEDERMAUS") for _count in range(3)]
        for bat in bats:
            bat.db.aggressive = True
        self.enter()
        self.assertEqual([bat.db.combat_target for bat in bats], [self.char1] * 3)
        self.assertEqual(self.char1.db.combat_target, bats[0])

    def test_peaceful_mobs_stay_calm(self):
        calm = [self.mob(key) for key in ("RATTE", "FLEDERMAUS", "RIESENASSEL")]
        calm += [self.mob(key) for key in ("RATTENSOLDAT", "RIESENSPINNE", "ORK")]
        self.enter()
        self.assertEqual([mob.db.combat_target for mob in calm], [None] * len(calm))
        self.assertFalse(self.room2.scripts.get(kampf.MANAGER_KEY))

    def test_builder_can_switch_it_per_mob(self):
        calm, wild = self.mob("RIESENTAUSENDFUESSLER"), self.mob("RATTE")
        calm.db.aggressive = False
        wild.db.aggressive = True
        self.enter()
        self.assertIsNone(calm.db.combat_target)
        self.assertEqual(wild.db.combat_target, self.char1)

    def test_busy_mob_keeps_its_target(self):
        rat = self.mob("RIESENTAUSENDFUESSLER")
        self.enter()
        self.enter(self.char2)
        self.assertEqual(rat.db.combat_target, self.char1)

    def test_mobs_do_not_provoke_each_other(self):
        rat = self.mob("RIESENTAUSENDFUESSLER")
        other = self.mob("RIESENTAUSENDFUESSLER", room=self.room1)
        other.move_to(self.room2, quiet=True)
        self.assertIsNone(rat.db.combat_target)
        self.assertIsNone(other.db.combat_target)

    def test_entering_the_game_provokes_too(self):
        rat = self.mob("RIESENTAUSENDFUESSLER", room=self.room1)
        self.assertIsNone(rat.db.combat_target)
        self.char1.at_post_puppet()
        self.assertEqual(rat.db.combat_target, self.char1)

    def test_aggressive_mob_turns_to_the_next_player(self):
        rat = self.mob("RIESENTAUSENDFUESSLER")
        self.enter()
        self.enter(self.char2)
        # der erste entkommt aus dem Raum
        self.char1.location = self.room1
        # eine echte Runde: Die Ratte bemerkt es und sucht sich den nächsten
        self.round_patcher.stop()
        with patch("typeclasses.characters.roll", return_value=99):
            kampf.run_round(self.room2)
        self.assertEqual(rat.db.combat_target, self.char2)

    # zusammenhalten

    def test_soldiers_defend_the_spider(self):
        soldiers = [self.mob("RATTENSOLDAT"), self.mob("RATTENSOLDAT")]
        spider, other = self.mob("RIESENSPINNE"), self.mob("RATTE")
        self.enter()
        kampf.start_attack(self.char1, spider)
        self.assertEqual([soldier.db.combat_target for soldier in soldiers], [self.char1] * 2)
        # eine gewöhnliche Ratte gehört nicht zum Trupp
        self.assertIsNone(other.db.combat_target)

    def test_soldiers_stand_together_but_the_spider_does_not_help(self):
        soldier, second = self.mob("RATTENSOLDAT"), self.mob("RATTENSOLDAT")
        spider = self.mob("RIESENSPINNE")
        self.enter()
        self.assertIsNone(second.db.combat_target)
        self.assertEqual(kampf.start_attack(self.char1, soldier), "")
        self.assertEqual(soldier.db.combat_target, self.char1)
        # der andere Soldat eilt zu Hilfe, die Spinne nicht
        self.assertEqual(second.db.combat_target, self.char1)
        self.assertIn("Der Rattensoldat eilt zu Hilfe und greift dich an!", self.seen)
        self.assertIsNone(spider.db.combat_target)
        # ein Builder kann es je Gegner ändern
        kampf.stop_attack(self.char1)
        kampf.stop_attack(soldier)
        spider.db.helps_pack = True
        kampf.start_attack(self.char1, soldier)
        self.assertEqual(spider.db.combat_target, self.char1)

    def test_pack_can_be_set_by_hand(self):
        rat, friend = self.mob("RATTE"), self.mob("RATTE")
        rat.db.pack = friend.db.pack = "kellerratten"
        self.enter()
        kampf.start_attack(self.char1, rat)
        self.assertEqual(friend.db.combat_target, self.char1)

    def test_attackiere_picks_one_of_several(self):
        first, second = self.mob("RATTE", room=self.room1), self.mob("RATTE", room=self.room1)
        del self.char1.msg  # `call` liest wieder mit
        self.call(CmdAttackiere(), "Ratte", "Du greifst die Ratte an.")
        self.assertEqual(self.char1.db.combat_target, first)
        # noch einmal: jetzt die andere
        self.call(CmdAttackiere(), "Ratte", "Du greifst die Ratte an.")
        self.assertEqual(self.char1.db.combat_target, second)
        # eine bestimmte geht weiterhin
        self.call(CmdAttackiere(), "1. Ratte", "Du greifst die Ratte an.")
        self.assertEqual(self.char1.db.combat_target, first)
        # was es nicht gibt, ändert nichts
        self.call(CmdAttackiere(), "Besen")
        self.assertEqual(self.char1.db.combat_target, first)

    def test_unplayed_characters_are_left_alone(self):
        rat = self.mob("RIESENTAUSENDFUESSLER")
        self.played.stop()
        self.assertFalse(self.char2.has_account)
        self.assertFalse(self.char2.is_prey())
        self.enter(self.char2)
        self.assertIsNone(rat.db.combat_target)
        # greift die Figur selbst an, wehrt sich die Ratte natürlich
        kampf.start_attack(self.char2, rat)
        self.assertEqual(rat.db.combat_target, self.char2)

    def test_grace_after_death(self):
        from time import time

        rat = self.mob("RIESENTAUSENDFUESSLER", room=self.room1)
        self.char1.home = self.room1
        self.assertTrue(self.char1.is_prey())
        self.char1.at_defeat(rat)
        # am Heimatort zurück, im selben Raum wie die Ratte: Sie lässt sie in Ruhe
        self.assertFalse(self.char1.is_prey())
        self.char1.at_post_puppet()
        self.assertIsNone(rat.db.combat_target)
        # nach der Schonfrist nicht mehr
        self.char1.db.safe_until = time() - 1
        self.char1.at_post_puppet()
        self.assertEqual(rat.db.combat_target, self.char1)
