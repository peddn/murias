# Das Wildlands-System

Beschreibung der Wildnis-Mechanik in `world/wildlands/` und der Testwelt in
`world/nereid/`. Dieses Dokument entsteht Teil für Teil, während der Code
gemeinsam am Quelltext durchgegangen wird.

## Vorhaben und Stand

| Teil | Inhalt | Dateien | Stand |
|---|---|---|---|
| 1 | Karte und Weltbeschreibung | `maps.py`, `world.py` (Anfang und Abfragen), `check.py`, `nereid/__init__.py`, `nereid/biomes.py`, `nereid/maps/` | durchgegangen 06.12.2026 |
| 2 | Die Wildnis im Spiel: Räume, Ausgänge, Gehen, Klettern, Schwimmen | `rooms.py`, `commands.py` (Bewegung, `@wildnis`), `server/conf/at_server_startstop.py` | durchgegangen 06.12.2026 |
| 3 | Beschreibungen, Nachbarfelder und Details | `world.py` (`describe…`, `get_details`), `sentences.py` | offen |
| 4 | Wetter | `noise.py`, `weather.py`, `world.py` (Wetter), `nereid/sentences.py`, `scripts.py`, `weathermap.py`, Befehle `wetter` und `@wetter` | offen |
| 5 | Orte und Zugänge | `places.py`, `nereid/places.py`, `nereid/portals.py` | offen |
| 6 | Tests und Werkzeuge | `tests.py`, `tools/play.py` | offen |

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

### Die Wildnis anlegen und betreten

- **Beim Serverstart** (`server/conf/at_server_startstop.py`) wird für jede
  Welt aus der Einstellung `WILDLANDS_WORLDS` die Wildnis angelegt, falls es
  sie noch nicht gibt, und die Ausgänge der Orte zurück in die Wildnis
  werden abgeglichen (Teil 5).
- **`@wildnis <welt> [= <x>,<y>]`** setzt einen Builder auf ein Feld. Ohne
  Koordinate ist es das erste begehbare Feld. Felder mit einem Zugang und
  gesperrte Felder werden abgelehnt.
- Spieler kommen sonst über die Tore der Orte in die Wildnis (Teil 5).
