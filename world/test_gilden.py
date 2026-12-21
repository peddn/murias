"""
Tests für den Beitritt zu einer Gilde: die Regel (`regeln.join_problem`),
die Gildenmeister (`GuildMaster` in `typeclasses/npcs.py`,
`world/nereid/npcs/gilden.py`) und ihre festen Plätze in der Wildnis.

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase
from evennia.contrib.grid import wilderness
from evennia.utils import create
from evennia.utils.search import search_tag
from evennia.utils.test_resources import EvenniaCommandTest

from commands.default_cmdsets import CharacterCmdSet
from typeclasses.npcs import GuildMaster

from . import bestaende, prototypes, regeln
from .nereid import bestaende as nereid_bestaende
from .nereid.npcs import gilden
from .testhilfe import NeutralTexts, spawn_at
from .wildlands.rooms import WildlandsMapProvider
from .wildlands.world import get_world


class TestJoinRules(SimpleTestCase):
    """Die Regel für den Beitritt und die Daten der Gildenmeister, ohne Datenbank."""

    def test_join_problem(self):
        self.assertEqual(regeln.MAX_GUILDS, 2)
        self.assertEqual(regeln.join_problem([], "köche"), "")
        self.assertEqual(regeln.join_problem(["jäger"], "köche"), "")
        self.assertEqual(
            regeln.join_problem(["köche"], "köche"), "Du bist schon Mitglied der Köche."
        )
        self.assertEqual(
            regeln.join_problem(["jäger", "schmiede"], "köche"),
            "Du gehörst schon 2 Gilden an; mehr geht nicht.",
        )
        self.assertEqual(regeln.join_problem([], "diebe"), "Diese Gilde gibt es nicht.")

    def test_one_master_for_every_guild(self):
        masters = [
            cls
            for cls in vars(gilden).values()
            if isinstance(cls, type) and issubclass(cls, GuildMaster) and cls is not GuildMaster
        ]
        self.assertEqual(sorted(cls.guild for cls in masters), sorted(regeln.GUILDS))
        for cls in masters:
            with self.subTest(master=cls.__name__):
                self.assertTrue(cls.triggers)
                self.assertIn(regeln.GUILDS[cls.guild]["name"], cls.desc)
                self.assertFalse(cls.attackable)
        # zu jedem ein Prototyp
        keys = [name for name in vars(prototypes) if name.startswith("GILDENMEISTER_")]
        self.assertEqual(len(keys), len(regeln.GUILDS))
        self.assertEqual(
            sorted(getattr(prototypes, key)["typeclass"].rsplit(".", 1)[1] for key in keys),
            sorted(cls.__name__ for cls in masters),
        )

    def test_they_stand_at_fixed_fields_of_the_wilderness(self):
        world = get_world("world.nereid")
        rules = [rule for rule in nereid_bestaende.RULES if rule["wild"].get("field")]
        self.assertEqual(len(rules), len(regeln.GUILDS))
        fields = set()
        for rule in rules:
            with self.subTest(rule=rule["key"]):
                self.assertTrue(rule["fixed"])
                self.assertEqual(rule["count"], 1)
                self.assertTrue(hasattr(prototypes, rule["prototype"]))
                field = rule["wild"]["field"]
                self.assertTrue(world.is_valid(field))
                self.assertFalse(world.get_biome(field).is_portal)
                fields.add(field)
        # jeder an einem eigenen Feld
        self.assertEqual(len(fields), len(rules))

    def test_wild_fixed(self):
        rule = bestaende.wild_fixed("probe", "KOBOLD", "nereid", [3, 4], delay=120)
        self.assertEqual(
            (rule["key"], rule["count"], rule["delay"], rule["fixed"]),
            ("wild_nereid_probe", 1, 120, True),
        )
        self.assertEqual(rule["wild"]["field"], (3, 4))


class TestGuildMasters(NeutralTexts, EvenniaCommandTest):
    """Der Beitritt im Gespräch, mit Datenbank."""

    def setUp(self):
        super().setUp()
        patcher = patch("world.npcs.delay", side_effect=lambda _time, func, *a, **kw: func())
        patcher.start()
        self.addCleanup(patcher.stop)
        self.cook = spawn_at("GILDENMEISTER_KOECHE", self.room1)
        self.seen = []
        self.char1.msg = lambda text=None, **kwargs: self.seen.append(
            str(text[0] if isinstance(text, tuple) else text)
        )

    def say(self, text):
        """Spricht den Gildenmeister an."""
        self.char1.execute_cmd(f"sag zu gildenmeister {text}")

    def test_he_says_who_he_is(self):
        self.assertEqual(self.cook.get_numbered_name(1, None)[0], "ein Gildenmeister")
        self.assertEqual(self.cook.get_display_desc(self.char1), "Der Gildenmeister der Köche.")
        self.say("hallo")
        self.assertEqual(
            self.seen[-1],
            'Der Gildenmeister sagt: "Ich bin der Gildenmeister der Köche. Willst du beitreten?"',
        )
        # "Meister" findet ihn auch
        self.char1.execute_cmd("sag zum meister hallo")
        self.assertIn("Ich bin der Gildenmeister der Köche.", self.seen[-1])

    def test_joining_gives_the_commands_of_the_guild(self):
        commands = {cmd.key: cmd for cmd in CharacterCmdSet().commands}
        self.assertFalse(commands["koche"].access(self.char1, "cmd"))
        self.say("ich will beitreten")
        self.assertEqual(
            self.seen[-2:],
            ['Der Gildenmeister sagt: "Willkommen."', "|yDu bist jetzt Mitglied der Köche.|n"],
        )
        self.assertEqual(self.char1.guilds(), ["köche"])
        self.assertTrue(commands["koche"].access(self.char1, "cmd"))
        self.assertTrue(commands["ernte"].access(self.char1, "cmd"))
        self.assertFalse(commands["braue"].access(self.char1, "cmd"))
        # noch einmal: schon Mitglied
        self.say("ja")
        self.assertEqual(self.seen[-1], 'Der Gildenmeister sagt: "Du bist schon Mitglied."')
        self.say("hallo")
        self.assertEqual(self.seen[-1], 'Der Gildenmeister sagt: "Du bist Mitglied der Köche."')

    def test_at_most_two_guilds(self):
        self.char1.tags.add("jäger", category="gilde")
        self.say("beitreten")
        self.assertEqual(self.char1.guilds(), ["jäger", "köche"])
        smith = spawn_at("GILDENMEISTER_SCHMIEDE", self.room2)
        self.cook.delete()
        self.char1.location = self.room2
        self.say("beitreten")
        self.assertEqual(
            self.seen[-1],
            'Der Gildenmeister sagt: "Du gehörst schon 2 Gilden an. Mehr geht nicht."',
        )
        self.assertEqual(self.char1.guilds(), ["jäger", "köche"])
        self.assertTrue(smith.pk)

    def test_join_guild(self):
        self.assertEqual(self.char2.join_guild("schmiede"), "")
        self.assertEqual(self.char2.join_guild("schmiede"), "Du bist schon Mitglied der Schmiede.")
        self.assertEqual(self.char2.join_guild("köche"), "")
        self.assertEqual(
            self.char2.join_guild("jäger"), "Du gehörst schon 2 Gilden an; mehr geht nicht."
        )
        self.assertEqual(self.char2.guilds(), ["schmiede", "köche"])

    def test_he_cannot_be_attacked(self):
        from . import kampf

        self.assertEqual(
            kampf.start_attack(self.char1, self.cook),
            "Den Gildenmeister kannst du nicht angreifen.",
        )

    def test_the_manager_puts_them_on_their_fields(self):
        wilderness.create_wilderness(
            name="nereid", mapprovider=WildlandsMapProvider("world.nereid")
        )
        with patch("world.bestaende.collect_rules", return_value=[]):
            manager = create.create_script(bestaende.Bestaende, key="bestaende_probe")
        rules = [rule for rule in nereid_bestaende.RULES if rule["wild"].get("field")]
        placed = bestaende.tick(manager, now=100, rules=rules)
        self.assertEqual(sorted(placed), sorted(rule["key"] for rule in rules))
        script = wilderness.WildernessScript.objects.get(db_key="nereid")
        for rule in rules:
            (master,) = search_tag(rule["key"], category=bestaende.TAG_CATEGORY)
            self.assertIsInstance(master, GuildMaster)
            self.assertEqual(tuple(script.itemcoordinates[master]), rule["wild"]["field"])
        # sie bleiben, wo sie sind: kein zweiter kommt dazu
        self.assertEqual(bestaende.tick(manager, now=200, rules=rules), [])
        # auch wenn ein Spieler auf dem Feld steht, kommt ein fehlender zurück
        rule = rules[0]
        (master,) = search_tag(rule["key"], category=bestaende.TAG_CATEGORY)
        master.delete()
        wilderness.enter_wilderness(self.char1, coordinates=rule["wild"]["field"], name="nereid")
        with patch.object(type(self.char1), "has_account", True):
            self.assertEqual(bestaende.tick(manager, now=300, rules=rules), [rule["key"]])
