"""
Tests für die Quests (`world/quests.py`), den Befehl `quests` und Naldors
Auftrag im Keller.

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase
from evennia.utils import create
from evennia.utils.test_resources import EvenniaCommandTest

from commands.quests import CmdQuests
from typeclasses.money import money_of
from typeclasses.npcs import Npc

from . import kampf, npcs, quests
from .npcs import accepts, addressed, completes, gives, has, lacks, quest_is, says
from .quests import defeat, quest
from .testhilfe import NeutralTexts, spawn_at


class TestQuestRules(SimpleTestCase):
    """Beschreibung und Fortschritt, ohne Datenbank."""

    def test_description(self):
        entry = quest("probe_a", title="Probe", goal=defeat("RATTE", 3), xp=5, items=["HOLZ"])
        self.addCleanup(quests.QUESTS.pop, "probe_a")
        self.assertEqual(entry.goal, ("defeat", "ratte", 3))
        self.assertEqual((entry.xp, entry.lapis, entry.items, entry.texts), (5, 0, ("HOLZ",), {}))
        self.assertIs(quests.get("probe_a"), entry)
        self.assertIsNone(quests.get("gibt_es_nicht"))

    def test_advance(self):
        entry = quests.Quest("x", "X", defeat("RATTE", 2), 0, 0, (), {})
        self.assertEqual(quests.advance(entry, 0, ["ratte"]), (1, False))
        self.assertEqual(quests.advance(entry, 1, ["ratte"]), (2, True))
        # ein anderer Gegner zählt nicht
        self.assertEqual(quests.advance(entry, 1, ["riesenratte"]), (1, False))
        self.assertEqual(quests.advance(entry._replace(goal=None), 0, ["ratte"]), (0, False))

    def test_the_cellar_quest(self):
        entry = quests.get("keller")
        self.assertEqual(entry.goal, ("defeat", "riesenspinne", 1))
        # jede Quest gibt Erfahrung; diese dazu Lapis und Balsamico
        self.assertGreater(entry.xp, 0)
        self.assertGreater(entry.lapis, 0)
        self.assertEqual(entry.items, ("BALSAMICO",))
        self.assertTrue(entry.title)

    def test_every_quest_gives_experience(self):
        quests.load()
        for key, entry in quests.QUESTS.items():
            self.assertGreater(entry.xp, 0, key)


class Bote(Npc):
    """Ein NPC für die Tests, der eine Quest vergibt."""

    grammar = {"gender": "m", "plural": "Boten"}
    triggers = [
        addressed(
            "auftrag",
            when=quest_is("probe", None),
            steps=[says("Erschlage zwei Ratten."), accepts("probe")],
        ),
        addressed("auftrag", when=quest_is("probe", "accepted"), steps=[says("Noch nicht.")]),
        addressed(
            "auftrag", when=quest_is("probe", "done"), steps=[says("Gut."), completes("probe")]
        ),
        addressed("auftrag", steps=[says("Erledigt ist erledigt.")]),
        addressed("holz", when=has("HOLZ"), steps=[says("Du hast Holz.")]),
        addressed("holz", when=lacks("HOLZ"), steps=[gives("HOLZ")]),
    ]


class TestQuests(NeutralTexts, EvenniaCommandTest):
    """Quests mit Datenbank."""

    def setUp(self):
        super().setUp()
        quest(
            "probe",
            title="Rattenjagd",
            goal=defeat("RATTE", 2),
            xp=30,
            lapis=120,
            items=["BROT"],
            texts={"accepted": "Erschlage zwei Ratten.", "done": "Geh zum Boten."},
        )
        self.addCleanup(quests.QUESTS.pop, "probe")
        patcher = patch("world.npcs.delay", side_effect=lambda _time, func, *a, **kw: func())
        patcher.start()
        self.addCleanup(patcher.stop)
        create.create_object(Bote, key="Bote", location=self.room1)
        self.seen = []
        self.char1.msg = lambda text=None, **kwargs: self.seen.append(
            str(text[0] if isinstance(text, tuple) else text)
        )

    def kill(self, prototype="RATTE", winners=None):
        """Lässt `char1` (und andere) einen Gegner besiegen."""
        mob = spawn_at(prototype, self.room1)
        for winner in winners or [self.char1]:
            winner.db.combat_target = mob
        with patch("typeclasses.mobs.roll", return_value=100):
            kampf._defeat(mob, self.char1, self.room1)
        for winner in winners or [self.char1]:
            winner.attributes.remove("combat_target")

    def test_accept_progress_done_reward(self):
        ask = lambda: self.char1.execute_cmd("sag zu bote auftrag")
        self.assertIsNone(quests.state(self.char1, "probe"))
        ask()
        self.assertEqual(
            self.seen[-2:],
            ['Der Bote sagt: "Erschlage zwei Ratten."', "|yNeue Quest: Rattenjagd|n"],
        )
        self.assertEqual(quests.state(self.char1, "probe"), "accepted")
        ask()
        self.assertEqual(self.seen[-1], 'Der Bote sagt: "Noch nicht."')
        # ein anderer Gegner zählt nicht
        self.kill("RIESENRATTE")
        self.assertEqual(quests.progress(self.char1, "probe"), 0)
        self.kill()
        self.assertIn("|yQuest Rattenjagd: 1 von 2|n", self.seen)
        self.kill()
        self.assertIn("|yQuest erfüllt: Rattenjagd|n", self.seen)
        self.assertEqual(quests.state(self.char1, "probe"), "done")
        xp = self.char1.xp
        ask()
        self.assertEqual(
            self.seen[-5:],
            [
                'Der Bote sagt: "Gut."',
                "|yQuest abgeschlossen: Rattenjagd|n",
                "Du erhältst 120 Lapis.",
                "Du erhältst ein Brot.",
                "Du gewinnst 30 Erfahrung.",
            ],
        )
        self.assertEqual(quests.state(self.char1, "probe"), "rewarded")
        self.assertEqual(money_of(self.char1), 120)
        self.assertEqual(self.char1.xp, xp + 30)
        self.assertIn("Brot", [obj.key for obj in self.char1.contents])

    def test_the_reward_comes_once(self):
        quests.accept(self.char1, "probe")
        self.kill()
        self.kill()
        self.assertTrue(quests.reward(self.char1, "probe"))
        self.assertFalse(quests.reward(self.char1, "probe"))
        self.assertFalse(quests.accept(self.char1, "probe"))
        # weitere Siege ändern nichts mehr
        self.kill()
        self.assertEqual(quests.state(self.char1, "probe"), "rewarded")
        self.assertEqual(money_of(self.char1), 120)
        self.char1.execute_cmd("sag zu bote auftrag")
        self.assertEqual(self.seen[-1], 'Der Bote sagt: "Erledigt ist erledigt."')

    def test_no_reward_before_the_goal(self):
        quests.accept(self.char1, "probe")
        self.assertFalse(quests.reward(self.char1, "probe"))
        self.assertFalse(quests.reward(self.char2, "probe"))
        self.assertEqual(money_of(self.char1), 0)

    def test_a_victory_counts_for_everyone_who_fought(self):
        quests.accept(self.char1, "probe")
        quests.accept(self.char2, "probe")
        self.kill(winners=[self.char1, self.char2])
        self.assertEqual(quests.progress(self.char1, "probe"), 1)
        self.assertEqual(quests.progress(self.char2, "probe"), 1)
        # wer die Quest nicht angenommen hat, bekommt nichts gutgeschrieben
        self.char2.db.quests = None
        self.kill(winners=[self.char1, self.char2])
        self.assertIsNone(quests.state(self.char2, "probe"))

    def test_conditions_on_what_someone_carries(self):
        self.char1.execute_cmd("sag zu bote holz")
        self.assertEqual(self.seen[-1], "Der Bote gibt dir ein Holz.")
        self.char1.execute_cmd("sag zu bote holz")
        self.assertEqual(self.seen[-1], 'Der Bote sagt: "Du hast Holz."')
        # ohne den, der auslöst, greift kein Auslöser mit Bedingung
        self.assertIsNone(npcs.matching(Bote.triggers, "addressed", {"holz"}))

    def test_quests_command(self):
        self.call(CmdQuests(), "", "Du hast noch keine Quest angenommen.")
        quests.accept(self.char1, "probe")
        self.call(
            CmdQuests(), "", "Laufende Quests\n  Rattenjagd: Erschlage zwei Ratten. (0 von 2)"
        )
        self.kill()
        self.kill()
        self.call(CmdQuests(), "", "Laufende Quests\n  Rattenjagd: Geh zum Boten.")
        quests.reward(self.char1, "probe")
        self.call(CmdQuests(), "", "Abgeschlossen\n  Rattenjagd")

    def test_a_quest_without_goal_is_done_at_once(self):
        quest("probe_b", title="Botengang", xp=5)
        self.addCleanup(quests.QUESTS.pop, "probe_b")
        quests.accept(self.char1, "probe_b")
        self.assertEqual(quests.state(self.char1, "probe_b"), "done")


class TestCellarQuest(NeutralTexts, EvenniaCommandTest):
    """Naldors Auftrag von der Zusage bis zum Lohn."""

    def setUp(self):
        super().setUp()
        for target in ("world.npcs.delay", "typeclasses.npcs.delay"):
            patcher = patch(target, side_effect=lambda _time, func, *a, **kw: func(*a))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.naldor = spawn_at("WIRT", self.room1)
        self.seen = []
        self.char1.msg = lambda text=None, **kwargs: self.seen.append(
            str(text[0] if isinstance(text, tuple) else text)
        )

    def say(self, text):
        """Spricht Naldor an."""
        self.char1.execute_cmd(f"sag zu naldor {text}")

    def keys(self):
        """Wie viele Kellerschlüssel `char1` trägt."""
        return len([obj for obj in self.char1.contents if obj.key == "Schlüssel"])

    def test_from_promise_to_reward(self):
        # vor der Zusage gibt es keinen Schlüssel
        self.say("gib mir den schlüssel")
        self.assertEqual(self.keys(), 0)
        self.say("was ist im keller los")
        self.assertEqual(self.seen[-1], 'Naldor sagt: "Hilfst du mir?"')
        self.say("ich helfe dir")
        self.assertEqual(self.keys(), 1)
        self.assertEqual(quests.state(self.char1, "keller"), "accepted")
        self.assertIn("|yNeue Quest: Schädlinge im Keller|n", self.seen)
        # Ersatz nur, wenn man keinen Schlüssel trägt
        self.say("schlüssel")
        self.assertEqual(self.keys(), 1)
        for obj in list(self.char1.contents):
            obj.delete()
        self.say("schlüssel")
        self.assertEqual(self.keys(), 1)
        # der Sieg über die Riesenspinne wird gemerkt
        spider = spawn_at("RIESENSPINNE", self.room1)
        self.char1.db.combat_target = spider
        kampf._defeat(spider, self.char1, self.room1)
        self.assertEqual(quests.state(self.char1, "keller"), "done")
        entry = quests.get("keller")
        self.say("der keller ist sauber")
        self.assertEqual(quests.state(self.char1, "keller"), "rewarded")
        self.assertEqual(money_of(self.char1), entry.lapis)
        self.assertIn("Du erhältst einen edlen Balsamico.", self.seen)
        self.assertIn(f"Du gewinnst {entry.xp} Erfahrung.", self.seen)
        # danach gibt es weiter Schlüssel, aber keinen Lohn mehr
        for obj in list(self.char1.contents):
            if obj.key == "Schlüssel":
                obj.delete()
        self.say("schlüssel")
        self.assertEqual(self.keys(), 1)
        self.say("keller")
        self.assertEqual(money_of(self.char1), entry.lapis)

    def test_the_spider_drops_the_gem_and_traders_buy_it(self):
        spider = spawn_at("RIESENSPINNE", self.room1)
        with patch("typeclasses.mobs.roll", return_value=100):
            spider.at_defeat(self.char1)
        (corpse,) = [obj for obj in self.room1.contents if obj.key == "Leiche"]
        self.assertEqual([obj.key for obj in corpse.contents], ["Edelstein"])
        trader = spawn_at("HAENDLER", self.room1)
        gem = corpse.contents[0]
        gem.location = self.char1
        self.char1.execute_cmd("gib händler edelstein")
        self.assertIn("Der Händler gibt dir 100 Lapis.", self.seen)
        self.assertEqual(money_of(trader), 0)
