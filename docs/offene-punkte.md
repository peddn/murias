# Offene Punkte und bekannte Schwachstellen

Gesammelt beim gemeinsamen Durchgehen des Contribs `german` und beim
Einschalten in *murias* (06.12.2026). Nichts davon ist dringend; es ist die
Merkliste für später. Wird ein Punkt erledigt oder entschieden, hier
streichen oder nach unten zu „Entschieden“ verschieben.

Markierungen: **(geprüft)** heißt, das Verhalten wurde ausprobiert.
**(aus dem Code)** heißt, es folgt aus dem Quelltext und wurde nicht
ausprobiert.

## 1. Contrib `german` (im Fork `peddn/evennia`, `evennia/contrib/base_systems/german/`)

### Grammatik (`grammar.py`)

- **Nur Adjektive reichen nicht.** „nimm den rostigen“ wird nicht gefunden,
  es muss ein Nomen folgen. (geprüft)
- **Namen aus mehreren Wörtern werden im Genitiv falsch gebeugt.** Aus
  „Schwert aus Stahl“ wird „Schwert aus Stahls“. Abhilfe heute: `genitive`
  von Hand setzen. (aus dem Code)
- **Genitiv der Mehrzahl klingt hölzern:** „zwei roter Äpfel“ ist richtig,
  gebräuchlicher wäre „zweier roter Äpfel“. (geprüft)
- **Anzahl 0** ergibt „0 Dolche“. Kommt im Spiel bisher nicht vor.
  (aus dem Code)
- **Die Endung muss nicht zum Fall passen.** „rotem Dolch“ und „roter Dolch“
  finden dasselbe Ding. Das ist gewollt großzügig, steht hier nur, damit es
  nicht als Fehler gemeldet wird. (geprüft)
- **Adjektive mit Stammwechsel** muss der Builder so eintragen, wie sie vor
  einer Endung lauten: `hoh` für „hoch“, `teur` für „teuer“, `dunkl` für
  „dunkel“. Steht im README des Contribs; eine Prüfung oder Hilfe im Befehl
  `grammatik` gibt es nicht.

### Mixin und Suche (`german.py`)

- **Ungefähre Treffer verdrängen gebeugte.** Evennias normale Suche findet
  auch Wortanfänge. Liegen ein „Dolch“ und ein „Dolchetui“ im Raum, dürfte
  `schau Dolche` das Etui finden, weil der Zweig für gebeugte Formen erst
  läuft, wenn die normale Suche nichts findet. (aus dem Code)
- **`schau an` findet „Anna“**, weil „an“ der Anfang des Namens ist.
  Dieselbe Eigenheit. (geprüft)
- **Gleichnamige Dinge werden mit der Grammatik des ersten aufgezählt.**
  Zwei „Apfel“, von denen nur einer Grammatik hat, erscheinen als „zwei rote
  Äpfel“; `schau die Äpfel` findet dann aber nur den einen. (geprüft)
- **`get_display_things` ist eine Kopie** von Evennias Fassung und ruft kein
  `super()` auf. Ändert Evennia seine Fassung, bekommt das Contrib das nicht
  mit; steht in der Vererbung ein anderes Contrib dahinter (z.B. `clothing`),
  wird dessen Fassung übergangen. (aus dem Code)
- **Die Reihenfolge in `_GRAMMAR` muss zu `matches_phrase` passen.** Stellt
  jemand dort zwei Parameter um, sucht das Mixin falsch, ohne Fehlermeldung.
  Die Tests würden es bemerken. (aus dem Code)
- **Die Suche hängt am Suchenden.** Ein Charakter ohne Mixin findet keine
  gebeugten Formen, auch wenn die Dinge Grammatik haben. (aus dem Code)
- **Suchen mit Einschränkung** auf Typeclass, Tag oder Attribut kennen nur
  den Namen ohne Beugung. (aus dem Code)

### Befehle (`german.py`) und Beispielwelt

- **`schau <etwas>` sucht immer zweimal**: einmal still, um Details zu
  erlauben, dann normal für die Meldungen. Unerheblich für die
  Geschwindigkeit, aber unschön. (aus dem Code)
- **Ein Detail ist unerreichbar, solange ein gleichnamiges Ding in
  Reichweite ist**, auch im eigenen Inventar. Evennias `look` aus
  `extended_room` verhält sich genauso. Details sollten Namen bekommen, die
  kein Ding trägt. (geprüft)
- **Nehmen, Ablegen, Inventar fehlen auf Deutsch.** `get`, `drop`,
  `inventory` sind englisch und bekommen den Nominativ: „You pick up ein
  alter rostiger Dolch.“ (geprüft)
- **Kein deutscher Hilfe-Befehl.** `hilfe schau` geht nicht, nur
  `help schau`. (geprüft)
- **Die Beispielwelt hängt den Befehlssatz fest an den Charakter**
  (`persistent=True`); er bleibt, auch wenn die Beispielwelt gelöscht wird.
  (aus dem Code)
- **Die Beispielwelt speichert ein leeres `desc`** bei Dingen ohne
  Beschreibung (`examine` zeigt `desc=None`). (geprüft)

### Tests und Übersetzung

- **Die deutsche Raumbeschreibung ist nur über einen Umweg getestet**
  (`patch` auf die Übersetzungsfunktion), weil Evennias Tests ohne
  Übersetzung laufen.
- **Kein Test läuft mit den empfohlenen Einstellungen.** Die Schreibweise
  „2. Apfel“ ist nur im laufenden Spiel ausprobiert.
- **`django.mo` ist eine Binärdatei.** Ein Pull Request zeigt dafür nur
  „geändert“; wer prüft, muss sie aus der `.po`-Datei neu erzeugen.

### Zusammenspiel mit anderen Contribs

- Verträglich (in *murias* im Einsatz): `wilderness`, `xyzgrid`,
  `extended_room`.
- Zusammenstoß zu erwarten, weil dieselben Hooks überschrieben werden:
  `rpsystem` (Suche, „Personen“, „Du siehst“), `clothing` („Du siehst“).
  (aus dem Code)

## 2. *murias*

- **Vorhaben: das Wildlands-System durchgehen und dabei dokumentieren.**
  In sechs Teilen, jeder Teil wird am Quelltext besprochen und ergibt einen
  Abschnitt in [wildlands.md](wildlands.md). Plan und Stand stehen dort in
  der Tabelle am Anfang. **Alle sechs Teile sind durchgegangen
  (06.12.2026).** Der Punkt bleibt als Hinweis stehen: Bei Änderungen am
  Wildlands-System den passenden Abschnitt dort nachziehen.
- **Vorhaben: eine sichtbare Karte der Wildnis für Spieler.** Bisher gibt es
  keine; die Zeichen in `biome.map` sind nur Zeichen für den Autor.
  Entschieden vom Besitzer (06.12.2026):
  - **Mischung:** Das Aussehen eines Feldes kommt aus der Tabelle (neues
    Anzeigezeichen je Biom und Überlagerung), eine neue Ebene `display.map`
    überschreibt es feldweise. Leere Stelle = Zeichen aus der Tabelle. Ist
    `display.map` vollständig bemalt, bestimmt sie die Karte allein.
  - **Die sichtbare Karte darf von der Wirklichkeit abweichen.** In
    `display.map` dürfen Zeichen auch auf Feldern stehen, die nicht begehbar
    sind oder gar nicht existieren (Meer, Gebirge am Rand, Beschriftung).
    Das Prüfskript meldet das deshalb **nicht** als Fehler.

  - **Farben (Tendenz des Besitzers, 06.12.2026):** Evennias Farbcodes
    (`|g`, `|y`, …) stehen direkt in `display.map`; gelesen wird mit
    Evennias `ANSIString`, das farbigen Text feldweise herausgibt
    (ausprobiert). Die Spalten der Datei stehen dann nicht mehr unter denen
    von `biome.map`, und `|` als Kartenzeichen muss `||` geschrieben werden.
    Das wird in Kauf genommen, weil die Karte nicht von Hand, sondern mit
    einem **externen Editor** gezeichnet werden soll. Verworfen: eine eigene
    Ebene `color.map` mit einem Farbbuchstaben pro Feld.
  - **Eigener Karteneditor** (entschieden 06.12.2026): ein eigenes Werkzeug
    statt eines vorhandenen Programms. Es schreibt die `.map`-Dateien
    direkt, mit Evennias Farbcodes. Naheliegend: alle Ebenen gemeinsam
    bearbeiten und Abweichungen zwischen Karte und Wirklichkeit zeigen.
    Form (z.B. eine Webseite im Browser) und Umfang sind noch offen.

  Noch offen: Ausschnitt
  und Zeichen für den Spieler, Anzeige über der Beschreibung oder als Befehl
  `karte`, Sichtweite je nach Gelände, Höhe und Nebel, Darstellung der Tore.
  Zu beachten: Die Kartengröße ist heute die der größten Ebene, und die Höhe
  der Karte geht ins Wetter ein. Eine `display.map`, die über die Biom-Ebene
  hinausragt, würde also das Wetter verschieben; die Anzeige-Ebene muss aus
  dieser Größenberechnung heraus. Gebaut wird nach dem Durchgehen des
  Wildlands-Systems.
- **Ein Schritt auf ein gesperrtes Feld gibt keine Meldung.** `westen` vor
  einer Steilwand bleibt stumm; nur `klettere westen` sagt „In diese
  Richtung geht es nicht weiter.“ (geprüft, auch als normaler Spieler)
- **`at_traverse` des Ausgangs ersetzt Evennias Fassung ganz**, statt sie zu
  erweitern. Ändert Evennia dort etwas, bekommt *murias* es nicht mit.
- **Tore werden immer mit „das“ genannt** („durch das Nordtor“). Ein Zugang
  mit anderem Geschlecht („die Pforte“) ergäbe falsches Deutsch; die Namen
  der Zugänge haben keine Grammatik aus dem Contrib.
- **Der Hinweis am Ausgang verschluckt Fehler.** `get_display_name` fängt
  drei Fehlerarten ab und zeigt dann einfach keinen Hinweis; ein echter
  Fehler bliebe unbemerkt.
- **`klettere` und `schwimme` suchen den Ausgang selbst**, mit einer eigenen
  Schleife statt mit Evennias Suche.
- **`@wildnis` meldet seine Benutzung auf Englisch** („Usage: …“).
- **Ein unbekannter Platzhalter in einem Satz wird dem Spieler gezeigt.**
  Ein Tippfehler wie `{wohr}` erscheint wörtlich im Text; es gibt keinen
  Test, der die Platzhalter aller Sätze prüft. (geprüft)
- **Die Auswahl des speziellsten Satzes zählt nur Bedingungen.** Ein Satz
  mit zwei unwichtigen Bedingungen schlägt einen mit einer wichtigen; ein
  Gewicht gibt es nicht. (aus dem Code)
- **Nachbarfelder werden nur in den vier Hauptrichtungen beschrieben,**
  gehen kann man in acht. Ein See im Nordosten wird nicht erwähnt.
- **`afar` ist fester Text im Akkusativ.** Die Grammatik aus dem Contrib
  wird dafür nicht benutzt; ein falscher Fall fällt nicht auf.
- **`describe` nimmt einen Betrachter entgegen, benutzt ihn aber nicht.**
- **Die Schwellen des Wetters stehen fest im Code** (`weather.py`, Methode
  `at`): ab welcher Bewölkung es regnet, ab wann Nebel entsteht und
  Ähnliches. Einstellbar über `WeatherConfig` sind nur Größe, Zug,
  Temperaturen und Nässe.
- **Das Intervall der Wettermeldungen steht doppelt:** 30 Sekunden im
  Skript `WeatherWatch` und noch einmal in `GLOBAL_SCRIPTS` der
  Einstellungen.
- **Wettermeldungen hängen am Raum, nicht am Spieler.** Das Skript merkt
  sich das zuletzt gesehene Wetter im Raum. Wer ein Feld neu betritt,
  bekommt bis zur nächsten Prüfung keine Meldung; ob dabei Wechsel verloren
  gehen, ist nicht untersucht. (aus dem Code)
- **Die Wetterzeit lässt sich nur für die ganze Welt verschieben,** und die
  Verschiebung bleibt nach einem Neustart bestehen, bis `@wetter/reset`
  läuft.
- **Das Wetter kann am Tor springen.** Alle Außenräume eines Ortes haben
  das Wetter einer einzigen Stelle (`weather_at`), das Feld vor dem Tor hat
  sein eigenes. Im Versuch stürmte es vor dem Nordtor, dahinter war es nur
  böig. (geprüft)
- **Ein Ort wird an drei Stellen von Hand beschrieben,** die
  zusammenpassen müssen: seine Karte in `places.py`, seine Felder in
  `biome.map` und seine Zugänge in `portals.py`. Das Prüfskript gleicht nur
  Tore und Zugänge ab, nicht Lage und Größe.
- **Das Feld `biom` eines Standorts hat in Orten eine andere Bedeutung:**
  dort steht die Art des Raums (`strasse`, `platz`), kein Biom.
- **Fehler werden an zwei Stellen pauschal verschluckt** (`PlaceRoom.area`
  und `find_place_room`, jeweils `except Exception`). Ein Tippfehler in den
  Einstellungen eines Ortes ergäbe stillschweigend „kein Wetter“.
- **Builder sehen die Raumnummer doppelt:** „Am Nordtor[#23(2,4,furtheim)](#23)“,
  einmal von `xyzgrid`, einmal von Evennia.
- **Nach `xyzgrid spawn` fehlen die Tore, bis der Server neu lädt.** Der
  Abgleich läuft nur beim Serverstart.
- **28 der 56 Tests brauchen keine Datenbank, bekommen aber eine.**
  `TestWorld`, `TestNoise`, `TestWeather` und `TestSentences` erben von
  Evennias Testklasse mit Datenbank, obwohl sie nur rechnen. Das
  widerspricht der Regel „reine Funktionen ohne Datenbank“ und kostet je
  Test knapp eine halbe Sekunde.
- **`TestPlaces` baut für jeden Test alle Orte neu auf** und braucht 20 der
  gut 40 Sekunden.
- **Mechanik und Testwelt sind in den Tests verwoben.** Die Tests benutzen
  feste Koordinaten von Nereid; wer die Testkarte umzeichnet, muss sie
  nachziehen.
- **Nicht getestet:** das Skript `WeatherWatch` selbst (nur die Funktion,
  die die Meldungen auswählt), die Wetterkarte und `tools/play.py`.
- **`tools/play.py` nimmt das Passwort auf der Befehlszeile.** Es steht
  damit in der Befehlsgeschichte der Shell und ist für andere Benutzer des
  Rechners in der Prozessliste sichtbar. Adresse und Port sind fest.
- **`scipy` ist in `requirements.txt` nicht auf eine Version festgelegt.**
- **Doppelte Zeichen in einer Tabelle fallen nicht auf.** Haben zwei Biome
  dasselbe `symbol`, gilt stillschweigend das spätere; das Prüfskript meldet
  es nicht. (aus dem Code)
- **Gemischte Sprache bei den Feldnamen von `Site`:** `biom`, `bewegung`,
  `ueberlagerung` neben `height`, `moisture`, `shelter`.
- **Die Weltbeschreibung hält auch Zustand:** die Verschiebung der
  Wetterzeit (`time_offset`) liegt an `WorldDefinition`, obwohl die Klasse
  sonst nur beschreibt.
- **Karten werden nur einmal gelesen.** Nach einer Änderung an einer
  `.map`-Datei braucht es ein `evennia reload`.
- **`get_display_exits` steht doppelt**, fast gleich in
  `world/wildlands/rooms.py` und `world/wildlands/places.py`.
- **Eigene Meldungen benutzen den nackten Namen** (fünf Stellen in
  `rooms.py` und `places.py`, z.B. „… verlässt den Ort durch das Nordtor“).
  Für Spielercharaktere stimmt das. Ein Wesen mit Grammatik stünde dort als
  „Wolf verlässt …“ statt „Ein Wolf verlässt …“.
- **Mehrere Namen für ein Detail** (`"gras;wiese;halme"`) gibt es nur in der
  Wildnis. In den Orten hat jedes Detail genau einen Namen.
- **`look` und `schau` sind zwei Befehle** nebeneinander. Der Hilfetext von
  `look` ist halb deutsch, halb englisch.
- ***murias* startet nicht ohne den Fork** mit dem Contrib `german`.
- **Altlast auf der VM `gaming`:** Dinge, die vor der Korrektur an der
  Wildnis dort abgelegt wurden, haben keinen Ort mehr.

## 3. Evennias deutsche Übersetzung (`evennia/locale/de`)

Stand 06.12.2026, gezählt mit `msgfmt --statistics`: 152 übersetzt, 87 leer,
7 als unsicher markiert; dazu etwa 3 Texte, die im Code stehen, aber in der
Datei fehlen.

Für Spieler sichtbar und noch englisch:

| Englisch | Wo |
|---|---|
| `somewhere`, `nowhere` | Ortsangaben in Meldungen |
| `{self} say, "…"` · `{object} says, "…"` | sagen |
| `{self} whisper to …` · `{object} whispers: …` | flüstern |
| `You` | das „Du“ in solchen Sätzen |
| ` (carried)` | Zusatz in der Trefferliste |
| `A character named '…' already exists.` | Charakter anlegen |
| `Your current location has ceased to exist, …` | Raum gelöscht |
| `This place should not exist ... contact an admin.` | Raum gelöscht |
| `You become {key}.` | unsicher markiert |
| `{object} is leaving {origin}, heading for {destination}.` | unsicher markiert; sehen andere beim Weggehen |
| `Could not view '{target_name}'.` | unsicher markiert |
| `You cannot drop {obj}` | unsicher markiert |
| ` (exit to {destination})` | unsicher markiert |

Der Rest betrifft den Zeileneditor für Builder (55 Texte) und die Prüfung
von Einstellungen (20 Texte).

Nicht über diese Datei lösbar: Die Texte der Standardbefehle (`get`, `drop`,
`inventory`, `help`) sind im Evennia-Code gar nicht zum Übersetzen markiert.

## 4. Korrektur an Evennias `wilderness` einreichen

Steht ausführlich (englisch) in
[upstream/wilderness-move-hooks.md](upstream/wilderness-move-hooks.md).
Offen: Pull Request an `evennia/evennia`, Eintrag im Änderungsprotokoll,
Evennias übrige Tests laufen lassen.

## Entschieden (nicht wieder aufrollen, außer der Besitzer will es)

- Gebeugte Formen werden bei der Suche berechnet, nicht gespeichert.
- Globale Suchen kennen nur den Namen ohne Beugung.
- Befehle folgen Evennias Schema; kein nachgestelltes „an“.
- Mehrere gleiche Dinge: Evennias Mechanik bleibt, die Form „2. Apfel“ kommt
  aus den Einstellungen.
- Beschriftungen der Raumbeschreibung kommen aus Evennias Übersetzung.
- `schau` zeigt Details über `get_detail`, ohne Meldung an die Umstehenden.
- `func` in `schau` bleibt, der Satz für „nirgendwo“ steht deutsch im Code.
- Hilfe-Rubriken: `schau` unter „Allgemein“, `grammatik` unter „Building“.
- Ausgänge werden mit „und“ aufgezählt.
- Bearbeitet wird mit vim über SSH, nicht mit Zed.
