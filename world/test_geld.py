"""
Tests für das Geld (`typeclasses/money.py`): ein Haufen mit Betrag, der
verschmilzt und sich teilen lässt.

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from evennia.contrib.base_systems.german.german import CmdBesitz, CmdGib, CmdLeg, CmdNimm
from evennia.utils.test_resources import EvenniaCommandTest

from commands.kampf import CmdPluendere
from typeclasses.corpse import create_corpse
from typeclasses.money import Money, create_money, money_of

from .testhilfe import NeutralTexts, spawn_at


class TestMoney(NeutralTexts, EvenniaCommandTest):
    """Geld mit Datenbank."""

    def piles(self, where):
        """Die Beträge der Haufen an einem Ort."""
        return [obj.amount for obj in where.contents if isinstance(obj, Money)]

    def test_the_name_shows_the_amount(self):
        pile = create_money(300, self.room1)
        name = pile.get_numbered_name
        self.assertEqual(name(1, self.char1), ("300 Lapis", "300 Lapis"))
        self.assertEqual(name(1, self.char1, case="dat", return_string=True), "300 Lapis")
        pile.amount = 1
        self.assertEqual(name(1, self.char1, case="akk", return_string=True), "einen Lapis")
        self.assertEqual(pile.db.desc, "Lapis. Damit wird bezahlt.")

    def test_money_in_one_place_is_one_pile(self):
        create_money(300, self.char1)
        create_money(200, self.char1)
        self.assertEqual(self.piles(self.char1), [500])
        self.assertEqual(money_of(self.char1), 500)
        self.assertEqual(money_of(self.char2), 0)
        # auch wenn es als Ding ankommt: vom Boden, aus einer Leiche
        ground = create_money(50, self.room1)
        ground.move_to(self.char1, quiet=True)
        self.assertEqual(self.piles(self.char1), [550])
        self.assertEqual(self.piles(self.room1), [])
        self.call(CmdBesitz(), "", "Du trägst bei dir: 550 Lapis.")

    def test_split_off(self):
        pile = create_money(1000, self.char1)
        self.assertIsNone(pile.split_off(1001))
        self.assertIsNone(pile.split_off(0))
        self.assertIs(pile.split_off(1000), pile)
        part = pile.split_off(250)
        self.assertEqual((pile.amount, part.amount), (750, 250))
        self.assertEqual(part.location, self.char1)
        self.assertEqual((part.key, part.gender, part.plural), ("Lapis", "m", "Lapis"))
        self.assertEqual(part.db.desc, pile.db.desc)

    def test_nimm_leg_gib_with_an_amount(self):
        create_money(1000, self.char1)
        create_money(10, self.char2)
        self.call(CmdGib(), "Char2 250 Lapis", "Du gibst Char2 250 Lapis.")
        self.assertEqual((money_of(self.char1), money_of(self.char2)), (750, 260))
        self.assertEqual(self.piles(self.char2), [260])
        self.call(CmdGib(), "5000 Lapis an Char2", "So viel hast du nicht.")
        self.call(CmdLeg(), "50 Lapis", "Du legst 50 Lapis ab.")
        self.call(CmdLeg(), "1 Lapis", "Du legst einen Lapis ab.")
        self.assertEqual(self.piles(self.room1), [51])
        self.call(CmdNimm(), "20 Lapis", "Du nimmst 20 Lapis.")
        self.call(CmdNimm(), "Lapis", "Du nimmst 31 Lapis.")
        self.assertEqual((self.piles(self.room1), self.piles(self.char1)), ([], [750]))

    def test_looting_names_what_was_in_the_corpse(self):
        create_money(300, self.char1)
        corpse = create_corpse(self.char2, "von Char2")
        create_money(40, corpse)
        spawn_at("HOLZ", corpse)
        self.call(
            CmdPluendere(), "Leiche", "Du plünderst die Leiche und nimmst ein Holz und 40 Lapis."
        )
        self.assertEqual(self.piles(self.char1), [340])

    def test_rat_soldiers_carry_some(self):
        soldier = spawn_at("RATTENSOLDAT", self.room1)
        with patch("typeclasses.mobs.random.randint", return_value=33) as randint:
            with patch("typeclasses.mobs.roll", return_value=1):
                soldier.at_defeat(self.char1)
        randint.assert_called_once_with(20, 60)
        (corpse,) = [obj for obj in self.room1.contents if obj.key == "Leiche"]
        self.assertEqual(self.piles(corpse), [33])

    def test_a_dead_character_leaves_the_money_in_the_corpse(self):
        create_money(300, self.char1)
        self.char1.home = self.room2
        self.char1.at_defeat(self.char2)
        (corpse,) = [obj for obj in self.room1.contents if obj.key == "Leiche"]
        self.assertEqual(self.piles(corpse), [300])
        self.assertEqual(money_of(self.char1), 0)
