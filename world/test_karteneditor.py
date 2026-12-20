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

from evennia.accounts.models import AccountDB
from evennia.utils import create
from evennia.utils.test_resources import EvenniaTestCase

from web.website.views import karteneditor

from . import karten
from .test_karten import OBEN, UNTEN, project

PROTOTYPES_URL = "/karteneditor/api/prototypen/"


class WithAccount:
    """
    Mixin für die Tests der Webseite: ein Konto, einmal je Klasse angelegt.
    Mehr brauchen die Seiten nicht; Figuren, Räume und Dinge, wie sie
    Evennias `EvenniaTest` für jeden Test baut, kosten nur Zeit.

    Jeder Test läuft in einer eigenen Transaktion, die danach zurückgerollt
    wird, und `EvenniaTestCase` leert danach Evennias Zwischenspeicher der
    Objekte. `setUp` holt das Konto deshalb frisch aus der Datenbank, mit
    dem Stand vom Anfang: ohne Berechtigung und nicht angemeldet.
    """

    @classmethod
    def setUpTestData(cls):
        """Legt das Konto an."""
        super().setUpTestData()
        cls.account_id = create.create_account(
            "TestAccount", email="test@test.com", password="testpassword"
        ).id

    def setUp(self):
        """Holt das Konto für diesen Test."""
        super().setUp()
        self.account = AccountDB.objects.get(id=self.account_id)

    def login(self, permission):
        """Meldet das Konto mit dieser Berechtigung auf der Webseite an."""
        self.account.permissions.clear()
        self.account.permissions.add(permission)
        self.client.force_login(self.account)

    def builder(self):
        """Meldet das Konto als Builder auf der Webseite an."""
        self.login("Builder")


class TestEditorPage(WithAccount, EvenniaTestCase):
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
        self.login("Player")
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


class TestEditorApi(WithAccount, EvenniaTestCase):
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

    def put(self, name, data, version=None):
        """
        Schickt eine Karte zum Speichern; mit `version` nur unter der
        Bedingung, dass die Datei noch diese Fassung hat (`If-Match`).
        """
        body = data if isinstance(data, str) else json.dumps(data)
        headers = {"If-Match": version} if version else {}
        return self.client.put(
            f"{self.url}{name}/", body, content_type="application/json", headers=headers
        )

    def test_only_builders_get_an_answer(self):
        # auch die Liste der Gegnerarten (`/karteneditor/api/prototypen/`)
        urls = (self.url, self.url + "probe/", PROTOTYPES_URL)
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 401, url)
            self.assertIn("angemeldet", response.json()["error"])
        self.assertEqual(self.put("probe", self.good).status_code, 401)
        self.login("Player")
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.assertEqual(self.put("probe", self.good).status_code, 403)
        self.assertEqual(karten.read(self.folder / "probe.json"), self.good)

    def test_list(self):
        self.builder()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        # nur Kartendateien; was sich nicht lesen lässt, wird trotzdem genannt; zu
        # keiner gibt es ein Kartenmodul, also lässt sich keine ins Spiel bringen
        self.assertEqual(
            data["files"],
            [
                {
                    "name": "kaputt",
                    "maps": [],
                    "module": None,
                    "error": "kaputt.json ist kein gültiges JSON",
                },
                {"name": "probe", "maps": ["oben", "unten"], "module": None},
            ],
        )
        # ein Builder darf nicht ins Spiel bringen; die Kennung des laufenden Servers
        self.assertFalse(data["developer"])
        self.assertEqual(data["instance"], karteneditor.SERVER_INSTANCE)
        # zu baumbar.json gehört world/nereid/baumbar.py
        (self.folder / "baumbar.json").write_text(karten.dump(self.good), encoding="utf-8")
        self.account.permissions.add("Developer")
        data = self.client.get(self.url).json()
        self.assertEqual(data["files"][0]["module"], "world.nereid.baumbar")
        self.assertTrue(data["developer"])

    def test_read(self):
        self.builder()
        response = self.client.get(self.url + "probe/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), self.good)
        self.assertEqual(self.client.get(self.url + "fehlt/").status_code, 404)
        self.assertEqual(self.client.get(self.url + "kaputt/").status_code, 400)

    def test_read_names_the_version(self):
        self.builder()
        version = self.client.get(self.url + "probe/")["ETag"]
        # ein Kennzeichen in Anführungszeichen, wie HTTP es will
        self.assertRegex(version, r'^"[0-9a-f]{64}"$')
        self.assertEqual(self.client.get(self.url + "probe/")["ETag"], version)
        changed = json.loads(json.dumps(self.good))
        changed["maps"][0]["rooms"][0]["key"] = "Anders"
        (self.folder / "probe.json").write_text(karten.dump(changed), encoding="utf-8")
        self.assertNotEqual(self.client.get(self.url + "probe/")["ETag"], version)

    def test_save(self):
        self.builder()
        path = self.folder / "probe.json"
        # inzwischen ändert sich die Datei; ohne Fassung wird trotzdem überschrieben
        meanwhile = json.loads(json.dumps(self.good))
        meanwhile["maps"][0]["rooms"][0]["key"] = "Von woanders"
        path.write_text(karten.dump(meanwhile), encoding="utf-8")
        changed = json.loads(json.dumps(self.good))
        changed["maps"][0]["rooms"][0]["key"] = "Größerer Raum"
        response = self.put("probe", changed)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"saved": "probe"})
        self.assertEqual(karten.read(path), changed)
        # in der Form des Editors, Umlaute lesbar
        self.assertEqual(path.read_text(encoding="utf-8"), karten.dump(changed))
        self.assertEqual(
            sorted(p.name for p in self.folder.iterdir()),
            sorted(["kaputt.json", "notiz.txt", "probe.json"]),
        )
        # eine neue Datei
        self.assertEqual(self.put("neu_2", self.good).status_code, 200)
        self.assertEqual(karten.read(self.folder / "neu_2.json"), self.good)

    def test_save_the_version_that_was_read(self):
        self.builder()
        version = self.client.get(self.url + "probe/")["ETag"]
        changed = json.loads(json.dumps(self.good))
        changed["maps"][0]["rooms"][0]["key"] = "Anders"
        response = self.put("probe", changed, version)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(karten.read(self.folder / "probe.json"), changed)
        # das neue Kennzeichen kommt mit, damit das nächste Speichern gelingt
        newer = response["ETag"]
        self.assertNotEqual(newer, version)
        self.assertEqual(self.client.get(self.url + "probe/")["ETag"], newer)
        changed["maps"][0]["rooms"][0]["key"] = "Noch anders"
        self.assertEqual(self.put("probe", changed, newer).status_code, 200)

    def test_a_file_changed_since_reading_is_not_overwritten(self):
        self.builder()
        version = self.client.get(self.url + "probe/")["ETag"]
        # inzwischen ändert sich die Datei, etwa durch git pull
        path = self.folder / "probe.json"
        meanwhile = json.loads(json.dumps(self.good))
        meanwhile["maps"][0]["rooms"][0]["key"] = "Von woanders"
        path.write_text(karten.dump(meanwhile), encoding="utf-8")
        before = path.read_text(encoding="utf-8")
        response = self.put("probe", self.good, version)
        self.assertEqual(response.status_code, 412)
        self.assertIn("geändert", response.json()["error"])
        self.assertEqual(path.read_text(encoding="utf-8"), before)
        # eine Datei, die es nicht mehr gibt, hat sich auch geändert
        path.unlink()
        self.assertEqual(self.put("probe", self.good, version).status_code, 412)
        self.assertFalse(path.exists())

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


class TestBringIntoGame(WithAccount, EvenniaTestCase):
    """
    Der Knopf „Ins Spiel bringen“: `POST /karteneditor/api/karten/<name>/ins-spiel/`.

    Die Befehle des Launchers laufen hier nicht wirklich, und der Server
    lädt nicht neu; beides wird ersetzt und nur beobachtet.
    """

    url = "/karteneditor/api/karten/baumbar/ins-spiel/"

    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.good = project(OBEN, UNTEN)
        # zu baumbar.json gibt es das Kartenmodul world/nereid/baumbar.py
        (self.folder / "baumbar.json").write_text(karten.dump(self.good), encoding="utf-8")
        (self.folder / "probe.json").write_text(karten.dump(self.good), encoding="utf-8")
        self.calls = []
        self.answers = {
            "add": (0, "Added (or readded) 2 XYMaps to grid."),
            "spawn": (0, "Starting spawn ...\n... spawn complete!"),
        }

        def launcher(*args, stdin=None):
            self.calls.append((args, stdin))
            return self.answers[args[1]]

        for target, value in (
            ("MAP_DIR", self.folder),
            ("_launcher", launcher),
            ("_reload", lambda: self.calls.append("reload")),
        ):
            patcher = patch(f"web.website.views.karteneditor.{target}", value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_only_developers_may(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 401)
        self.login("Builder")
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 403)
        self.assertIn("Developer", response.json()["error"])
        self.assertEqual(self.calls, [])

    def test_runs_the_commands_and_then_reloads(self):
        self.login("Developer")
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["done"], "baumbar")
        self.assertEqual(data["instance"], karteneditor.SERVER_INSTANCE)
        self.assertIn("spawn complete", data["output"])
        # dieselben Befehle wie von Hand, spawn mit Bestätigung, zuletzt neu laden
        self.assertEqual(
            self.calls,
            [
                (("xyzgrid", "add", "world.nereid.baumbar"), None),
                (("xyzgrid", "spawn"), "Y\n"),
                "reload",
            ],
        )

    def test_a_failing_command_stops_everything(self):
        self.login("Developer")
        self.answers["add"] = (0, "No maps found with the path world.nereid.baumbar.")
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 500)
        data = response.json()
        self.assertIn("evennia xyzgrid add", data["error"])
        self.assertIn("No maps found", data["output"])
        self.assertEqual(len(self.calls), 1)
        self.calls.clear()
        self.answers["add"] = (0, "Added (or readded) 2 XYMaps to grid.")
        self.answers["spawn"] = (1, "Traceback ...")
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 500)
        self.assertIn("evennia xyzgrid spawn", response.json()["error"])
        self.assertNotIn("reload", self.calls)

    def test_only_files_with_a_map_module_and_good_maps(self):
        self.login("Developer")
        response = self.client.post("/karteneditor/api/karten/probe/ins-spiel/")
        self.assertEqual(response.status_code, 400)
        self.assertIn("world/nereid/probe.py", response.json()["error"])
        self.assertEqual(
            self.client.post("/karteneditor/api/karten/fehlt/ins-spiel/").status_code, 404
        )
        bad = json.loads(json.dumps(self.good))
        bad["maps"][0]["transitions"][0]["target"] = None
        (self.folder / "baumbar.json").write_text(json.dumps(bad), encoding="utf-8")
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Das Ziel fehlt", response.json()["error"])
        self.assertEqual(self.calls, [])

    def test_only_post_and_only_once_at_a_time(self):
        self.login("Developer")
        self.assertEqual(self.client.get(self.url).status_code, 405)
        with karteneditor._RUNNING:
            response = self.client.post(self.url)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.calls, [])


class TestPrototypeList(WithAccount, EvenniaTestCase):
    """
    Die Gegnerarten für die Bestände: `GET /karteneditor/api/prototypen/`.
    Wer sie nicht sehen darf, prüft `TestEditorApi.test_only_builders_get_an_answer`.
    """

    def test_lists_the_mobs(self):
        self.builder()
        response = self.client.get(PROTOTYPES_URL)
        self.assertEqual(response.status_code, 200)
        mobs = response.json()["prototypes"]
        # nur Gegner, nach dem Namen des Prototyps sortiert, mit dem Namen im Spiel
        self.assertIn({"key": "RATTE", "name": "Ratte"}, mobs)
        self.assertIn({"key": "RIESENSPINNE", "name": "Riesenspinne"}, mobs)
        self.assertNotIn("KURZSCHWERT", [mob["key"] for mob in mobs])
        # Vorkommen wachsen auch über Bestände nach
        self.assertIn({"key": "KRAEUTERVORKOMMEN", "name": "Kräutervorkommen"}, mobs)
        # NPCs lassen sich wie Gegner fest in einen Raum setzen
        self.assertIn({"key": "WIRT", "name": "Naldor"}, mobs)
        self.assertEqual([mob["key"] for mob in mobs], sorted(mob["key"] for mob in mobs))

    def test_lists_the_room_classes_and_what_fails_to_load(self):
        # ein Ordner mit einer Datei je Ort; eine Datei darin ist kaputt, und
        # einen zweiten Ordner gibt es gar nicht
        self.builder()
        packages = ("world.testhilfe_raeume", "world.gibt_es_nicht")
        with patch("world.karten.BEHAVIOR_PACKAGES", packages):
            data = self.client.get(PROTOTYPES_URL).json()
        self.assertEqual(
            data["rooms"],
            [
                {
                    "key": "world.testhilfe_raeume.probe.Probenraum",
                    "name": "Probenraum",
                    "doc": "Ein Raum für Tests. Zweite Zeile, die der Editor nicht zeigt.",
                }
            ],
        )
        self.assertEqual(len(data["room_errors"]), 2)
        self.assertIn("world.testhilfe_raeume.kaputt", data["room_errors"][0])
        self.assertIn("absichtlich kaputt", data["room_errors"][0])
        self.assertIn("world.gibt_es_nicht", data["room_errors"][1])

    def test_lists_the_things_for_fixed_items(self):
        self.builder()
        things = self.client.get(PROTOTYPES_URL).json()["items"]
        keys = [thing["key"] for thing in things]
        # Dinge und Ausrüstung, keine Gegner, sortiert
        self.assertIn("KELLERSCHLUESSEL", keys)
        self.assertIn("KURZSCHWERT", keys)
        self.assertNotIn("RATTE", keys)
        self.assertEqual(keys, sorted(keys))
