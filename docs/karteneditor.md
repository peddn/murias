# Karteneditor

Mit dem Karteneditor zeichnest du die Karten für das XYZGrid (Evennias
Contrib `grid/xyzgrid`) im Browser und gibst Namen, Beschreibungen und
Einzelheiten der Räume in Feldern ein, statt sie in einer Python-Datei zu
tippen.

- **Der Editor:** `tools/karteneditor.html`. Eine einzelne Datei; per
  Doppelklick im Browser öffnen. Er braucht keinen Server und kein Internet.
- **Auf der Webseite des Spiels** steht derselbe Editor unter
  `/karteneditor/`, auf der VM also
  `http://gaming.lan.seegson.net:4001/karteneditor/`. Zu sehen bekommt ihn,
  wer auf der Webseite angemeldet ist und im Spiel bauen darf (Berechtigung
  `Builder` oder höher); alle anderen landen bei der Anmeldung oder
  bekommen eine Absage. Der Server liest und schreibt dabei keine Karten:
  Auch hier öffnest du die JSON-Datei von deinem Rechner und speicherst
  sie dorthin.
- **Die Quelle der Karten:** eine JSON-Datei, für die Baumbar
  `world/nereid/karten/baumbar.json`. Der Editor liest und schreibt sie.
- **Was das Spiel liest:** weiterhin die Python-Datei, für die Baumbar
  `world/nereid/baumbar.py`. Der Editor erzeugt die Blöcke dafür; du
  kopierst sie hinein.

Eine JSON-Datei kann mehrere Karten enthalten, die zusammengehören, etwa
die drei Ebenen der Baumbar. Nur so kann ein Übergang sein Ziel auf einer
anderen Karte kennen.

## Der Ablauf

1. `tools/karteneditor.html` im Browser öffnen.
2. **Datei öffnen …** und `world/nereid/karten/baumbar.json` wählen.
3. Zeichnen und Texte eingeben (siehe unten).
4. **Speichern.** Als lokale Datei in Chrome oder Edge geöffnet, schreibt
   der Editor direkt in die geöffnete Datei. In anderen Browsern (Firefox,
   Safari) und auf der Webseite des Spiels lädt er die Datei stattdessen
   herunter; dann legst du sie von Hand an ihren Platz. (Direktes
   Schreiben erlaubt der Browser einer Webseite nur über HTTPS; die VM
   liefert bisher HTTP.)
5. Die Blöcke rechts in die Python-Datei kopieren (siehe „Die Blöcke“).
6. Prüfen, im Ordner `murias`:

   ```bash
   evennia test --settings settings.py world.test_texte
   ```

   Der Test vergleicht JSON-Datei und Python-Datei. Schlägt
   `test_python_file_matches_the_json_source` an, sind die Blöcke nicht
   oder nicht vollständig übernommen.
7. Ins Spiel bringen:

   ```bash
   evennia xyzgrid add world.nereid.baumbar
   ```

   ```bash
   evennia xyzgrid spawn
   ```

   ```bash
   evennia reload
   ```

Der Editor merkt sich den Stand zusätzlich im Browser. Nach einem
versehentlich geschlossenen Fenster ist er beim nächsten Öffnen wieder da.
Verlass dich nicht darauf: Die gespeicherte JSON-Datei ist die Quelle.

## Zeichnen

Oben wählst du die Karte (ein Reiter je Karte, **+ Karte** legt eine neue
an), darunter das Werkzeug. Dann klickst du ins Gitter. Norden ist oben;
die Zahlen am Rand sind die Koordinaten.

Die großen, gepunkteten Felder sind Plätze für Räume. Die schmalen Felder
dazwischen sind für Wege.

| Werkzeug | Was ein Klick tut |
|---|---|
| Auswählen | wählt einen Raum oder Übergang zum Bearbeiten |
| Raum | setzt einen Raum |
| Übergang | setzt einen Übergang auf eine andere Karte |
| Weg | setzt einen Weg zwischen zwei Feldern; das Zeichen ergibt sich aus der Lage. Schräge Wege wechseln bei jedem Klick: `/`, `\`, beide gekreuzt, leer |
| `-` `\|` `/` `\` | ein bestimmter Weg |
| `x` | zwei schräge Wege, die sich kreuzen |
| `+` | zwei gerade Wege, die sich kreuzen |
| `u` `d` | Weg hoch, Weg runter |
| `v` `^` `<` `>` | Einbahnweg in Pfeilrichtung |
| Löschen | entfernt, was auf dem Feld steht |

Ein Klick mit demselben Zeichen auf einen Weg entfernt ihn wieder. Ein
Klick auf einen vorhandenen Raum wählt ihn aus, egal mit welchem Werkzeug.

**Lange Wege:** Zwei Räume, die weiter auseinanderliegen, verbindest du,
indem du jedes Feld dazwischen mit `-` oder `|` füllst, auch die
gepunkteten. Im Spiel ist das ein einziger Ausgang.

**Hoch und runter:**

- Zu einem Übergang genügt ein Zeichen neben dem Raum: `d` zum Übergang
  darunter, `u` zum Übergang darüber.
- Zwischen zwei Räumen derselben Karte liegen die Räume zwei Felder
  auseinander: unter dem oberen Raum `d`, auf dem gepunkteten Feld
  dazwischen `|`, über dem unteren Raum `u`. Ein einzelnes `u` zwischen
  zwei Räumen hieße von beiden Seiten „hoch“.

**Karte verschieben:** Die vier Pfeile schieben alles um ein Feld, wenn du
links oder unten Platz brauchst. Übergänge anderer Karten, die auf Räume
dieser Karte zeigen, wandern mit.

## Räume beschreiben

Einen Raum auswählen; rechts erscheinen seine Felder.

- **Name:** die Überschrift des Raums im Spiel.
- **Beschreibung:** der Text bei `schau`. Eine Leerzeile trennt Absätze.
- **Einzelheiten:** was man mit `schau <wort>` ansehen kann. Je Einzelheit
  ein Wort oder mehrere, mit Komma getrennt und kleingeschrieben, und der
  Text dazu.

Anführungszeichen, Umlaute und Zeilenumbrüche schreibst du, wie sie
erscheinen sollen; der Editor setzt sie richtig in die Blöcke.

## Übergänge

Ein Übergang ist kein Raum, sondern ein Sprung auf eine andere Karte.
Einen Übergang auswählen; rechts wählst du

- **Zeichen auf der Karte:** ein Großbuchstabe. Jeder Übergang einer Karte
  braucht ein eigenes.
- **Man kommt an in:** den Raum auf der anderen Karte.

Jeder Übergang braucht sein Gegenstück auf der anderen Karte, sonst führt
er nur in eine Richtung.

## Hinweise

Unter dem Gitter steht, was noch nicht stimmt: ein Raum ohne Namen oder
Beschreibung, ein Raum ohne Weg, ein Übergang ohne Ziel oder ohne Rückweg,
ein doppeltes Wort bei den Einzelheiten. Steht dort „Keine.“, ist die
Karte in sich stimmig.

## Die Blöcke

Rechts unten stehen drei Felder, jedes mit **Kopieren**:

| Feld | Block in der Python-Datei | gilt für |
|---|---|---|
| Zeichnung | `<VORSILBE>_MAP = r"""…"""` | die gezeigte Karte |
| Räume | `<VORSILBE>_PROTOTYPES = _finish(…)` | die gezeigte Karte |
| Übergänge aller Karten | die Klassen im Abschnitt „Übergänge“ | alle Karten |

Die Vorsilbe stellst du je Karte oben ein (`BAUMBAR`, `KELLER`, `GAENGE`).

In der Python-Datei ersetzt du den Block gleichen Namens ganz, vom Namen
bis zur schließenden Klammer bzw. bis zu den schließenden `"""`. Zeichnung
und Räume kopierst du je Karte einmal, also die Reiter der Reihe nach
durchgehen.

Am Ende des Felds „Übergänge“ steht als Kommentar die Zeile `"legend"` je
Karte. Sie gehört in das Wörterbuch der Karte weiter unten in der
Python-Datei (`KELLER = {…}`) und ändert sich nur, wenn ein Übergang
dazukommt, wegfällt oder sein Zeichen wechselt.

**Eine neue Karte** braucht in der Python-Datei zusätzlich ihr eigenes
Wörterbuch und einen Platz in `XYMAP_DATA_LIST`. Das schreibt der Editor
nicht.

## Was der Editor nicht kann

- Die Python-Datei selbst lesen oder schreiben. Er erzeugt nur die Blöcke.
- Eintragen, wer in welchem Raum lebt, wo eine Tür ist oder was dort
  wächst. Das kommt mit den Paketen Bestände, Tür und Loch, Vorkommen.
- Karten mit mehr als 20 mal 20 Räumen.

## Das JSON-Format

Für den Fall, dass du die Datei von Hand ansiehst:

```json
{
  "format": "murias-karten",
  "version": 1,
  "maps": [
    {
      "zcoord": "baumbar_keller",
      "variable": "KELLER",
      "rooms": [
        {"x": 0, "y": 1, "key": "…", "desc": "…",
         "details": [{"words": ["fass"], "text": "…"}]}
      ],
      "transitions": [
        {"x": 0, "y": 2, "symbol": "T",
         "target": {"zcoord": "baumbar", "x": 0, "y": 1}}
      ],
      "links": [
        {"gx": 1, "gy": 2, "symbol": "-"}
      ]
    }
  ]
}
```

Räume und Übergänge stehen auf ganzen Koordinaten (`x`, `y`). Wege stehen
auf dem feinen Gitter (`gx`, `gy`), in dem ein Raum `(x, y)` auf
`(2x, 2y)` liegt; der Weg zwischen den Räumen `(0, 1)` und `(1, 1)` liegt
also auf `(1, 2)`.
