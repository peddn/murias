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
from typeclasses.mobs import Fledermaus, Goblin, Goblinhaeuptling, Goblinsoldat, Riesenratte

from . import kampf


class TestMobs(EvenniaCommandTest):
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
        self.seen = []
        self.char1.msg = lambda text=None, **kwargs: self.seen.append(
            str(text[0] if isinstance(text, tuple) else text)
        )

    def mob(self, prototype_key, room=None):
        """Erzeugt einen Gegner, ohne dass er dabei jemanden sieht."""
        mob = spawn(prototype_key)[0]
        mob.location = room or self.room2
        return mob

    def enter(self, character=None):
        """Lässt eine Figur von `room1` nach `room2` gehen."""
        character = character or self.char1
        character.move_to(self.room2, quiet=True)
        return character

    # Werte

    def test_values(self):
        expected = {
            # Prototyp: Klasse, Stufe, Trefferpunkte, Nahkampf, Ausweichen, Rüstung, Erfahrung
            "RIESENRATTE": (Riesenratte, 1, 10, 50, 45, 0, 10),
            "FLEDERMAUS": (Fledermaus, 1, 4, 45, 65, 0, 4),
            "GOBLIN": (Goblin, 2, 11, 40, 50, 2, 18),
            "GOBLINSOLDAT": (Goblinsoldat, 3, 14, 55, 45, 2, 30),
            "GOBLINHAEUPTLING": (Goblinhaeuptling, 5, 24, 75, 50, 5, 120),
        }
        for key, (cls, level, hp, close, dodge, armour, xp) in expected.items():
            mob = self.mob(key)
            with self.subTest(prototype=key):
                self.assertIsInstance(mob, cls)
                self.assertEqual(
                    (
                        mob.level,
                        mob.traits.hp.max,
                        mob.traits.close.value,
                        mob.traits.dodge.value,
                        mob.armour_points,
                        mob.xp_value,
                    ),
                    (level, hp, close, dodge, armour, xp),
                )
                self.assertTrue(mob.is_mob)
                self.assertTrue(mob.is_aggressive())

    def test_small_animals_bite_without_penalty(self):
        rat, bat = self.mob("RIESENRATTE"), self.mob("FLEDERMAUS")
        self.assertEqual(rat.damage_modifier, (0, 0))
        self.assertEqual(bat.damage_modifier, (0, 0))
        self.assertEqual(rat.max_damage(), 6)
        self.assertEqual(bat.max_damage(), 4)
        # der Häuptling ist kräftig: Stärke 16 und Statur 12 geben +1W4
        self.assertEqual(self.mob("GOBLINHAEUPTLING").damage_modifier, (1, 4))

    def test_names(self):
        soldier = self.mob("GOBLINSOLDAT")
        self.assertEqual(
            soldier.get_numbered_name(1, None, case="akk", return_string=True),
            "einen Goblinsoldaten",
        )
        self.assertEqual(
            self.mob("GOBLINHAEUPTLING").get_numbered_name(
                1, None, case="gen", definite=True, return_string=True
            ),
            "des Goblinhäuptlings",
        )
        self.assertEqual(
            self.mob("FLEDERMAUS").get_numbered_name(3, None, return_string=True),
            "drei Fledermäuse",
        )

    def test_gear_and_kind(self):
        goblin, boss = self.mob("GOBLIN"), self.mob("GOBLINHAEUPTLING")
        self.assertEqual(
            sorted(item.key for item in goblin.contents), ["Kurzspeer", "Lederrüstung", "Schild"]
        )
        self.assertEqual(boss.attack_weapon().key, "Streitaxt")
        self.assertTrue(goblin.tags.has("humanoid", category="art"))
        self.assertTrue(self.mob("FLEDERMAUS").tags.has("tier", category="art"))
        self.assertEqual(self.mob("RIESENRATTE").harvest, ("RATTENFELL", "abgezogen"))

    def test_boss_leaves_his_chain(self):
        boss = self.mob("GOBLINHAEUPTLING")
        with patch("typeclasses.mobs.roll", return_value=100):
            boss.at_defeat(self.char1)
        corpse = [obj for obj in self.room2.contents if isinstance(obj, Corpse)][0]
        self.assertIn("Zahnkette", [obj.key for obj in corpse.contents])

    # von selbst angreifen

    def test_aggressive_mob_attacks_who_enters(self):
        rat = self.mob("RIESENRATTE")
        self.enter()
        self.assertEqual(rat.db.combat_target, self.char1)
        # die Figur wehrt sich, und der Raum hat seinen Takt
        self.assertEqual(self.char1.db.combat_target, rat)
        self.assertTrue(self.room2.scripts.get(kampf.MANAGER_KEY))
        self.assertIn("Die Riesenratte greift dich an!", self.seen)

    def test_the_attack_follows_the_look(self):
        self.mob("RIESENRATTE")
        self.enter()
        attack = self.seen.index("Die Riesenratte greift dich an!")
        self.assertTrue(any("Room2" in line for line in self.seen[:attack]))

    def test_all_aggressive_mobs_attack_at_once(self):
        bats = [self.mob("FLEDERMAUS") for _count in range(3)]
        self.enter()
        self.assertEqual([bat.db.combat_target for bat in bats], [self.char1] * 3)
        self.assertEqual(self.char1.db.combat_target, bats[0])

    def test_peaceful_mobs_stay_calm(self):
        rat, orc = self.mob("RATTE"), self.mob("ORK")
        self.enter()
        self.assertIsNone(rat.db.combat_target)
        self.assertIsNone(orc.db.combat_target)
        self.assertFalse(self.room2.scripts.get(kampf.MANAGER_KEY))

    def test_builder_can_switch_it_per_mob(self):
        calm, wild = self.mob("RIESENRATTE"), self.mob("RATTE")
        calm.db.aggressive = False
        wild.db.aggressive = True
        self.enter()
        self.assertIsNone(calm.db.combat_target)
        self.assertEqual(wild.db.combat_target, self.char1)

    def test_busy_mob_keeps_its_target(self):
        rat = self.mob("RIESENRATTE")
        self.enter()
        self.enter(self.char2)
        self.assertEqual(rat.db.combat_target, self.char1)

    def test_mobs_do_not_provoke_each_other(self):
        rat = self.mob("RIESENRATTE")
        other = self.mob("RIESENRATTE", room=self.room1)
        other.move_to(self.room2, quiet=True)
        self.assertIsNone(rat.db.combat_target)
        self.assertIsNone(other.db.combat_target)

    def test_entering_the_game_provokes_too(self):
        rat = self.mob("RIESENRATTE", room=self.room1)
        self.assertIsNone(rat.db.combat_target)
        self.char1.at_post_puppet()
        self.assertEqual(rat.db.combat_target, self.char1)

    def test_players_still_cannot_attack_each_other(self):
        self.assertEqual(
            kampf.start_attack(self.char1, self.char2), "Char2 kannst du nicht angreifen."
        )

    def test_aggressive_mob_turns_to_the_next_player(self):
        rat = self.mob("RIESENRATTE")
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

    def test_soldiers_stand_together(self):
        first, second = self.mob("GOBLINSOLDAT"), self.mob("GOBLINSOLDAT")
        for soldier in (first, second):
            soldier.db.aggressive = False
        self.enter()
        self.assertIsNone(second.db.combat_target)
        self.assertEqual(kampf.start_attack(self.char1, first), "")
        self.assertEqual(first.db.combat_target, self.char1)
        self.assertEqual(second.db.combat_target, self.char1)
        self.assertIn("Der Goblinsoldat eilt zu Hilfe und greift dich an!", self.seen)

    def test_the_boss_fights_alone(self):
        soldier, boss, goblin = (
            self.mob("GOBLINSOLDAT"),
            self.mob("GOBLINHAEUPTLING"),
            self.mob("GOBLIN"),
        )
        for mob in (soldier, boss, goblin):
            mob.db.aggressive = False
        self.enter()
        kampf.start_attack(self.char1, soldier)
        # weder der Häuptling noch ein gewöhnlicher Goblin hilft dem Soldaten
        self.assertIsNone(boss.db.combat_target)
        self.assertIsNone(goblin.db.combat_target)
        kampf.stop_attack(self.char1)
        kampf.stop_attack(soldier)
        # und dem Häuptling hilft niemand
        kampf.start_attack(self.char1, boss)
        self.assertIsNone(soldier.db.combat_target)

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
        rat = self.mob("RIESENRATTE")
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

        rat = self.mob("RIESENRATTE", room=self.room1)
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
