# Das Wildlands-System

Beschreibung der Wildnis-Mechanik in `world/wildlands/` und der Testwelt in
`world/nereid/`. Dieses Dokument ist Teil für Teil entstanden, während der
Code gemeinsam am Quelltext durchgegangen wurde. Bei Änderungen am Code den
passenden Abschnitt nachziehen.

## Vorhaben und Stand

| Teil | Inhalt | Dateien | Stand |
|---|---|---|---|
| 1 | Karte und Weltbeschreibung | `maps.py`, `world.py` (Anfang und Abfragen), `check.py`, `nereid/__init__.py`, `nereid/biomes.py`, `nereid/maps/` | durchgegangen 06.12.2026 |
| 2 | Die Wildnis im Spiel: Räume, Ausgänge, Gehen, Klettern, Schwimmen | `rooms.py`, `commands.py` (Bewegung, `@wildnis`), `server/conf/at_server_startstop.py` | durchgegangen 06.12.2026 |
| 3 | Beschreibungen, Nachbarfelder und Details | `world.py` (`describe…`, `get_details`), `sentences.py` | durchgegangen 06.12.2026 |
| 4 | Wetter | `noise.py`, `weather.py`, `world.py` (Wetter), `nereid/sentences.py`, `scripts.py`, `weathermap.py`, Befehle `wetter` und `@wetter` | durchgegangen 06.12.2026 |
| 5 | Orte und Zugänge | `places.py`, `nereid/places.py`, `nereid/portals.py` | durchgegangen 06.12.2026 |
| 6 | Tests und Werkzeuge | `tests.py`, `tools/play.py` | durchgegangen 06.12.2026 |

Schwachstellen, die dabei auffallen, stehen in
[offene-punkte.md](offene-punkte.md).

## Teil 1: Karte und Weltbeschreibung

### Grundgedanke

Mechanik und Inhalt sind getrennt. `world/wildlands/` enthält nur Mechanik
und weiß nichts von einer bestimmten Welt. Eine Welt ist ein eigenes Paket
(hier `world/nereid/`), das ein Objekt namens `WORLD` bereitstellt. Die
Mechanik holt es mit `get_world("world.nereid")`.

Dieser Teil kommt ohne Evennia aus: Er liest Textdateien und beantwortet
Fragen zu einer Koordinate. Räume, Charaktere und Datenbank kommen erst in
Teil 2 dazu.

### Die Kartenebenen (`maps.py`)

Eine Welt wird in vier Textdateien gezeichnet, ein Zeichen pro Feld:

| Datei | Inhalt | Zeichen |
|---|---|---|
| `biome.map` | Geländeart | eines je Biom, z.B. `.` Wiese, `&` Wald. Leerzeichen = das Feld existiert nicht |
| `height.map` | Höhe | Ziffer 0 bis 9. Leer = Standardhöhe des Bioms |
| `region.map` | benanntes Gebiet | ein Buchstabe je Region |
| `overlay.map` | was über dem Biom liegt | z.B. `#` Straße, `H` Brücke |

Regeln:

- Die **erste Zeile der Datei ist der Norden**. Koordinaten sind `(x, y)`
  mit `(0, 0)` in der linken unteren Ecke, wie in Evennias `wilderness`.
- Alle Ebenen werden auf dieselbe Größe gebracht: zu kurze Zeilen werden
  rechts, fehlende Zeilen unten mit Leerzeichen aufgefüllt. Eine Ebene darf
  also kleiner sein als die Biom-Ebene, sie ist dann an der Nordwestecke
  ausgerichtet.
- Eine fehlende Datei ergibt eine leere Ebene.
- Die Dateien werden beim ersten Zugriff einmal gelesen. Nach einer Änderung
  an einer Karte muss der Server neu geladen werden.

`MapLayers.get(ebene, koordinate)` liefert das Zeichen an einer Stelle,
außerhalb der Karte ein Leerzeichen.

### Die Tabellen einer Welt (`world.py`, `nereid/biomes.py`)

Was ein Zeichen bedeutet, steht in drei Tabellen:

- **`Biome`** – eine Geländeart. Wichtigste Angaben: `symbol` (Zeichen in
  der Karte), `name`, `movement` (gehen, klettern, schwimmen oder gesperrt),
  `height` (Standardhöhe), `descs` (Varianten der Beschreibung), `details`.
  Dazu Klimawerte für das Wetter (`moisture`, `warmth`, `shelter`,
  `open_sky`, `dries`) und `afar`, wie das Biom vom Nachbarfeld aus aussieht.
- **`Region`** – ein benanntes Gebiet mit `symbol`, `name` und `details`.
- **`Overlay`** – etwas über dem Biom. Mit `walkable=True` macht es ein
  Kletter- oder Schwimmfeld begehbar (Brücke, Passstraße).

Daneben gibt es `Portal` (Zugang in einen Ort, Teil 5) und `Site` (Standort
für das Wetter, Teil 4).

`world/nereid/__init__.py` setzt alles zu einer `WorldDefinition` zusammen:
Name, Verzeichnis der Karten, die drei Tabellen, weltweite Details, ein
Startwert `seed` für alles Pseudozufällige, die Einstellungen des Wetters,
die Wettersätze und die Zugänge.

### Abfragen zu einer Koordinate (`WorldDefinition`)

| Methode | liefert |
|---|---|
| `get_biome(k)` | das Biom, oder `None`, wenn das Feld nicht existiert |
| `get_region(k)`, `get_overlay(k)` | Region bzw. Überlagerung, oder `None` |
| `get_height(k)` | Höhe 0 bis 9: aus der Höhen-Ebene, sonst vom Biom |
| `get_height_band(k)` | „tief“ (bis 2), „mittel“ (bis 5), „hoch“ (bis 7), „alpin“ |
| `get_movement(k)` | Fortbewegungsart, die das Feld verlangt |
| `is_valid(k)` | ob man das Feld überhaupt betreten kann |
| `required_movement(start, ziel)` | Fortbewegungsart für einen Schritt |
| `pick(auswahl, k, salt)` | eine feste Wahl aus mehreren Möglichkeiten |

Zwei Regeln stecken darin:

- **Fortbewegung:** Ohne Biom ist das Feld gesperrt. Eine begehbare
  Überlagerung macht daraus Gehen. Sonst gilt die Angabe des Bioms. Für
  einen Schritt zählt das Ziel; ist das Ziel begehbar, zählt der Start. Aus
  dem Fels heraus muss man also ebenso klettern wie hinein.
- **Pseudozufall:** `pick` wählt für dieselbe Koordinate immer dasselbe,
  auch nach einem Neustart. So hat jedes Wiesenfeld dauerhaft eine der drei
  Wiesenbeschreibungen, ohne dass etwas gespeichert wird. `salt`
  unterscheidet mehrere unabhängige Auswahlen am selben Feld.

### Das Prüfskript (`check.py`)

```bash
python -m world.wildlands.check world.nereid
```

Zeigt die Karte mit Zeilennummern und einer Statistik und meldet:

- Zeichen, die in einer Tabelle doppelt vergeben sind (zwei Biome mit `.`),
- Tippfehler in den Sätzen der Welt: unbekannte Platzhalter, Bedingungen
  und Werte (Teil 3),
- unbekannte Zeichen in einer Ebene; Höhen, die keine Ziffer sind,
- Einträge in Höhe, Region oder Überlagerung auf Feldern ohne Biom,
- Tor-Felder ohne Zugang und Zugänge, die nicht auf einem Tor liegen, nirgends
  hinführen oder von außen nicht zu Fuß erreichbar sind,
- Inseln: betretbare Felder, die vom Rest der Karte nicht erreichbar sind.

Dieselbe Prüfung läuft als Test (`test_map_has_no_problems`).

### Eine Welt erweitern

- **Neues Biom:** einen Eintrag `Biome(...)` in `BIOMES` mit einem freien
  Zeichen anlegen, das Zeichen in `biome.map` zeichnen, Prüfskript laufen
  lassen.
- **Neue Region oder Überlagerung:** genauso, in `REGIONS` bzw. `OVERLAYS`
  und der passenden Ebene.
- **Höhe ändern:** Ziffern in `height.map`; ohne Ziffer gilt die Höhe des
  Bioms.

## Teil 2: Die Wildnis im Spiel

### Was Evennias `wilderness` vorgibt

Die Wildnis hat nicht einen Raum pro Feld. Evennias Contrib arbeitet so:

- Pro Wildnis gibt es **ein Skript** (`WildernessScript`) in der Datenbank.
  Es führt zwei Listen: `itemcoordinates` (welches Objekt steht auf welcher
  Koordinate) und `rooms` (welcher Raum zeigt gerade welche Koordinate).
- Ein **Raum ist ein Sichtfenster.** Er wird erst angelegt, wenn jemand ein
  Feld betritt, und zeigt dann dessen Koordinate. Geht der letzte weg, wird
  derselbe Raum für das nächste Feld wiederverwendet. Stehen zwei Spieler
  auf verschiedenen Feldern, gibt es zwei Räume.
- Jeder Raum hat **acht Ausgänge**, die in den Raum selbst zurückführen.
  „Gehen“ heißt: die Koordinate ändern, nicht den Raum wechseln.
- Woher die Karte kommt, bestimmt ein **Map-Provider**. Das ist die Stelle,
  an der *murias* einhängt.

### Der Map-Provider (`rooms.py`, `WildlandsMapProvider`)

Verbindet Evennias Wildnis mit der Weltbeschreibung aus Teil 1:

| Evennia fragt | *murias* antwortet mit |
|---|---|
| Welche Klasse hat ein Raum, ein Ausgang? | `WildlandsRoom`, `WildlandsExit` |
| Ist diese Koordinate gültig? | `world.is_valid(k)` |
| Wie heißt der Ort? | `world.get_location_name(k)` |

Der Provider wird vom Contrib in der Datenbank gespeichert. Er hält deshalb
nur den Python-Pfad der Welt (`"world.nereid"`) und holt die Welt bei jedem
Zugriff frisch. So wirkt eine Änderung an der Welt nach einem Neuladen,
ohne dass in der Datenbank etwas veraltet.

### Der Raum (`WildlandsRoom`)

Der Raum speichert nichts über sein Feld. Name, Beschreibung, Details und
die Liste der Ausgänge werden bei jedem Ansehen aus der Koordinate
berechnet. Builder sehen hinter dem Namen Koordinate und Höhe.

### Der Ausgang (`WildlandsExit`)

- **Namen:** Die Ausgänge heißen intern englisch (`north`, `east`, …), wie
  Evennia sie anlegt. `DIRECTIONS` ordnet jedem deutsche Eingaben
  (`norden`, `o`, `no`, …) und den Anzeigenamen zu. Die deutschen Eingaben
  werden beim Anlegen des Ausgangs als Aliase eingetragen; Evennias Kürzel
  (`n`, `ne`, `e`, …) bleiben daneben gültig.
- **Hinweis am Namen:** „Westen (klettern)“, „Osten (schwimmen)“ oder der
  Name eines Tores. Er hängt davon ab, wo der Betrachter steht, und wird
  deshalb für jeden Betrachter berechnet.
- **Der Schritt** (`at_traverse`): Liegt auf dem Zielfeld ein Zugang, geht
  es in den Ort (Teil 5). Sonst wird geprüft, ob die verlangte
  Fortbewegungsart zur gewählten passt; dann folgen die Meldung an die
  Zurückbleibenden, der Wechsel der Koordinate über `move_obj` und die
  Meldung an die neuen Nachbarn.

### Gehen, Klettern, Schwimmen

Eine Richtung allein (`westen`) bedeutet Gehen. Verlangt der Schritt etwas
anderes, kommt ein Hinweis mit dem passenden Befehl.

`klettere <richtung>` und `schwimme <richtung>` (`commands.py`) suchen den
Ausgang, prüfen, dass der Schritt genau diese Art verlangt, und setzen dann
für die Dauer des Schrittes ein Merkzeichen am Charakter
(`ndb.wild_move_mode`). Der Ausgang liest es und lässt den Schritt zu.
Danach wird es wieder entfernt, auch wenn unterwegs ein Fehler auftritt.

| Eingabe | Schritt verlangt | Ergebnis |
|---|---|---|
| `westen` | gehen | geht |
| `westen` | klettern | Hinweis auf `klettere` |
| `klettere westen` | klettern | klettert |
| `klettere süden` | gehen | „Dorthin musst du nicht klettern.“ |
| `schwimme osten` | schwimmen | schwimmt |

### Gesperrte Felder

Führt ein Ausgang auf ein Feld, das es nicht gibt oder das gesperrt ist
(Steilwand), sperrt Evennias Wildnis ihn: Er ist weder zu sehen noch zu
benutzen. Superuser sehen ihn trotzdem, weil für sie keine Sperren gelten;
zum Prüfen als Builder `quell` benutzen.

Wer es trotzdem versucht, bekommt „In diese Richtung geht es nicht weiter.“
Das gilt für die bloße Richtung, für `klettere` und `schwimme` und auch für
Superuser (`WildlandsExit.at_failed_traverse`).

### Die Wildnis anlegen und betreten

- **Beim Serverstart** (`server/conf/at_server_startstop.py`) wird für jede
  Welt aus der Einstellung `WILDLANDS_WORLDS` die Wildnis angelegt, falls es
  sie noch nicht gibt, und die Ausgänge der Orte zurück in die Wildnis
  werden abgeglichen (Teil 5).
- **`@wildnis <welt> [= <x>,<y>]`** setzt einen Builder auf ein Feld. Ohne
  Koordinate ist es das erste begehbare Feld. Felder mit einem Zugang und
  gesperrte Felder werden abgelehnt.
- Spieler kommen sonst über die Tore der Orte in die Wildnis (Teil 5).

## Teil 3: Beschreibungen, Nachbarfelder und Details

Alles in diesem Teil wird bei jedem Ansehen berechnet. Gespeichert ist
nichts; dieselbe Koordinate und dieselbe Spielzeit ergeben denselben Text.

### Der Name eines Feldes (`get_location_name`)

- ohne Region: der Name des Bioms, z.B. „Wiese“
- mit Region: „Region (Biom)“, z.B. „Grauzinnen (Fels)“
- ersetzt eine Überlagerung das Biom (siehe unten), steht ihr Name: „Spiegelsee
  (Brücke)“
- außerhalb der Karte: „Nirgendwo“

### Die Beschreibung (`describe`)

Sie wird aus Sätzen in fester Reihenfolge zusammengesetzt:

1. **Grundbeschreibung des Bioms:** eine der Varianten aus `descs`, fest
   gewählt je Feld (`pick`, Teil 1).
2. **Satz der Überlagerung,** falls dort eine liegt: „Eine gepflasterte
   Straße führt hier entlang.“
3. **Wettersätze,** je Thema höchstens einer, in der Reihenfolge Himmel,
   Niederschlag, Wind, Temperatur, Boden, Trend (Teil 4).
4. **Nebel oder Nachbarfelder:** Bei Nebel ein Nebelsatz. Sonst die Sätze
   über die Nachbarfelder. Im Nebel sieht man sie nicht.

**Wann eine Überlagerung das Biom ersetzt:** wenn sie begehbar ist und das
Biom darunter nicht (`_overlay_replaces_biome`). Auf der Brücke steht man
nicht im See; dann entfällt Schritt 1, und Name und Beschreibung kommen von
der Brücke. Eine Straße über eine Wiese ersetzt nichts, ihr Satz kommt dazu.

### Nachbarfelder (`describe_surroundings`)

Betrachtet werden die vier Hauptrichtungen, nicht die Diagonalen. Erwähnt
wird ein Nachbarfeld, wenn sein Biom ein anderes ist als das eigene und eine
Angabe `afar` hat, oder wenn dort ein Zugang mit `afar` liegt. Gleiche
Angaben werden zusammengefasst:

- „Im Norden und Westen siehst du schroffen Fels.“
- „Im Süden siehst du das Nordtor von Furtheim.“

`afar` muss im Akkusativ stehen („dichten Wald“), weil es in den Satz „… siehst
du …“ eingesetzt wird. Ein leeres `afar` heißt: wird nicht erwähnt.

### Details (`get_details`)

Ansehbare Kleinigkeiten ohne eigenes Objekt (`schau halme`). Vier Quellen
werden übereinandergelegt, die spätere überschreibt die frühere:

1. Details der ganzen Welt (`DETAILS`)
2. Wetter: „wetter“ und, unter freiem Himmel, „himmel“ (berechnet)
3. Biom
4. Region, dann Überlagerung

Mehrere Namen für einen Text trennt man mit Semikolon:
`"gras;wiese;halme": "…"`. Unter freiem Himmel geht der berechnete Himmel
einem festen Text des Bioms vor; im Wald (`open_sky=False`) gilt der feste
Text des Bioms.

Der Raum sucht erst den genauen Namen, dann das kürzeste Detail, das mit der
Eingabe beginnt (`schau hal`).

### Sätze mit Bedingungen (`sentences.py`)

Das Werkzeug, mit dem die Wettersätze ausgewählt werden. Es ist allgemein
gehalten und weiß nichts vom Wetter.

```python
S("niederschlag", "Feiner Regen fällt gleichmäßig.",
  niederschlag="regen", wind=("still", "brise"))
S("niederschlag", "Es tropft unablässig aus dem Blätterdach.",
  niederschlag="regen", wind=("still", "brise"), biom="forest")
```

- `S(thema, text, …, bedingung=wert)` legt einen Satz an. Mehrere Texte sind
  gleichwertige Varianten. Ein Wert in Klammern heißt „einer von diesen“.
- Ein Satz **passt**, wenn alle seine Bedingungen zum aktuellen Zustand
  passen. Der Zustand ist ein Wörterbuch wie
  `{"niederschlag": "regen", "wind": "brise", "biom": "forest", …}`.
- Je Thema gewinnt unter den passenden Sätzen der **mit den meisten
  Bedingungen**, also der speziellste. Bei Gleichstand kommen alle Texte in
  einen Topf.
- Aus dem Topf wählt `pick` einen aus: je Feld verschieden, eine Spielstunde
  lang gleich.
- Ein Satz ohne Bedingungen ist der Rückfall und muss immer stimmen. Passt
  gar kein Satz, bleibt das Thema stumm.
- Platzhalter wie `{woher}` werden aus dem Zustand gefüllt. Ein unbekannter
  Platzhalter bleibt stehen, statt einen Fehler auszulösen.
- **Schutz vor Tippfehlern:** Welche Schlüssel und Werte es im Zustand gibt,
  steht als `STATE_VALUES` in `world.py`. Das Prüfskript meldet jeden Satz,
  der einen anderen Platzhalter, eine andere Bedingung (`wnd="sturm"`) oder
  einen anderen Wert (`wind="boeigg"`) benutzt. Ein solcher Satz würde sonst
  nie gewählt, ohne dass es jemand merkt. Wer einen neuen Schlüssel in den
  Zustand aufnimmt, trägt ihn dort ein.

### Eine Welt erweitern

- **Andere Grundbeschreibung:** Texte in `descs` des Bioms ändern oder
  ergänzen. Mehr Varianten heißt mehr Abwechslung zwischen Feldern.
- **Neues Detail:** einen Eintrag in `details` beim Biom, bei der Region,
  der Überlagerung oder in `DETAILS` für die ganze Welt.
- **Wie etwas von nebenan aussieht:** `afar` des Bioms oder des Zugangs, im
  Akkusativ.

## Teil 4: Wetter

### Grundgedanke

Das Wetter ist eine **reine Funktion von Ort und Zeit**. Es wird nichts
gespeichert und nichts fortgeschrieben: Dieselbe Koordinate zur selben
Spielzeit ergibt immer dasselbe Wetter, auch nach einem Neustart. Daraus
folgt alles Weitere:

- Vergangenheit und Zukunft lassen sich einfach abfragen (nasser Boden,
  aufziehender Regen).
- Zwei Spieler am selben Ort sehen dasselbe, ohne dass etwas abgeglichen
  wird.
- Zum Testen lässt sich die Zeit beliebig vor- und zurückstellen.

Der Weg von der Zahl zum Satz hat vier Stufen:

```
Rauschfelder  ->  Wetter (Zahlen)  ->  Zustand (benannte Stufen)  ->  Sätze
  noise.py         weather.py           world.py: site_state           Teil 3
```

### Rauschfelder (`noise.py`)

Ein Rauschfeld liefert zu jeder Stelle eine Zahl zwischen 0 und 1, und zwar
so, dass benachbarte Stellen ähnliche Zahlen haben: sanfte Hügel statt
Würfelzufall. Die Berechnung kommt aus der Bibliothek `opensimplex`;
`Field` ist eine dünne Schicht darüber.

- `seed`: gleicher Startwert, gleiches Feld.
- `scale`: Größe der Strukturen in Kartenfeldern.
- `octaves`: mehrere Schichten übereinander für feinere Ränder.
- `warp`: verzerrt die Formen, damit sie geschwungen statt rundlich sind.
- Die dritte Achse `z` ist die Zeit: Das Feld verformt sich langsam.

Die Version der Bibliothek ist in `requirements.txt` festgelegt, und ein
Test (`TestNoise`) hält Referenzwerte fest. Ändern sich die Zahlen, hätte
sich das Wetter der ganzen Welt verschoben.

### Das Wettermodell (`weather.py`)

Fünf Felder, alle aus dem Startwert der Welt abgeleitet:

| Feld | Größe | Rolle |
|---|---|---|
| Luftdruck | groß, langsam | bildet die Wetterlagen |
| Wolken | mittel, schneller | liegen darüber |
| Feuchte | mittel | |
| Wärme | sehr groß, kaum bewegt | warme und kühle Gegenden |
| Böen | klein, schnell | |

**Das Wetter zieht.** Statt die Felder zu bewegen, wird die Abfragestelle
gegen den Wind verschoben (`_shifted`): Was jetzt hier ist, lag vor einer
Stunde windaufwärts. Die Felder ziehen verschieden schnell.

Daraus werden abgeleitet, damit keine unmöglichen Kombinationen entstehen:

- **Bewölkung:** tiefer Druck und Wolkenfeld, verstärkt durch feuchtes
  Klima des Bioms.
- **Temperatur:** Jahresmittel, Jahreszeit, Tageszeit (durch Wolken
  gedämpft), Höhe, Nord-Süd-Lage, Wärmefeld, Klima des Bioms.
- **Wind:** je steiler das Druckfeld, desto stärker; in der Höhe mehr;
  Windschutz des Bioms zieht Stufen ab.
- **Niederschlag:** nur wenn Bewölkung und Feuchte beide hoch sind; unter
  0,5 Grad als Schnee.
- **Nebel:** feucht, windstill, kein Niederschlag, nicht in der
  Mittagswärme.
- **Gewitter:** Wolkenbruch bei Wärme und sehr tiefem Druck.

Das Ergebnis ist ein `Weather` mit den Zahlen und den benannten Stufen:

| Größe | Stufen |
|---|---|
| Himmel | klar, locker, bedeckt, duester |
| Niederschlag | kein, niesel, regen, wolkenbruch, schnee, starkschnee |
| Wind | still, brise, boeig, sturm |
| Temperatur | frost, kalt, mild, warm, heiss |

**Zeit:** Das Jahr hat 360 Tage zu 24 Stunden und beginnt mitten im Winter.
Tageszeiten: nacht (22–5 Uhr), morgen (bis 9), tag (bis 18), abend. Die
Spielzeit kommt von Evennia und läuft in der Voreinstellung doppelt so
schnell wie die echte Zeit (`TIME_FACTOR`).

**Stellschrauben** stehen als `WeatherConfig` in der Welt
(`nereid/__init__.py`): Größe und Zuggeschwindigkeit der Wetterlagen,
Windrichtung, Nässe, Temperaturen.

### Vom Wetter zum Zustand (`world.py`)

- **Standort (`Site`):** bündelt, was das Wetter über einen Ort wissen muss:
  Koordinate, Biom, Höhe, Klimawerte. Für ein Kartenfeld entsteht er aus
  Biom und Höhe (`site_at`), für einen Ort wird er festgelegt (Teil 5).
- **Zustand (`site_state`):** das Wörterbuch, gegen das die Sätze geprüft
  werden. Es enthält die Stufen des Wetters und dazu:

| Schlüssel | Werte | Herkunft |
|---|---|---|
| `biom`, `band`, `bewegung`, `ueberlagerung`, `region` | | vom Standort |
| `tageszeit`, `jahreszeit` | | aus der Zeit |
| `sicht` | frei, verdeckt, nebel | Nebel, sonst `open_sky` des Bioms |
| `boden` | trocken, nass, schnee | **Blick zurück**: Regen in den letzten Stunden, je nach `dries` des Bioms |
| `trend` | aufzug, abzug, gleich | **Blick voraus**: das Wetter in zwei Stunden |
| `woher` | Himmelsrichtung | aus der Windrichtung, für Platzhalter |

Je Ansehen eines Feldes wird das Wetter achtmal berechnet (jetzt,
Vergangenheit, Zukunft); gemessen dauert eine Beschreibung knapp 6 ms.

### Die Sätze der Welt (`nereid/sentences.py`)

82 Sätze in acht Themen: Himmel, Niederschlag, Wind, Temperatur, Boden,
Trend, Nebel und „wechsel“ (Meldungen bei Wetterumschwung). Die Schlüssel
und Werte für Bedingungen stehen am Anfang der Datei. Die Auswahl
beschreibt Teil 3.

### Im Spiel

- **In der Beschreibung:** je Thema höchstens ein Satz (Teil 3).
- **`wetter`:** alle Wettersätze des Standorts.
- **`schau himmel`, `schau wetter`:** als Details.
- **Meldungen bei Wechsel (`scripts.py`):** Das Skript `WeatherWatch` läuft
  alle 30 Sekunden (festgelegt im Skript selbst), sieht in jedem Raum nach, in dem ein Spieler steht, und
  vergleicht das Wetter mit dem der letzten Prüfung. Ändern sich
  Niederschlag, Wind oder Nebel, bekommt der Raum einen Satz. Angelegt wird
  das Skript über `GLOBAL_SCRIPTS` in den Einstellungen.

### Werkzeuge zum Abstimmen

- **`@wetter`** (Builder): Rohwerte und Stufen am Standort.
- **`@wetter/vor <stunden>`**: verschiebt die Wetterzeit der Welt (auch
  negativ). **`@wetter/reset`** setzt sie zurück. Die Verschiebung betrifft
  Wetter, Tages- und Jahreszeit, nicht Evennias Spielzeit.
- **Wetterkarte:**

  ```bash
  python -m world.wildlands.weathermap world.nereid --start 0 --frames 4 --step 3
  ```

  zeichnet das Wetter über die ganze Karte in mehreren Zeitschritten, mit
  einem Zeichen je Feld für Himmel, Niederschlag, Nebel oder Gewitter. Damit
  sieht man, ob Wetterlagen die richtige Größe und Geschwindigkeit haben.

### Eine Welt erweitern

- **Klima eines Bioms:** `moisture`, `warmth`, `shelter`, `open_sky`,
  `dries` am Biom.
- **Wetter der ganzen Welt:** `WeatherConfig` in der Welt; danach mit der
  Wetterkarte prüfen.
- **Neuer Satz:** `S(thema, text, bedingungen…)` in `nereid/sentences.py`.
  Je mehr Bedingungen, desto eher gewinnt er.
- **Welt ohne Wetter:** `weather` weglassen; dann entfallen Wettersätze,
  Details und Meldungen.

## Teil 5: Orte und Zugänge

### Grundgedanke

Die Wildnis besteht aus berechneten Feldern. Ein **Ort** (Stadt, Turm,
Höhle) besteht dagegen aus gewöhnlichen, einzeln beschriebenen Räumen, die
dauerhaft in der Datenbank liegen. Beide Welten sind über **Zugänge**
verbunden.

Für die Orte werden zwei Contribs von Evennia kombiniert:

- **`xyzgrid`** zeichnet einen Ort als kleine Textkarte, erzeugt daraus
  Räume und Ausgänge und zeigt dem Spieler einen Kartenausschnitt.
- **`extended_room`** liefert Details, Zustände und Beschreibungen, die
  sich mit Tages- und Jahreszeit ändern.

*murias* fügt hinzu: das Wetter der Wildnis in den Außenräumen, deutsche
Richtungsnamen und die Tore.

### Einen Ort zeichnen (`nereid/places.py`)

Ein Ort ist ein Wörterbuch mit vier Einträgen:

- **`zcoord`**: der Name des Ortes, z.B. `"furtheim"`. Räume haben die
  Koordinate `(x, y, "furtheim")`.
- **`map`**: die Karte als Text. `#` ist ein Raum, `-` und `|` sind
  Verbindungen, die Ziffern am Rand sind die Koordinaten.
- **`prototypes`**: je Raum Name, Beschreibung und Attribute, unter dem
  Schlüssel `(x, y)`.
- **`options`**: Einstellungen. Unter `"wildlands"` stehen die von
  *murias*:

| Schlüssel | Bedeutung |
|---|---|
| `world` | Welt, deren Wetter und Sätze gelten |
| `weather_at` | Wildniskoordinate, deren Wetter im ganzen Ort gilt. Ohne sie hat der Ort kein Wetter |
| `biome` | Biom, dessen Klima gilt |
| `height` | Höhenlevel |
| `outdoor` | Vorgabe für alle Räume: drinnen oder draußen |
| `kind` | Art der Außenräume für die Satzauswahl, z.B. `"strasse"` |

Einzelne Räume weichen über Attribute im Prototyp ab: `outdoor`,
`place_kind` (z.B. `"platz"`, `"garten"`, `"hof"`), `shelter`,
`weather_auto`, `details`.

Alle Orte einer Welt stehen in der Liste `XYMAP_DATA_LIST`.

`weather_at` muss kein betretbares Feld sein, nur auf der Karte liegen.
Furtheim nimmt eine Stelle innerhalb seiner Mauern.

**Prüfung:** Beim Serverstart werden die Einstellungen aller Orte geprüft
(`check_areas` in `places.py`): unbekannte Schlüssel wie `wether_at`, eine
Welt, die sich nicht laden lässt, ein unbekanntes Biom, eine Höhe außerhalb
0 bis 9, eine Stelle außerhalb der Karte. Meldungen stehen im
Serverprotokoll mit dem Vorsatz `wildlands:`.

**Anlegen und aktualisieren:**

```bash
evennia xyzgrid add world.nereid.places
evennia xyzgrid spawn
evennia reload
```

`add` liest die Karten, `spawn` erzeugt oder ändert die Räume, `reload`
lässt die Tore abgleichen (siehe unten). Bei leerer Datenbank muss der
Server vorher einmal gestartet worden sein.

### Der Raum eines Ortes (`places.py`, `PlaceRoom`)

- **Drinnen oder draußen** (`is_outdoor`): das Attribut des Raums, sonst die
  Vorgabe des Ortes.
- **Standort für das Wetter** (`get_site`): nur für Außenräume. Alle
  Außenräume eines Ortes teilen sich die Stelle `weather_at`; als „Biom“ für
  die Satzauswahl dient die Art des Raums (`strasse`, `platz`, …). So gibt
  es eigene Wettersätze für Gassen und Plätze.
- **Beschreibung** (`get_display_desc`): die geschriebene Beschreibung, bei
  Außenräumen gefolgt von den Wettersätzen. Mit `weather_auto = False`
  entfallen die automatischen Sätze.
- **Zustände** (`room_states`): Aus dem Wetter werden Zustände wie `regen`,
  `nass`, `verschneit`, `nebel`, `sturm`, dazu Tages- und Jahreszeit. Eine
  Beschreibung kann darauf reagieren:

  ```
  "... $state(nacht, Eine Fackel am Torbogen wirft unruhiges Licht auf die Mauer.)"
  ```

  Der Text in der Klammer erscheint nur, wenn der Zustand gilt. Das ist die
  Mechanik von `extended_room`; *murias* liefert die Zustände dazu.
  Innenräume kennen nur Tages- und Jahreszeit.
- **Details:** die des Raums, bei Außenräumen dazu „wetter“ und „himmel“.

### Zugänge (`world.py`: `Portal`, `nereid/portals.py`)

In der Wildnis belegt ein Ort Felder der Biom-Ebene: `x` Mauer (gesperrt),
`o` Tor. Zu jedem Tor gehört ein Eintrag:

```python
Portal((18, 7), "Nordtor", {"south": (2, 4, "furtheim")},
       afar="das Nordtor von Furtheim", refuse="Die Mauer von Furtheim ist hier geschlossen. …")
```

- Koordinate des Tor-Feldes und Name.
- **`targets`**: aus welcher Bewegungsrichtung man in welchen Raum kommt.
  `"south"` heißt: Wer nach Süden auf das Feld läuft, also von Norden kommt,
  landet in Raum `(2, 4)` von Furtheim. Aus jeder anderen Richtung ist der
  Zugang verschlossen, und der Spieler bekommt den Text `refuse`.
- `afar`: wie der Zugang vom Nachbarfeld aus aussieht (Teil 3).
- **`gender`**: Geschlecht des Namens, `"m"`, `"f"` oder `"n"` (Vorgabe).
  Daraus bilden die Meldungen den Artikel: „geht durch das Nordtor“, „durch
  die Pforte“, „durch den Durchgang“ (`portal_phrase` in `rooms.py`, mit der
  Grammatik des Contribs `german`).

**Hinein** (`rooms.py`, `WildlandsExit.enter_portal`): Ein Tor-Feld wird nie
betreten. Führt ein Schritt darauf, landet der Charakter stattdessen im
Zielraum. Am Ausgang davor steht der Name des Tores: „Süden (Nordtor)“.

**Hinaus** (`places.py`, `GateExit`): Im Torraum gibt es einen Ausgang
zurück, angezeigt als „Norden (hinaus)“. Er setzt den Charakter auf das Feld
vor dem Tor.

**Abgleich** (`sync_portals`): Die Ausgänge hinaus zeichnet niemand von
Hand. Bei jedem Serverstart wird für jeden Zugang der passende Ausgang im
Torraum angelegt oder aktualisiert. Fehlt der Zielraum noch, steht eine
Warnung im Protokoll. Deshalb das `evennia reload` nach `xyzgrid spawn`.

### Einen Ort hinzufügen

1. In `nereid/places.py` Karte und Prototypen anlegen und in
   `XYMAP_DATA_LIST` eintragen.
2. In `biome.map` die Felder des Ortes zeichnen: `x` für Mauern, `o` für
   Tore.
3. In `nereid/portals.py` je Tor einen `Portal` eintragen.
4. `python -m world.wildlands.check world.nereid` – meldet Tore ohne Zugang
   und Zugänge, die von außen nicht erreichbar sind.
5. `evennia xyzgrid add …`, `evennia xyzgrid spawn`, `evennia reload`.

## Teil 6: Tests und Werkzeuge

### Die Tests (`world/wildlands/tests.py`)

```bash
evennia test --settings settings.py world.wildlands
```

66 Tests in sechs Klassen (Stand 07.12.2026, Laufzeit etwa 35 Sekunden):

| Klasse | Tests | prüft | Laufzeit |
|---|---|---|---|
| `TestWorld` | 11 | Karte, Biome, Bewegung, Höhe, Namen, Beschreibung, Details (Teil 1 und 3) | unter 1 s |
| `TestWildlandsInGame` | 17 | Räume, Ausgänge, Klettern, Schwimmen, Ablegen, `schau`, Wetterbefehle (Teil 2) | 6 s |
| `TestNoise` | 2 | Referenzwerte und Wertebereich des Rauschens | unter 1 s |
| `TestWeather` | 9 | Kalender, Wetter als reine Funktion, Zustand, nasser Boden (Teil 4) | 1 s |
| `TestSentences` | 9 | Satzauswahl und Vollständigkeit der Wettersätze | unter 1 s |
| `TestPlaces` | 18 | Orte, Wetter und Zustände in Orten, Tore hinein und hinaus (Teil 5) | 20 s |

Eine einzelne Klasse oder einen einzelnen Test lässt man laufen, indem man
den Pfad verlängert:

```bash
evennia test --settings settings.py world.wildlands.tests.TestWeather
evennia test --settings settings.py world.wildlands.tests.TestWeather.test_calendar
```

**Mit und ohne Datenbank.** Die vier Klassen, die nur rechnen (`TestWorld`,
`TestNoise`, `TestWeather`, `TestSentences`), erben von Djangos
`SimpleTestCase`. Diese Klasse verbietet jeden Datenbankzugriff; so bleibt
sichergestellt, dass Karte, Wetter und Sätze ohne Evennias Datenbank
auskommen. Nur `TestWildlandsInGame` und `TestPlaces` brauchen Räume und
Charaktere.

**Feste Stellen und feste Zeit.** Am Anfang der Datei stehen benannte
Koordinaten der Testkarte (`GRASS`, `ROCK`, `LAKE`, `BRIDGE`, …) und eine
feste Spielzeit `SUMMER_DAY`. Tests im Spiel ersetzen `WorldDefinition.now`
durch diese Zeit, damit das Wetter während eines Tests nicht umschlägt.

**Vier Arten von Tests:**

- **Beispiele:** eine bestimmte Eingabe, ein bestimmtes Ergebnis
  (`test_climb`, `test_enter_through_gate`).
- **Eigenschaften über viele Stichproben:** `TestWeather` zieht 600 zufällige
  Paare aus Ort und Zeit, mit festem Startwert, also bei jedem Lauf
  dieselben. Geprüft wird, was immer gelten muss: kein Niederschlag ohne
  Wolken, Schnee nur unter 0,5 Grad, Nebel nur bei Windstille.
- **Vollständigkeit der Texte:** `TestSentences` geht alle Kombinationen
  durch und verlangt, dass es zu jeder einen Satz gibt, z.B. zu jedem
  Niederschlag bei jedem Wind in jedem Biom, und zu jedem Wetterwechsel eine
  Meldung. Diese Tests prüfen den Inhalt der Welt, nicht die Mechanik: Wer
  ein Biom hinzufügt, erfährt hier, welche Sätze fehlen.
- **Suchen in der Zeit:** Tests wie `test_ground_remembers_rain` gehen
  Stunde für Stunde durch bis zu 60 Tage, bis der gesuchte Fall eintritt
  (Regen hört auf), und prüfen ihn dann.

**Schutz der Zahlen:** `TestNoise.test_reference_values` hält drei Werte des
Rauschens fest. Schlägt er nach einem Update der Bibliothek fehl, hat sich
das Wetter der ganzen Welt verschoben.

**Schutz der Karte:** `TestWorld.test_map_has_no_problems` lässt das
Prüfskript laufen (Teil 1).

### Werkzeuge

| Werkzeug | Aufruf | Zweck |
|---|---|---|
| Prüfskript | `python -m world.wildlands.check world.nereid` | Karte zeichnen und auf Widersprüche prüfen (Teil 1) |
| Wetterkarte | `python -m world.wildlands.weathermap world.nereid --start 0 --frames 4 --step 3` | Wetter über die ganze Karte und die Zeit (Teil 4) |
| Telnet-Skript | `python tools/play.py <konto> "befehl 1" "befehl 2"` | Befehle an den laufenden Server schicken und den Mitschnitt ausgeben |
| `@wildnis`, `@wetter` | im Spiel, Builder | Feld betreten; Wetterwerte ansehen und die Wetterzeit verschieben |
| `quell` / `unquell` | im Spiel | sehen, was ein Spieler ohne Sonderrechte sieht |

`tools/play.py` verbindet sich mit `localhost:4000` (änderbar mit `--host`
und `--port`), meldet sich an, schickt die Befehle nacheinander und wartet
nach jedem kurz auf die Antwort. Das Passwort kommt aus der
Umgebungsvariablen `MURIAS_PASSWORT`; ist sie nicht gesetzt, fragt das
Skript danach. Auf der Befehlszeile steht es nie. Mit `--ansi` bleiben die
Farbcodes erhalten. Gedacht zum schnellen
Nachstellen eines Ablaufs, nicht als Test.

### Abhängigkeiten (`requirements.txt`)

- `opensimplex==0.4.5.1` – das Rauschen, auf eine Version festgelegt.
- `scipy==1.18.1` – wird von `xyzgrid` für die Wegsuche gebraucht.
- Dazu der Evennia-Fork mit dem Contrib `german`
  ([entwicklungsumgebung.md](entwicklungsumgebung.md)).
