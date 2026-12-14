"""
Der Karteneditor auf der Webseite des Spiels, unter `/karteneditor/`.

Der Editor ist ein eigenes kleines Programm für den Browser
(`tools/karteneditor`, gebaut mit Vite). Hier werden seine gebauten Dateien
aus `tools/karteneditor/dist` ausgeliefert. Dieser Ordner steht nicht im
Repository; er entsteht mit

    cd tools/karteneditor
    npm ci
    npm run build

Zu sehen bekommt den Editor, wer auf der Webseite angemeldet ist und im
Spiel bauen darf (Berechtigung `Builder` oder höher).

Der Editor liest und speichert Karten auf dem Server, über die Adressen
unter `/karteneditor/api/karten/`:

    GET  /karteneditor/api/karten/                    die Kartendateien
    GET  /karteneditor/api/karten/<name>/             der Inhalt einer Datei
    PUT  /karteneditor/api/karten/<name>/             eine Datei speichern
    POST /karteneditor/api/karten/<name>/ins-spiel/   die Datei ins Spiel bringen
    GET  /karteneditor/api/prototypen/                Gegnerarten und Dinge

Die Dateien liegen in `world/nereid/karten`, also im Ordner des Spiels und
damit in der Arbeitskopie des Repositorys. Gespeichert wird nur, was
`world/karten.py` als Kartendatei annimmt. Ins Repository kommt eine
Änderung erst mit `git commit` und `git push` (siehe
`docs/karteneditor.md`).

Damit der Editor keine Datei überschreibt, die sich geändert hat, seit er
sie geladen hat (etwa durch `git pull` auf der VM oder aus einem zweiten
Fenster), trägt jede Antwort mit einer Datei ein Kennzeichen ihrer Fassung
im Kopf `ETag`. Schickt der Editor es beim Speichern im Kopf `If-Match`
zurück, speichert der Server nur, wenn die Datei noch diese Fassung hat,
und antwortet sonst mit 412. Ohne `If-Match` wird überschrieben.

Ins Spiel bringt eine Datei, wer die Berechtigung `Developer` hat (wie
`reload` im Spiel): Der Server führt dieselben Befehle aus wie von Hand,
`evennia xyzgrid add world.nereid.<name>` und `evennia xyzgrid spawn`, und
lädt sich danach neu. Zu einer Datei gehört das Kartenmodul gleichen
Namens in `world/nereid`, zu `baumbar.json` also `world/nereid/baumbar.py`.

"""

import functools
import hashlib
import importlib.util
import json
import mimetypes
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import evennia

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, SuspiciousFileOperation
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.utils._os import safe_join
from django.views.decorators.csrf import ensure_csrf_cookie

from world import karten

DIST = Path(settings.GAME_DIR) / "tools" / "karteneditor" / "dist"
MAP_DIR = Path(settings.GAME_DIR) / "world" / "nereid" / "karten"

# Der Name einer Kartendatei, ohne ".json".
_NAME = re.compile(r"[a-z0-9_]+")
# Hier stehen die Kartenmodule: zu karten/<name>.json gehört <MAP_PACKAGE>.<name>.
MAP_PACKAGE = "world.nereid"
# Eine Kennung dieses Serverprozesses; nach einem Neuladen ist sie eine
# andere. Daran erkennt der Editor, dass der Server neu geladen hat.
SERVER_INSTANCE = f"{os.getpid()}-{time.time()}"
# So lange darf ein Befehl des Launchers brauchen, in Sekunden.
LAUNCHER_TIMEOUT = 600
# Hält fest, dass gerade eine Datei ins Spiel gebracht wird.
_RUNNING = threading.Lock()

NOT_BUILT = """<!doctype html>
<html lang="de">
<meta charset="utf-8">
<title>Karteneditor</title>
<h1>Der Karteneditor ist noch nicht gebaut</h1>
<p>Im Ordner des Spiels:</p>
<pre>cd tools/karteneditor
npm ci
npm run build</pre>
<p>Danach diese Seite neu laden. Die Anleitung steht in <code>docs/karteneditor.md</code>.</p>
"""


@login_required
@ensure_csrf_cookie
def karteneditor(request, path=""):
    """
    Liefert den Karteneditor aus: seine Seite oder eine seiner gebauten
    Dateien.

    Args:
        request (HttpRequest): Die Anfrage. Wer nicht angemeldet ist, wird
            zur Anmeldung geschickt.
        path (str): Was hinter `/karteneditor/` steht. Nennt es eine gebaute
            Datei, kommt diese; alles andere ist eine Adresse innerhalb des
            Editors (etwa `karte/2`) und bekommt die Seite.

    Returns:
        HttpResponse: Die Seite oder die Datei; mit Status 503 ein Hinweis,
        wenn der Editor noch nicht gebaut ist.

    Raises:
        PermissionDenied: Wenn das Konto nicht bauen darf.
        Http404: Wenn eine gebaute Datei fehlt.

    """
    if not request.user.check_permstring("Builder"):
        raise PermissionDenied
    index = DIST / "index.html"
    if not index.is_file():
        return HttpResponse(NOT_BUILT, status=503)
    try:
        wanted = Path(safe_join(DIST, path)) if path else index
    except SuspiciousFileOperation:
        wanted = index
    if wanted.is_file() and wanted != index:
        content_type = mimetypes.guess_type(wanted.name)[0] or "application/octet-stream"
        return FileResponse(wanted.open("rb"), content_type=content_type)
    if path.startswith("assets/"):
        raise Http404(path)
    return HttpResponse(index.read_text(encoding="utf-8"), content_type="text/html; charset=utf-8")


def _api(view):
    """
    Für die Adressen, die der Editor selbst aufruft: Wer nicht angemeldet
    ist oder nicht bauen darf, bekommt eine Antwort als JSON statt einer
    Umleitung zur Anmeldung, mit der ein Programm nichts anfangen kann.
    """

    @functools.wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return _error("Du bist nicht angemeldet. Die Seite neu laden und anmelden.", 401)
        if not request.user.check_permstring("Builder"):
            return _error("Dein Konto darf keine Karten bearbeiten.", 403)
        return view(request, *args, **kwargs)

    return wrapped


def _error(message, status):
    """Eine Absage als JSON."""
    return JsonResponse({"error": message}, status=status)


def _version(path):
    """
    Das Kennzeichen der Fassung einer Datei, wie es im Kopf `ETag` steht.

    Args:
        path (Path): Die Datei.

    Returns:
        str or None: Die Prüfsumme ihres Inhalts in Anführungszeichen, oder
        `None`, wenn es die Datei nicht gibt.

    """
    try:
        return '"' + hashlib.sha256(path.read_bytes()).hexdigest() + '"'
    except FileNotFoundError:
        return None


def _still_current(request, path):
    """
    Sagt, ob eine Datei noch die Fassung hat, die die Anfrage im Kopf
    `If-Match` nennt.

    Args:
        request (HttpRequest): Die Anfrage.
        path (Path): Die Datei.

    Returns:
        bool: `True`, wenn die Anfrage keine Fassung nennt oder die Datei
        noch eine der genannten hat.

    """
    wanted = request.headers.get("If-Match")
    if not wanted:
        return True
    current = _version(path)
    if current is None:
        return False
    tags = {tag.strip().removeprefix("W/") for tag in wanted.split(",")}
    return "*" in tags or current in tags


def _module_for(name):
    """
    Das Kartenmodul, das eine Kartendatei ins Spiel bringt.

    Args:
        name (str): Der Name der Datei ohne `.json`.

    Returns:
        str or None: Der Pfad des Moduls, etwa `"world.nereid.baumbar"`,
        oder `None`, wenn es keines gibt.

    """
    module = f"{MAP_PACKAGE}.{name}"
    try:
        return module if importlib.util.find_spec(module) else None
    except ImportError:
        return None


def _launcher(*args, stdin=None):
    """
    Führt einen Befehl des Launchers aus, wie `evennia xyzgrid add …` im
    Ordner des Spiels.

    Args:
        *args (str): Was hinter `evennia` steht.
        stdin (str, optional): Was der Befehl als Eingabe bekommt, etwa die
            Bestätigung `Y` für `spawn`.

    Returns:
        tuple: `(returncode, output)` mit allem, was der Befehl ausgegeben hat.

    """
    try:
        done = subprocess.run(
            [sys.executable, "-m", "evennia", *args],
            cwd=settings.GAME_DIR,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=LAUNCHER_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return 1, str(error)
    return done.returncode, done.stdout + done.stderr


def _reload():
    """
    Lädt den Server neu, wie `reload` im Spiel, aber erst eine Sekunde
    später: Die Antwort an den Editor muss vorher noch hinaus.
    """
    from twisted.internet import reactor

    def restart():
        if settings.BROADCAST_SERVER_RESTART_MESSAGES:
            evennia.SESSION_HANDLER.announce_all(
                settings.SERVER_RELOAD_INITIATE_MSG.format(reason="")
            )
        evennia.SESSION_HANDLER.portal_restart_server()

    reactor.callFromThread(reactor.callLater, 1, restart)


@_api
def api_maps(request):
    """
    Nennt die Kartendateien auf dem Server.

    Args:
        request (HttpRequest): Die Anfrage; nur GET.

    Returns:
        JsonResponse: `{"files": [{"name": …, "maps": [zcoord, …],
        "module": …}], "developer": …, "instance": …}`, die Dateien nach
        Namen sortiert. Eine Datei, die sich nicht lesen lässt, steht mit
        `error` dabei; `module` ist das Kartenmodul, das sie ins Spiel
        bringt, oder `None`. `developer` sagt, ob das Konto Dateien ins Spiel
        bringen darf, `instance` ist die Kennung des laufenden Servers.

    """
    if request.method != "GET":
        return _error("Hier gibt es nur etwas zu lesen.", 405)
    files = []
    for path in sorted(MAP_DIR.glob("*.json")):
        entry = {"name": path.stem, "maps": [], "module": _module_for(path.stem)}
        try:
            data = karten.read(path)
            entry["maps"] = [area.get("zcoord", "") for area in data.get("maps", [])]
        except (karten.MapError, AttributeError) as error:
            entry["error"] = str(error).split(":")[0]
        files.append(entry)
    return JsonResponse(
        {
            "files": files,
            "developer": request.user.check_permstring("Developer"),
            "instance": SERVER_INSTANCE,
        }
    )


@_api
def api_map(request, name):
    """
    Liest oder speichert eine Kartendatei.

    Args:
        request (HttpRequest): GET liefert den Inhalt der Datei; PUT
            speichert den mitgeschickten Inhalt, wenn er eine Kartendatei
            ist.
        name (str): Der Name der Datei ohne `.json`: Kleinbuchstaben,
            Ziffern, Unterstrich.

    Returns:
        JsonResponse: Der Inhalt der Datei, oder `{"saved": name}`, beides
        mit dem Kennzeichen der Fassung im Kopf `ETag`; im Fehlerfall
        `{"error": …}` mit dem Grund. Nennt ein PUT im Kopf `If-Match` eine
        Fassung, die die Datei nicht mehr hat, wird nicht gespeichert
        (Status 412).

    """
    if not _NAME.fullmatch(name):
        return _error("So kann eine Kartendatei nicht heißen.", 404)
    path = MAP_DIR / f"{name}.json"
    if request.method == "GET":
        if not path.is_file():
            return _error(f"Eine Kartendatei „{name}“ gibt es nicht.", 404)
        version = _version(path)
        try:
            response = JsonResponse(karten.read(path))
        except karten.MapError as error:
            return _error(str(error), 400)
        response["ETag"] = version
        return response
    if request.method != "PUT":
        return _error("Hier geht nur Lesen und Speichern.", 405)
    try:
        data = karten.check(json.loads(request.body.decode("utf-8")))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return _error("Was hier ankam, ist kein gültiges JSON.", 400)
    except karten.MapError as error:
        return _error(str(error), 400)
    if not _still_current(request, path):
        return _error(
            "Die Datei hat sich auf dem Server geändert, seit du sie geladen hast"
            " (etwa durch git pull oder in einem anderen Fenster).",
            412,
        )
    # erst daneben schreiben, dann austauschen: Bricht das Schreiben ab,
    # bleibt die alte Datei ganz
    handle, temporary = tempfile.mkstemp(dir=MAP_DIR, prefix=f".{name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(karten.dump(data))
        os.replace(temporary, path)
    except OSError as error:
        Path(temporary).unlink(missing_ok=True)
        return _error(f"Die Datei ließ sich nicht schreiben: {error}", 500)
    response = JsonResponse({"saved": name})
    response["ETag"] = _version(path)
    return response


@_api
def api_publish(request, name):
    """
    Bringt eine Kartendatei ins Spiel: `evennia xyzgrid add` mit ihrem
    Kartenmodul, dann `evennia xyzgrid spawn`, dann lädt der Server neu.

    `spawn` legt neue Räume an, ändert vorhandene und löscht Räume, die aus
    der Karte gestrichen sind, samt allem, was darin liegt. Der Editor fragt
    deshalb vorher nach.

    Args:
        request (HttpRequest): Die Anfrage; nur POST, nur mit der
            Berechtigung `Developer`.
        name (str): Der Name der Datei ohne `.json`.

    Returns:
        JsonResponse: `{"done": name, "output": …, "instance": …}` mit der
        Ausgabe der Befehle und der Kennung des Servers, der gleich neu
        lädt; im Fehlerfall `{"error": …}`, nach einem gescheiterten Befehl
        auch mit `output`.

    """
    if request.method != "POST":
        return _error("Hier geht nur POST.", 405)
    if not request.user.check_permstring("Developer"):
        return _error(
            "Ins Spiel bringen darf nur, wer die Berechtigung Developer hat; der Server lädt"
            " dabei neu.",
            403,
        )
    if not _NAME.fullmatch(name):
        return _error("So kann eine Kartendatei nicht heißen.", 404)
    path = MAP_DIR / f"{name}.json"
    if not path.is_file():
        return _error(f"Eine Kartendatei „{name}“ gibt es nicht.", 404)
    module = _module_for(name)
    if not module:
        folder = MAP_PACKAGE.replace(".", "/")
        return _error(
            f"Zu {name}.json gibt es kein Kartenmodul {folder}/{name}.py; ohne das kann das"
            " Spiel die Datei nicht lesen.",
            400,
        )
    try:
        karten.check(karten.read(path))
    except karten.MapError as error:
        return _error(str(error), 400)
    if not _RUNNING.acquire(blocking=False):
        return _error("Es wird gerade schon eine Karte ins Spiel gebracht.", 409)
    try:
        output = []
        for args, stdin, success in (
            (("xyzgrid", "add", module), None, "Added (or readded)"),
            (("xyzgrid", "spawn"), "Y\n", "spawn complete"),
        ):
            code, text = _launcher(*args, stdin=stdin)
            output.append(f"$ evennia {' '.join(args)}\n{text.strip()}")
            if code or success not in text:
                return JsonResponse(
                    {
                        "error": f"evennia {' '.join(args)} ist gescheitert; der Server lädt nicht"
                        " neu.",
                        "output": "\n\n".join(output),
                    },
                    status=500,
                )
        _reload()
    finally:
        _RUNNING.release()
    return JsonResponse({"done": name, "output": "\n\n".join(output), "instance": SERVER_INSTANCE})


@_api
def api_prototypes(request):
    """
    Nennt die Arten, die ein Bestand oder ein fester Gegner haben kann
    (alle Prototypen, deren Klasse in `typeclasses/mobs.py` oder
    `typeclasses/deposits.py` steht, also Gegner und Vorkommen, dazu die
    NPCs aus einem Ordner `npcs`), die
    Dinge für feste Dinge (Klassen aus `typeclasses/objects.py` und
    `typeclasses/gear.py`) und die Raumklassen für das Verhalten eines Raums
    (`room_classes`).

    Args:
        request (HttpRequest): Die Anfrage; nur GET.

    Returns:
        JsonResponse: `{"prototypes": [{"key": "RATTE", "name": "Ratte"}, …],
        "items": [{"key": "KELLERSCHLUESSEL", "name": "Schlüssel"}, …],
        "rooms": […], "room_errors": […]}`, Gegner und Dinge nach dem Namen
        des Prototyps sortiert; `rooms` und `room_errors` wie bei
        `room_classes`.

    """
    from evennia.prototypes.prototypes import search_prototype

    if request.method != "GET":
        return _error("Hier gibt es nur etwas zu lesen.", 405)
    found = {"prototypes": [], "items": []}
    for prototype in search_prototype():
        typeclass = str(prototype.get("typeclass", ""))
        if typeclass.startswith(("typeclasses.mobs.", "typeclasses.deposits.")) or (
            ".npcs." in typeclass
        ):
            kind = "prototypes"
        elif typeclass.startswith(("typeclasses.objects.", "typeclasses.gear.")):
            kind = "items"
        else:
            continue
        found[kind].append(
            {"key": prototype["prototype_key"].upper(), "name": prototype.get("key", "")}
        )
    found = {
        kind: sorted(entries, key=lambda entry: entry["key"]) for kind, entries in found.items()
    }
    found["rooms"], found["room_errors"] = room_classes()
    return JsonResponse(found)


def room_classes():
    """
    Die Raumklassen mit eigenem Verhalten: jede Unterklasse von `PlaceRoom`,
    die in einer Datei eines Ordners aus `karten.BEHAVIOR_PACKAGES`
    geschrieben ist (nicht nur dort importiert). Ein Eintrag, der kein
    Ordner, sondern eine einzelne Datei ist, zählt selbst.

    Returns:
        tuple: `(klassen, fehler)`. Je Klasse `{"key": Python-Pfad, "name":
        Name der Klasse, "doc": erste Zeile ihrer Beschreibung}`, nach dem
        Pfad sortiert. Je Datei oder Ordner, die sich nicht laden lassen
        (etwa wegen eines Tippfehlers im Code), ein Satz mit dem Grund; die
        anderen zählen trotzdem.

    """
    import importlib
    import inspect
    import pkgutil

    from world import karten
    from world.wildlands.places import PlaceRoom

    def load(name):
        try:
            return importlib.import_module(name)
        except Exception as error:  # noqa: BLE001 – der Grund geht an den Editor
            errors.append(f"{name} lässt sich nicht laden: {type(error).__name__}: {error}")
            return None

    classes, errors, modules = [], [], []
    for package_name in karten.BEHAVIOR_PACKAGES:
        package = load(package_name)
        if package is None:
            continue
        if not hasattr(package, "__path__"):
            modules.append(package)
            continue
        for info in sorted(pkgutil.iter_modules(package.__path__), key=lambda info: info.name):
            module = load(f"{package_name}.{info.name}")
            if module is not None:
                modules.append(module)
    for module in modules:
        for cls_name, cls in inspect.getmembers(module, inspect.isclass):
            if issubclass(cls, PlaceRoom) and cls.__module__ == module.__name__:
                doc = (inspect.getdoc(cls) or "").strip().splitlines()
                classes.append(
                    {
                        "key": f"{module.__name__}.{cls_name}",
                        "name": cls_name,
                        "doc": doc[0] if doc else "",
                    }
                )
    return sorted(classes, key=lambda entry: entry["key"]), errors


@_api
def api_unknown(request, **kwargs):
    """Alles andere unter `/karteneditor/api/` gibt es nicht."""
    return _error("Diese Adresse gibt es nicht.", 404)
