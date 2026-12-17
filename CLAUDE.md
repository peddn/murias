# CLAUDE.md – Arbeitsregeln für dieses Repository

*murias* ist ein deutschsprachiges MUD auf Basis von Evennia. Überblick über
den Aufbau: `README.md`. Einrichtung zum Entwickeln:
`docs/entwicklungsumgebung.md`.

## Grundsätze

- **Was Evennia kann, macht Evennia.** Erst prüfen, ob ein Ziel mit
  Einstellungen, Evennias Übersetzung (`LANGUAGE_CODE`), einem vorhandenen
  Hook oder einem Contrib erreichbar ist. Eigener Code nur für das, was
  Evennia nicht leistet.
- **Das Regelwerk (OpenQuest-SRD) ist Unterbau, nicht Vorschrift.** Für
  Welt und Balancing dient es nur als Anregung (Entscheidung des
  Besitzers, 08.12.2026).
- **Deutsche Grammatik kommt aus dem Contrib `german`** im Evennia-Fork
  (`peddn/evennia`, `evennia/contrib/base_systems/german/`). Was allgemein für
  deutsche Spiele gilt, gehört dorthin, nicht nach *murias*.
- **Befehle folgen Evennias Schema:** Befehlswort, dann Argumente.
  Nachgestellte Wörter (wie das „bei“ in „tritt der Gilde bei“) möglichst
  vermeiden; wo sie der Sprachlichkeit dienen, also ein Befehl ohne sie
  kein natürliches Deutsch wäre, sind sie in Ordnung (Entscheidung des
  Besitzers, 12.12.2026). So gebaut sind bisher `rüste <ding> aus`,
  `schließe <tür> ab` und `schließe <tür> auf` sowie die frei gewählten
  Eingaben der Durchgänge, etwa `klettere loch runter`. `schau` bleibt
  ohne Sonderbehandlung für „schau den Dolch an“; der Spieler lässt das
  „an“ weg (06.12.2026).
- **Inhalte schreibt der Besitzer.** Beschreibungen von Räumen, Gegnern,
  Dingen und Völkern, Raummeldungen, Geschichte und jede Art von
  Gestaltung (auch ASCII-Art) stammen von ihm, nicht von Claude. Wo ein
  Gerüst oder eine Vorlage Text braucht, kommt eine sehr einfache,
  sachliche, aber passende Beschreibung hinein, etwa „Ein Stück Holz.
  Rohstoff: Holz.“ oder „Hier wachsen Kräuter: …“; der Besitzer
  überschreibt sie später (Entscheidung des Besitzers, 12.12.2026; vorher
  nichtssagende Platzhalter wie „(Beschreibung fehlt.)“). Nichts
  ausschmücken, keine Geschichte, keine Stimmung, nichts über die Welt
  dazuerfinden. Ausgenommen sind Meldungen der Spielmechanik („Du triffst
  …“, Fehlermeldungen, Hilfetexte der Befehle) (Entscheidung des
  Besitzers, 08.12.2026).
- **Tests zuerst.** Reine Funktionen ohne Datenbank vor Tests mit Datenbank.
- Etwas als geprüft bezeichnen nur, wenn es wirklich gelaufen ist; sonst
  dazuschreiben, dass es ungeprüft ist.

## Code gemeinsam durchgehen

> **Ruht seit dem 07.12.2026** (Entscheidung des Besitzers): Bis er es
> ausdrücklich wieder sagt, keinen Code mit ihm durchgehen und es auch nicht
> anbieten. Die Regeln darunter bleiben stehen und gelten wieder, sobald er
> es sagt; dann diesen Vermerk entfernen.

Der Besitzer will den Code nachvollziehen, nicht nur bekommen. An geeigneten
Stellen den erstellten Code **am Quelltext** detailliert mit ihm durchgehen:
erklären, besprechen, Fragen beantworten.

- Geeignete Stellen: nach einem abgeschlossenen Baustein (neues Modul, neuer
  Befehl, größerer Umbau), vor einem Pull Request, und immer wenn er danach
  fragt.
- Von selbst anbieten, statt darauf zu warten – aber nicht nach jeder kleinen
  Änderung.
- Am echten Code entlang, in der Reihenfolge, in der er abläuft: Datei und
  Stelle nennen, was sie tut, warum sie so gebaut ist, welche Evennia-Mechanik
  dahintersteckt. Auch Schwachstellen und offene Fragen ansprechen.
- Ergibt das Gespräch Änderungen, erst besprechen, dann umbauen.
- Das gilt genauso für die Arbeit am **Evennia-Fork** (`peddn/evennia`), vor
  allem am Contrib `german`. Die Regel steht hier und nicht im Fork, weil
  dessen Regeldateien (`AGENTS.md`, `CLAUDE.md`) vom Evennia-Projekt stammen
  und ein Eintrag dort in jeden Pull Request an Evennia mitwandern würde.

## Der Evennia-Fork (`peddn/evennia`)

- **`main` ist eine Kopie des Originals** (`evennia/evennia`) und bleibt es.
  Nichts nach `main` mergen, auch nicht per Pull Request (Entscheidung des
  Besitzers, 07.12.2026).
- **Gearbeitet wird auf `feature/german`.** Dort liegen das Contrib `german`,
  die Ergänzung der deutschen Übersetzung und die Korrektur an `wilderness`
  zusammen; diesen Branch benutzt die VM. Eine neue Sitzung startet auf
  `main` und muss zuerst auf `feature/german` wechseln; Änderungen kommen
  per Pull Request dorthin.
- **Beiträge an Evennia** entstehen auf eigenen Branches, die auf `main`
  aufsetzen, je Thema einer, mit englischen Texten. Stand und Plan:
  `docs/offene-punkte.md`, Abschnitt 4.

## Sprache

- Antworten, Doku, Commit-Nachrichten und Texte im Spiel auf Deutsch.
- Der Besitzer hat Grundkenntnisse: Fachbegriffe beim ersten Auftreten kurz
  erklären.

## Git

- Nie direkt auf `main` committen. Änderungen kommen über einen Branch und
  einen Pull Request; der Besitzer merged selbst.
- Pull Requests **nie beobachten** (kein Abonnieren von Kommentaren oder
  Prüfläufen) und das auch nicht anbieten. Der Besitzer meldet sich selbst.
- Keine Geheimnisse ins Repository: `server/conf/secret_settings.py`,
  Passwörter, private Schlüssel.
- Wenn der Besitzer selbst etwas committen soll (eigener Code, Karten auf
  der VM), ihm **jedes Mal** die Befehle zeigen: `git status`, `git add`
  mit den einzelnen Dateien, `git commit -m "…"`, `git push`
  (Entscheidung des Besitzers, 11.12.2026).

## Doku

- `docs/entwicklungsumgebung.md` wird aktuell gehalten: Ändert sich ein
  Branch, ein Befehl, eine Einstellung oder die Zahl der Tests, dort
  nachziehen.
- `docs/offene-punkte.md` ist die Merkliste für Schwachstellen und
  Aufgeschobenes, auch für das Contrib im Fork. Neue Funde dort eintragen,
  Erledigtes streichen, Entscheidungen des Besitzers unter „Entschieden“.
- `docs/wildlands.md` beschreibt das Wildlands-System und wächst mit dem
  gemeinsamen Durchgehen; Plan und Stand stehen dort am Anfang. Nach jedem
  besprochenen Teil den Abschnitt schreiben und den Stand nachziehen.
- `docs/karteneditor.md` beschreibt den Karteneditor
  (`tools/karteneditor`, Vue; Tests dort mit `npm test`). Die Karten
  stehen als JSON-Dateien unter `world/nereid/karten/`; das Spiel liest
  sie über `world/karten.py`. Der Besitzer bearbeitet sie im Editor auf
  der VM und committet von dort; vor Änderungen an einer Kartendatei den
  Stand von `main` holen.
- `docs/rohstoffe.md` hält Gilden, Rohstoffe und die Lieferungen
  zwischen den Gilden fest. Entscheidet der Besitzer etwas dazu, dort
  nachziehen.
- `docs/wirtschaft.md` beschreibt, wie der Handel heute läuft (einfach,
  feste Preise), und hält darunter das zurückgestellte Konzept für
  Weltkasse, Weltlager, Händler, Preise und Steuer fest. Das Konzept
  nicht bauen, bis der Besitzer es wieder aufnimmt; entscheidet er etwas
  dazu, dort nachziehen.
- `docs/welt.md` hält Welt und Hintergrundgeschichte fest: Orte, Figuren,
  Erzählung, so wie der Besitzer sie vorgibt. Was er dazu sagt, dort
  notieren; nichts dazuerfinden, Offenes als offen kennzeichnen.
- `docs/upstream/` enthält englische Notizen für Beiträge an Evennia; nur
  dort ist die Doku nicht deutsch.
- Die Entwicklung von *murias* und des Contribs wird **hier** beschrieben,
  nicht im Heimnetz-Repository (`peddn/heimnetz`). Dort steht nur, was auf
  der VM `gaming` installiert ist und läuft.
