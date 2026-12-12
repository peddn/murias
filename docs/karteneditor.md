# Karteneditor

Mit dem Karteneditor zeichnest du die Karten für das XYZGrid (Evennias
Contrib `grid/xyzgrid`) im Browser und gibst Namen, Beschreibungen und
Einzelheiten der Räume in Feldern ein.

- **Der Editor** steht auf der Webseite des Spiels unter `/karteneditor/`,
  auf der VM also `http://gaming.lan.seegson.net:4001/karteneditor/`. Zu
  sehen bekommt ihn, wer auf der Webseite angemeldet ist und im Spiel bauen
  darf (Berechtigung `Builder` oder höher); alle anderen landen bei der
  Anmeldung oder bekommen eine Absage.
- **Die Karten** stehen als JSON-Dateien im Ordner `world/nereid/karten`
  des Spiels, für die Baumbar `baumbar.json`. Der Editor liest und
  speichert sie direkt dort, auf dem Server.
- **Das Spiel** liest dieselben Dateien: `world/nereid/baumbar.py` besteht
  nur noch aus wenigen Zeilen, die `karten/baumbar.json` einlesen und
  daraus bauen, was das XYZGrid braucht (`world/karten.py`). Es gibt nichts
  mehr von Hand zu kopieren.
- **Sein Quelltext** liegt in `tools/karteneditor` und muss gebaut werden,
  bevor die Webseite ihn ausliefern kann (siehe „Bauen“).

Eine JSON-Datei kann mehrere Karten enthalten, die zusammengehören, etwa
die drei Ebenen der Baumbar. Nur so kann ein Übergang sein Ziel auf einer
anderen Karte kennen. Auch die Vorlagen für Räume gehören zu einer Datei
und gelten für alle ihre Karten (siehe „Vorlagen“).

**Aufbau der Seite:** Oben die Kopfzeile mit der Datei auf dem Server
(Laden, Speichern, Ins Spiel bringen), Rückgängig und Wiederholen, rechts
das Ein- und Ausführen als Datei. Darunter eine Zeile mit der offenen
Datei, „● ungespeichert“ und der letzten Meldung. Links die Reiter der
Karten, die Werkzeuge, das Gitter und die Hinweise; rechts, was gerade
gewählt ist (Raum, Übergang oder Vorlage), und darunter die Liste der
Vorlagen. Rückfragen erscheinen in einem Fenster über dem Editor; Escape
oder ein Klick daneben bricht ab.

## Drei Orte, an denen eine Karte liegt

Eine Änderung wandert in drei Schritten, und jeder braucht einen Anstoß
von dir:

| Ort | Wie die Änderung dorthin kommt |
|---|---|
| die JSON-Datei im Ordner des Spiels auf der VM | **Speichern** im Editor |
| das laufende Spiel | Knopf **Ins Spiel bringen** im Editor, oder von Hand `evennia xyzgrid add …`, `spawn`, `reload` (siehe „Ins Spiel bringen“) |
| das Repository auf GitHub | `git commit` und `git push` auf der VM (siehe „Ins Repository bringen“) |

Der Ordner des Spiels auf der VM ist eine Arbeitskopie des Repositorys.
Was der Editor speichert, liegt also schon an der richtigen Stelle, ist
aber erst nach `git commit` und `git push` auch auf GitHub.

## Bauen

Der Editor ist in Vue geschrieben und wird mit Vite gebaut: Aus dem
Quelltext in `tools/karteneditor/src` entstehen die Dateien, die der
Browser lädt, im Ordner `tools/karteneditor/dist`. Dieser Ordner steht
nicht im Repository. Gebaut wird deshalb auf der VM, einmal am Anfang und
nach jedem `git pull`, der den Editor ändert. Dafür braucht die VM Node.js
(ab Version 22) mit `npm`.

Im Ordner des Spiels:

```bash
cd tools/karteneditor
```

```bash
npm ci
```

```bash
npm run build
```

`npm ci` lädt die Pakete in genau den Versionen, die in
`package-lock.json` stehen; `npm run build` baut. Der Server muss danach
nicht neu gestartet werden, die Seite neu laden genügt. Ist der Editor
nicht gebaut, sagt die Seite das und nennt diese drei Befehle.

**Woran du es erkennst:** `npm run build` endet mit `✓ built in …`, und es
gibt `tools/karteneditor/dist/index.html`.

## Der Ablauf

1. Im Browser `/karteneditor/` auf der Webseite des Spiels öffnen und
   anmelden.
2. Oben unter **Auf dem Server** die Datei wählen (etwa `baumbar`) und
   **Laden** drücken.
3. Zeichnen und Texte eingeben (siehe unten).
4. **Speichern.** Der Editor schreibt die Datei auf dem Server. Solange es
   Änderungen gibt, die noch nicht gespeichert sind, steht daneben
   „● ungespeichert“.
5. **Ins Spiel bringen** und, wenn es gut ist, ins Repository (siehe unten).

Der Server nimmt nur an, was das Spiel auch einlesen kann. Ein Übergang
ohne Ziel zum Beispiel wird nicht gespeichert; der Editor zeigt dann die
Begründung des Servers an, und die Datei bleibt, wie sie war.

**Die Datei auf dem Server ist die Quelle.** Der Editor merkt sich im
Browser nur, welche Datei zuletzt offen war, und lädt sie beim nächsten
Öffnen frisch vom Server, auch nach einem `git pull` auf der VM. Die
Adresse bleibt dabei, wie sie war (`/karteneditor/karte/2` zeigt wieder
die dritte Karte). Was nicht gespeichert ist, steht nur in der offenen
Seite: Wer sie schließt oder neu lädt, solange „● ungespeichert“
dasteht, bekommt die Rückfrage des Browsers, ob er die Seite wirklich
verlassen will.

**Wenn sich die Datei inzwischen geändert hat.** Beim Laden merkt sich
der Editor, welche Fassung der Datei er bekommen hat. Hat sie sich auf
dem Server seitdem geändert (durch `git pull` oder durch Speichern in
einem anderen Fenster), speichert der Server nicht einfach darüber,
sondern der Editor fragt „Die Datei hat sich auf dem Server geändert“,
mit drei Möglichkeiten:

- **Überschreiben** schreibt deinen Stand über die Datei; was sich dort
  geändert hat, geht verloren.
- **Als Datei holen** speichert nichts auf dem Server, sondern holt deinen
  Stand als Datei auf deinen Rechner. Danach kannst du mit **Laden** den
  Stand des Servers holen.
- **Abbrechen** speichert nichts.

Zwei Fassungen zusammenführen kann der Editor nicht; das geht nur mit
`git`.

**Eine neue Datei:** **Neu**, zeichnen, **Speichern**; der Editor fragt
nach dem Namen (Kleinbuchstaben, Ziffern, Unterstrich). Damit das Spiel
sie liest, braucht sie zusätzlich ein Kartenmodul wie
`world/nereid/baumbar.py`, das auf sie zeigt. Neue Karten innerhalb von
`baumbar.json` gehören dagegen von selbst dazu.

**Als Datei auf dem eigenen Rechner:** **Datei einlesen …** und **Als
Datei holen** lesen und schreiben eine JSON-Datei auf deinem Rechner, etwa
als Sicherung oder um eine Karte weiterzugeben. Eine eingelesene Datei ist
erst auf dem Server, wenn du sie dort speicherst.

## Ins Spiel bringen

**Mit dem Knopf:** **Ins Spiel bringen** in der Kopfzeile. Der Editor fragt
nach, speichert, falls noch etwas ungespeichert ist, und lässt dann den
Server dieselben Befehle ausführen wie unten von Hand: `evennia xyzgrid
add world.nereid.<datei>` und `evennia xyzgrid spawn`. Danach lädt der
Server neu; alle Spieler sehen die übliche Meldung über den Neustart. Der
Editor wartet, bis der Server wieder antwortet, und meldet „„baumbar“ ist
im Spiel.“ Das dauert einige Sekunden.

- Den Knopf drücken kann nur, wer die Berechtigung **Developer** hat, wie
  `reload` im Spiel. Bei anderen ist er grau; fährst du mit der Maus
  darüber, steht da, warum.
- Ins Spiel kommt die Datei, die oben als offen angezeigt wird, so wie sie
  auf dem Server liegt. Zu ihr muss es ein Kartenmodul gleichen Namens
  geben (zu `baumbar.json` also `world/nereid/baumbar.py`); sonst ist der
  Knopf grau.
- Scheitert ein Befehl, lädt der Server nicht neu. Der Editor sagt, welcher
  Befehl es war; unter **Ausgabe der Befehle** steht, was er ausgegeben
  hat. Das steht auch nach einem Erfolg dort, zum Nachlesen.
- Für das, was `spawn` löscht, gelten die Hinweise unten genauso.

**Von Hand**, im Ordner des Spiels auf der VM:

```bash
evennia xyzgrid add world.nereid.baumbar
```

```bash
evennia xyzgrid spawn
```

```bash
evennia reload
```

`spawn` fragt nach; mit Enter bestätigen. Hinkommen als Builder:
`tel (0,1,baumbar)`.

- Scheitert `evennia xyzgrid add` mit „'str' object does not support item
  assignment“, kann das XYZGrid seine gespeicherten Karten nicht mehr
  lesen, weil ein Kartenmodul eine Klasse nicht mehr hat, die dort
  vermerkt ist. Für die Baumbar ist das abgefangen; bei einem neuen
  Kartenmodul gehört dafür die Funktion `__getattr__` aus
  `world/nereid/baumbar.py` mit hinein.
- Räume, die du aus einer Karte gestrichen hast, löscht `spawn` samt
  allem, was darin liegt.
- Eine ganze Karte, die du aus der Datei gestrichen hast, musst du vorher
  aus dem Spiel nehmen: `evennia xyzgrid delete <name der karte>`. Sonst
  findet das XYZGrid beim nächsten Neuladen eine Karte in der Datenbank,
  die es in der Datei nicht mehr gibt.

## Ins Repository bringen

Im Ordner des Spiels auf der VM, wenn die Karte so bleiben soll:

```bash
git add world/nereid/karten
```

```bash
git commit -m "Karten der Baumbar"
```

```bash
git push
```

Das geht direkt auf `main`; für Karten und Texte, die du selbst schreibst,
ist das der einfachste Weg. Solange Änderungen auf der VM nicht committet
sind, meldet `git pull` dort einen Konflikt, wenn dieselbe Datei auch auf
GitHub geändert wurde; also erst committen, dann holen.

## Zeichnen

Oben wählst du die Karte (ein Reiter je Karte, **+ Karte** legt eine neue
an); jede Karte hat ihre eigene Adresse (`/karteneditor/karte/0`,
`/karte/1` …), die du als Lesezeichen ablegen kannst. Darunter wählst du
das Werkzeug. Dann klickst du ins Gitter. Norden ist oben;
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
| Vorlage: Übertragen | gibt dem Raum die gewählte Vorlage und leert seine eigenen Texte, siehe „Vorlagen“ |
| Revier: Malen | gibt dem Raum das gewählte Revier, mit „(kein Revier)“ nimmt es ihm weg, siehe „Reviere und Bestände“ |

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

## Rückgängig und Wiederholen

**↶ Rückgängig** nimmt den letzten Schritt zurück, **↷ Wiederholen** stellt
ihn wieder her. Mit der Tastatur: Strg+Z, und Strg+Umschalt+Z oder Strg+Y
(auf dem Mac mit der Befehlstaste).

- Ein Schritt ist ein Klick auf die Karte, ein Verschieben, eine neue oder
  gelöschte Karte, eine Einzelheit oder ein Wort.
- Getipptes in einem Feld zählt als ein Schritt, solange du ohne längere
  Pause (eine Sekunde) schreibst.
- Steht der Cursor in einem Textfeld, gehört Strg+Z dem Browser und nimmt
  wie gewohnt das Getippte in diesem Feld zurück. Die beiden Knöpfe wirken
  immer auf den Editor.
- Der Editor merkt sich die letzten 100 Schritte. Der Verlauf beginnt neu,
  wenn du eine Datei lädst oder die Seite neu lädst; Speichern ändert ihn
  nicht.

## Räume beschreiben

Einen Raum auswählen; rechts erscheinen seine Felder.

- **Vorlage:** von welcher Vorlage der Raum übernimmt, was er leer lässt;
  siehe „Vorlagen“.
- **Verhalten:** eine Raumklasse aus dem Code des Spiels, für Räume mit
  eigenen Befehlen oder Reaktionen (siehe „Räume mit eigenem Verhalten“).
  „(gewöhnlicher Raum)“ ist die Vorgabe.
- **Name:** die Überschrift des Raums im Spiel.
- **Beschreibung:** der Text bei `schau`. Eine Leerzeile trennt Absätze.
- **Einzelheiten:** was man mit `schau <wort>` ansehen kann, siehe unten.
- **Raummeldungen:** Sätze, eine je Zeile, von denen ab und zu einer im
  Raum erscheint, solange dort jemand spielt (etwa einer je Minute; der
  Raum wechselt sich dabei mit den Gegnern ab, die dort stehen). Leere
  Zeilen fallen beim Speichern weg.

Anführungszeichen, Umlaute und Zeilenumbrüche schreibst du, wie sie
erscheinen sollen.

## Räume mit eigenem Verhalten

Was ein Raum über die Felder des Editors hinaus können soll (ein Befehl
nur in diesem Raum, eine Reaktion, ein Rätsel), steht als Python-Klasse
im Ordner `world/nereid/raeume/`, eine Datei je Ort (etwa `baumbar.py`):
eine Unterklasse von `PlaceRoom`. Der Editor fragt den Server, welche
Klassen es in den Dateien dieses Ordners gibt, und bietet sie am Raum
unter **Verhalten** an, mit dem Namen der Klasse und der ersten Zeile
ihrer Beschreibung. Der Name einer Klasse darf nicht mit `_` beginnen
oder enden: Evennia macht aus jeder Klasse ein Datenbankmodell, und
Django lehnt solche Namen ab; der Server startet dann nicht.

- Eine neue Datei im Ordner findet der Editor von selbst.
- Lässt sich eine Datei nicht laden, etwa wegen eines Tippfehlers im Code,
  steht unter der Auswahl rot, welche und warum. Die Klassen der anderen
  Dateien stehen trotzdem zur Wahl, und die Karte lässt sich speichern.
- Nach „Ins Spiel bringen“ hat der Raum sofort seine neue Klasse; wählst
  du wieder „(gewöhnlicher Raum)“, bekommt er die gewöhnliche zurück.
  Attribute, Dinge und Koordinaten bleiben dabei.
- Eine Klasse, die es auf dem Server nicht (mehr) gibt, melden die
  Hinweise.
- Ein weiterer Ordner mit Raumklassen kommt in `BEHAVIOR_PACKAGES` in
  `world/karten.py`.

## Einzelheiten

Die Einzelheiten eines Raums stehen als Liste unter der Beschreibung: je
Einzelheit eine Zeile mit ihren Wörtern und dem Anfang ihres Textes. Ein
Klick auf eine Zeile klappt sie zum Bearbeiten auf; immer nur eine ist
offen.

- **+ Einzelheit** legt eine neue an und klappt sie auf.
- **Wörter:** Ein Wort tippen und mit Enter oder Komma abschließen; es
  steht dann als Marke da. Das `×` an einer Marke entfernt das Wort, die
  Rücktaste im leeren Feld das letzte. Mehrere Wörter für dasselbe Ding
  (`fass`, `fässer`) zeigen denselben Text. Wörter werden kleingeschrieben,
  und jedes gibt es in einem Raum nur einmal.
- **Markiertes Wort als Einzelheit:** In der Beschreibung ein Wort
  markieren, dann den Knopf drücken. Es entsteht eine Einzelheit mit
  diesem Wort.
- **Zeichen am Ende einer Zeile:** Ein roter Punkt heißt, dass etwas fehlt
  (Wort oder Text). Ein gelber Kreis heißt, dass keines der Wörter in der
  Beschreibung des Raums vorkommt; so eine Einzelheit findet ein Spieler
  kaum. Fährst du mit der Maus darüber, steht da, was gemeint ist.

## Vorlagen

Viele Räume sind sich gleich: eine Straße, ein Kellerraum, ein Stück
Höhle. Dafür gibt es Vorlagen. Eine Vorlage hat dieselben Felder wie ein
Raum (Name, Beschreibung, Einzelheiten, Raummeldungen) und einen eigenen Namen, etwa
„Kellerraum“. Sie gilt für alle Karten der Datei.

**Was ein Raum von seiner Vorlage übernimmt:**

- **Name, Beschreibung und Raummeldungen,** wenn sie im Raum leer sind.
  Der Text der Vorlage steht dann grau im leeren Feld. Schreibst du etwas
  hinein, gilt im Spiel dein Text (bei den Raummeldungen: nur deine, keine
  der Vorlage dazu).
- **Die Einzelheiten der Vorlage,** außer denen, deren Wort der Raum
  selbst belegt. Unter den eigenen Einzelheiten des Raums stehen sie als
  „Aus der Vorlage“. **Hier anpassen** übernimmt eine davon als eigene in
  den Raum; dort fasst du sie anders, und für diesen Raum gilt dann seine.

Änderst du die Vorlage, ändern sich alle Räume mit ihr. Im Spiel kommt
das mit **Ins Spiel bringen** an.

**Eine Vorlage anlegen:**

- **Als Vorlage übernehmen** am Raum: Name, Beschreibung und Einzelheiten
  des Raums wandern in eine neue Vorlage, der Raum übernimmt sie dann von
  dort. So machst du aus einem fertigen Raum die Vorlage für die übrigen.
- **+ Vorlage** in der Liste der Vorlagen legt eine leere an.

**Eine Vorlage auf Räume übertragen,** wie „Format übertragen“ in einer
Textverarbeitung: In der Liste der Vorlagen **Übertragen** drücken (oder
in der Werkzeugleiste unter „Vorlage“ eine wählen), dann die Räume
nacheinander anklicken. **Dabei werden die eigenen Texte der Räume
geleert;** sie übernehmen danach alles von der Vorlage. Rückgängig holt
sie zurück. Soll ein Raum eigene Texte behalten, wähle die Vorlage
stattdessen im Raum unter **Vorlage**; dort bleibt alles stehen.

**Bearbeiten, umbenennen, löschen:** Einen Namen in der Liste anklicken
(oder am Raum **Bearbeiten**); rechts erscheinen ihre Felder. Ein neuer
Name gilt, wenn du das Feld verlässt oder Enter drückst; die Räume ziehen
mit. Gelöscht wird nach Rückfrage; die Räume behalten dann nur, was sie
selbst haben.

Im Gitter zeigt ein Raum mit Vorlage den ersten Buchstaben ihres Namens;
fährst du mit der Maus darüber, steht ihr ganzer Name da.

## Reviere und Bestände

Hier legst du fest, welche Gegner wo leben und wie schnell sie
nachwachsen. Im Spiel kümmert sich ein Verwalter darum
(`world/bestaende.py`); ins Spiel kommt alles mit **Ins Spiel bringen**.

**Reviere malen.** Ein Revier ist eine Gruppe von Räumen, in der Gegner
eines Bestands leben, etwa „keller“. In der Werkzeugleiste unter
„Revier“:

1. Ein Revier wählen, oder **+ Neues Revier …** und einen Namen eingeben
   (Kleinbuchstaben, Ziffern, `_`).
2. Die Räume anklicken, die dazugehören. Sie bekommen die Farbe des
   Reviers; unter dem Gitter steht die Legende mit der Zahl der Räume.
   Ein Klick auf einen Eintrag der Legende wählt das Revier zum Malen.
3. Mit **(kein Revier)** nimmst du Räumen ihr Revier wieder weg.

Ein Revier darf über mehrere Karten gehen. Am einzelnen Raum lässt es
sich auch unter „Revier, feste Gegner und Dinge“ wählen.

**Umbenennen und löschen:** der Knopf **…** an einem Eintrag der Legende.
Das Fenster nennt, wie viele Räume und Bestände dazugehören.
**Umbenennen** zieht alle Räume und Bestände mit. **Löschen** nimmt das
Revier allen Räumen auf allen Karten und streicht seine Bestände;
Rückgängig holt alles zurück. Im Spiel bleiben Gegner, die dort schon
leben, stehen; sie wachsen nur nicht mehr nach. Ein Revier verschwindet
auch von selbst, sobald kein Raum und kein Bestand es mehr benutzt.

**Bestände.** Rechts in der Liste „Bestände“ legt **+ Bestand** einen an;
ein Klick auf eine Zeile klappt sie auf. Ein Bestand kann Gegner oder
Vorkommen nachwachsen lassen (Holz, Erz, Kräuter …, siehe
`docs/rohstoffe.md`); ein gesammeltes Vorkommen zählt wie ein getöteter
Gegner:

- **Revier:** wo die Gegner leben oder die Vorkommen wachsen.
- **Gegner oder Vorkommen:** aus der Liste des Servers (Ratte,
  Riesenratte, Fledermaus …, Kräutervorkommen …).
- **Sollzahl:** wie viele im Revier leben sollen.
- **Wartezeit (Sekunden):** wie lange es dauert, bis ein getöteter ersetzt
  ist; daneben steht sie in Minuten. Ersatz kommt nur in einen Raum des
  Reviers, in dem gerade kein Spieler steht.

Beim ersten Mal „Ins Spiel bringen“ entstehen alle Gegner eines Bestands
auf einmal, verteilt auf die Räume des Reviers.

**Feste Gegner.** Am Raum unter „Revier, feste Gegner und Dinge“: **+ Fester
Gegner**, Gegnerart und Wartezeit. Ein fester Gegner steht immer in genau
diesem Raum und kommt nach der Wartezeit zurück, auch wenn dort jemand
steht, etwa die Spinne in ihrer Höhle. Fährst du im Gitter mit der Maus
über den Raum, stehen die festen Gegner im Hinweis.

**Feste Dinge.** Am Raum unter „Revier, feste Gegner und Dinge“: **+ Festes
Ding** und das Ding aus der Liste des Servers (Dinge und Ausrüstung, mit
dem Namen des Prototyps dahinter, weil mehrere gleich heißen können). Das
Ding liegt nach „Ins Spiel bringen“ im Raum. Nimmt es jemand mit, behält
er es; beim nächsten Reset des Reviers liegt ein neues da. Liegt eines
dieses Prototyps noch im Raum, entsteht keines dazu; zweimal derselbe
Prototyp heißt zwei Stück. Ein Raum ohne Revier wird nie zurückgesetzt;
die Hinweise melden das.

**Reset.** Jedes Revier wird in festen Abständen zurückgesetzt, auch wenn
dort gerade Spieler stehen (`world/reset.py`). Wie oft, stellst du je
Karte ein: oben neben dem Namen der Karte unter **Reset (Sekunden)**;
daneben steht die Zeit lesbar. Leer heißt die Vorgabe des Spiels (30
Minuten, `INTERVAL` in `world/reset.py`), 0 heißt nie. Geht ein Revier
über mehrere Karten, gilt die kürzeste Zeit, die nicht 0 ist. Eine
kürzere Zeit gilt nach „Ins Spiel bringen“ sofort, eine längere ab dem
nächsten Reset. Dabei geht
jede Tür in einem Raum des Reviers auf beiden Seiten in ihren
Anfangszustand zurück (geschlossen, abgeschlossen wie in der Karte); wer
daneben steht, liest „Die Tür schließt sich.“ und „Im Schloss dreht sich
ein Schlüssel.“. Gegner und Dinge setzt der Reset nicht zurück; Gegner
wachsen nach ihren Beständen nach. Ein Revier, das neu gemalt wurde, ist
erst nach einer vollen Runde dran. Eine Tür setzt der Reset nur zurück,
wenn ihr Raum zu einem Revier gehört.

Die Hinweise unter dem Gitter melden einen Bestand ohne Raum in seinem
Revier, eine fehlende oder unbekannte Gegnerart und eine Sollzahl oder
Wartezeit, die keine ganze Zahl ab 0 ist.

## Türen und Durchgänge

Ein Weg kann eine **Tür** oder ein **Durchgang** sein. Mit dem Werkzeug
**Auswählen** den Weg anklicken; rechts unter „Zusatz“ wählen.

**Tür:** Beide Ausgänge an den Enden des Wegs werden diese Tür.

- **Wort und Artikel:** wie die Tür heißt, etwa „Luke“ (die), „Gitter“
  (das), „Riegel“ (der); ohne Angabe „Tür“. Im Spiel: `öffne luke`,
  `schließe luke`; statt des Worts geht auch die Richtung (`öffne
  runter`). Bei den Ausgängen steht „Unten (geschlossene Luke)“ oder
  „Unten (Luke)“.
- **Am Anfang geschlossen:** die Vorgabe. Durch eine geschlossene Tür
  kommt niemand, auch kein Gegner und kein Superuser.
- **Schlüssel:** eine Kennung, etwa `kellertuer`. Wer einen Schlüssel mit
  dieser Kennung bei sich trägt, kann die Tür mit `schließe tür ab` und
  `schließe tür auf` ab- und aufschließen; eine abgeschlossene Tür lässt
  sich nicht öffnen. Ohne Kennung hat die Tür kein Schloss.
- **Am Anfang abgeschlossen:** nur bei einer geschlossenen Tür.
- **Beschreibung:** was man bei `schau tür` (oder `schau luke` …) liest;
  dahinter steht der Zustand, etwa „Die Tür ist abgeschlossen.“ Eine
  Einzelheit „tür“ im Raum käme nie zum Zug, weil `schau` zuerst die Tür
  selbst findet; andere Wörter rund um die Tür („schloss“, „klinke“)
  legst du als Einzelheiten im Raum an.
- Der **Schlüssel selbst** ist ein Ding in `world/prototypes.py`, gebaut mit
  `_schluessel("kellertuer", key=…, desc=…)`; `KELLERSCHLUESSEL` steht dort
  schon als Platzhalter. Ein Builder erzeugt ihn mit `spawn
  KELLERSCHLUESSEL`. Ein Schlüssel ist **nur einmal benutzbar**: Nach
  einmal Ab- oder Aufschließen ist er weg („Der Schlüssel ist
  verbraucht.“). Einer, der ewig hält, bekommt `single_use=False`; trägt
  jemand beide Sorten, wird zuerst der dauerhafte benutzt. Die
  Riesenspinne hinterlässt den `KELLERSCHLUESSEL` immer in ihrer Leiche
  (`loot` in `typeclasses/mobs.py`); er passt an jede Tür mit der
  Kennung `kellertuer`.
- Ein erneutes „Ins Spiel bringen“ ändert den Zustand einer Tür nicht, die
  schon im Spiel ist (offen, zu, abgeschlossen); Wort und Schlüssel
  schon.

**Durchgang:** ein Weg, durch den man nur mit einer eigenen Eingabe
kommt, etwa `klettere loch runter` oder `zwänge durch spalt`.

- **Eingaben:** eine je Zeile, so viele du willst. Groß- und
  Kleinschreibung und doppelte Leerzeichen spielen keine Rolle; sonst muss
  die Eingabe genau so getippt werden. Das Verb ist frei, es darf auch
  eines sein, das schon ein Befehl ist (`klettere`).
- Ein Durchgang steht **nicht unter „Ausgänge“**, keine Richtung führt
  hindurch, und `schau` findet ihn über kein Wort (auch nicht als
  Superuser). Von ihm erfahren Spieler nur aus der Beschreibung des Raums,
  etwa über eine Einzelheit „loch“.
- **Gegner dürfen hindurch:** ohne Haken nicht.
- **Texte:** was du liest, wenn du hindurchgehst; was die anderen im Raum
  lesen (`{Wer}` steht für den, der geht); was man im neuen Raum bei
  deiner Ankunft liest. Ohne Texte ist es eine gewöhnliche Bewegung mit
  den üblichen Meldungen.

**Gegenseite:** Führt der Weg über einen Übergang auf eine andere Karte,
wie zwischen Baumbar und Keller, gilt der Zusatz nur für den Ausgang auf
dieser Karte. Die Gegenseite bekommt ihren eigenen: die Tür also am `d`
unter der Baumbar und am `u` über dem Kellerraum (mit demselben
Schlüssel); den Durchgang nach unten am `d` im Keller mit „klettere loch
runter“, den nach oben am `u` in den Gängen mit „klettere loch hoch“.

Im Gitter ist ein Weg mit Tür hell hinterlegt, ein Durchgang rund
umrandet; fährst du mit der Maus darüber, steht „Tür“ oder „Durchgang“
da. Auf einer Kreuzung (`x`, `+`) geht kein Zusatz.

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
Beschreibung (auch nicht aus seiner Vorlage), ein Raum ohne Weg, ein
Übergang ohne Ziel oder ohne Rückweg, ein doppeltes Wort bei den
Einzelheiten, eine Vorlage ohne Namen oder mit doppeltem Namen, und was an
Beständen und festen Gegnern nicht stimmt. Steht dort „Keine.“, ist die
Karte in sich stimmig.

Zu sehen sind die Hinweise der **gezeigten Karte**, dazu die zur ganzen
Datei (Bestände, Vorlagen). Darunter steht, wie viele es auf anderen
Karten noch gibt. **Alle** zeigt die Hinweise aller Karten; **Diese
Karte** schaltet zurück.

## Was der Editor nicht kann

- Die Karte ins Repository bringen; das sind die Befehle oben, von Hand.
- Eine ganze Karte aus dem Spiel nehmen, die du aus der Datei gestrichen
  hast (`evennia xyzgrid delete`, siehe „Ins Spiel bringen“).
- Ein Kartenmodul für eine neue Datei anlegen.
- Eintragen, was in einem Raum wächst; die Vorkommen kommen später.
- Zeigen, wie viele Gegner gerade im Spiel leben.
- Karten mit mehr als 20 mal 20 Räumen.
- Die Karten von Furtheim und dem Wachturm (`world/nereid/places.py`) und
  die Wildnis; dort kommen Dinge vor, die er noch nicht kennt.

## Das JSON-Format

Für den Fall, dass du die Datei von Hand ansiehst:

```json
{
  "format": "murias-karten",
  "version": 8,
  "templates": [
    {"name": "Kellerraum", "key": "…", "desc": "…",
     "details": [{"words": ["regal"], "text": "…"}]}
  ],
  "maps": [
    {
      "zcoord": "baumbar_keller",
      "reset": 1800,
      "rooms": [
        {"x": 0, "y": 1, "key": "", "desc": "",
         "details": [{"words": ["fass"], "text": "…"}],
         "template": "Kellerraum"}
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

`template` steht nur bei Räumen mit Vorlage. Ein Weg mit Zusatz trägt
`"feature": "door"` (wahlweise `noun`, `gender`, `closed`, `key`,
`locked`, `desc`) oder `"feature": "passage"` (`commands`, wahlweise `mobs`,
`text_self`, `text_others`, `text_arrive`). Dateien der Version 1 haben keine
Vorlagen, Dateien der Version 2 keine Bestände, Dateien der Version 3
keine Zusätze an Wegen, Dateien der Version 4 keine Reset-Zeit (`reset`
an der Karte, in Sekunden, steht nur da, wenn sie eingetragen ist),
Dateien der Version 5 keine festen Dinge (`"items": [{"prototype":
"KELLERSCHLUESSEL"}]` am Raum), Dateien der Version 6 kein Verhalten
(`"typeclass": "world.nereid.raeume.baumbar.Bretterraum"` am Raum),
Dateien der Version 7 keine Raummeldungen (`"messages": ["…"]` an Raum
und Vorlage); der Editor und das Spiel lesen sie weiter, und beim
nächsten Speichern werden sie zu Version 8.

**Bestände** (Version 3) stehen so in der Datei:

```json
{
  "stocks": [
    {"territory": "keller", "prototype": "RATTE", "count": 2, "delay": 300}
  ],
  "maps": [
    {
      "zcoord": "baumbar_keller",
      "rooms": [
        {"x": 0, "y": 1, "…": "…", "territory": "keller"},
        {"x": 2, "y": 0, "…": "…",
         "fixed": [{"prototype": "RIESENSPINNE", "delay": 1800}]}
      ]
    }
  ]
}
```

- Ein **Bestand** (`stocks`): Im Revier `territory` sollen `count` Gegner
  aus dem Prototyp `prototype` leben (die Namen aus `world/prototypes.py`,
  etwa `RATTE`, `RIESENRATTE`, `FLEDERMAUS`). Ein getöteter ist nach
  `delay` Sekunden ersetzt, in einem Raum des Reviers, in dem gerade kein
  Spieler steht.
- Ein **Revier** sind alle Räume mit demselben `territory`
  (Kleinbuchstaben, Ziffern, `_`); es darf über mehrere Karten gehen. Im
  Spiel trägt jeder Raum sein Revier als Marke in der Gruppe `revier`;
  ein Builder sieht sie mit `@tag <raum>`. Der Name eines Reviers gilt im
  ganzen Spiel: Zwei Dateien mit einem Revier „keller“ teilen es sich.
- Ein **fester Gegner** (`fixed`) steht in genau diesem Raum und kommt nach
  `delay` Sekunden zurück, auch wenn dort jemand steht.

Im Spiel kümmert sich darum ein Verwalter (`world/bestaende.py`). Ins Spiel
kommen neue Regeln wie alles andere: mit **Ins Spiel bringen**. Beim
ersten Mal entstehen alle Gegner eines Bestands auf einmal.
