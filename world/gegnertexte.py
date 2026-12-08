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

Varianten
---------

Eine Gegnerart kann Varianten haben, damit nicht alle gleich aussehen. Dazu
bekommt ihr Eintrag eine dritte Angabe `variants`: eine Liste, aus der für
jeden neuen Gegner eine Variante ausgelost wird. Eine Variante ändert nur
das Aussehen, nie die Werte. Sie besteht aus:

- `adjective` (muss sein): das Eigenschaftswort, das der Gegner im Namen
  trägt. Eingetragen wird der Wortstamm ohne Endung; gebeugt wird von
  selbst ("grau" ergibt "die graue Riesenratte", "eine graue Riesenratte",
  "der grauen Riesenratte"). Wörter, deren Stamm sich vor der Endung
  ändert, so eintragen, wie sie vor der Endung lauten: "dunkl" für dunkel,
  "teur" für teuer, "hoh" für hoch. Jedes Wort darf in einer Art nur einmal
  vorkommen.
- `desc` (kann fehlen): eine eigene Beschreibung. Fehlt sie, gilt die der
  Art.
- `ambient` (kann fehlen): eigene Raummeldungen. Fehlen sie, gelten die
  der Art.

Der Form nach:

    "Riesenratte": {
        "desc": "…",
        "ambient": ["…"],
        "variants": [
            {"adjective": "…", "desc": "…"},
            {"adjective": "…", "desc": "…", "ambient": ["…"]},
        ],
    },

Varianten wirken auf Gegner, die danach entstehen; wer schon in der Welt
steht, behält sein Eigenschaftswort. Die Texte einer Variante lassen sich
wie alle anderen jederzeit ändern. Wird eine Variante gelöscht, zeigen ihre
Gegner wieder die Texte der Art, behalten aber ihr Wort im Namen.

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
        "ambient": [
            "{Wer} stellt sich auf die Hinterbeine und Schnuppert interessiert. Hat sie"
            " vielleicht etwas gewittert?",
            "{Wer} versucht die Wand hochzuklettern, versagt dabei jedoch kläglich.",
        ],
        "variants": [
            {"adjective": "grau"},
            {"adjective": "neugierig"},
            {"adjective": "dick"},
        ],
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
