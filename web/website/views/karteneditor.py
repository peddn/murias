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

    GET  /karteneditor/api/karten/          die Kartendateien
    GET  /karteneditor/api/karten/<name>/   der Inhalt einer Datei
    PUT  /karteneditor/api/karten/<name>/   eine Datei speichern

Die Dateien liegen in `world/nereid/karten`, also im Ordner des Spiels und
damit in der Arbeitskopie des Repositorys. Gespeichert wird nur, was
`world/karten.py` als Kartendatei annimmt. Ins Repository kommt eine
Änderung erst mit `git commit` und `git push`; ins Spiel mit
`evennia xyzgrid add …` und `spawn` (siehe `docs/karteneditor.md`).

"""

import functools
import json
import mimetypes
import os
import re
import tempfile
from pathlib import Path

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


@_api
def api_maps(request):
    """
    Nennt die Kartendateien auf dem Server.

    Args:
        request (HttpRequest): Die Anfrage; nur GET.

    Returns:
        JsonResponse: `{"files": [{"name": …, "maps": [zcoord, …]}]}`,
        nach Namen sortiert. Eine Datei, die sich nicht lesen lässt, steht
        mit `error` dabei.

    """
    if request.method != "GET":
        return _error("Hier gibt es nur etwas zu lesen.", 405)
    files = []
    for path in sorted(MAP_DIR.glob("*.json")):
        entry = {"name": path.stem, "maps": []}
        try:
            data = karten.read(path)
            entry["maps"] = [area.get("zcoord", "") for area in data.get("maps", [])]
        except (karten.MapError, AttributeError) as error:
            entry["error"] = str(error).split(":")[0]
        files.append(entry)
    return JsonResponse({"files": files})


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
        JsonResponse: Der Inhalt der Datei, oder `{"saved": name}`; im
        Fehlerfall `{"error": …}` mit dem Grund.

    """
    if not _NAME.fullmatch(name):
        return _error("So kann eine Kartendatei nicht heißen.", 404)
    path = MAP_DIR / f"{name}.json"
    if request.method == "GET":
        if not path.is_file():
            return _error(f"Eine Kartendatei „{name}“ gibt es nicht.", 404)
        try:
            return JsonResponse(karten.read(path))
        except karten.MapError as error:
            return _error(str(error), 400)
    if request.method != "PUT":
        return _error("Hier geht nur Lesen und Speichern.", 405)
    try:
        data = karten.check(json.loads(request.body.decode("utf-8")))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return _error("Was hier ankam, ist kein gültiges JSON.", 400)
    except karten.MapError as error:
        return _error(str(error), 400)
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
    return JsonResponse({"saved": name})


@_api
def api_unknown(request, **kwargs):
    """Alles andere unter `/karteneditor/api/` gibt es nicht."""
    return _error("Diese Adresse gibt es nicht.", 404)
