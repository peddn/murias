"""
Texte der Gegner: Beschreibung und zufällige Raummeldungen.

Diese Datei gehört dem Besitzer. Hier steht kein Code und keine Zahl, nur
Text; die Werte der Gegner stehen in `typeclasses/mobs.py`. Was hier als
Platzhalter steht, ist absichtlich nichtssagend und soll ersetzt werden.

Je Gegner zwei Angaben:

- `desc`: was man mit `schau <gegner>` liest.
- `ambient`: Sätze, von denen im Raum ab und zu einer erscheint, wenn ein
  Spieler anwesend ist und der Gegner nicht kämpft. Eine leere Liste heißt:
  Der Gegner meldet sich nie.

In den Sätzen von `ambient` steht für den Gegner ein Platzhalter, damit
Artikel und Beugung stimmen:

    {Wer}     Der Rattensoldat      (Satzanfang)
    {wer}     der Rattensoldat
    {wen}     den Rattensoldaten
    {wem}     dem Rattensoldaten
    {wessen}  des Rattensoldaten

Beispiel: "{Wer} kratzt sich nervös hinter dem Ohr."

Nach einer Änderung genügt `evennia reload`; die Texte gelten dann sofort
für alle Gegner, auch für die, die schon in der Welt stehen. Eine
Beschreibung, die ein Builder einem einzelnen Gegner mit `desc` gibt, geht
dem Text hier vor.

Der Schlüssel ist der Name der Gegnerart, wie er in `typeclasses/mobs.py`
als `text_key` steht.

"""

GEGNER = {
    "Ratte": {
        "desc": "Eine flinke, stinkende Ratte. Sie sieht mit ihren scharfen Zähnen nicht ganz"
        " ungefährlich aus.",
        "ambient": [],
    },
    "Fledermaus": {
        "desc": "(Beschreibung fehlt.)",
        "ambient": ["{Wer} regt sich."],
    },
    "Riesenassel": {
        "desc": "(Beschreibung fehlt.)",
        "ambient": ["{Wer} regt sich."],
    },
    "Riesenratte": {
        "desc": "(Beschreibung fehlt.)",
        "ambient": ["{Wer} regt sich."],
    },
    "Riesentausendfüßler": {
        "desc": "(Beschreibung fehlt.)",
        "ambient": ["{Wer} regt sich."],
    },
    "Rattensoldat": {
        "desc": "(Beschreibung fehlt.)",
        "ambient": ["{Wer} regt sich."],
    },
    "Riesenspinne": {
        "desc": "(Beschreibung fehlt.)",
        "ambient": ["{Wer} regt sich."],
    },
    "Ork": {
        "desc": "Ein hässlicher, schmutziger und böser Vertreter der geschundenen Rasse der Orks.",
        "ambient": [],
    },
}
