"""
Tests für die Räume mit eigenem Verhalten (`world/nereid/raeume/`).

Geprüft wird, was die Räume tun, nicht ihre Texte: Die schreibt der
Besitzer, und ein geänderter Satz soll keinen Test scheitern lassen.

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from evennia.utils.test_resources import EvenniaCommandTest

from world.nereid.raeume.baumbar import BRETTER_WARTEZEIT, Bretterraum, CmdHebe

from .testhilfe import listen

# Die Uhr des Contribs `cooldowns`; ein Test stellt sie, statt zu warten.
UHR = "evennia.contrib.game_systems.cooldowns.cooldowns.time.time"


class TestBretterraum(EvenniaCommandTest):
    """Der Bretterraum der Baumbar: `hebe bretter` und seine Abklingzeit."""

    def setUp(self):
        super().setUp()
        self.raum = Bretterraum.create("Bretter", xyz=(0, 0, "probe"))[0]
        self.char1.location = self.raum

    def hebe(self, args, now=1000):
        """Tippt `hebe <args>` im Raum, zur Zeit `now`; liefert, was neu im Raum liegt."""
        before = set(self.raum.contents)
        with patch(UHR, return_value=now):
            self.call(CmdHebe(), args, obj=self.raum)
        return [obj for obj in self.raum.contents if obj not in before]

    def test_the_room_brings_its_command(self):
        # at_object_creation hängt die Befehle an den Raum
        self.assertTrue(self.raum.cmdset.has("BretterraumCmdSet"))

    def test_only_the_boards_can_be_lifted(self):
        self.assertEqual(self.hebe(""), [])
        self.assertEqual(self.hebe("teppich"), [])

    def test_lifting_the_boards_leaves_a_thing_and_others_see_it(self):
        self.char2.location = self.raum
        seen = listen(self.char2)
        self.assertEqual(len(self.hebe("Bretter")), 1)
        self.assertEqual(len(seen), 1)

    def test_once_until_the_wait_is_over(self):
        self.assertEqual(len(self.hebe("bretter", now=1000)), 1)
        self.assertEqual(self.hebe("bretter", now=1000 + BRETTER_WARTEZEIT - 1), [])
        self.assertEqual(len(self.hebe("bretter", now=1000 + BRETTER_WARTEZEIT)), 1)
