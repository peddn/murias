"""
Karten aus dem Karteneditor: aus einer Kartendatei wird, was das Contrib
`grid/xyzgrid` braucht.

Der Karteneditor (`tools/karteneditor`, Anleitung in `docs/karteneditor.md`)
speichert Karten als JSON-Datei. Dieses Modul liest so eine Datei, prüft sie
und baut daraus je Karte die Zeichnung, die Prototypen der Räume und die
Übergänge. Ein Kartenmodul des Spiels braucht dann nur noch wenige Zeilen,
siehe `world/nereid/baumbar.py`.

Das Format (Version 8)
----------------------

    {
      "format": "murias-karten", "version": 8,
      "templates": [{"name": "Kellerraum", "key": "…", "desc": "…",
                     "details": [{"words": ["regal"], "text": "…"}],
                     "messages": ["…"]}],
      "stocks": [{"territory": "keller", "prototype": "RIESENRATTE",
                  "count": 2, "delay": 300}],
      "maps": [{
        "zcoord": "baumbar_keller", "reset": 1800,
        "rooms": [{"x": 0, "y": 1, "key": "…", "desc": "…",
                   "details": [{"words": ["fass"], "text": "…"}],
                   "messages": ["…"],
                   "template": "Kellerraum", "territory": "keller",
                   "fixed": [{"prototype": "RIESENSPINNE", "delay": 1800}],
                   "items": [{"prototype": "KELLERSCHLUESSEL"}],
                   "typeclass": "world.nereid.raeume.baumbar.Bretterraum"}],
        "transitions": [{"x": 0, "y": 2, "symbol": "T",
                         "target": {"zcoord": "baumbar", "x": 0, "y": 1}}],
        "links": [{"gx": 1, "gy": 2, "symbol": "-"},
                  {"gx": 4, "gy": 1, "symbol": "d", "feature": "passage",
                   "commands": ["klettere loch runter"]}]
      }]
    }

Räume und Übergänge stehen auf ganzen Koordinaten (x, y). Wege stehen auf
dem feinen Gitter (gx, gy), in dem ein Raum (x, y) auf (2x, 2y) liegt; so
lässt sich jedes Zeichen der Zeichnung genau festhalten.

Vorlagen (`templates`) gelten für alle Karten der Datei. Ein Raum mit einer
Vorlage (`template`, ihr Name) übernimmt von ihr, was er selbst leer lässt:
Name, Beschreibung und Raummeldungen, und die Einzelheiten der Vorlage,
soweit er kein Wort davon selbst belegt.

Raummeldungen (`messages`) sind Sätze, von denen ab und zu einer im Raum
erscheint, solange dort jemand spielt (`world/ambient.py`). Im Spiel
trägt der Raum sie als Attribut `room_messages`, wie Evennias
`ExtendedRoom` es vorsieht.

Bestände (`stocks`) sagen, wie viele Gegner einer Art in einem Revier
leben sollen und wie lange es dauert, bis ein getöteter ersetzt ist
(`delay`, in Sekunden). Ein Revier sind alle Räume mit demselben
`territory`; im Spiel trägt jeder Raum sein Revier als Marke in der Gruppe
`revier` (`PlaceRoom.at_object_post_spawn`). Ein fester Gegner (`fixed`)
steht in genau einem Raum und kommt nach seiner Wartezeit dorthin zurück.
Der Verwalter der Bestände (`world/bestaende.py`) liest die Regeln über
`rules` aus der Datei.

Feste Dinge (`items`) liegen in einem Raum: Ein Ding aus seinem
Prototyp entsteht beim Ins-Spiel-Bringen und mit jedem Reset des Reviers
neu, wenn keines dieses Prototyps mehr im Raum liegt
(`PlaceRoom.restock`). Der Raum trägt sie als Attribut `fixed_items`.

Ein Raum mit eigenem Verhalten (`typeclass`) bekommt statt `PlaceRoom` eine
Unterklasse davon, geschrieben in einer Datei eines Ordners aus
`BEHAVIOR_PACKAGES`, etwa `world/nereid/raeume/baumbar.py`. Ohne Angabe erbt er die Klasse des
Eltern-Prototyps.

Eine Karte kann sagen, nach wie vielen Sekunden ihre Reviere
zurückgesetzt werden (`reset`; 0 heißt nie). Ohne Angabe gilt
`reset.INTERVAL`. Geht ein Revier über mehrere Karten, gilt die kürzeste
Zeit (`world/reset.py`). Das Kartenmodul stellt die Zeiten über `resets`
als `RESETS` bereit.

Ein Weg kann einen Zusatz haben (`feature`), der die Ausgänge an seinen
Enden verändert:

- `"door"`: eine Tür (`typeclasses.exits.DoorExit`). Wahlweise `noun` (das
  Wort, Vorgabe „Tür“) und `gender` (`m`, `f`, `n`), `closed` (am Anfang
  geschlossen, Vorgabe `true`), `key` (welcher Schlüssel passt),
  `locked` (am Anfang abgeschlossen) und `desc` (was man bei `schau tür`
  liest, vor dem Zustand der Tür).
- `"passage"`: ein Durchgang (`PassageExit`), durch den man nur mit einer
  seiner Eingaben kommt (`commands`, etwa „klettere loch runter“), nicht
  über die Richtung. Wahlweise `mobs` (Gegner dürfen hindurch) und die
  Texte `text_self`, `text_others`, `text_arrive`.

Versionen 1 (ohne Vorlagen), 2 (ohne Bestände), 3 (ohne Zusätze an
Wegen), 4 (ohne Reset-Zeit), 5 (ohne feste Dinge), 6 (ohne Verhalten)
und 7 (ohne Raummeldungen) werden weiter gelesen.

Alles hier sind reine Funktionen ohne Datenbank.

"""

import copy
import importlib
import json
import re
import sys

from evennia.contrib.grid.xyzgrid import xymap_legend
from evennia.utils import logger

FORMAT = "murias-karten"
VERSION = 8
# Diese Versionen lassen sich lesen.
VERSIONS = (1, 2, 3, 4, 5, 6, 7, 8)
# Größte Karte: so viele Räume je Richtung.
SIZE = 20
# Zeichen für Wege, wie sie das Contrib kennt.
LINKS = ("-", "|", "/", "\\", "x", "+", "u", "d", "v", "^", "<", ">")
# Zeichen für Übergänge: Großbuchstaben, die das Contrib nicht belegt (I ist
# vergeben).
TRANSITIONS = tuple("TLABCDEFGHJKMNOPQRSUVWXYZ")

_NAME = re.compile(r"[a-z0-9_]+")
# Der Python-Pfad einer Klasse, etwa world.nereid.raeume.baumbar.Bretterraum.
_CLASS_PATH = re.compile(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)+")
# In diesen Ordnern stehen Raumklassen mit eigenem Verhalten, eine Datei je
# Ort; der Editor bietet jede Unterklasse von PlaceRoom aus jeder Datei darin
# an. Eine neue Datei findet er von selbst, ein neuer Ordner kommt hierher.
BEHAVIOR_PACKAGES = ("world.nereid.raeume",)
# Zusätze an Wegen und die Klassen der Ausgänge, die sie ergeben.
DOOR_EXIT = "typeclasses.exits.DoorExit"
PASSAGE_EXIT = "typeclasses.exits.PassageExit"
FEATURES = {"door": DOOR_EXIT, "passage": PASSAGE_EXIT}
# Was zu welchem Zusatz gehört.
_DOOR_FIELDS = ("closed", "locked", "noun", "gender", "key", "desc")
_PASSAGE_FIELDS = ("commands", "mobs", "text_self", "text_others", "text_arrive")
GENDERS = ("m", "f", "n")
# Himmelsrichtung von einem Raum zu einem Feld neben ihm, wie das XYZGrid
# sie für die Prototypen der Ausgänge benutzt: (x, y, richtung).
_DIRECTIONS = {
    (0, 1): "n",
    (1, 1): "ne",
    (1, 0): "e",
    (1, -1): "se",
    (0, -1): "s",
    (-1, -1): "sw",
    (-1, 0): "w",
    (-1, 1): "nw",
}
# Wo ein Weg Räume verbindet, vom Weg aus gesehen. Hoch und runter können in
# jeder Richtung neben dem Raum liegen; Kreuzungen tragen keinen Zusatz.
_LINK_ENDS = {
    "-": ((-1, 0), (1, 0)),
    "<": ((-1, 0), (1, 0)),
    ">": ((-1, 0), (1, 0)),
    "|": ((0, -1), (0, 1)),
    "v": ((0, -1), (0, 1)),
    "^": ((0, -1), (0, 1)),
    "/": ((-1, -1), (1, 1)),
    "\\": ((-1, 1), (1, -1)),
    "u": tuple(_DIRECTIONS),
    "d": tuple(_DIRECTIONS),
}
# So heißen die Klassen der Übergänge: Transition_<karte>_<zeichen>.
_TRANSITION = "Transition_"
# Der Name einer Klasse, im Unterschied zu einer Konstanten wie XYMAP_DATA:
# beginnt groß und enthält Kleinbuchstaben.
_CLASS_NAME = re.compile(r"[A-Z]\w*[a-z]\w*")


class MapError(ValueError):
    """Eine Kartendatei passt nicht zum Format; der Text sagt, was nicht stimmt."""


def _coordinate(value, limit, where):
    """Prüft eine Koordinate und liefert sie."""
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value < limit:
        raise MapError(f"{where}: {value!r} ist keine Koordinate von 0 bis {limit - 1}.")
    return value


def _text(value, where):
    """Prüft, dass ein Feld ein Text ist."""
    if not isinstance(value, str):
        raise MapError(f"{where} muss ein Text sein.")


def _items(holder, field, where):
    """Liefert eine Liste aus den Daten; fehlt sie, ist sie leer."""
    value = holder.get(field, []) if isinstance(holder, dict) else None
    if not isinstance(value, list):
        raise MapError(f"{where}: „{field}“ ist keine Liste.")
    return value


def _territory(value, at):
    """Prüft den Namen eines Reviers und liefert ihn."""
    if not isinstance(value, str) or not _NAME.fullmatch(value):
        raise MapError(f"{at}: Ein Revier heißt nur mit Kleinbuchstaben, Ziffern und _.")
    return value


def _prototype(value, at):
    """Prüft den Namen eines Prototyps für einen Gegner und liefert ihn."""
    if not isinstance(value, str) or not value.strip():
        raise MapError(f"{at} braucht einen Prototyp (etwa RATTE).")
    return value


def _count(value, at):
    """Prüft eine Zahl, die nicht negativ sein darf (Sollzahl, Wartezeit)."""
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise MapError(f"{at} muss eine ganze Zahl ab 0 sein, nicht {value!r}.")


def normalize_command(text):
    """Eine Eingabe in der Form, in der das Spiel vergleicht: klein, einfache Leerzeichen."""
    return " ".join(text.lower().split())


def _check_feature(link, at):
    """Prüft den Zusatz eines Wegs: Tür oder Durchgang mit ihren Angaben."""
    feature = link.get("feature")
    if feature is None:
        fields = [field for field in (*_DOOR_FIELDS, *_PASSAGE_FIELDS) if field in link]
        if fields:
            raise MapError(f"{at}: „{fields[0]}“ gibt es nur bei einer Tür oder einem Durchgang.")
        return
    if feature not in FEATURES:
        raise MapError(f"{at}: {feature!r} ist kein Zusatz (door, passage).")
    if link["symbol"] not in _LINK_ENDS:
        raise MapError(f"{at}: Auf einer Kreuzung kann keine Tür und kein Durchgang sein.")
    wrong = _PASSAGE_FIELDS if feature == "door" else _DOOR_FIELDS
    for field in wrong:
        if field in link:
            which = "einem Durchgang" if feature == "door" else "einer Tür"
            raise MapError(f"{at}: „{field}“ gibt es nur bei {which}.")
    if feature == "door":
        for field in ("closed", "locked"):
            if field in link and not isinstance(link[field], bool):
                raise MapError(
                    f"{at}: „{field}“ (geschlossen, abgeschlossen) muss true oder false sein."
                )
        if link.get("locked") and link.get("closed") is False:
            raise MapError(f"{at}: Abgeschlossen sein kann nur eine geschlossene Tür.")
        if "noun" in link and (not isinstance(link["noun"], str) or not link["noun"].strip()):
            raise MapError(f"{at}: Das Wort der Tür muss ein Text sein, nicht leer.")
        if "gender" in link and link["gender"] not in GENDERS:
            raise MapError(f"{at}: Das Geschlecht des Worts ist m, f oder n.")
        if "key" in link and not isinstance(link["key"], str):
            raise MapError(f"{at}: Der Schlüssel muss ein Text sein.")
        _text(link.get("desc", ""), f"{at}: Die Beschreibung der Tür")
        return
    commands = link.get("commands")
    if not isinstance(commands, list) or not all(isinstance(text, str) for text in commands):
        raise MapError(f"{at}: Die Eingaben eines Durchgangs sind eine Liste von Texten.")
    if not [text for text in commands if text.strip()]:
        raise MapError(f"{at}: Ein Durchgang braucht mindestens eine Eingabe.")
    if "mobs" in link and not isinstance(link["mobs"], bool):
        raise MapError(f"{at}: „mobs“ (Gegner dürfen hindurch) muss true oder false sein.")
    for field in ("text_self", "text_others", "text_arrive"):
        _text(link.get(field, ""), f"{at}: „{field}“")


def _check_texts(holder, at):
    """Prüft Name, Beschreibung, Einzelheiten und Raummeldungen eines Raums oder einer Vorlage."""
    _text(holder.get("key", ""), f"{at}: Der Name")
    _text(holder.get("desc", ""), f"{at}: Die Beschreibung")
    messages = holder.get("messages", [])
    if not isinstance(messages, list) or not all(isinstance(text, str) for text in messages):
        raise MapError(f"{at}: Die Raummeldungen sind keine Liste von Texten.")
    for detail in _items(holder, "details", at):
        words = detail.get("words") if isinstance(detail, dict) else None
        if not isinstance(words, list) or not all(isinstance(word, str) for word in words):
            raise MapError(f"{at}: Die Wörter einer Einzelheit sind keine Liste von Texten.")
        _text(detail.get("text", ""), f"{at}: Der Text einer Einzelheit")


def check(data):
    """
    Prüft den Inhalt einer Kartendatei.

    Geprüft wird alles, woran das Einlesen ins Spiel scheitern würde: das
    Format, die Namen der Karten, Koordinaten, die Zeichen und die Ziele der
    Übergänge. Was nur unschön ist (ein Raum ohne Beschreibung, ein Raum
    ohne Weg), meldet der Editor als Hinweis und wird hier nicht beanstandet.

    Args:
        data (dict): Der Inhalt der Datei.

    Returns:
        dict: Dieselben Daten, unverändert.

    Raises:
        MapError: Wenn etwas nicht stimmt; der Text sagt, was.

    """
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise MapError(f'Das ist keine Kartendatei (erwartet: "format": "{FORMAT}").')
    if data.get("version") not in VERSIONS:
        raise MapError(
            f"Unbekannte Version {data.get('version')!r}; bekannt ist bis Version {VERSION}."
        )
    names = set()
    for template in _items(data, "templates", "Die Datei"):
        name = template.get("name") if isinstance(template, dict) else None
        if not isinstance(name, str) or not name.strip():
            raise MapError("Eine Vorlage braucht einen Namen.")
        if name in names:
            raise MapError(f"Der Name der Vorlage „{name}“ kommt doppelt vor.")
        names.add(name)
        _check_texts(template, f"Vorlage „{name}“")
    stocks = set()
    for stock in _items(data, "stocks", "Die Datei"):
        if not isinstance(stock, dict):
            raise MapError("Ein Bestand ist kein Eintrag mit Feldern.")
        territory = _territory(stock.get("territory"), "Ein Bestand")
        prototype = _prototype(stock.get("prototype"), f"Bestand im Revier „{territory}“")
        at = f"Bestand „{territory}/{prototype}“"
        _count(stock.get("count"), f"{at}: Die Sollzahl")
        _count(stock.get("delay"), f"{at}: Die Wartezeit")
        if (territory, prototype) in stocks:
            raise MapError(f"{at} kommt doppelt vor.")
        stocks.add((territory, prototype))
    maps = _items(data, "maps", "Die Datei")
    if not maps:
        raise MapError("Die Datei enthält keine Karte.")
    rooms_of = {}
    for index, entry in enumerate(maps):
        where = f"Karte {index + 1}"
        if not isinstance(entry, dict):
            raise MapError(f"{where} ist kein Eintrag mit Feldern.")
        zcoord = entry.get("zcoord")
        if not isinstance(zcoord, str) or not _NAME.fullmatch(zcoord):
            raise MapError(
                f"{where}: Der Name der Karte darf nur Kleinbuchstaben, Ziffern und _ enthalten."
            )
        if zcoord in rooms_of:
            raise MapError(f"Der Name der Karte „{zcoord}“ kommt doppelt vor.")
        where = f"Karte „{zcoord}“"
        if "reset" in entry:
            _count(entry["reset"], f"{where}: Die Zeit bis zum Reset")
        taken = set()

        def claim(position, what):
            if position in taken:
                raise MapError(
                    f"{where}: Feld ({position[0] / 2:g}, {position[1] / 2:g}) ist doppelt"
                    f" belegt ({what})."
                )
            taken.add(position)

        rooms_of[zcoord] = set()
        for room in _items(entry, "rooms", where):
            x = _coordinate(room.get("x"), SIZE, f"{where}, Raum")
            y = _coordinate(room.get("y"), SIZE, f"{where}, Raum")
            claim((2 * x, 2 * y), "Raum")
            rooms_of[zcoord].add((x, y))
            at = f"{where}, Raum ({x}, {y})"
            _check_texts(room, at)
            if "template" in room and room["template"] not in names:
                raise MapError(f"{at}: Eine Vorlage „{room['template']}“ gibt es nicht.")
            if "territory" in room:
                _territory(room["territory"], at)
            for fixed in _items(room, "fixed", at):
                if not isinstance(fixed, dict):
                    raise MapError(f"{at}: Ein fester Gegner ist kein Eintrag mit Feldern.")
                _prototype(fixed.get("prototype"), f"{at}: Ein fester Gegner")
                _count(fixed.get("delay"), f"{at}: Die Wartezeit eines festen Gegners")
            for item in _items(room, "items", at):
                if not isinstance(item, dict):
                    raise MapError(f"{at}: Ein festes Ding ist kein Eintrag mit Feldern.")
                if not isinstance(item.get("prototype"), str) or not item["prototype"].strip():
                    raise MapError(f"{at}: Ein festes Ding braucht einen Prototyp.")
            if "typeclass" in room and not (
                isinstance(room["typeclass"], str) and _CLASS_PATH.fullmatch(room["typeclass"])
            ):
                raise MapError(
                    f"{at}: Das Verhalten muss der Python-Pfad einer Klasse sein, etwa"
                    " world.nereid.raeume.baumbar.Bretterraum."
                )
        symbols = set()
        for transition in _items(entry, "transitions", where):
            x = _coordinate(transition.get("x"), SIZE, f"{where}, Übergang")
            y = _coordinate(transition.get("y"), SIZE, f"{where}, Übergang")
            claim((2 * x, 2 * y), "Übergang")
            symbol = transition.get("symbol")
            if symbol not in TRANSITIONS:
                raise MapError(f"{where}: {symbol!r} ist kein Zeichen für einen Übergang.")
            if symbol in symbols:
                raise MapError(
                    f"{where}: Das Zeichen {symbol} kommt doppelt vor; jeder Übergang braucht"
                    " ein eigenes."
                )
            symbols.add(symbol)
        for link in _items(entry, "links", where):
            gx = _coordinate(link.get("gx"), 2 * SIZE - 1, f"{where}, Weg")
            gy = _coordinate(link.get("gy"), 2 * SIZE - 1, f"{where}, Weg")
            claim((gx, gy), "Weg")
            if link.get("symbol") not in LINKS:
                raise MapError(f"{where}: {link.get('symbol')!r} ist kein Zeichen für einen Weg.")
            _check_feature(link, f"{where}, Weg bei ({gx / 2:g}, {gy / 2:g})")
    # die Ziele der Übergänge: erst jetzt sind alle Karten bekannt
    for entry in maps:
        for transition in entry.get("transitions", []):
            at = (
                f"Karte „{entry['zcoord']}“, Übergang {transition['symbol']}"
                f" ({transition['x']}, {transition['y']})"
            )
            target = transition.get("target")
            if not isinstance(target, dict) or target.get("zcoord") not in rooms_of:
                raise MapError(f"{at}: Das Ziel fehlt.")
            if (target.get("x"), target.get("y")) not in rooms_of[target["zcoord"]]:
                raise MapError(
                    f"{at}: Am Ziel ({target.get('x')}, {target.get('y')}) auf"
                    f" {target['zcoord']} steht kein Raum."
                )
    return data


def cells(entry):
    """
    Nennt alle belegten Felder einer Karte auf dem feinen Gitter.

    Args:
        entry (dict): Eine Karte aus der Datei.

    Returns:
        dict: `{(gx, gy): zeichen}`; ein Raum ist `#`.

    """
    found = {(2 * room["x"], 2 * room["y"]): "#" for room in entry.get("rooms", [])}
    for transition in entry.get("transitions", []):
        found[(2 * transition["x"], 2 * transition["y"])] = transition["symbol"]
    for link in entry.get("links", []):
        found[(link["gx"], link["gy"])] = link["symbol"]
    return found


def map_text(entry):
    """
    Zeichnet eine Karte als Text, so wie das Contrib sie einliest: zwei
    Eckmarken `+` in derselben Spalte, danach und davor je eine Leerzeile,
    Spalte `x = 0` zwei Zeichen rechts der Marke, unterste Zeile `y = 0`.

    Args:
        entry (dict): Eine Karte aus der Datei.

    Returns:
        str: Die Zeichnung mit Randbeschriftung.

    """
    found = cells(entry)
    max_x = max((-(-gx // 2) for gx, _gy in found), default=0)
    max_y = max((-(-gy // 2) for _gx, gy in found), default=0)
    header = " +" + "".join(f" {x % 10}" for x in range(max_x + 1))
    lines = []
    for gy in range(2 * max_y, -1, -1):
        label = f"{gy // 2:>2} " if gy % 2 == 0 else "   "
        row = "".join(found.get((gx, gy), " ") for gx in range(2 * max_x + 1))
        lines.append((label + row).rstrip())
    return "\n".join(["", header, "", *lines, "", header, ""])


def _details(holder):
    """Die Einzelheiten eines Raums oder einer Vorlage als `{wort: text}`."""
    return {
        word: detail.get("text", "")
        for detail in holder.get("details", [])
        for word in detail["words"]
    }


def resolve(room, templates=()):
    """
    Was ein Raum im Spiel ist, mit dem, was er von seiner Vorlage übernimmt.

    Args:
        room (dict): Ein Raum aus der Datei.
        templates (list, optional): Die Vorlagen der Datei.

    Returns:
        tuple: `(key, desc, details, messages)`, die Einzelheiten als
        `{wort: text}`. Name, Beschreibung und Raummeldungen kommen aus der
        Vorlage, wenn sie im Raum leer sind; die Einzelheiten der Vorlage
        gelten, soweit der Raum kein Wort davon selbst belegt.

    """
    key, desc = room.get("key", ""), room.get("desc", "")
    details = _details(room)
    messages = [text for text in room.get("messages", []) if text.strip()]
    template = next((t for t in templates if t["name"] == room.get("template")), None)
    if template:
        key = key if key.strip() else template.get("key", "")
        desc = desc if desc.strip() else template.get("desc", "")
        details = {**_details(template), **details}
        messages = messages or [text for text in template.get("messages", []) if text.strip()]
    return key, desc, details, messages


def prototypes(entry, templates=()):
    """
    Baut die Prototypen der Räume einer Karte.

    Args:
        entry (dict): Eine Karte aus der Datei.
        templates (list, optional): Die Vorlagen der Datei; ein Raum
            übernimmt von seiner, was er selbst leer lässt (`resolve`).

    Returns:
        dict: `{(x, y): {"key": …, "desc": …, "territory": …,
        "fixed_items": […]}}`; hat der Raum Einzelheiten, dazu
        `"attrs": [("details", {wort: text})]` mit einem Eintrag je Wort.
        `territory` ist das Revier oder leer; Evennia macht daraus ein
        Attribut, und der Raum daraus seine Marke
        (`PlaceRoom.at_object_post_spawn`). `fixed_items` sind die
        Prototypen der festen Dinge, je Ding einer. `typeclass` steht nur
        da, wenn der Raum ein eigenes Verhalten hat.

    """
    found = {}
    for room in entry.get("rooms", []):
        key, desc, details, messages = resolve(room, templates)
        # das Revier immer, auch leer: Beim Aktualisieren lässt Evennia einen
        # Wert stehen, der im Prototyp fehlt; die Marke bliebe dann am Raum
        prototype = {
            "key": key,
            "desc": desc,
            "territory": room.get("territory", ""),
            # ebenso die festen Dinge, auch ohne welche
            "fixed_items": [item["prototype"] for item in room.get("items", [])],
            # ebenso die Raummeldungen, auch ohne welche
            "room_messages": messages,
        }
        if room.get("typeclass"):
            prototype["typeclass"] = room["typeclass"]
        if details:
            prototype["attrs"] = [("details", details)]
        found[(room["x"], room["y"])] = prototype
    return found


def exits(entry):
    """
    Baut die Prototypen der Ausgänge, die ein Zusatz an einem Weg verändert:
    Türen und Durchgänge.

    Ein Zusatz gilt für die Ausgänge der Räume, die der Weg an seinen Enden
    berührt; ein Ausgang heißt beim XYZGrid nach dem Raum, aus dem er führt,
    und der Himmelsrichtung, in der der Weg von dort ausgeht.

    Args:
        entry (dict): Eine Karte aus der Datei.

    Returns:
        dict: `{(x, y, richtung): {"typeclass": …, …}}`. Eine Tür dazu mit
        `closed_at_start`, `locked_at_start` (ihr Zustand beim ersten Mal im
        Spiel), `door_noun`, `door_gender`, `door_key` und `desc`; ein Durchgang mit
        `commands` (in der Form, in der das Spiel vergleicht), `mobs` und
        seinen Texten. Alle Angaben stehen immer da, auch leer: Beim
        Aktualisieren ließe Evennia sonst einen alten Wert stehen.

    """
    rooms = {(2 * room["x"], 2 * room["y"]) for room in entry.get("rooms", [])}
    found = {}
    for link in entry.get("links", []):
        feature = link.get("feature")
        if feature not in FEATURES:
            continue
        if feature == "door":
            prototype = {
                "typeclass": DOOR_EXIT,
                "closed_at_start": link.get("closed", True),
                "locked_at_start": link.get("locked", False),
                "door_noun": link.get("noun", "Tür"),
                "door_gender": link.get("gender", "f"),
                "door_key": link.get("key", ""),
                "desc": link.get("desc", ""),
            }
        else:
            prototype = {
                "typeclass": PASSAGE_EXIT,
                "commands": [normalize_command(text) for text in link["commands"] if text.strip()],
                "mobs": link.get("mobs", False),
                "text_self": link.get("text_self", ""),
                "text_others": link.get("text_others", ""),
                "text_arrive": link.get("text_arrive", ""),
            }
        for dx, dy in _LINK_ENDS.get(link["symbol"], ()):
            node = (link["gx"] + dx, link["gy"] + dy)
            if node in rooms:
                direction = _DIRECTIONS[(-dx, -dy)]
                found[(node[0] // 2, node[1] // 2, direction)] = dict(prototype)
    return found


def rules(data, module):
    """
    Die Regeln für den Verwalter der Bestände (`world/bestaende.py`).

    Args:
        data (dict): Der Inhalt einer Kartendatei, schon geprüft.
        module (str): Der Name des Kartenmoduls; er macht die Kennung jeder
            Regel im ganzen Spiel eindeutig.

    Returns:
        list: Je Regel ein Wörterbuch mit `key` (Kennung; Gegner aus dieser
        Regel tragen sie als Marke), `prototype`, `count` (Sollzahl),
        `delay` (Wartezeit in Sekunden), `territory` (das Revier, in dessen
        Räume ein Gegner gesetzt werden darf), `rooms` und `fixed`. Erst die
        Bestände der Datei, dann je fester Gegner eine Regel mit Sollzahl 1,
        ohne Revier und mit seinem einen Raum in `rooms` als `(x, y, karte)`.

    """
    found = []
    for stock in data.get("stocks", []):
        found.append(
            {
                "key": f"{module}:{stock['territory']}/{stock['prototype']}",
                "prototype": stock["prototype"],
                "count": stock["count"],
                "delay": stock["delay"],
                "territory": stock["territory"],
                "rooms": [],
                "fixed": False,
            }
        )
    for entry in data["maps"]:
        for room in entry.get("rooms", []):
            for index, fixed in enumerate(room.get("fixed", [])):
                place = f"{entry['zcoord']}({room['x']},{room['y']})"
                found.append(
                    {
                        "key": f"{module}:{place}#{index}/{fixed['prototype']}",
                        "prototype": fixed["prototype"],
                        "count": 1,
                        "delay": fixed["delay"],
                        "territory": None,
                        "rooms": [(room["x"], room["y"], entry["zcoord"])],
                        "fixed": True,
                    }
                )
    return found


def resets(data):
    """
    Die Reset-Zeiten der Karten, für den Reset der Reviere (`world/reset.py`).

    Args:
        data (dict): Der Inhalt einer Kartendatei, schon geprüft.

    Returns:
        dict: Name der Karte zu Sekunden (0 heißt nie); nur Karten, die eine
        Zeit angeben.

    """
    return {entry["zcoord"]: entry["reset"] for entry in data["maps"] if "reset" in entry}


def legend(entry, module):
    """
    Baut die Übergänge einer Karte: je Zeichen eine Klasse, die den Raum
    nennt, in dem man ankommt.

    Das XYZGrid legt die Karten samt diesen Klassen in der Datenbank ab und
    merkt sich dabei nur, in welchem Modul eine Klasse unter welchem Namen
    steht. Die Klassen werden deshalb in das Kartenmodul eingetragen, als
    stünden sie dort geschrieben.

    Args:
        entry (dict): Eine Karte aus der Datei.
        module (str): Der Name des Kartenmoduls, etwa
            `"world.nereid.baumbar"`; es muss schon geladen sein.

    Returns:
        dict: `{zeichen: klasse}` für den Eintrag `legend` der Karte.

    """
    found = {}
    for transition in entry.get("transitions", []):
        target = transition["target"]
        symbol = transition["symbol"]
        name = f"{_TRANSITION}{entry['zcoord']}_{symbol}"
        node = type(
            name,
            (xymap_legend.TransitionMapNode,),
            {
                "__doc__": f"Auf der Karte `{entry['zcoord']}`: nach `{target['zcoord']}`.",
                "__module__": module,
                "symbol": symbol,
                "target_map_xyz": (target["x"], target["y"], target["zcoord"]),
            },
        )
        setattr(sys.modules[module], name, node)
        found[symbol] = node
    return found


def missing_transition(module, name):
    """
    Steht für einen Übergang ein, den es im Kartenmodul nicht mehr gibt, den
    die Datenbank aber noch kennt.

    Das XYZGrid legt alle Karten samt den Klassen ihrer Übergänge in einem
    einzigen Wert in der Datenbank ab. Findet es beim Lesen auch nur eine
    dieser Klassen nicht mehr, ist der ganze Wert unlesbar, und
    `evennia xyzgrid add` scheitert mit "'str' object does not support item
    assignment", für alle Karten des Spiels. Das geschieht, wenn in der
    Kartendatei ein Übergang gestrichen oder sein Zeichen geändert wurde,
    und es geschah beim Umstieg von den von Hand geschriebenen Klassen
    (`BaumbarToKeller`) auf die aus der Datei erzeugten.

    Ein Kartenmodul reicht deshalb seine unbekannten Namen hierher weiter:

        def __getattr__(name):
            return karten.missing_transition(__name__, name)

    Der Ersatz dient nur dazu, dass sich der alte Wert lesen lässt; das
    nächste `evennia xyzgrid add` ersetzt ihn durch den Stand der Datei.

    Args:
        module (str): Der Name des Kartenmoduls.
        name (str): Der gesuchte Name.

    Returns:
        type: Ein Übergang ohne Ziel, wenn der Name der einer Klasse sein
        kann.

    Raises:
        AttributeError: Bei jedem anderen Namen, etwa einer Konstanten wie
            `XYMAP_DATA`, nach der das XYZGrid ein Kartenmodul fragt.

    """
    if not _CLASS_NAME.fullmatch(name):
        raise AttributeError(f"module {module!r} has no attribute {name!r}")
    node = type(
        name,
        (xymap_legend.TransitionMapNode,),
        {
            "__doc__": "Ein Übergang, den es im Kartenmodul nicht mehr gibt.",
            "__module__": module,
            "symbol": name[-1] if name.startswith(_TRANSITION) else "T",
        },
    )
    # im Modul eintragen: Solange der alte Wert noch nicht ganz ersetzt ist,
    # wird er auch wieder geschrieben, und dabei muss unter dem Namen
    # dieselbe Klasse zu finden sein
    setattr(sys.modules[module], name, node)
    return node


def build(data, module, finish=None, options=None):
    """
    Baut aus dem Inhalt einer Kartendatei die Liste, die ein Kartenmodul als
    `XYMAP_DATA_LIST` bereitstellt.

    Args:
        data (dict): Der Inhalt der Datei; er wird vorher geprüft.
        module (str): Der Name des Kartenmoduls, das diese Karten
            bereitstellt (`__name__`); dort werden die Übergänge eingetragen,
            siehe `legend`.
        finish (callable, optional): Bekommt die Prototypen der Räume einer
            Karte und liefert sie fertig zurück, etwa mit den
            Eltern-Prototypen des Spiels.
        options (dict, optional): Die Einstellungen (`options`) jeder Karte;
            jede bekommt ihre eigene Kopie.

    Returns:
        list: Je Karte ein Wörterbuch mit `zcoord`, `map`, `legend`,
        `prototypes` und, wenn angegeben, `options`.

    Raises:
        MapError: Wenn die Daten nicht zum Format passen.

    """
    check(data)
    # Das XYZGrid erkennt vorhandene Ausgänge nur unter den Unterklassen von
    # XYZExit, die Python schon geladen hat. `evennia xyzgrid spawn` läuft als
    # eigener Prozess; ohne die Klassen der Türen und Durchgänge legte es
    # neben jeder vorhandenen Tür eine zweite an.
    for path in FEATURES.values():
        importlib.import_module(path.rsplit(".", 1)[0])
    # Ebenso die Klassen der Räume mit eigenem Verhalten. Hat ihr Modul einen
    # Fehler, trifft das nur diese Räume: Er kommt ins Log, und die Karte
    # lässt sich trotzdem lesen. Sonst machte ein Tippfehler in einer Datei mit Raumklassen
    # die ganze Karte und die gespeicherten Daten des XYZGrid unlesbar.
    modules = {
        room["typeclass"].rsplit(".", 1)[0]
        for entry in data["maps"]
        for room in entry.get("rooms", [])
        if room.get("typeclass")
    }
    for name in sorted(modules):
        try:
            importlib.import_module(name)
        except Exception as error:  # noqa: BLE001 – ein Fehler im Code eines Raums
            logger.log_err(
                f"Karten von {module}: Die Raumklassen in {name} lassen sich nicht laden"
                f" ({type(error).__name__}: {error}); Räume mit diesem Verhalten"
                " bekommen beim Neuladen eine Standardklasse."
            )
    built = []
    templates = data.get("templates", [])
    for entry in data["maps"]:
        rooms = {**prototypes(entry, templates), **exits(entry)}
        area = {
            "zcoord": entry["zcoord"],
            "map": map_text(entry),
            "legend": legend(entry, module),
            "prototypes": finish(rooms) if finish else rooms,
        }
        if options is not None:
            area["options"] = copy.deepcopy(options)
        built.append(area)
    return built


def read(path):
    """
    Liest eine Kartendatei.

    Args:
        path (Path): Die Datei.

    Returns:
        dict: Ihr Inhalt, ungeprüft.

    Raises:
        MapError: Wenn die Datei kein JSON enthält.

    """
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise MapError(f"{path.name} ist kein gültiges JSON: {error}") from error


def dump(data):
    """
    Schreibt den Inhalt einer Kartendatei als Text, in derselben Form wie der
    Editor: eingerückt, Umlaute lesbar, mit Zeilenende.

    Args:
        data (dict): Der Inhalt.

    Returns:
        str: Der Text der Datei.

    """
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
