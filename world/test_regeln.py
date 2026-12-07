"""
Tests für die Spielregeln in `world/regeln.py`. Alles reine Funktionen, ohne
Datenbank.

    evennia test --settings settings.py world

"""

from django.test import SimpleTestCase

from . import regeln


class TestAttributes(SimpleTestCase):
    """Trefferpunkte, Magiepunkte und Schadensbonus."""

    def test_hit_points(self):
        self.assertEqual(regeln.hit_points(constitution=8, size=8), 8)
        self.assertEqual(regeln.hit_points(constitution=11, size=10), 11)  # 10,5 wird aufgerundet
        self.assertEqual(regeln.hit_points(constitution=18, size=18), 18)

    def test_magic_points(self):
        self.assertEqual(regeln.magic_points(power=13), 13)

    def test_damage_modifier(self):
        expected = {
            1: (-1, 6),
            10: (-1, 6),
            11: (-1, 4),
            15: (-1, 4),
            16: (0, 0),
            25: (0, 0),
            26: (1, 4),
            30: (1, 4),
            31: (1, 6),
            45: (1, 6),
            46: (2, 6),
            60: (2, 6),
            61: (3, 6),
            75: (3, 6),
            76: (4, 6),
            90: (4, 6),
            91: (5, 6),
            105: (5, 6),
            106: (6, 6),
        }
        for total, dice in expected.items():
            with self.subTest(total=total):
                self.assertEqual(regeln.damage_modifier(strength=total - 1, size=1), dice)

    def test_dice_text(self):
        self.assertEqual(regeln.dice_text((-1, 6)), "-1W6")
        self.assertEqual(regeln.dice_text((0, 0)), "+0")
        self.assertEqual(regeln.dice_text((2, 6)), "+2W6")


class TestSkills(SimpleTestCase):
    """Grundwerte und Stufen der Fertigkeiten."""

    values = {"str": 12, "con": 11, "dex": 14, "siz": 10, "int": 9, "pow": 13, "cha": 8}

    def test_every_characteristic_has_a_name(self):
        self.assertEqual(list(regeln.CHARACTERISTICS), list(self.values))

    def test_skill_base(self):
        expected = {
            "dodge": 24,  # DEX+10
            "persistence": 23,  # POW+10
            "resilience": 24,  # CON+POW
            "close": 26,  # DEX+STR
            "ranged": 23,  # DEX+INT
            "unarmed": 26,  # DEX+STR
            "personal_magic": 39,  # POW×3
        }
        self.assertEqual(set(regeln.SKILLS), set(expected))
        for key, base in expected.items():
            with self.subTest(skill=key):
                self.assertEqual(regeln.skill_base(key, self.values), base)

    def test_skill_groups(self):
        self.assertEqual(
            regeln.skills_in_group("resistance"), ["dodge", "persistence", "resilience"]
        )
        self.assertEqual(regeln.skills_in_group("combat"), ["close", "ranged", "unarmed"])
        self.assertEqual(regeln.skills_in_group("magic"), ["personal_magic"])

    def test_skill_level(self):
        expected = {
            0: "Anfänger",
            25: "Anfänger",
            26: "Lehrling",
            50: "Lehrling",
            51: "Veteran",
            75: "Veteran",
            76: "Experte",
            99: "Experte",
            100: "Meister",
        }
        for value, level in expected.items():
            with self.subTest(value=value):
                self.assertEqual(regeln.skill_level(value), level)


class TestSkillTest(SimpleTestCase):
    """Die Probe mit dem W100."""

    def test_success_and_failure(self):
        self.assertEqual(regeln.skill_test(55, 54), regeln.SUCCESS)
        self.assertEqual(regeln.skill_test(55, 55), regeln.CRITICAL)  # Pasch und gelungen
        self.assertEqual(regeln.skill_test(55, 56), regeln.FAILURE)
        self.assertEqual(regeln.skill_test(55, 1), regeln.SUCCESS)

    def test_doubles(self):
        self.assertEqual(regeln.skill_test(60, 44), regeln.CRITICAL)
        self.assertEqual(regeln.skill_test(60, 66), regeln.FUMBLE)
        self.assertEqual(regeln.skill_test(60, 100), regeln.FUMBLE)  # 00 ist ein Pasch

    def test_modifier(self):
        self.assertEqual(regeln.skill_test(40, 58, modifier=20), regeln.SUCCESS)
        self.assertEqual(regeln.skill_test(40, 30, modifier=-20), regeln.FAILURE)

    def test_zero_or_less_always_fails(self):
        self.assertEqual(regeln.skill_test(10, 1, modifier=-20), regeln.FAILURE)
        self.assertEqual(regeln.skill_test(10, 11, modifier=-20), regeln.FUMBLE)

    def test_modified_to_hundred(self):
        # gelingt immer, nur die 00 ist ein Patzer
        self.assertEqual(regeln.skill_test(80, 98, modifier=20), regeln.SUCCESS)
        self.assertEqual(regeln.skill_test(80, 99, modifier=50), regeln.CRITICAL)
        self.assertEqual(regeln.skill_test(80, 100, modifier=20), regeln.FUMBLE)

    def test_master_never_fails(self):
        for roll in (1, 56, 99, 100):
            with self.subTest(roll=roll):
                self.assertEqual(regeln.skill_test(100, roll), regeln.CRITICAL)
        self.assertEqual(regeln.skill_test(100, 100, modifier=-50), regeln.CRITICAL)

    def test_roll_out_of_range(self):
        with self.assertRaises(ValueError):
            regeln.skill_test(50, 0)
        with self.assertRaises(ValueError):
            regeln.skill_test(50, 101)
