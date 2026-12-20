"""
Erstellung einer Spielfigur: das Menü hinter dem Befehl `erschaffe`.

Evennias Contrib `character_creator` führt dieses Menü aus (Einstellung
`CHARGEN_MENU`). Er legt die Figur vorab mit einem zufälligen Platzhalter
als Namen an und merkt sich an ihr im Attribut `chargen_step`, bei welchem
Schritt die Erstellung steht; so lässt sie sich unterbrechen und später
fortsetzen. Erst wenn das Attribut entfernt ist, gilt die Figur als fertig.

Ein Knoten ist eine Funktion `menunode_…`, die Text und Auswahl eines
Schritts liefert. Die Schritte: Begrüßung, Volk, Charakteristiken,
Abwehr, Kampf, Name, Bestätigung, Schluss. Was erlaubt ist (Grenzen,
Punkte), entscheidet `world/regeln.py`; hier wird nur gefragt, angezeigt
und an die Figur geschrieben.

Die Punkte, die noch zu verteilen sind, werden nirgends gespeichert: Sie
ergeben sich aus den Werten der Figur.

"""

import re

from django.conf import settings
from evennia.prototypes.spawner import spawn
from evennia.utils import logger

from world.wildlands.places import find_place_room

from typeclasses.characters import Character

from . import prototypes, regeln

NAME_MIN = 3
NAME_MAX = 20
_LETTERS = re.compile(r"[A-Za-zÄÖÜäöüß]+")

_STOP = {"key": ("abbrechen", "a"), "desc": "später weitermachen", "goto": "menunode_pause"}
_NUMBER = re.compile(r"[+-]?[0-9]+")

# Womit eine neue Figur beginnt (Entscheidung des Besitzers, 20.12.2026):
# ein Kleidungsstück, das sie gleich trägt, und etwas Nahrung; keine Waffe,
# keine Rüstung, kein Geld. Namen von Prototypen in `world/prototypes.py`.
START_ITEMS = ("KITTEL", "BROT", "BROT")
START_WORN = ("KITTEL",)


def _back(node):
    """Die Auswahl "zurück" zu einem früheren Knoten."""
    return {"key": ("zurück", "z"), "desc": "einen Schritt zurück", "goto": node}


def _next(node, points_left):
    """Die Auswahl "weiter"; sie erinnert an Punkte, die noch übrig sind."""
    desc = "zum nächsten Schritt"
    if points_left:
        desc += f" (du hast noch {points_left} Punkte übrig)"
    return {"key": ("weiter", "w"), "desc": desc, "goto": node}


def read_assignment(text, names, current):
    """
    Liest eine Eingabe der Form "<Name> <Zahl>", etwa "stärke 14" oder
    "str +2". Der Name darf das Kürzel sein oder ein eindeutiger Anfang
    des ausgeschriebenen Namens. Eine Zahl mit Vorzeichen ändert den
    jetzigen Wert, eine ohne ersetzt ihn.

    Args:
        text (str): Die Eingabe des Spielers.
        names (dict): Was zur Wahl steht, Schlüssel zu ausgeschriebenem
            Namen.
        current (dict): Die jetzigen Werte, Schlüssel zu Zahl.

    Returns:
        tuple: Schlüssel und neuer Wert.

    Raises:
        ValueError: Wenn die Eingabe nicht zu verstehen ist; der Text der
            Ausnahme sagt dem Spieler, warum.

    """
    words = text.lower().split()
    if len(words) < 2 or not _NUMBER.fullmatch(words[-1]):
        raise ValueError("Das habe ich nicht verstanden.")
    wanted, number = " ".join(words[:-1]), words[-1]
    if wanted in names:
        matches = [wanted]
    else:
        matches = [key for key, name in names.items() if name.lower().startswith(wanted)]
    if len(matches) != 1:
        raise ValueError(f"„{wanted}“ kenne ich hier nicht.")
    key = matches[0]
    if number[0] in "+-":
        return key, current[key] + int(number)
    return key, int(number)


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
    Begrüßung. Der Contrib beginnt immer bei einem Knoten dieses Namens.

    Args:
        caller (Session): Die Verbindung des Spielers; an ihr hängt die
            entstehende Figur als `new_char`.
        raw_string (str): Die letzte Eingabe.

    Returns:
        tuple: Text und Auswahl des Knotens.

    """
    caller.new_char.db.chargen_step = "menunode_welcome"
    text = (
        "|wEine neue Figur|n\n\n"
        "Du wählst ein Volk, verteilst Punkte auf Charakteristiken und Fertigkeiten und "
        "gibst deiner Figur zuletzt einen Namen. Du kannst jederzeit unterbrechen und "
        "später an derselben Stelle weitermachen."
    )
    return text, [{"key": ("weiter", "w"), "desc": "los geht's", "goto": "menunode_folk"}, _STOP]


def menunode_folk(caller, raw_string="", **kwargs):
    """
    Das Volk wählen.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Returns:
        tuple: Text und Auswahl des Knotens.

    """
    character = caller.new_char
    character.db.chargen_step = "menunode_folk"
    current = regeln.FOLKS[character.db.folk]
    text = (
        "|wDein Volk|n\n\n"
        f"Bisher gewählt: {current.name}. Wählst du ein anderes Volk, beginnen die "
        "Charakteristiken wieder bei dessen Startwerten."
    )
    options = [
        {"key": folk.name.lower(), "desc": folk.desc, "goto": (_set_folk, {"folk": key})}
        for key, folk in regeln.FOLKS.items()
    ]
    return text, options + [_back("menunode_welcome"), _STOP]


def _set_folk(caller, raw_string, folk=regeln.DEFAULT_FOLK, **kwargs):
    """
    Schreibt das gewählte Volk an die Figur. Bei einem Wechsel fallen die
    Charakteristiken auf die Startwerte des neuen Volks zurück.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.
        folk (str): Der Schlüssel des Volks in `regeln.FOLKS`.

    Returns:
        str: Der nächste Knoten.

    """
    character = caller.new_char
    if folk != character.db.folk:
        character.db.folk = folk
        for key, value in regeln.FOLKS[folk].start.items():
            character.traits.get(key).base = value
    return "menunode_characteristics"


def menunode_characteristics(caller, raw_string="", **kwargs):
    """
    Punkte auf die Charakteristiken verteilen.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Keyword Args:
        error (str): Warum die letzte Eingabe nicht ging.

    Returns:
        tuple: Text und Auswahl des Knotens.

    """
    character = caller.new_char
    character.db.chargen_step = "menunode_characteristics"
    folk = regeln.FOLKS[character.db.folk]
    values = character.characteristics
    points_left = regeln.characteristic_points_left(character.db.folk, values)
    lines = [
        f"  {name:<13}{key:<5}{values[key]:>3}   ({folk.minimum[key]} bis {folk.maximum[key]})"
        for key, name in regeln.CHARACTERISTICS.items()
    ]
    text = (
        f"|wCharakteristiken|n ({folk.name})\n\n"
        + "\n".join(lines)
        + f"\n\nTrefferpunkte {character.traits.hp.max}, Magiepunkte {character.traits.mp.max}, "
        f"Schadensbonus {regeln.dice_text(character.damage_modifier)}\n"
        f"Punkte übrig: |w{points_left}|n\n\n"
        "Gib eine Charakteristik und ihren neuen Wert ein, etwa |wstärke 14|n oder "
        "|wstr 14|n; |wstr +2|n und |wstr -1|n ändern den jetzigen Wert."
    )
    if error := kwargs.get("error"):
        text += f"\n\n|r{error}|n"
    options = [
        _next("menunode_resistance", points_left),
        _back("menunode_folk"),
        _STOP,
        {"key": "_default", "goto": _set_characteristic},
    ]
    return text, options


def _set_characteristic(caller, raw_string, **kwargs):
    """
    Setzt eine Charakteristik auf den eingegebenen Wert, wenn die Regeln es
    erlauben.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die Eingabe, etwa "str 14".

    Returns:
        str or tuple: Derselbe Knoten, bei einem Fehler mit Begründung.

    """
    character = caller.new_char
    values = character.characteristics
    try:
        key, new_value = read_assignment(raw_string, regeln.CHARACTERISTICS, values)
    except ValueError as err:
        return "menunode_characteristics", {"error": str(err)}
    if problem := regeln.characteristic_problem(character.db.folk, values, key, new_value):
        return "menunode_characteristics", {"error": problem}
    character.traits.get(key).base = new_value
    return "menunode_characteristics"


def _skills_node(caller, group, title, next_node, back_node, error=""):
    """
    Der gemeinsame Bau der Schritte, in denen Punkte auf die Fertigkeiten
    einer Gruppe verteilt werden.

    Args:
        caller (Session): Die Verbindung des Spielers.
        group (str): Die Gruppe in `regeln.SKILL_POINTS`.
        title (str): Die Überschrift des Schritts.
        next_node (str): Der Knoten nach "weiter".
        back_node (str): Der Knoten nach "zurück".
        error (str, optional): Warum die letzte Eingabe nicht ging.

    Returns:
        tuple: Text und Auswahl des Knotens.

    """
    character = caller.new_char
    character.db.chargen_step = f"menunode_{group}"
    keys = regeln.skills_in_group(group)
    points = {key: character.traits.get(key).points for key in regeln.SKILLS}
    points_left = regeln.skill_points_left(group, points)
    lines = []
    for key in keys:
        trait = character.traits.get(key)
        lines.append(
            f"  {trait.name:<19}{trait.base:>9} + {trait.points:>6} = {trait.value:>4}"
            f"   {trait.level}"
        )
    text = (
        f"|w{title}|n\n\n"
        f"  {'Fertigkeit':<19}Grundwert + Punkte = Wert\n"
        + "\n".join(lines)
        + f"\n\nPunkte übrig: |w{points_left}|n "
        f"(höchstens {regeln.SKILL_POINTS_EACH} in eine Fertigkeit)\n\n"
        "Gib eine Fertigkeit und die Punkte ein, die du hineinsteckst, etwa "
        f"|w{regeln.SKILLS[keys[0]].name.lower()} 20|n; ein Anfang des Namens genügt."
    )
    if error:
        text += f"\n\n|r{error}|n"
    options = [
        _next(next_node, points_left),
        _back(back_node),
        _STOP,
        {"key": "_default", "goto": (_set_skill_points, {"group": group})},
    ]
    return text, options


def _set_skill_points(caller, raw_string, group="", **kwargs):
    """
    Steckt die eingegebenen Punkte in eine Fertigkeit, wenn die Regeln es
    erlauben.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die Eingabe, etwa "ausweichen 20".
        group (str): Die Gruppe, deren Schritt gerade läuft.

    Returns:
        str or tuple: Derselbe Knoten, bei einem Fehler mit Begründung.

    """
    character = caller.new_char
    node = f"menunode_{group}"
    names = {key: regeln.SKILLS[key].name for key in regeln.skills_in_group(group)}
    points = {key: character.traits.get(key).points for key in regeln.SKILLS}
    try:
        key, new_points = read_assignment(raw_string, names, points)
    except ValueError as err:
        return node, {"error": str(err)}
    if problem := regeln.skill_points_problem(points, key, new_points):
        return node, {"error": problem}
    character.traits.get(key).points = new_points
    return node


def menunode_resistance(caller, raw_string="", **kwargs):
    """
    Punkte auf die Abwehrfertigkeiten verteilen.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Keyword Args:
        error (str): Warum die letzte Eingabe nicht ging.

    Returns:
        tuple: Text und Auswahl des Knotens.

    """
    return _skills_node(
        caller,
        "resistance",
        "Abwehr",
        "menunode_combat",
        "menunode_characteristics",
        kwargs.get("error", ""),
    )


def menunode_combat(caller, raw_string="", **kwargs):
    """
    Punkte auf die Kampffertigkeiten verteilen.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Keyword Args:
        error (str): Warum die letzte Eingabe nicht ging.

    Returns:
        tuple: Text und Auswahl des Knotens.

    """
    return _skills_node(
        caller,
        "combat",
        "Kampf",
        "menunode_name",
        "menunode_resistance",
        kwargs.get("error", ""),
    )


def birthplace(folk):
    """
    Sucht die Geburtsstätte eines Volks: den Raum, in dem seine neuen
    Figuren beginnen und in den sie nach dem Tod zurückkehren
    (`BIRTHPLACES` in den Einstellungen).

    Args:
        folk (str): Ein Schlüssel von `regeln.FOLKS`.

    Returns:
        Object or None: Der Raum; None, wenn für das Volk nichts
        eingetragen ist oder der Raum (noch) nicht im Spiel ist.

    """
    xyz = getattr(settings, "BIRTHPLACES", {}).get(folk)
    if not xyz:
        return None
    room = find_place_room(xyz)
    if not room:
        logger.log_warn(f"chargen: Die Geburtsstätte {xyz} für '{folk}' gibt es (noch) nicht.")
    return room


def create_start_gear(character):
    """
    Gibt einer neuen Figur, womit sie beginnt (`START_ITEMS`), und zieht
    ihr das Kleidungsstück gleich an.

    Args:
        character (Character): Die fertige Figur.

    Returns:
        list: Die erzeugten Gegenstände.

    """
    items = []
    for prototype_key in START_ITEMS:
        item = spawn(prototype_key)[0]
        item.location = character
        item.home = character
        items.append(item)
        if prototype_key in START_WORN:
            character.equip(item)
    # aus der Zeit, als die Ausrüstung im Menü gewählt wurde
    character.attributes.remove("chargen_gear")
    return items


def place_at_birth(character):
    """
    Stellt eine neue Figur in die Geburtsstätte ihres Volks. Dorthin kehrt
    sie auch nach dem Tod zurück. Gibt es den Ort nicht, bleibt sie, wo
    Evennia sie hinstellt.

    Args:
        character (Character): Die fertige Figur.

    Returns:
        Object or None: Die Geburtsstätte.

    """
    room = birthplace(character.db.folk)
    if room:
        character.home = room
        # dort betritt sie das Spiel: Evennia stellt eine Figur ohne Ort
        # an den Ort, an dem sie zuletzt war
        character.db.prelogout_location = room
    return room


def menunode_gear(caller, raw_string="", **kwargs):
    """
    Früher die Wahl der Startausrüstung. Eine Figur, deren Erstellung bei
    diesem Schritt unterbrochen wurde, macht beim Namen weiter.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Returns:
        tuple: Text und Auswahl des Knotens für den Namen.

    """
    return menunode_name(caller, raw_string, **kwargs)


def menunode_name(caller, raw_string="", **kwargs):
    """
    Nach dem Namen fragen.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Keyword Args:
        error (str): Warum der zuletzt eingegebene Name nicht ging.

    Returns:
        tuple: Text und Auswahl des Knotens.

    """
    caller.new_char.db.chargen_step = "menunode_name"
    text = (
        "|wDer Name|n\n\n"
        f"Wie soll deine Figur heißen? Ein Name hat {NAME_MIN} bis {NAME_MAX} Buchstaben."
    )
    if error := kwargs.get("error"):
        text += f"\n\n|r{error}|n Gib einen anderen Namen ein."
    return text, [_back("menunode_combat"), _STOP, {"key": "_default", "goto": _check_name}]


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
        return "menunode_name", {"error": problem}
    caller.new_char.key = name
    return "menunode_confirm_name"


def menunode_confirm_name(caller, raw_string="", **kwargs):
    """
    Den Namen bestätigen lassen; danach ist die Figur fertig.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Returns:
        tuple: Text und Auswahl des Knotens.

    """
    character = caller.new_char
    character.db.chargen_step = "menunode_confirm_name"
    text = (
        f"Deine Figur heißt dann |w{character.key}|n. Bleibt es dabei? "
        "Mit |wja|n ist sie fertig; Volk und Werte lassen sich danach nicht mehr ändern."
    )
    options = [
        {"key": ("ja", "j"), "desc": "so soll sie heißen", "goto": "menunode_end"},
        {"key": ("nein", "n"), "desc": "anderen Namen wählen", "goto": "menunode_name"},
        _STOP,
    ]
    return text, options


def menunode_end(caller, raw_string="", **kwargs):
    """
    Schluss: Die Figur ist fertig. Sie bekommt ein Kleidungsstück und etwas
    Nahrung, steht in der Geburtsstätte ihres Volks und beginnt mit vollen
    Trefferpunkten und Magiepunkten. Danach betritt der
    Contrib mit ihr das Spiel.

    Args:
        caller (Session): Die Verbindung des Spielers.
        raw_string (str): Die letzte Eingabe.

    Returns:
        tuple: Der Abschiedstext, ohne Auswahl; damit endet das Menü.

    """
    character = caller.new_char
    character.traits.hp.reset()
    character.traits.mp.reset()
    create_start_gear(character)
    place_at_birth(character)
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
