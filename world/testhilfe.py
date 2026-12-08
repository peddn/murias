"""
Hilfen für die Tests.

Die Texte der Gegner (`world/gegnertexte.py`) schreibt der Besitzer und
ändert sie jederzeit. Tests, die Gegner erzeugen, dürfen davon nicht
abhängen: Bekäme eine Art Varianten, hieße der Gegner im Test auf einmal
"die graue Ratte" statt "die Ratte". `NeutralTexts` ersetzt die Texte
deshalb für die Dauer eines Tests durch nichtssagende ohne Varianten.

"""

from unittest.mock import patch

from .gegnertexte import GEGNER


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
