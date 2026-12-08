"""
Tests für die Seite des Karteneditors auf der Webseite des Spiels
(`web/website/views/karteneditor.py`). Der Editor selbst ist eine
HTML-Datei und wird hier nicht geprüft, nur wer ihn zu sehen bekommt.

    evennia test --settings settings.py world

"""

from evennia.utils.test_resources import EvenniaTest


class TestEditorPage(EvenniaTest):
    """Die Adresse `/karteneditor/`."""

    url = "/karteneditor/"

    def test_guests_are_sent_to_the_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)
        self.assertIn("next=/karteneditor/", response.url)

    def test_players_are_refused(self):
        self.account.permissions.clear()
        self.account.permissions.add("Player")
        self.client.force_login(self.account)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_builders_get_the_editor(self):
        self.account.permissions.add("Builder")
        self.client.force_login(self.account)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/html; charset=utf-8")
        self.assertIn("<title>Karteneditor</title>", response.content.decode("utf-8"))
