"""
Hilfen für die Tests.

Gemeinsam benutzt: `listen` (sammelt, was jemand zu lesen bekommt),
`spawn_at` (ein Ding aus einem Prototyp an einen Ort) und `make_door`
(eine Tür, wie sie das XYZGrid aus der Kartendatei anlegt).

Die Texte der Gegner (`world/gegnertexte.py`) schreibt der Besitzer und
ändert sie jederzeit. Tests, die Gegner erzeugen, dürfen davon nicht
abhängen: Bekäme eine Art Varianten, hieße der Gegner im Test auf einmal
"die graue Ratte" statt "die Ratte". `NeutralTexts` ersetzt die Texte
deshalb für die Dauer eines Tests durch nichtssagende ohne Varianten.

"""

from unittest.mock import patch

from evennia.prototypes.spawner import batch_update_objects_with_prototype, spawn
from evennia.utils import create

from .gegnertexte import GEGNER


def listen(obj):
    """
    Fängt ab, was jemand zu lesen bekommt.

    Args:
        obj (Object): Wer liest; sein `msg` wird ersetzt.

    Returns:
        list: Die Meldungen als Text, in der Reihenfolge, in der sie kommen.
        Meldungen an einen Raum kommen als Paar aus Text und Angaben; davon
        steht nur der Text in der Liste.

    """
    seen = []
    obj.msg = lambda text=None, **kwargs: seen.append(
        str(text[0] if isinstance(text, tuple) else text)
    )
    return seen


def spawn_at(prototype_key, location):
    """
    Erzeugt ein Ding aus einem Prototyp und setzt es an einen Ort.

    Args:
        prototype_key (str or dict): Name oder Inhalt des Prototyps.
        location (Object): Wohin: ein Raum oder wer es bei sich trägt.

    Returns:
        Object: Das neue Ding.

    """
    obj = spawn(prototype_key)[0]
    obj.location = location
    return obj


def make_door(key, location, destination, **attrs):
    """
    Eine Tür, wie sie das XYZGrid aus der Kartendatei anlegt: erst ein
    gewöhnlicher Ausgang, dann der Prototyp der Tür darüber.

    Args:
        key (str): Die Richtung, etwa "down".
        location (Object): Der Raum, in dem die Tür ist.
        destination (Object): Wohin sie führt.
        **attrs: Was vom Prototyp abweicht (geschlossen, abgeschlossen am
            Anfang, Wort, Geschlecht, Kennung des Schlüssels, Beschreibung).

    Returns:
        DoorExit: Die Tür.

    """
    from world import karten
    from world.wildlands.places import PlaceExit

    exit_obj = create.create_object(PlaceExit, key=key, location=location, destination=destination)
    prototype = {
        "prototype_key": f"probe_tuer_{key}",
        "typeclass": karten.DOOR_EXIT,
        "closed_at_start": True,
        "locked_at_start": False,
        "door_noun": "Tür",
        "door_gender": "f",
        "door_key": "kellertuer",
        **attrs,
    }
    batch_update_objects_with_prototype(prototype, objects=[exit_obj])
    return exit_obj


def neutral_texts():
    """
    Baut für jede Gegnerart einen Eintrag ohne Inhalt.

    Returns:
        dict: Je Art eine Beschreibung, keine Raummeldungen, keine Varianten.

    """
    return {key: {"desc": "(Probetext.)", "ambient": []} for key in GEGNER}


class NeutralTexts:
    """
    Mixin für Testklassen: Solange ein Test läuft, haben alle Gegner
    nichtssagende Texte und keine Varianten. Einzelne Tests können die
    Einträge darüber hinaus mit `patch.dict(GEGNER[...], ...)` ändern.

    Muss in der Liste der Basisklassen vor der Testklasse von Evennia stehen.

    """

    def setUp(self):
        """Tauscht die Texte aus, bevor der Test Gegner erzeugt."""
        patcher = patch.dict(GEGNER, neutral_texts())
        patcher.start()
        self.addCleanup(patcher.stop)
        super().setUp()
