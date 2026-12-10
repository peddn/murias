"""
Tests für die Seite des Karteneditors auf der Webseite des Spiels
(`web/website/views/karteneditor.py`). Der Editor selbst wird mit Vite
gebaut und hat seine eigenen Tests (`tools/karteneditor`, `npm test`); hier
wird nur geprüft, wer ihn zu sehen bekommt und was ausgeliefert wird.

    evennia test --settings settings.py world

"""

import tempfile
from pathlib import Path
from unittest.mock import patch

from evennia.utils.test_resources import EvenniaTest


class TestEditorPage(EvenniaTest):
    """Die Adressen unter `/karteneditor/`."""

    url = "/karteneditor/"

    def setUp(self):
        super().setUp()
        # ein gebauter Editor zur Probe, unabhängig davon, ob wirklich gebaut ist
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dist = Path(folder.name) / "dist"
        (self.dist / "assets").mkdir(parents=True)
        (self.dist / "index.html").write_text("<title>Karteneditor</title>", encoding="utf-8")
        (self.dist / "assets" / "index-abc.js").write_text("// Skript", encoding="utf-8")
        (self.dist / "assets" / "index-abc.css").write_text("/* Stil */", encoding="utf-8")
        (self.dist.parent / "geheim.txt").write_text("nicht ausliefern", encoding="utf-8")
        patcher = patch("web.website.views.karteneditor.DIST", self.dist)
        patcher.start()
        self.addCleanup(patcher.stop)

    def builder(self):
        """Meldet das Konto als Builder auf der Webseite an."""
        self.account.permissions.add("Builder")
        self.client.force_login(self.account)

    def body(self, response):
        """Der Inhalt einer Antwort als Text, auch wenn sie eine Datei ausliefert."""
        content = getattr(response, "streaming_content", None)
        data = b"".join(content) if content is not None else response.content
        return data.decode("utf-8")

    def test_guests_are_sent_to_the_login(self):
        for url in (self.url, self.url + "karte/0", self.url + "assets/index-abc.js"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn("login", response.url)
            self.assertIn(f"next={url}", response.url)

    def test_players_are_refused(self):
        self.account.permissions.clear()
        self.account.permissions.add("Player")
        self.client.force_login(self.account)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.get(self.url + "assets/index-abc.js").status_code, 403)

    def test_builders_get_the_editor(self):
        self.builder()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/html; charset=utf-8")
        self.assertIn("<title>Karteneditor</title>", self.body(response))

    def test_addresses_inside_the_editor_get_the_page_too(self):
        # der Editor hat eigene Adressen (/karteneditor/karte/2); lädt jemand
        # eine davon neu, muss wieder die Seite kommen
        self.builder()
        for path in ("karte/0", "karte/2", "irgendwas"):
            response = self.client.get(self.url + path)
            self.assertEqual(response.status_code, 200, path)
            self.assertIn("<title>Karteneditor</title>", self.body(response))

    def test_built_files_are_served(self):
        self.builder()
        script = self.client.get(self.url + "assets/index-abc.js")
        self.assertEqual(script.status_code, 200)
        self.assertIn("javascript", script["Content-Type"])
        self.assertEqual(self.body(script), "// Skript")
        style = self.client.get(self.url + "assets/index-abc.css")
        self.assertEqual(style["Content-Type"], "text/css")
        # was es unter assets nicht gibt, ist ein Fehler und nicht die Seite
        self.assertEqual(self.client.get(self.url + "assets/fehlt.js").status_code, 404)

    def test_nothing_outside_the_built_folder_is_served(self):
        self.builder()
        for path in ("../geheim.txt", "assets/../../geheim.txt", "%2e%2e/geheim.txt"):
            response = self.client.get(self.url + path)
            self.assertNotIn("nicht ausliefern", self.body(response), path)

    def test_an_editor_that_is_not_built_says_so(self):
        self.builder()
        (self.dist / "index.html").unlink()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 503)
        self.assertIn("npm run build", self.body(response))
