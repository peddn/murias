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

Dieselben Platzhalter gelten in `desc`.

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
            "{Wer} stellt sich auf die Hinterbeine und schnuppert interessiert. Hat sie"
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
        "desc": "Eine kleine nicht besonders gefährlich aussehende Fledermaus. Bei genauerem"
        " Hinsehen erkennst du allerdings kleine lange und spitze Eckzähne. Mehreren dieser"
        " Tiere möchtest du dann doch nicht begegnen.",
        "ambient": [
            "{Wer} flattert kurz umher und landet dann wieder kopfüber an der Decke.",
            "{Wer} öffnet kurz ein Auge und schläft dann ungestört weiter.",
        ],
        "variants": [
            {"adjective": "schläfrig"},
            {"adjective": "braun"},
        ],
    },
    "Riesenassel": {
        "desc": "Einen Vertreter der Gattung der Isopoden in dieser Größe hast du noch nie"
        " gesehen. Ihr Chitinpanzer ist tiefschwarz und glänzt, wenn Licht darauf fällt.",
        "ambient": [
            "{Wer} kaut mit ihren Fresswerkzeugen genüsslich an auf dem Boden wachsendem Moos.",
            "{Wer} erschrickt sich vor irgendetwas und rollt sich schnell zusammen.",
        ],
        "variants": [
            {"adjective": "flink"},
            {"adjective": "gemütlich"},
            {"adjective": "schimmernd"},
        ],
    },
    "Riesenratte": {
        "desc": "Eine Ratte von enormen Ausmaßen. Sie hat die Größe eines großen Hundes, scharfe"
        " Schneidezähne und lange, kräftige Krallen.",
        "ambient": [
            "{Wer} kratzt sich nervös hinter dem Ohr. Wahrscheinlich hat sie Flöhe.",
            "{Wer} schaut dich böse an und zischt dabei bedrohlich.",
        ],
        "variants": [
            {"adjective": "schmutzig"},
            {"adjective": "zerschunden"},
            {"adjective": "räudig"},
        ],
    },
    "Riesentausendfüßler": {
        "desc": "So einen großen Tausendfüßler hast du noch nie gesehen. Sein Panzer ist glatt"
        " und scheint das Tier in keinster Weise in seiner Beweglichkeit einzuschränken. Er"
        " macht mit seinen kräftigen Beißwerkzeugen einen gefährlichen Eindruck.",
        "ambient": [
            "{Wer} bewegt sich schnell und geschmeidig an den Wänden entlang.",
            "Du hörst ein raschelndes Geräusch, als sich {wer} zusammenrollt.",
        ],
        "variants": [
            {"adjective": "feuerrot"},
            {"adjective": "giftgrün"},
            {"adjective": "reglos"},
        ],
    },
    "Rattensoldat": {
        "desc": "{Wer} ist mindestens genauso groß wie ein großer Hund und trägt Rüstung und"
        " Waffe. Du rubbelst dir die Augen und schaust nochmal hin. Die Ratte ist immer noch"
        " riesig und gerüstet und scheint von irgendeiner Kraft beherrscht zu werden.",
        "ambient": [
            "{Wer} prüft die Schärfe der Speerspitze und schneidet sich dabei in die Tatze.",
            "{Wer} lässt dich keine Sekunde aus den Augen.",
        ],
        "variants": [
            {"adjective": "standhaft"},
            {"adjective": "hibbelig"},
            {"adjective": "argwöhnisch"},
        ],
    },
    "Riesenspinne": {
        "desc": "Eine Spinne von enormen Ausmaßen.",
        "ambient": [
            "{Wer} fängt an, Stellen des Höhleneingangs mit ihrem Spinnenfaden auszubessern.",
            "{Wer} bewegt sich keinen Millimeter und scheint auf eine günstige Gelegenheit zu"
            " lauern.",
        ],
        "variants": [
            {"adjective": "hässlich"},
            {"adjective": "kräftig"},
        ],
    },
    "Kobold": {
        "desc": "Ein kleiner, schwacher Kobold.",
        "ambient": [],
    },
    "Hase": {
        "desc": "Ein Hase.",
        "ambient": [],
    },
    "Wildschwein": {
        "desc": "Ein Wildschwein.",
        "ambient": [],
    },
    "Ork": {
        "desc": "Ein hässlicher, schmutziger und böser Vertreter der geschundenen Rasse der Orks.",
        "ambient": [
            "{Wer} schnieft und spuckt dann auf den Boden.",
            "{Wer} bohrt in der Nase und ... nein, das vergisst du lieber gleich wieder.",
            "{Wer} sabbert aus dem Mund, während er dümmlich vor sich hin starrt.",
        ],
        "variants": [
            {"adjective": "dreckig"},
            {"adjective": "beschmiert"},
            {"adjective": "lumpig"},
        ],
    },
}
