"""
Tests für das Herstellen: die Regeln dazu in `regeln.py`, die Rezepte in
`world/rezepte.py` und die Befehle `gerbe`, `fertige`, `nähe`, `schmelze`,
`schmiede`, `koche` und `braue` (`commands/herstellen.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase
from evennia.utils.test_resources import EvenniaCommandTest

from commands.herstellen import (
    CmdAbbrechen,
    CmdBraue,
    CmdFertige,
    CmdGerbe,
    CmdKoche,
    CmdNaehe,
    CmdSchmelze,
    CmdSchmiede,
    HerstellenCmdSet,
)

from . import prototypes, regeln, rezepte
from .testhilfe import spawn_at


class TestCraftingRules(SimpleTestCase):
    """Verben, Handwerke, fehlende Eingaben und Güte, ohne Datenbank."""

    def test_each_verb_trains_the_making_craft_of_its_guild(self):
        self.assertEqual(
            {verb: (rule["guild"], rule["craft"]) for verb, rule in regeln.CRAFTING.items()},
            {
                "gerbe": ("jäger", "huntcraft"),
                "fertige": ("jäger", "huntcraft"),
                "nähe": ("schneider", "tailoring"),
                "schmelze": ("schmiede", "smithing"),
                "schmiede": ("schmiede", "smithing"),
                "koche": ("köche", "cooking"),
                "braue": ("alchemisten", "alchemy"),
            },
        )
        for verb, rule in regeln.CRAFTING.items():
            with self.subTest(verb=verb):
                self.assertIn(rule["craft"], regeln.GUILDS[rule["guild"]]["crafts"])
                self.assertTrue(rule["infinitive"] and rule["you"])
        self.assertEqual(
            {
                key: regeln.CRAFTS[key]
                for key in ("huntcraft", "tailoring", "smithing", "cooking", "alchemy")
            },
            {
                "huntcraft": "Jagdhandwerk",
                "tailoring": "Schneidern",
                "smithing": "Schmieden",
                "cooking": "Kochen",
                "alchemy": "Alchemie",
            },
        )

    def test_tools_and_workshops_have_names(self):
        self.assertEqual(
            sorted(regeln.CRAFT_TOOLS),
            ["jagdmesser", "kessel", "kochtopf", "naehnadel", "schmiedehammer"],
        )
        self.assertEqual(sorted(regeln.WORKSHOPS), ["esse", "feuerstelle", "gerbbottich"])

    def test_missing_inputs(self):
        # je Ding die Liste seiner Marken; jedes Ding zählt nur einmal
        self.assertEqual(regeln.missing_inputs(["gemuese", "gemuese"], [["gemuese"]] * 2), [])
        self.assertEqual(
            regeln.missing_inputs(["gemuese", "gemuese", "kraut"], [["gemuese"], ["holz"]]),
            [("gemuese", 1), ("kraut", 1)],
        )
        self.assertEqual(regeln.missing_inputs(["holz", "holz"], []), [("holz", 2)])
        self.assertEqual(regeln.missing_inputs([], [["holz"]]), [])
        # ein Ding mit zwei Marken deckt nur einen Bedarf
        self.assertEqual(
            regeln.missing_inputs(["axt", "jagdmesser"], [["axt", "jagdmesser"]]),
            [("jagdmesser", 1)],
        )

    def test_quality_changes_food_and_potions(self):
        potion = {
            "nutrition": 0,
            "hydration": 40,
            "restores": {"hp": 3},
            "effect": {"name": "Heilung", "duration": 60, "regen": {"hp": 1}},
        }
        self.assertEqual(
            regeln.with_quality(potion, "erstklassig"),
            {
                "nutrition": 0,
                "hydration": 60,
                "restores": {"hp": 5},
                "effect": {"name": "Heilung", "duration": 90, "regen": {"hp": 1}},
            },
        )
        self.assertEqual(
            regeln.with_quality(potion, "minderwertig"),
            {
                "nutrition": 0,
                "hydration": 20,
                "restores": {"hp": 2},
                "effect": {"name": "Heilung", "duration": 30, "regen": {"hp": 1}},
            },
        )
        # ohne Güte und ohne solche Werte ändert sich nichts
        self.assertEqual(regeln.with_quality(potion, ""), {})
        self.assertEqual(regeln.with_quality({"nutrition": None}, "erstklassig"), {})
        # die Vorlage bleibt, wie sie war
        self.assertEqual(potion["effect"]["duration"], 60)


class TestRecipes(SimpleTestCase):
    """Die Rezepte als Daten, ohne Datenbank."""

    def test_first_recipes(self):
        self.assertEqual(
            {
                (recipe.verb, recipe.name): (
                    recipe.ingredients,
                    recipe.tools,
                    recipe.workshops,
                    recipe.output_prototypes,
                )
                for recipe in rezepte.RECIPES.values()
            },
            {
                ("gerbe", "leder"): ({"fell": 1}, (), ("gerbbottich",), ["LEDER"]),
                ("fertige", "kurzbogen"): (
                    {"holz": 2, "leder": 1},
                    ("jagdmesser",),
                    (),
                    ["KURZBOGEN"],
                ),
                ("nähe", "lederwams"): ({"leder": 3}, ("naehnadel",), (), ["LEDER_TORSO"]),
                ("schmelze", "eisen"): ({"eisenerz": 2}, (), ("esse",), ["EISEN"]),
                ("schmiede", "dolch"): ({"eisen": 1}, ("schmiedehammer",), ("esse",), ["DOLCH"]),
                ("koche", "gemüseeintopf"): (
                    {"gemuese": 2},
                    ("kochtopf",),
                    ("feuerstelle",),
                    ["GEMUESEEINTOPF"],
                ),
                ("koche", "kräutersuppe"): (
                    {"gemuese": 1, "kraut": 1},
                    ("kochtopf",),
                    ("feuerstelle",),
                    ["KRAEUTERSUPPE"],
                ),
                ("braue", "heiltrank"): ({"kraut": 2}, ("kessel",), (), ["HEILTRANK"]),
            },
        )

    def test_recipes_are_consistent(self):
        for recipe in rezepte.RECIPES.values():
            with self.subTest(recipe=recipe.name):
                self.assertIn(recipe.verb, regeln.CRAFTING)
                self.assertEqual(recipe.name, recipe.name.lower())
                for material in recipe.ingredients:
                    self.assertIn(material, regeln.MATERIALS)
                for tool in recipe.tools:
                    self.assertIn(tool, regeln.CRAFT_TOOLS)
                for workshop in recipe.workshops:
                    self.assertIn(workshop, regeln.WORKSHOPS)
                for key in recipe.output_prototypes:
                    self.assertTrue(hasattr(prototypes, key), key)
                # was das Contrib liest
                self.assertEqual(
                    sorted(recipe.consumable_tags),
                    sorted(tag for tag, count in recipe.ingredients.items() for _ in range(count)),
                )
                self.assertEqual(recipe.tool_tags, [*recipe.tools, *recipe.workshops])
                self.assertFalse(recipe.exact_consumables)
                self.assertFalse(recipe.exact_tools)

    def test_recipes_of_a_verb(self):
        self.assertEqual(
            [recipe.name for recipe in rezepte.recipes_of("koche")],
            ["gemüseeintopf", "kräutersuppe"],
        )
        self.assertEqual(rezepte.recipes_of("hacke"), [])

    def test_find(self):
        cook = rezepte.recipes_of("koche")
        self.assertEqual([r.name for r in rezepte.find(cook, "Gemüseeintopf")], ["gemüseeintopf"])
        self.assertEqual([r.name for r in rezepte.find(cook, "kräuter")], ["kräutersuppe"])
        self.assertEqual([r.name for r in rezepte.find(cook, "suppe")], ["kräutersuppe"])
        self.assertEqual(len(rezepte.find(cook, "e")), 2)
        self.assertEqual(rezepte.find(cook, "dolch"), [])

    def test_summary(self):
        self.assertEqual(
            rezepte.Kraeutersuppe.summary(),
            "Kräutersuppe: 1× Gemüse, 1× Kräuter; Werkzeug: Kochtopf; Werkstatt: Feuerstelle",
        )
        self.assertEqual(rezepte.Leder.summary(), "Leder: 1× Fell; Werkstatt: Gerbbottich")

    def test_every_verb_has_a_recipe(self):
        for verb in regeln.CRAFTING:
            self.assertTrue(rezepte.recipes_of(verb), verb)

    def test_things_for_crafting(self):
        for key, tag in (
            ("KOCHTOPF", "kochtopf"),
            ("KESSEL", "kessel"),
            ("NAEHNADEL", "naehnadel"),
            ("SCHMIEDEHAMMER", "schmiedehammer"),
            ("DOLCH", "jagdmesser"),
            ("FEUERSTELLE", "feuerstelle"),
            ("ESSE", "esse"),
            ("GERBBOTTICH", "gerbbottich"),
        ):
            self.assertIn((tag, "crafting_tool"), getattr(prototypes, key)["tags"], key)
        for key in ("FEUERSTELLE", "ESSE", "GERBBOTTICH"):
            self.assertIn("get:false()", getattr(prototypes, key)["locks"], key)
        for key, material in (
            ("LEDER", "leder"),
            ("EISEN", "eisen"),
            ("RATTENFELL", "fell"),
            # die Fledermaus gibt Fell; Leder entsteht erst durch Gerben
            ("FLEDERMAUSFLUEGEL", "fell"),
        ):
            self.assertEqual(
                getattr(prototypes, key)["tags"], [(material, "crafting_material")], key
            )


class TestCrafting(EvenniaCommandTest):
    """Herstellen mit Datenbank."""

    def setUp(self):
        super().setUp()
        # ohne Warten: Jeder Schritt folgt sofort auf den vorigen
        patcher = patch(
            "commands.herstellen.delay", side_effect=lambda _time, func, *a, **kw: func(*a, **kw)
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def join(self, *guilds):
        """Setzt `char1` in Gilden, wie `tag me = <gilde>:gilde` im Spiel."""
        for guild in guilds:
            self.char1.tags.add(guild, category="gilde")

    def give(self, *prototype_keys):
        """Legt `char1` Dinge ins Inventar."""
        return [spawn_at(key, self.char1) for key in prototype_keys]

    def names(self):
        """Was `char1` bei sich trägt, mit Artikel, sortiert."""
        return sorted(
            obj.get_numbered_name(1, self.char1, return_string=True) for obj in self.char1.contents
        )

    def cook(self, roll, skill=50):
        """Kocht einen Gemüseeintopf mit festem Wurf."""
        self.join("köche")
        self.char1.db.crafts = {"cooking": (skill, 0)}
        self.give("GEMUESE", "GEMUESE", "KOCHTOPF")
        spawn_at("FEUERSTELLE", self.room1)
        with patch("typeclasses.characters.roll", return_value=roll):
            self.char1.execute_cmd("koche gemüseeintopf")
        return [obj for obj in self.char1.contents if obj.key == "Gemüseeintopf"]

    def test_only_members_have_the_verbs(self):
        commands = {cmd.key: cmd for cmd in HerstellenCmdSet().commands}
        self.assertEqual(sorted(commands), sorted([*regeln.CRAFTING, "abbrechen"]))
        self.assertTrue(commands["abbrechen"].access(self.char2, "cmd"))
        for verb, rule in regeln.CRAFTING.items():
            self.assertFalse(commands[verb].access(self.char2, "cmd"), verb)
        self.join("köche")
        self.assertTrue(commands["koche"].access(self.char1, "cmd"))
        self.assertFalse(commands["braue"].access(self.char1, "cmd"))

    def test_without_name_the_verb_lists_its_recipes(self):
        self.call(
            CmdKoche(),
            "",
            "Mit „koche“ kannst du herstellen:\n"
            "  Gemüseeintopf: 2× Gemüse; Werkzeug: Kochtopf; Werkstatt: Feuerstelle\n"
            "  Kräutersuppe: 1× Gemüse, 1× Kräuter; Werkzeug: Kochtopf; Werkstatt: Feuerstelle",
        )

    def test_unknown_and_ambiguous_recipe(self):
        self.call(CmdKoche(), "dolch", "Ein Rezept 'dolch' gibt es für „koche“ nicht.")
        self.call(CmdKoche(), "e", "Welches Rezept meinst du: Gemüseeintopf oder Kräutersuppe?")

    def test_missing_inputs_are_named_and_nothing_is_used_up(self):
        self.give("GEMUESE", "HOLZ")
        self.call(
            CmdKoche(),
            "gemüseeintopf",
            "Dafür fehlt dir noch: 1× Gemüse, Kochtopf, Feuerstelle.",
        )
        self.assertEqual(self.names(), ["ein Gemüse", "ein Holz"])
        self.assertEqual(self.char1.craft_state("cooking"), (0, 0))

    def test_tool_must_be_carried_and_workshop_in_the_room(self):
        self.give("GEMUESE", "GEMUESE")
        # der Topf am Boden zählt nicht, die Feuerstelle im Raum schon
        spawn_at("KOCHTOPF", self.room1)
        spawn_at("FEUERSTELLE", self.room1)
        self.call(CmdKoche(), "gemüseeintopf", "Dafür fehlt dir noch: Kochtopf.")

    def test_a_workshop_stays_where_it_is(self):
        hearth = spawn_at("FEUERSTELLE", self.room1)
        self.assertFalse(hearth.access(self.char2, "get"))
        self.assertTrue(spawn_at("KOCHTOPF", self.room1).access(self.char2, "get"))

    def test_success(self):
        seen = []
        self.char2.msg = lambda text=None, **kwargs: seen.append(str(text))
        self.give("HOLZ", "KRAUT")
        (stew,) = self.cook(40)
        # verbraucht ist nur, was das Rezept braucht; Werkzeug bleibt
        self.assertEqual(
            self.names(), ["ein Gemüseeintopf", "ein Holz", "ein Kochtopf", "ein Kraut"]
        )
        self.assertEqual(stew.db.nutrition, prototypes.GEMUESEEINTOPF["nutrition"])
        self.assertEqual(self.char1.craft_state("cooking"), (50, 2))
        # die Mühe zählt nach der Dauer des Rezepts
        self.assertEqual(rezepte.Gemueseeintopf.duration, regeln.CRAFT_DURATION)

    def test_messages(self):
        self.join("köche")
        self.give("GEMUESE", "GEMUESE", "KOCHTOPF")
        spawn_at("FEUERSTELLE", self.room1)
        with patch("typeclasses.characters.roll", return_value=5):
            self.call(
                CmdKoche(),
                "gemüse",
                "Du setzt den Kochtopf auf die Feuerstelle.|Du gibst Gemüse in den Topf."
                "|Du rührst um.|Du kochst, aber es gerät dir schlecht: Du erhältst einen minderwertigen"
                " Gemüseeintopf.|Kochen steigt auf 1 %.",
            )

    def test_quality_follows_the_outcome(self):
        base = prototypes.GEMUESEEINTOPF["nutrition"]
        (stew,) = self.cook(44)
        self.assertEqual(
            stew.get_numbered_name(1, self.char1)[0], "ein erstklassiger Gemüseeintopf"
        )
        self.assertEqual(stew.db.nutrition, int(base * 1.5 + 0.5))
        stew.delete()
        (stew,) = self.cook(60)
        self.assertEqual(
            stew.get_numbered_name(1, self.char1)[0], "ein minderwertiger Gemüseeintopf"
        )
        self.assertEqual(stew.db.nutrition, int(base * 0.5 + 0.5))

    def test_a_good_piece_gives_experience(self):
        self.cook(40)
        self.assertEqual(self.char1.xp, 2)
        # Minderwertiges und Patzer bringen nichts
        self.cook(60)
        self.cook(99)
        self.assertEqual(self.char1.xp, 2)
        # auf höherer Stufe ist das einfache Rezept weniger wert
        self.char1.level = 5
        self.char1.xp = 0
        self.cook(40)
        self.assertEqual(self.char1.xp, 1)

    def test_gathering_gives_no_experience(self):
        from commands.handwerk import CmdErnte

        self.join("köche")
        self.char1.db.crafts = {"harvesting": (50, 0)}
        spawn_at("GEMUESEVORKOMMEN", self.room1)
        with patch("typeclasses.characters.roll", return_value=40):
            self.call(CmdErnte(), "Gemüsevorkommen", "Du erntest und gewinnst ein Gemüse.")
        self.assertEqual(self.char1.xp, 0)

    def test_fumble_uses_up_the_ingredients(self):
        self.assertEqual(self.cook(99), [])
        self.assertEqual(self.names(), ["ein Kochtopf"])

    def test_effect_lasts_longer_with_quality(self):
        self.join("köche")
        self.char1.db.crafts = {"cooking": (50, 0)}
        self.give("GEMUESE", "KRAUT", "KOCHTOPF")
        spawn_at("FEUERSTELLE", self.room1)
        with patch("typeclasses.characters.roll", return_value=44):
            self.char1.execute_cmd("koche kräutersuppe")
        (soup,) = [obj for obj in self.char1.contents if obj.key == "Kräutersuppe"]
        effect = prototypes.KRAEUTERSUPPE["effect"]
        self.assertEqual(soup.db.effect["duration"], int(effect["duration"] * 1.5 + 0.5))
        self.assertEqual(soup.db.effect["needs"], effect["needs"])

    def test_not_in_combat(self):
        self.join("köche")
        self.give("GEMUESE", "GEMUESE", "KOCHTOPF")
        spawn_at("FEUERSTELLE", self.room1)
        self.char2.db.combat_target = self.char1
        self.call(CmdKoche(), "gemüseeintopf", "Mitten im Kampf hast du dafür keine Hand frei.")
        self.assertEqual(len(self.char1.contents), 3)

    def test_every_recipe_can_be_made(self):
        commands = {
            "gerbe": CmdGerbe,
            "fertige": CmdFertige,
            "nähe": CmdNaehe,
            "schmelze": CmdSchmelze,
            "schmiede": CmdSchmiede,
            "koche": CmdKoche,
            "braue": CmdBraue,
        }
        materials = {
            "fell": "RATTENFELL",
            "holz": "HOLZ",
            "leder": "LEDER",
            "eisenerz": "EISENERZ",
            "eisen": "EISEN",
            "gemuese": "GEMUESE",
            "kraut": "KRAUT",
        }
        tools = {
            "jagdmesser": "DOLCH",
            "naehnadel": "NAEHNADEL",
            "schmiedehammer": "SCHMIEDEHAMMER",
            "kochtopf": "KOCHTOPF",
            "kessel": "KESSEL",
        }
        for recipe in rezepte.RECIPES.values():
            with self.subTest(recipe=recipe.name):
                for obj in [*self.char1.contents, *self.room1.contents]:
                    if obj not in (self.char1, self.char2):
                        obj.delete()
                self.char1.db.crafts = {regeln.CRAFTING[recipe.verb]["craft"]: (50, 0)}
                for tag in recipe.consumable_tags:
                    self.give(materials[tag])
                for tag in recipe.tools:
                    self.give(tools[tag])
                for tag in recipe.workshops:
                    spawn_at(tag.upper(), self.room1)
                carried = len(self.char1.contents)
                with patch("typeclasses.characters.roll", return_value=40):
                    text = self.call(commands[recipe.verb](), recipe.name, "Du ")
                self.assertIn(f"|Du {regeln.CRAFTING[recipe.verb]['you']} und erhältst", text)
                # Zutaten weg, ein Erzeugnis dazu
                self.assertEqual(
                    len(self.char1.contents), carried - len(recipe.consumable_tags) + 1
                )
                made = [
                    obj
                    for obj in self.char1.contents
                    if obj.key == getattr(prototypes, recipe.output_prototypes[0])["key"]
                ]
                self.assertTrue(made)

    def test_a_ruined_piece_counts_as_material(self):
        # ein zerlegtes Schwert ist Eisen wie ein Barren
        self.join("schmiede")
        self.char1.db.crafts = {"smithing": (50, 0)}
        sword = spawn_at("KURZSCHWERT", self.char1)
        sword.ruin()
        self.give("SCHMIEDEHAMMER")
        spawn_at("ESSE", self.room1)
        with patch("typeclasses.characters.roll", return_value=40):
            text = self.call(CmdSchmiede(), "dolch", "Du erhitzt Eisen in der Esse.")
        self.assertIn("|Du schmiedest und erhältst einen Dolch.", text)
        self.assertEqual(self.names(), ["ein Dolch", "ein Schmiedehammer"])

    def test_fertige_leaves_fertigkeiten_alone(self):
        # beide Befehle beginnen gleich; jeder muss seinen eigenen treffen
        self.join("jäger")
        seen = []
        self.char1.msg = lambda text=None, **kwargs: seen.append(
            str(text[0] if isinstance(text, tuple) else text)
        )
        self.char1.execute_cmd("fertigkeiten")
        self.assertIn("Jagdhandwerk", seen[-1])
        self.char1.execute_cmd("fertige")
        self.assertIn("Mit „fertige“ kannst du herstellen:", seen[-1])
        self.char1.execute_cmd("fertige kurzbogen")
        self.assertEqual(seen[-1], "Dafür fehlt dir noch: 2× Holz, 1× Leder, Jagdmesser.")

    def test_help_texts(self):
        for cmd in HerstellenCmdSet().commands:
            if cmd.key == "abbrechen":
                continue
            with self.subTest(cmd=cmd.key):
                self.assertIn(f"Verwendung:\n      {cmd.key}\n", cmd.__doc__)
                self.assertNotIn("{", cmd.__doc__)

    def test_guild_members_see_exactly_what_happens(self):
        seen2, seen3 = [], []
        self.char2.msg = lambda text=None, **kwargs: seen2.append(str(text))
        char3 = spawn_at(
            {"typeclass": "typeclasses.characters.Character", "key": "Dritte"}, self.room1
        )
        char3.msg = lambda text=None, **kwargs: seen3.append(str(text))
        self.char2.tags.add("köche", category="gilde")
        char3.tags.add("alchemisten", category="gilde")
        self.give("KRAUT")
        self.join("köche")
        self.give("GEMUESE", "KOCHTOPF")
        spawn_at("FEUERSTELLE", self.room1)
        self.char1.db.crafts = {"cooking": (50, 0)}
        with patch("typeclasses.characters.roll", return_value=40):
            self.char1.execute_cmd("koche kräutersuppe")
        self.assertEqual(
            seen2,
            [
                "Char setzt einen Kochtopf auf die Feuerstelle.",
                "Char gibt Gemüse und Kräuter in den Topf.",
                "Char rührt im Topf: Kräutersuppe.",
            ],
        )
        self.assertEqual(
            seen3,
            [
                "Char hantiert an der Feuerstelle.",
                "Char gibt etwas in einen Topf.",
                "Char rührt in einem Topf.",
            ],
        )

    def test_contrib_finds_the_recipes(self):
        from django.conf import settings

        self.assertEqual(settings.CRAFT_RECIPE_MODULES, ["world.rezepte"])


class TestMakingTakesTime(EvenniaCommandTest):
    """Der Ablauf in Schritten: Dauer, Abbruch, nichts verbraucht."""

    def setUp(self):
        super().setUp()
        # die Zeitgeber sammeln statt warten; `tick` löst den nächsten aus
        self.pending = []
        patcher = patch(
            "commands.herstellen.delay",
            side_effect=lambda time, func, *a, **kw: self.pending.append((time, func)),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.seen = []
        self.char1.msg = lambda text=None, **kwargs: self.seen.append(
            str(text[0] if isinstance(text, tuple) else text)
        )
        self.char1.tags.add("köche", category="gilde")
        self.char1.db.crafts = {"cooking": (50, 0)}
        for key in ("GEMUESE", "GEMUESE", "KOCHTOPF"):
            spawn_at(key, self.char1)
        self.hearth = spawn_at("FEUERSTELLE", self.room1)

    def tick(self):
        """Löst den wartenden Zeitgeber aus."""
        _time, func = self.pending.pop(0)
        func()

    def carried(self):
        """Die Namen dessen, was `char1` trägt, sortiert."""
        return sorted(obj.key for obj in self.char1.contents)

    def test_steps_are_spread_over_the_duration(self):
        self.char1.execute_cmd("koche gemüseeintopf")
        # der erste Schritt sofort, die Zutaten noch da
        self.assertEqual(self.seen, ["Du setzt den Kochtopf auf die Feuerstelle."])
        self.assertEqual(self.carried(), ["Gemüse", "Gemüse", "Kochtopf"])
        self.assertEqual([time for time, _func in self.pending], [regeln.CRAFT_DURATION / 3])
        self.tick()
        self.tick()
        self.assertEqual(self.seen[-1], "Du rührst um.")
        self.assertEqual(self.carried(), ["Gemüse", "Gemüse", "Kochtopf"])
        self.assertEqual(self.char1.craft_state("cooking"), (50, 0))
        # erst nach dem letzten Abstand fällt die Probe
        with patch("typeclasses.characters.roll", return_value=40):
            self.tick()
        self.assertEqual(
            self.seen[-2:],
            ["Du kochst und erhältst einen Gemüseeintopf.", "Du gewinnst 2 Erfahrung."],
        )
        self.assertEqual(self.carried(), ["Gemüseeintopf", "Kochtopf"])
        self.assertEqual(self.pending, [])
        self.assertIsNone(self.char1.ndb.making)

    def test_equipment_takes_longer(self):
        self.assertEqual(rezepte.Dolch.duration, 20)
        self.assertEqual(rezepte.Kurzbogen.duration, 20)
        self.assertEqual(rezepte.Lederwams.duration, 20)

    def test_only_one_at_a_time(self):
        self.char1.execute_cmd("koche gemüseeintopf")
        self.char1.execute_cmd("koche gemüseeintopf")
        self.assertEqual(
            self.seen[-1], "Du bist schon bei der Arbeit. Mit „abbrechen“ hörst du auf."
        )
        self.assertEqual(len(self.pending), 1)

    def test_abbrechen(self):
        self.call(CmdAbbrechen(), "", "Du stellst gerade nichts her.")
        self.char1.execute_cmd("koche gemüseeintopf")
        self.char1.execute_cmd("brich ab")
        self.assertEqual(self.seen[-1], "Du brichst die Arbeit ab.")
        self.assertIsNone(self.char1.ndb.making)
        self.assertEqual(self.carried(), ["Gemüse", "Gemüse", "Kochtopf"])
        # ein Zeitgeber, der doch noch feuert, tut nichts mehr
        count = len(self.seen)
        self.tick()
        self.assertEqual(len(self.seen), count)
        self.assertEqual(self.char1.craft_state("cooking"), (50, 0))

    def test_walking_away_stops_it(self):
        self.char1.execute_cmd("koche gemüseeintopf")
        self.char1.move_to(self.room2)
        self.assertIn("Du gehst weg und brichst die Arbeit ab.", self.seen)
        self.assertIsNone(self.char1.ndb.making)
        self.assertEqual(self.carried(), ["Gemüse", "Gemüse", "Kochtopf"])

    def test_combat_stops_it(self):
        self.char1.execute_cmd("koche gemüseeintopf")
        self.char2.db.combat_target = self.char1
        self.tick()
        self.assertEqual(self.seen[-1], "Im Kampf brichst du die Arbeit ab.")
        self.assertIsNone(self.char1.ndb.making)

    def test_losing_something_stops_it(self):
        self.char1.execute_cmd("koche gemüseeintopf")
        self.hearth.delete()
        self.tick()
        self.assertEqual(self.seen[-1], "Dir fehlt jetzt: Feuerstelle. Du brichst die Arbeit ab.")
        self.assertEqual(self.carried(), ["Gemüse", "Gemüse", "Kochtopf"])

    def test_effort_follows_the_duration(self):
        self.char1.execute_cmd("koche gemüseeintopf")
        with patch.object(type(self.char1), "spend") as spend:
            with patch("typeclasses.characters.roll", return_value=40):
                while self.pending:
                    self.tick()
        spend.assert_called_once_with(regeln.CRAFT_DURATION)


class TestRealTimer(EvenniaCommandTest):
    """Mit Evennias echtem Zeitgeber: anmelden und wieder abmelden."""

    def test_the_timer_is_set_and_cancelled(self):
        self.char1.tags.add("köche", category="gilde")
        for key in ("GEMUESE", "GEMUESE", "KOCHTOPF"):
            spawn_at(key, self.char1)
        spawn_at("FEUERSTELLE", self.room1)
        self.char1.execute_cmd("koche gemüseeintopf")
        task = self.char1.ndb.making.task
        self.assertTrue(task.active())
        self.char1.execute_cmd("abbrechen")
        self.assertFalse(task.active())
        self.assertIsNone(self.char1.ndb.making)


class TestSteps(SimpleTestCase):
    """Die Schritte der Rezepte als Daten, ohne Datenbank."""

    def test_every_verb_has_steps_in_three_versions(self):
        self.assertEqual(sorted(rezepte.STEPS), sorted(regeln.CRAFTING))
        for recipe in rezepte.RECIPES.values():
            with self.subTest(recipe=recipe.name):
                steps = recipe.step_texts()
                self.assertTrue(steps)
                for you, member, other in steps:
                    self.assertTrue(you.startswith("Du "))
                    for text in (you, member, other):
                        self.assertNotIn("{", text)
                    # die nichtssagende Fassung verrät weder Zutat noch Erzeugnis
                    self.assertNotIn(recipe.label(), other)

    def test_a_recipe_can_bring_its_own_steps(self):
        class Probe(rezepte.Heiltrank):
            name = "probetrank"
            steps = (("Du zerreibst {zutaten}.", "zerreibt {zutaten}.", "zerreibt etwas."),)

        self.addCleanup(rezepte.RECIPES.pop, "probetrank")
        self.assertEqual(
            Probe.step_texts(), [("Du zerreibst Kräuter.", "zerreibt Kräuter.", "zerreibt etwas.")]
        )

    def test_recipe_xp(self):
        # nur Gelungenes zählt
        self.assertEqual(regeln.recipe_xp(regeln.SUCCESS, 4, 1, 1), 4)
        self.assertEqual(regeln.recipe_xp(regeln.CRITICAL, 4, 1, 1), 4)
        self.assertEqual(regeln.recipe_xp(regeln.FAILURE, 4, 1, 1), 0)
        self.assertEqual(regeln.recipe_xp(regeln.FUMBLE, 4, 1, 1), 0)
        # je Stufe über dem Rezept zwei Zehntel weniger, mindestens ein Zehntel
        self.assertEqual(regeln.recipe_xp(regeln.SUCCESS, 10, 1, 3), 6)
        self.assertEqual(regeln.recipe_xp(regeln.SUCCESS, 10, 1, 9), 1)
        self.assertEqual(regeln.recipe_xp(regeln.SUCCESS, 10, 3, 1), 10)

    def test_recipes_are_worth_less_than_a_rat(self):
        self.assertEqual(
            {recipe.name: recipe.xp_value for recipe in rezepte.RECIPES.values()},
            {
                "leder": 2,
                "kurzbogen": 4,
                "lederwams": 4,
                "eisen": 2,
                "dolch": 4,
                "gemüseeintopf": 2,
                "kräutersuppe": 3,
                "heiltrank": 3,
            },
        )
        for recipe in rezepte.RECIPES.values():
            self.assertEqual(recipe.level, 1, recipe.name)

    def test_need_cost_takes_seconds(self):
        self.assertEqual(regeln.need_cost("food", 60), regeln.need_cost("food", "gather"))
