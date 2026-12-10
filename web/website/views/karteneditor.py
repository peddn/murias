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
Spiel bauen darf (Berechtigung `Builder` oder höher). Der Server liest und
schreibt dabei keine Karten.

"""

import mimetypes
from pathlib import Path

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, SuspiciousFileOperation
from django.http import FileResponse, Http404, HttpResponse
from django.utils._os import safe_join

DIST = Path(settings.GAME_DIR) / "tools" / "karteneditor" / "dist"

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
