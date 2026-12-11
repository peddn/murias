"""
Tests für die Raummeldungen der Räume (`world/ambient.py`): Sätze, die ab
und zu in einem Raum erscheinen, aus der Kartendatei.

    evennia test --settings settings.py world

"""

from unittest.mock import MagicMock, patch

from evennia.utils.test_resources import EvenniaTest

from . import ambient
from .gegnertexte import GEGNER
from .testhilfe import NeutralTexts, listen, spawn_at
from .wildlands.places import PlaceRoom


class TestRoomMessages(NeutralTexts, EvenniaTest):
    """Raummeldungen eines Raums, allein und neben Gegnern."""

    def setUp(self):
        super().setUp()
        self.raum = PlaceRoom.create("Gang", xyz=(0, 0, "probe"))[0]
        self.raum.room_messages = ["Es tropft.", "Es zieht."]
        self.char1.location = self.raum

    def sessions(self, *characters):
        """Ein Ersatz für die Liste der Verbindungen: Diese Figuren werden gespielt."""
        handler = MagicMock()
        handler.get_sessions.return_value = [
            MagicMock(**{"get_puppet.return_value": character}) for character in characters
        ]
        return patch("world.ambient.SESSION_HANDLER", handler)

    def test_a_room_shows_one_of_its_messages(self):
        seen = listen(self.char1)
        with self.sessions(self.char1):
            shown = ambient.tick(chance=1)
        self.assertEqual(len(shown), 1)
        self.assertIn(shown[0], ("Es tropft.", "Es zieht."))
        self.assertEqual(seen, shown)

    def test_room_and_mobs_take_turns(self):
        spawn_at("RIESENRATTE", self.raum)
        with patch.dict(GEGNER["Riesenratte"], {"ambient": ["{Wer} A."]}):
            with self.sessions(self.char1):
                # die Wahl zwischen Raum und Gegner fällt hier auf den Gegner …
                with patch("world.ambient.random.choice", side_effect=lambda items: items[0]):
                    self.assertEqual(ambient.tick(chance=1), ["Die Riesenratte A."])
                # … und hier auf den Raum
                with patch("world.ambient.random.choice", side_effect=lambda items: items[-1]):
                    self.assertEqual(ambient.tick(chance=1), ["Es zieht."])

    def test_without_messages_or_players_nothing(self):
        self.raum.room_messages = []
        with self.sessions(self.char1):
            self.assertEqual(ambient.tick(chance=1), [])
        self.raum.room_messages = ["Es tropft."]
        with self.sessions():
            self.assertEqual(ambient.tick(chance=1), [])
