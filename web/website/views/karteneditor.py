"""
Der Karteneditor auf der Webseite des Spiels, unter `/karteneditor/`.

Die Seite liefert die Datei `tools/karteneditor.html` unverändert aus. Der
Editor läuft ganz im Browser; der Server liest und schreibt dabei keine
Karten. Zu sehen bekommt ihn, wer auf der Webseite angemeldet ist und im
Spiel bauen darf (Berechtigung `Builder` oder höher).

"""

from pathlib import Path

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse

EDITOR_FILE = Path(settings.GAME_DIR) / "tools" / "karteneditor.html"


@login_required
def karteneditor(request):
    """
    Liefert den Karteneditor aus.

    Args:
        request (HttpRequest): Die Anfrage. Wer nicht angemeldet ist, wird
            zur Anmeldung geschickt.

    Returns:
        HttpResponse: Die HTML-Datei des Editors.

    Raises:
        PermissionDenied: Wenn das Konto nicht bauen darf.

    """
    if not request.user.check_permstring("Builder"):
        raise PermissionDenied
    return HttpResponse(
        EDITOR_FILE.read_text(encoding="utf-8"), content_type="text/html; charset=utf-8"
    )
