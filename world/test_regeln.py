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

    def test_points_grow_with_the_level(self):
        # je Stufe über der ersten ein Fünftel des Grundwerts dazu, aufgerundet
        for level, low, high in ((1, 8, 14), (2, 10, 17), (5, 15, 26), (10, 23, 40), (20, 39, 68)):
            with self.subTest(level=level):
                self.assertEqual(regeln.hit_points(8, 8, level), low)
                self.assertEqual(regeln.hit_points(14, 14, level), high)
                self.assertEqual(regeln.magic_points(8, level), low)
        self.assertEqual(regeln.magic_points(16, 10), 45)
        self.assertEqual(regeln.magic_points(10, 6), 20)  # genau das Doppelte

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
        # ein Meister scheitert nie; kritisch ist sein Erfolg nur mit Pasch
        expected = {
            1: regeln.SUCCESS,
            56: regeln.SUCCESS,
            99: regeln.CRITICAL,
            100: regeln.CRITICAL,
        }
        for roll, outcome in expected.items():
            with self.subTest(roll=roll):
                self.assertEqual(regeln.skill_test(100, roll), outcome)
        self.assertEqual(regeln.skill_test(100, 98, modifier=-50), regeln.SUCCESS)

    def test_roll_out_of_range(self):
        with self.assertRaises(ValueError):
            regeln.skill_test(50, 0)
        with self.assertRaises(ValueError):
            regeln.skill_test(50, 101)


class TestFolks(SimpleTestCase):
    """Völker und das Verteilen der Punkte bei der Erschaffung."""

    def test_folks_are_complete(self):
        self.assertEqual(list(regeln.FOLKS), ["mensch", "elf"])
        self.assertIn(regeln.DEFAULT_FOLK, regeln.FOLKS)
        for key, folk in regeln.FOLKS.items():
            for values in (folk.start, folk.minimum, folk.maximum):
                self.assertEqual(list(values), list(regeln.CHARACTERISTICS), key)
            for name in regeln.CHARACTERISTICS:
                self.assertLessEqual(folk.minimum[name], folk.start[name], (key, name))
                self.assertLessEqual(folk.start[name], folk.maximum[name], (key, name))

    def test_folks_are_about_equal(self):
        totals = {key: sum(folk.start.values()) + folk.points for key, folk in regeln.FOLKS.items()}
        self.assertEqual(totals, {"mensch": 96, "elf": 99})

    def test_characteristic_points_left(self):
        values = dict(regeln.FOLKS["mensch"].start)
        self.assertEqual(regeln.characteristic_points_left("mensch", values), 40)
        values["str"] = 12
        values["cha"] = 6
        self.assertEqual(regeln.characteristic_points_left("mensch", values), 38)
        self.assertEqual(
            regeln.characteristic_points_left("elf", dict(regeln.FOLKS["elf"].start)), 10
        )

    def test_characteristic_problem(self):
        values = dict(regeln.FOLKS["mensch"].start)
        self.assertEqual(regeln.characteristic_problem("mensch", values, "str", 18), "")
        self.assertEqual(regeln.characteristic_problem("mensch", values, "str", 3), "")
        self.assertEqual(
            regeln.characteristic_problem("mensch", values, "str", 19),
            "Stärke liegt bei Menschen zwischen 3 und 18.",
        )
        self.assertEqual(
            regeln.characteristic_problem("mensch", values, "siz", 7),
            "Statur liegt bei Menschen zwischen 8 und 18.",
        )
        # 40 Punkte reichen für vier Werte auf 18, nicht für mehr
        for key in ("str", "con", "dex", "siz"):
            values[key] = 18
        self.assertEqual(regeln.characteristic_points_left("mensch", values), 0)
        self.assertEqual(
            regeln.characteristic_problem("mensch", values, "int", 10),
            "Dafür fehlen dir 2 Punkte.",
        )
        # senken geht immer, und ein Tausch innerhalb der Punkte auch
        self.assertEqual(regeln.characteristic_problem("mensch", values, "str", 16), "")

    def test_characteristic_problem_elf(self):
        values = dict(regeln.FOLKS["elf"].start)
        self.assertEqual(regeln.characteristic_problem("elf", values, "dex", 24), "")
        self.assertEqual(
            regeln.characteristic_problem("elf", values, "str", 16),
            "Stärke liegt bei Elfen zwischen 5 und 15.",
        )
        self.assertEqual(
            regeln.characteristic_problem("elf", values, "int", 28),
            "Intelligenz liegt bei Elfen zwischen 9 und 24.",
        )

    def test_skill_points(self):
        points = dict.fromkeys(regeln.SKILLS, 0)
        self.assertEqual(regeln.skill_points_left("resistance", points), 50)
        self.assertEqual(regeln.skill_points_problem(points, "dodge", 30), "")
        self.assertEqual(
            regeln.skill_points_problem(points, "dodge", 31),
            "In eine Fertigkeit gehen 0 bis 30 Punkte.",
        )
        self.assertEqual(
            regeln.skill_points_problem(points, "dodge", -1),
            "In eine Fertigkeit gehen 0 bis 30 Punkte.",
        )
        points["dodge"] = 30
        points["close"] = 30  # andere Gruppe, zählt hier nicht mit
        self.assertEqual(regeln.skill_points_left("resistance", points), 20)
        self.assertEqual(regeln.skill_points_problem(points, "persistence", 20), "")
        self.assertEqual(
            regeln.skill_points_problem(points, "persistence", 25),
            "Dafür fehlen dir 5 Punkte.",
        )
        self.assertEqual(regeln.skill_points_problem(points, "dodge", 10), "")
        self.assertEqual(
            regeln.skill_points_problem(points, "persistence", 21),
            "Dafür fehlt dir 1 Punkt.",
        )


class TestGear(SimpleTestCase):
    """Würfelangaben und die Wahl der Plätze für Ausrüstung."""

    def test_parse_dice(self):
        self.assertEqual(regeln.parse_dice("1W8"), (1, 8, 0))
        self.assertEqual(regeln.parse_dice(" 2w8 "), (2, 8, 0))
        self.assertEqual(regeln.parse_dice("1W4+1"), (1, 4, 1))
        self.assertEqual(regeln.parse_dice("1W6-1"), (1, 6, -1))
        for bad in ("", "W6", "1D6", "1W", "1W6+", "schwert"):
            with self.assertRaises(ValueError, msg=bad):
                regeln.parse_dice(bad)

    def slots(self, **used):
        """Die Plätze eines Menschen; belegt ist, was mit True genannt wird."""
        return {
            name: (slot_type, used.get(name, False))
            for name, slot_type in regeln.DEFAULT_SLOTS.items()
        }

    def test_default_slots(self):
        self.assertEqual(
            regeln.DEFAULT_SLOTS,
            {
                "haupthand": "hand",
                "nebenhand": "hand",
                "kopf": "kopf",
                "torso": "torso",
                "arme": "arme",
                "beine": "beine",
                # Kleidung und Schmuck, zusätzlich zur Rüstung; von manchen
                # Arten gibt es zwei Plätze
                "kleidung_kopf": "kleidung_kopf",
                "kleidung_torso": "kleidung_torso",
                "kleidung_torso_2": "kleidung_torso",
                "kleidung_arme": "kleidung_arme",
                "kleidung_beine": "kleidung_beine",
                "hals": "hals",
                "finger_1": "finger",
                "finger_2": "finger",
                "handgelenk_1": "handgelenk",
                "handgelenk_2": "handgelenk",
            },
        )

    def test_zones(self):
        self.assertEqual(sum(chance for _zone, chance in regeln.ZONE_CHANCES), 100)
        self.assertEqual({zone for zone, _chance in regeln.ZONE_CHANCES}, set(regeln.ZONES))
        self.assertEqual(set(regeln.ZONE_PHRASES), set(regeln.ZONES))
        expected = {1: "torso", 40: "torso", 41: "beine", 70: "beine", 71: "arme", 90: "arme"}
        expected.update({91: "kopf", 100: "kopf"})
        for rolled, zone in expected.items():
            with self.subTest(rolled=rolled):
                self.assertEqual(regeln.hit_zone(rolled), zone)

    def test_armour_grades(self):
        self.assertEqual(
            regeln.ARMOUR_GRADES,
            {"STOFF": 1, "LEDER": 2, "RING": 3, "SCHUPPEN": 4, "KETTEN": 5, "PLATTEN": 6},
        )
        self.assertEqual(
            regeln.armour_set("LEDER"), ("LEDER_KOPF", "LEDER_TORSO", "LEDER_ARME", "LEDER_BEINE")
        )

    def test_first_free_slots_are_chosen(self):
        self.assertEqual(regeln.choose_slots(self.slots(), "hand", 1), (["haupthand"], ""))
        self.assertEqual(
            regeln.choose_slots(self.slots(haupthand=True), "hand", 1), (["nebenhand"], "")
        )
        self.assertEqual(
            regeln.choose_slots(self.slots(), "hand", 2), (["haupthand", "nebenhand"], "")
        )
        self.assertEqual(
            regeln.choose_slots(self.slots(haupthand=True), "torso", 1), (["torso"], "")
        )
        self.assertEqual(regeln.choose_slots(self.slots(torso=True), "kopf", 1), (["kopf"], ""))

    def test_no_room(self):
        full = self.slots(haupthand=True, nebenhand=True, torso=True)
        self.assertEqual(regeln.choose_slots(full, "hand", 1), ([], "Du hast keine Hand frei."))
        self.assertEqual(
            regeln.choose_slots(self.slots(nebenhand=True), "hand", 2),
            ([], "Dafür brauchst du beide Hände frei."),
        )
        self.assertEqual(regeln.choose_slots(full, "torso", 1), ([], "Dort trägst du schon etwas."))
        # ein Stück aus der Zeit vor den Rüstungsteilen passt nirgends hin
        self.assertEqual(
            regeln.choose_slots(self.slots(), "body", 1),
            ([], "Dafür fehlt dir der passende Platz am Körper."),
        )
        self.assertEqual(
            regeln.choose_slots(self.slots(), "hand", 3),
            ([], "Dafür fehlt dir der passende Platz am Körper."),
        )

    def test_named_slots(self):
        self.assertEqual(
            regeln.choose_slots(self.slots(), "hand", 1, ["nebenhand"]), (["nebenhand"], "")
        )
        self.assertEqual(
            regeln.choose_slots(self.slots(), "hand", 2, ["nebenhand", "haupthand"]),
            (["nebenhand", "haupthand"], ""),
        )
        problems = {
            ("hand", 1, ("fuß",)): "Einen Platz „fuß“ hast du nicht.",
            ("hand", 1, ("torso",)): "Das gehört nicht an den Platz Torso.",
            (
                "hand",
                1,
                ("haupthand", "nebenhand"),
            ): "Dafür brauchst du genau 1 Plätze der Art Hand.",
            ("hand", 2, ("haupthand",)): "Dafür brauchst du genau 2 Plätze der Art Hand.",
            (
                "hand",
                2,
                ("haupthand", "haupthand"),
            ): "Dafür brauchst du genau 2 Plätze der Art Hand.",
        }
        for (slot_type, needed, wanted), problem in problems.items():
            with self.subTest(wanted=wanted, needed=needed):
                self.assertEqual(
                    regeln.choose_slots(self.slots(), slot_type, needed, list(wanted)),
                    ([], problem),
                )
        self.assertEqual(
            regeln.choose_slots(self.slots(nebenhand=True), "hand", 1, ["nebenhand"]),
            ([], "Der Platz Nebenhand ist schon belegt."),
        )


class TestCombat(SimpleTestCase):
    """Die Auswertung eines Angriffs, Schaden und Erholung."""

    def test_resolve_attack(self):
        C, S, F, X = regeln.CRITICAL, regeln.SUCCESS, regeln.FAILURE, regeln.FUMBLE
        table = {
            # Angriff, Abwehr: Ausgang, Angreifer patzt, Verteidiger patzt
            (X, None): (regeln.MISS, True, False),
            (F, None): (regeln.MISS, False, False),
            (S, None): (regeln.HIT, False, False),
            (S, X): (regeln.HIT, False, True),
            (S, F): (regeln.HIT, False, False),
            (S, S): (regeln.BLOCKED, False, False),
            (S, C): (regeln.BLOCKED, False, False),
            (C, None): (regeln.HIT_MAX, False, False),
            (C, X): (regeln.HIT_MAX, False, True),
            (C, F): (regeln.HIT_MAX, False, False),
            (C, S): (regeln.HIT_MAX, False, False),
            (C, C): (regeln.HIT, False, False),
        }
        for (attack, defence), expected in table.items():
            with self.subTest(attack=attack, defence=defence):
                self.assertEqual(regeln.resolve_attack(attack, defence), expected)

    def test_critical_parry_makes_the_attacker_fumble(self):
        self.assertEqual(
            regeln.resolve_attack(regeln.SUCCESS, regeln.CRITICAL, parry=True),
            (regeln.BLOCKED, True, False),
        )
        self.assertEqual(
            regeln.resolve_attack(regeln.SUCCESS, regeln.SUCCESS, parry=True),
            (regeln.BLOCKED, False, False),
        )
        self.assertEqual(
            regeln.resolve_attack(regeln.CRITICAL, regeln.CRITICAL, parry=True),
            (regeln.HIT, False, False),
        )

    def test_best_defence(self):
        self.assertEqual(regeln.best_defence(dodge=40, parry=35), ("dodge", 40))
        self.assertEqual(regeln.best_defence(dodge=30, parry=35), ("parry", 35))
        self.assertEqual(regeln.best_defence(dodge=35, parry=35), ("parry", 35))

    def test_max_damage(self):
        self.assertEqual(regeln.max_damage((1, 8, 0), (0, 0)), 8)
        self.assertEqual(regeln.max_damage((1, 4, 1), (1, 6)), 11)
        self.assertEqual(regeln.max_damage((2, 8, 0), (2, 6)), 28)
        self.assertEqual(regeln.max_damage((1, 4, 0), (-1, 6)), 3)
        self.assertEqual(regeln.max_damage((1, 1, 0), (-1, 6)), 1)

    def test_damage_taken(self):
        self.assertEqual(regeln.damage_taken(6, 3, 0), 9)
        self.assertEqual(regeln.damage_taken(6, 3, 2), 7)
        self.assertEqual(regeln.damage_taken(2, -5, 0), 1)  # ein Treffer richtet mindestens 1 an
        self.assertEqual(regeln.damage_taken(2, -5, 2), 0)  # die Rüstung kann alles abfangen
        self.assertEqual(regeln.damage_taken(3, 0, 6), 0)

    def test_recovery_interval(self):
        expected = {1: 120, 4: 120, 5: 60, 8: 60, 9: 40, 12: 40, 14: 30, 16: 30, 18: 24, 24: 20}
        for characteristic, seconds in expected.items():
            with self.subTest(characteristic=characteristic):
                self.assertEqual(regeln.recovery_interval(characteristic), seconds)
        self.assertEqual(regeln.recovery_interval(0), 120)
        self.assertEqual(regeln.recovery_interval(4000), 1)


class TestGrowth(SimpleTestCase):
    """Erfahrung, Stufen und das Steigern."""

    def test_xp_for_next(self):
        expected = {1: 100, 2: 150, 3: 225, 4: 338, 5: 506, 9: 2563, 19: 147789}
        for level, need in expected.items():
            with self.subTest(level=level):
                self.assertEqual(regeln.xp_for_next(level), need)
        self.assertEqual(sum(regeln.xp_for_next(level) for level in range(1, 10)), 7489)

    def test_xp_award(self):
        self.assertEqual(regeln.xp_award(25, opponent_level=3, level=1), 25)
        self.assertEqual(regeln.xp_award(25, opponent_level=3, level=3), 25)
        self.assertEqual(regeln.xp_award(25, opponent_level=3, level=4), 20)
        self.assertEqual(regeln.xp_award(10, opponent_level=1, level=2), 8)
        self.assertEqual(regeln.xp_award(10, opponent_level=1, level=5), 2)
        # nie weniger als ein Zehntel, nie weniger als 1
        self.assertEqual(regeln.xp_award(10, opponent_level=1, level=6), 1)
        self.assertEqual(regeln.xp_award(100, opponent_level=1, level=50), 10)
        # geteilt
        self.assertEqual(regeln.xp_award(25, opponent_level=3, level=1, sharers=2), 12)
        self.assertEqual(regeln.xp_award(10, opponent_level=1, level=1, sharers=4), 2)
        # wer nichts wert ist, bringt nichts
        self.assertEqual(regeln.xp_award(0, opponent_level=9, level=1), 0)

    def test_xp_loss(self):
        self.assertEqual(regeln.xp_loss(0), 0)
        self.assertEqual(regeln.xp_loss(3), 0)
        self.assertEqual(regeln.xp_loss(90), 22)

    def test_skill_step(self):
        expected = {
            0: (5, 1),
            25: (30, 1),
            26: (31, 2),
            50: (55, 2),
            62: (67, 3),
            75: (80, 3),
            76: (81, 5),
            94: (99, 5),
            95: (100, 10),
            99: (100, 10),
            100: None,
        }
        for value, step in expected.items():
            with self.subTest(value=value):
                self.assertEqual(regeln.skill_step(value), step)

    def test_from_sixty_to_master_costs_thirty_seven(self):
        value, total = 60, 0
        while step := regeln.skill_step(value):
            value, cost = step
            total += cost
        self.assertEqual((value, total), (100, 37))

    def test_characteristic_cap(self):
        self.assertEqual(regeln.characteristic_cap("mensch", "str"), 21)
        self.assertEqual(regeln.characteristic_cap("elf", "dex"), 27)
        self.assertEqual(regeln.characteristic_cap("elf", "str"), 18)
        self.assertEqual(regeln.characteristic_cap("mensch", "siz"), 0)


class TestCrafts(SimpleTestCase):
    """Handwerk: Fertigkeiten, die durch Gebrauch wachsen."""

    def test_craft_cost(self):
        expected = {0: 1, 9: 1, 10: 2, 19: 2, 20: 3, 50: 6, 99: 10}
        for value, cost in expected.items():
            with self.subTest(value=value):
                self.assertEqual(regeln.craft_cost(value), cost)
        self.assertEqual(sum(regeln.craft_cost(value) for value in range(50)), 150)
        self.assertEqual(sum(regeln.craft_cost(value) for value in range(100)), 550)

    def test_craft_progress(self):
        self.assertEqual(regeln.craft_progress(0, 0, 0), (0, 0))
        self.assertEqual(regeln.craft_progress(0, 0, 1), (1, 0))
        self.assertEqual(regeln.craft_progress(0, 0, 3), (3, 0))
        # ab 10 % kostet jedes Prozent 2
        self.assertEqual(regeln.craft_progress(10, 0, 1), (10, 1))
        self.assertEqual(regeln.craft_progress(10, 1, 1), (11, 0))
        self.assertEqual(regeln.craft_progress(9, 0, 5), (12, 0))
        # bei 100 ist Schluss
        self.assertEqual(regeln.craft_progress(99, 9, 3), (100, 0))
        self.assertEqual(regeln.craft_progress(100, 0, 3), (100, 0))

    def test_every_attempt_but_a_fumble_teaches(self):
        self.assertEqual(
            regeln.CRAFT_XP,
            {regeln.CRITICAL: 3, regeln.SUCCESS: 2, regeln.FAILURE: 1, regeln.FUMBLE: 0},
        )
        self.assertEqual(set(regeln.HARVEST_QUALITY) | {regeln.FUMBLE}, set(regeln.CRAFT_XP))


class TestGuilds(SimpleTestCase):
    """Die Gilden, ihre Handwerke und wer welche Ausrüstung zerlegen darf."""

    def test_guilds(self):
        # Evennia schreibt Marken klein: Die Schlüssel müssen es schon sein,
        # sonst passt die Sperre nicht zur Marke an der Figur.
        self.assertEqual(
            {key: guild["name"] for key, guild in regeln.GUILDS.items()},
            {
                "jäger": "Jägergilde",
                "schneider": "Schneider",
                "schmiede": "Schmiede",
                "köche": "Köche",
                "alchemisten": "Alchemisten",
            },
        )
        # jedes Handwerk gehört zu genau einer Gilde
        owned = [craft for guild in regeln.GUILDS.values() for craft in guild["crafts"]]
        self.assertEqual(sorted(owned), sorted(regeln.CRAFTS))
        self.assertEqual(regeln.GUILDS["jäger"]["crafts"], ("hunting", "woodcutting", "huntcraft"))

    def test_crafts_of(self):
        self.assertEqual(regeln.crafts_of([]), [])
        self.assertEqual(regeln.crafts_of(["schmiede"]), ["mining", "smithing"])
        self.assertEqual(
            regeln.crafts_of(["jäger", "schmiede"]),
            ["hunting", "woodcutting", "huntcraft", "mining", "smithing"],
        )

    def test_guild_lock(self):
        self.assertEqual(regeln.guild_lock("jäger"), "cmd:tag(jäger, gilde)")

    def test_gear_guild(self):
        # Fernwaffen macht die Jägergilde, auch die Schleuder aus Leder
        self.assertEqual(regeln.gear_guild("holz", ranged=True), "jäger")
        self.assertEqual(regeln.gear_guild("leder", ranged=True), "jäger")
        # Rüstung aus Stoff und Leder die Schneider
        self.assertEqual(regeln.gear_guild("stoff"), "schneider")
        self.assertEqual(regeln.gear_guild("leder"), "schneider")
        # alles andere die Schmiede: Metall, Nahkampfwaffen aus Holz, Schilde
        self.assertEqual(regeln.gear_guild("eisen"), "schmiede")
        self.assertEqual(regeln.gear_guild("holz"), "schmiede")
        self.assertEqual(regeln.gear_guild(None), "schmiede")
