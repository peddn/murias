"""
Tests für die NPCs: Auslöser und Abläufe (`world/npcs.py`) und die Klasse
`Npc` (`typeclasses/npcs.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase
from evennia.contrib.base_systems.german.german import CmdFluester, CmdSag
from evennia.utils import create
from evennia.utils.test_resources import EvenniaCommandTest

from typeclasses.npcs import Npc

from . import ambient, kampf, npcs
from .npcs import (
    attacked,
    addressed,
    receives,
    enters,
    said,
    gives,
    attacks,
    wait,
    calls,
    says,
    does,
)
from .testhilfe import spawn_at


class TestTriggers(SimpleTestCase):
    """Auslöser und ihre Auswahl, ohne Datenbank."""

    def test_constructors(self):
        self.assertEqual(
            addressed("Keller", "Problem", steps=[says("a"), wait(3)]),
            npcs.Trigger("addressed", ("keller", "problem"), (("says", "a"), ("wait", 3)), ()),
        )
        self.assertEqual(said("ratte", steps=[does("b")]).event, "said")
        self.assertEqual(enters(steps=[]), npcs.Trigger("enters", (), (), ()))
        self.assertEqual(receives("KELLERSCHLUESSEL", steps=[]).words, ("kellerschluessel",))
        self.assertEqual(attacked(steps=[attacks()]).steps, (("attacks", None),))
        self.assertEqual(gives("DOLCH"), ("gives", "DOLCH"))
        self.assertEqual(calls(len), ("calls", len))

    def test_words_of(self):
        self.assertEqual(
            npcs.words_of("Was ist das Problem im Keller?"),
            {"was", "ist", "das", "problem", "im", "keller"},
        )
        self.assertEqual(npcs.words_of(""), set())

    def test_matching_takes_the_first_that_fits(self):
        cellar = addressed("keller", "problem", steps=[says("Keller")])
        rat = said("ratte", steps=[says("Ratte")])
        other = addressed(steps=[says("?")])
        triggers = [cellar, rat, other]
        find = npcs.matching
        self.assertIs(find(triggers, "addressed", {"im", "keller"}), cellar)
        self.assertIs(find(triggers, "addressed", {"problem"}), cellar)
        # ohne Stichwörter: die Ausweichantwort, weil sie am Ende steht
        self.assertIs(find(triggers, "addressed", {"wetter"}), other)
        # nur ganze Wörter zählen
        self.assertIs(find(triggers, "addressed", {"kellertür"}), other)
        self.assertIs(find(triggers, "said", {"ratte"}), rat)
        self.assertIsNone(find(triggers, "said", {"keller"}))
        self.assertIsNone(find(triggers, "enters"))


class Wache(Npc):
    """Ein NPC für die Tests."""

    grammar = {"gender": "f", "plural": "Wachen", "adjective": "alt"}
    desc = "Eine Wache."
    ambient = ("{Wer} gähnt.",)
    triggers = [
        addressed("keller", steps=[says("Unten."), wait(3), says("Nimm das, {name}.")]),
        addressed("schlüssel", steps=[gives("KELLERSCHLUESSEL")]),
        addressed("dieb", steps=[says("Na warte!"), attacks()]),
        addressed("zeig", steps=[calls(lambda npc, who: who.msg(f"{npc.key} zeigt."))]),
        said("ratte", steps=[does("verzieht das Gesicht.")]),
        receives("DOLCH", steps=[says("Ein Dolch.")]),
        receives(steps=[says("Danke.")]),
        attacked(steps=[says("Zu Hilfe!")]),
        addressed(steps=[says("Dazu weiß ich nichts.")]),
    ]


class Pfoertner(Npc):
    """Ein NPC, der grüßt und sich angreifen lässt."""

    grammar = {"gender": "m", "plural": "Pförtner"}
    attackable = True
    triggers = [enters(steps=[says("Guten Tag, {name}.")])]


class TestNpc(EvenniaCommandTest):
    """NPCs mit Datenbank."""

    def setUp(self):
        super().setUp()
        # die Zeitgeber sammeln statt warten; `tick` löst den nächsten aus
        self.pending = []
        patcher = patch(
            "world.npcs.delay",
            side_effect=lambda time, func, *a, **kw: self.pending.append((time, func)),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.guard = create.create_object(Wache, key="Wache", location=self.room1)
        self.seen = []
        self.char1.msg = lambda text=None, **kwargs: self.seen.append(
            str(text[0] if isinstance(text, tuple) else text)
        )

    def tick(self):
        """Löst den wartenden Zeitgeber aus."""
        _time, func = self.pending.pop(0)
        func()

    def test_it_is_a_person_with_grammar_and_description(self):
        self.assertTrue(self.guard.is_mob)
        self.assertEqual(self.guard.get_numbered_name(1, None)[0], "eine alte Wache")
        self.assertEqual(self.guard.get_display_desc(self.char1), "Eine Wache.")
        self.guard.db.desc = "Eine andere Wache."
        self.assertEqual(self.guard.get_display_desc(self.char1), "Eine andere Wache.")

    def test_it_shows_its_own_sentences_now_and_then(self):
        self.assertEqual(ambient.candidates(self.room1), [self.guard])
        self.assertEqual(
            ambient.render(self.guard.texts()["ambient"][0], self.guard), "Die alte Wache gähnt."
        )

    def test_addressed_speech_starts_a_monologue(self):
        self.char1.execute_cmd("sag zu wache Was ist im Keller?")
        self.assertEqual(
            self.seen,
            ['Du sagst zur alten Wache: "|nWas ist im Keller?|n"', 'Die alte Wache sagt: "Unten."'],
        )
        self.assertEqual([time for time, _func in self.pending], [3])
        self.tick()
        self.assertEqual(self.seen[-1], 'Die alte Wache sagt: "Nimm das, Char."')
        self.assertIsNone(self.guard.ndb.routine)

    def test_only_one_routine_at_a_time(self):
        self.char1.execute_cmd("sag zu wache keller")
        count = len(self.seen)
        self.char1.execute_cmd("sag zu wache schlüssel")
        # nur der eigene Satz, keine Antwort und kein Schlüssel
        self.assertEqual(len(self.seen), count + 1)
        self.assertEqual(len(self.char1.contents), 0)

    def test_the_monologue_ends_when_the_listener_leaves(self):
        self.char1.execute_cmd("sag zu wache keller")
        self.char1.location = self.room2
        count = len(self.seen)
        self.tick()
        self.assertEqual(len(self.seen), count)
        self.assertIsNone(self.guard.ndb.routine)

    def test_fallback_and_plain_speech(self):
        self.char1.execute_cmd("sag zu wache Wie wird das Wetter?")
        self.assertEqual(self.seen[-1], 'Die alte Wache sagt: "Dazu weiß ich nichts."')
        # nicht angesprochen: nur die Auslöser für alles Gesagte
        count = len(self.seen)
        self.char1.execute_cmd("sag Im Keller ist es kalt.")
        self.assertEqual(len(self.seen), count + 1)
        self.char1.execute_cmd("sag Da läuft eine Ratte!")
        self.assertEqual(self.seen[-1], "Die alte Wache verzieht das Gesicht.")

    def test_addressed_speech_is_also_heard(self):
        # für "ratte" gibt es nur einen Auslöser für alles Gesagte; die
        # Ausweichantwort für Angesprochenes steht davor und greift
        self.char1.execute_cmd("sag zu wache ratte")
        self.assertEqual(self.seen[-1], 'Die alte Wache sagt: "Dazu weiß ich nichts."')
        gate = create.create_object(Pfoertner, key="Pförtner", location=self.room1)
        gate.triggers = [said("ratte", steps=[says("Wo?")])]
        self.guard.delete()
        self.char1.execute_cmd("sag zu pförtner ratte")
        self.assertEqual(self.seen[-1], 'Der Pförtner sagt: "Wo?"')

    def test_whispers_reach_only_the_one_meant(self):
        self.call(CmdFluester(), "Wache = keller", caller=self.char2)
        self.assertEqual(self.pending[0][0], 3)
        self.guard.ndb.routine.stop()
        with patch.object(Wache, "at_heard") as heard:
            self.call(CmdFluester(), "Char = ratte", caller=self.char2)
            heard.assert_not_called()
            self.call(CmdSag(), "ratte", caller=self.char2)
            heard.assert_called_once_with(self.char2, "ratte", addressed=False)

    def test_npcs_do_not_answer_each_other(self):
        other = create.create_object(Wache, key="Zweite", location=self.room1)
        other.at_say("ratte")
        self.assertEqual(self.seen, ['Zweite sagt: "ratte"'])

    def test_it_gives_things(self):
        self.char1.execute_cmd("sag zu wache schlüssel")
        self.assertEqual(self.seen[-1], "Die alte Wache gibt dir einen Schlüssel.")
        self.assertEqual([obj.key for obj in self.char1.contents], ["Schlüssel"])

    def test_it_calls_a_function(self):
        self.char1.execute_cmd("sag zu wache zeig")
        self.assertEqual(self.seen[-1], "Wache zeigt.")

    def test_it_reacts_to_what_it_is_given(self):
        dagger = spawn_at("DOLCH", self.char1)
        self.char1.execute_cmd("gib dolch an wache")
        self.assertEqual(dagger.location, self.guard)
        # erst die Meldung der Gabe, dann die Antwort
        self.assertEqual(self.seen[-1], "Du gibst der alten Wache einen Dolch.")
        self.tick()
        self.assertEqual(self.seen[-1], 'Die alte Wache sagt: "Ein Dolch."')
        spawn_at("HOLZ", self.char1)
        self.char1.execute_cmd("gib holz an wache")
        self.tick()
        self.assertEqual(self.seen[-1], 'Die alte Wache sagt: "Danke."')

    def test_it_greets_who_enters(self):
        self.guard.delete()
        create.create_object(Pfoertner, key="Pförtner", location=self.room2)
        self.char1.move_to(self.room2)
        self.assertEqual(self.seen[-1], 'Der Pförtner sagt: "Guten Tag, Char."')

    def test_peaceful_until_it_attacks(self):
        self.assertEqual(
            kampf.start_attack(self.char1, self.guard),
            "Die alte Wache kannst du nicht angreifen.",
        )
        with patch("world.kampf.CombatManager"):
            self.char1.execute_cmd("sag zu wache du dieb")
            self.assertIn('Die alte Wache sagt: "Na warte!"', self.seen)
            self.assertIn("Die alte Wache greift dich an!", self.seen)
            self.assertEqual(self.guard.db.combat_target, self.char1)
            # von da an lässt sie sich auch angreifen
            kampf.stop_attack(self.char1)
            self.assertEqual(kampf.start_attack(self.char1, self.guard), "")

    def test_an_attack_interrupts(self):
        self.guard.attackable = True
        self.guard.locks.add("attack:all()")
        self.char1.execute_cmd("sag zu wache keller")
        with patch("world.kampf.CombatManager"):
            self.assertEqual(kampf.start_attack(self.char1, self.guard), "")
        self.assertEqual(self.seen[-1], 'Die alte Wache sagt: "Zu Hilfe!"')
        # der unterbrochene Monolog geht nicht weiter
        count = len(self.seen)
        self.tick()
        self.assertEqual(len(self.seen), count)

    def test_attackable_by_class(self):
        gate = create.create_object(Pfoertner, key="Pförtner", location=self.room1)
        with patch("world.kampf.CombatManager"):
            self.assertEqual(kampf.start_attack(self.char1, gate), "")

    def test_naldor(self):
        self.guard.delete()
        wirt = spawn_at("WIRT", self.room1)
        # ein Eigenname, ohne Artikel; "Wirt" findet ihn auch
        self.assertEqual(wirt.get_numbered_name(1, None)[0], "Naldor")
        self.char1.execute_cmd("sag zum wirt Hallo")
        self.assertEqual(
            self.seen[-2:],
            ['Du sagst zu Naldor: "|nHallo|n"', 'Naldor sagt: "Dazu weiß ich nichts."'],
        )
        self.char1.execute_cmd("sag zu naldor Was ist das Problem im Keller?")
        self.assertTrue(self.seen[-1].startswith('Naldor sagt: "'))
        self.assertNotIn("Dazu weiß ich nichts", self.seen[-1])
