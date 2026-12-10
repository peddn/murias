"""
Tests für die Seite des Karteneditors auf der Webseite des Spiels
(`web/website/views/karteneditor.py`). Der Editor selbst wird mit Vite
gebaut und hat seine eigenen Tests (`tools/karteneditor`, `npm test`); hier
wird geprüft, wer ihn zu sehen bekommt, was ausgeliefert wird und wie er
Karten auf dem Server liest und speichert.

    evennia test --settings settings.py world

"""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from evennia.utils.test_resources import EvenniaTest

from . import karten
from .test_karten import OBEN, UNTEN, project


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


class TestEditorApi(EvenniaTest):
    """Karten auf dem Server lesen und speichern, unter `/karteneditor/api/karten/`."""

    url = "/karteneditor/api/karten/"

    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / "karten"
        self.folder.mkdir()
        self.good = project(OBEN, UNTEN)
        (self.folder / "probe.json").write_text(karten.dump(self.good), encoding="utf-8")
        (self.folder / "kaputt.json").write_text("kein json", encoding="utf-8")
        (self.folder / "notiz.txt").write_text("keine Karte", encoding="utf-8")
        (self.folder.parent / "geheim.json").write_text(karten.dump(self.good), encoding="utf-8")
        patcher = patch("web.website.views.karteneditor.MAP_DIR", self.folder)
        patcher.start()
        self.addCleanup(patcher.stop)

    def builder(self):
        """Meldet das Konto als Builder auf der Webseite an."""
        self.account.permissions.add("Builder")
        self.client.force_login(self.account)

    def put(self, name, data):
        """Schickt eine Karte zum Speichern."""
        body = data if isinstance(data, str) else json.dumps(data)
        return self.client.put(f"{self.url}{name}/", body, content_type="application/json")

    def test_only_builders_get_an_answer(self):
        for url in (self.url, self.url + "probe/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 401, url)
            self.assertIn("angemeldet", response.json()["error"])
        self.assertEqual(self.put("probe", self.good).status_code, 401)
        self.account.permissions.clear()
        self.account.permissions.add("Player")
        self.client.force_login(self.account)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.put("probe", self.good).status_code, 403)
        self.assertEqual(karten.read(self.folder / "probe.json"), self.good)

    def test_list(self):
        self.builder()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        # nur Kartendateien; was sich nicht lesen lässt, wird trotzdem genannt
        self.assertEqual(
            response.json(),
            {
                "files": [
                    {"name": "kaputt", "maps": [], "error": "kaputt.json ist kein gültiges JSON"},
                    {"name": "probe", "maps": ["oben", "unten"]},
                ]
            },
        )

    def test_read(self):
        self.builder()
        response = self.client.get(self.url + "probe/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), self.good)
        self.assertEqual(self.client.get(self.url + "fehlt/").status_code, 404)
        self.assertEqual(self.client.get(self.url + "kaputt/").status_code, 400)

    def test_save(self):
        self.builder()
        changed = json.loads(json.dumps(self.good))
        changed["maps"][0]["rooms"][0]["key"] = "Größerer Raum"
        response = self.put("probe", changed)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"saved": "probe"})
        path = self.folder / "probe.json"
        self.assertEqual(karten.read(path), changed)
        # in der Form des Editors, Umlaute lesbar
        self.assertEqual(path.read_text(encoding="utf-8"), karten.dump(changed))
        self.assertEqual(
            sorted(p.name for p in self.folder.iterdir()),
            sorted(["kaputt.json", "notiz.txt", "probe.json"]),
        )

    def test_save_a_new_file(self):
        self.builder()
        self.assertEqual(self.put("neu_2", self.good).status_code, 200)
        self.assertEqual(karten.read(self.folder / "neu_2.json"), self.good)

    def test_bad_maps_are_not_saved(self):
        self.builder()
        before = (self.folder / "probe.json").read_text(encoding="utf-8")
        bad = json.loads(json.dumps(self.good))
        bad["maps"][0]["transitions"][0]["target"] = None
        response = self.put("probe", bad)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Das Ziel fehlt", response.json()["error"])
        response = self.put("probe", "kein json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("kein gültiges JSON", response.json()["error"])
        self.assertEqual((self.folder / "probe.json").read_text(encoding="utf-8"), before)

    def test_names_stay_inside_the_folder(self):
        self.builder()
        for name in ("../geheim", "Probe", "pro be", "probe.json", "a/b"):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(f"{self.url}{name}/").status_code, 404)
                self.assertEqual(self.put(name, self.good).status_code, 404)
        self.assertEqual(
            sorted(p.name for p in self.folder.iterdir()),
            sorted(["kaputt.json", "notiz.txt", "probe.json"]),
        )

    def test_other_methods_are_refused(self):
        self.builder()
        self.assertEqual(self.client.post(self.url, {}).status_code, 405)
        self.assertEqual(self.client.delete(self.url + "probe/").status_code, 405)
        self.assertTrue((self.folder / "probe.json").exists())
