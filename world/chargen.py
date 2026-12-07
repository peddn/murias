"""
Erstellung einer Spielfigur: das Menü hinter dem Befehl `erschaffe`.

Evennias Contrib `character_creator` führt dieses Menü aus (Einstellung
`CHARGEN_MENU`). Er legt die Figur vorab mit einem zufälligen Platzhalter
als Namen an und merkt sich an ihr im Attribut `chargen_step`, bei welchem
Schritt die Erstellung steht; so lässt sie sich unterbrechen und später
fortsetzen. Erst wenn das Attribut entfernt ist, gilt die Figur als fertig.

Die erste Fassung fragt nur den Namen ab (Entscheidung des Besitzers,
07.12.2026). Weitere Schritte kommen als weitere Knoten dazu; ein Knoten
ist eine Funktion `menunode_…`, die Text und Auswahl eines Schritts liefert.

"""

import re

from typeclasses.characters import Character

NAME_MIN = 3
NAME_MAX = 20
_LETTERS = re.compile(r"[A-Za-zÄÖÜäöüß]+")

_STOP = {"key": ("abbrechen", "a"), "desc": "später weitermachen", "goto": "menunode_pause"}


def tidy_name(text):
    """
    Bringt eine Eingabe in die Schreibweise eines Namens: ohne Leerraum
    außen, erster Buchstabe groß, der Rest klein.

    Args:
        text (str): Die Eingabe des Spielers.

    Returns:
        str: Der Name, etwa "Jörg" für " jÖRG ".

    """
    text = text.strip()
    return text[:1].upper() + text[1:].lower()


def name_problem(name):
    """
    Prüft, ob ein Name der Form nach erlaubt ist.

    Args:
        name (str): Der Name, schon durch `tidy_name` gegangen.

    Returns:
        str: Was am Namen nicht geht, oder ein leerer Text, wenn alles passt.

    """
    if not _LETTERS.fullmatch(name):
        return "Ein Name besteht nur aus Buchstaben, ohne Leerzeichen, Ziffern oder Zeichen."
    if not NAME_MIN <= len(name) <= NAME_MAX:
        return f"Ein Name hat {NAME_MIN} bis {NAME_MAX} Buchstaben."
    return ""


def name_taken(name, character=None):
    """
    Prüft, ob schon eine andere Figur so heißt, Groß- und Kleinschreibung
    außer Acht gelassen.

    Args:
        name (str): Der gewünschte Name.
        character (Character, optional): Die Figur, die den Namen bekommen
            soll; sie selbst zählt nicht.

    Returns:
        bool: True, wenn der Name vergeben ist.

    """
    others = Character.objects.filter_family(db_key__iexact=name)
    if character:
        others = others.exclude(id=character.id)
    return others.exists()


def menunode_welcome(caller, raw_string="", **kwargs):
    """
    Erster Schritt: nach dem Namen fragen. Der Contrib beginnt immer bei
    einem Knoten dieses Namens.

    Args:
        caller (Session): Die Verbindung des Spielers; an ihr hängt die
            entstehende Figur als `new_char`.
        raw_string (str): Die letzte Eingabe.

    Keyword Args:
        error (str): Warum der zuletzt eingegebene Name nicht ging.

    Returns:
        tuple: Text und Auswahl des Knotens.

    """
    caller.new_char.db.chargen_step = "menunode_welcome"
    text = (
        "|wEine neue Figur|n\n\n"
        f"Wie soll deine Figur heißen? Ein Name hat {NAME_MIN} bis {NAME_MAX} Buchstaben."
    )
    if error := kwargs.get("error"):
        text += f"\n\n|r{error}|n Gib einen anderen Namen ein."
    return text, [_STOP, {"key": "_default", "goto": _check_name}]


def _check_name(caller, raw_string, **kwargs):
    """
    Nimmt den eingegebenen Namen an oder schickt mit einer Begründung
    zurück zur Frage. Ein angenommener Name wird sofort an die Figur
    geschrieben und ist damit für andere vergeben.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Der eingegebene Name.

    Returns:
        str or tuple: Der nächste Knoten, bei einem Fehler mit Begründung.

    """
    name = tidy_name(raw_string)
    problem = name_problem(name)
    if not problem and name_taken(name, caller.new_char):
        problem = f"Der Name {name} ist schon vergeben."
    if problem:
        return "menunode_welcome", {"error": problem}
    caller.new_char.key = name
    return "menunode_confirm_name"


def menunode_confirm_name(caller, raw_string="", **kwargs):
    """
    Zweiter Schritt: den Namen bestätigen lassen.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Returns:
        tuple: Text und Auswahl des Knotens.

    """
    character = caller.new_char
    character.db.chargen_step = "menunode_confirm_name"
    text = f"Deine Figur heißt dann |w{character.key}|n. Bleibt es dabei?"
    options = [
        {"key": ("ja", "j"), "desc": "so soll sie heißen", "goto": "menunode_end"},
        {"key": ("nein", "n"), "desc": "anderen Namen wählen", "goto": "menunode_welcome"},
        _STOP,
    ]
    return text, options


def menunode_end(caller, raw_string="", **kwargs):
    """
    Schluss: Die Figur ist fertig. Danach betritt der Contrib mit ihr das
    Spiel.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Returns:
        tuple: Der Abschiedstext, ohne Auswahl; damit endet das Menü.

    """
    character = caller.new_char
    character.attributes.remove("chargen_step")
    return f"|w{character.key}|n ist erschaffen. Viel Vergnügen im Spiel!", None


def menunode_pause(caller, raw_string="", **kwargs):
    """
    Unterbrechung: Das Menü endet, die Figur bleibt unfertig liegen.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Returns:
        tuple: Der Hinweistext, ohne Auswahl; damit endet das Menü.

    """
    return "Die Erstellung ist unterbrochen. Mit |werschaffe|n machst du später weiter.", None
