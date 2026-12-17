# Wirtschaft

> **Zurückgestellt** (Entscheidung des Besitzers, 17.12.2026): Dieses
> Konzept ist für eine spätere Umsetzung archiviert. Nichts davon bauen,
> bis er es ausdrücklich wieder aufnimmt. Bis dahin gilt die einfache
> Fassung im nächsten Abschnitt.

## Was heute gilt: die einfache Fassung

Gebaut am 17.12.2026 nach dem KISS-Prinzip, geprüft durch die Tests
(`world/test_handel.py`), nicht am laufenden Server.

- **Feste Preise** für Verkauf und Ankauf, je Händler in seiner Klasse
  (`wares`, `buys`; Anleitung in `world/handel.py`).
- **Kein Kreislauf:** Geld entsteht neu (Beute der Rattensoldaten,
  Ankauf) und verschwindet nicht aus der Welt, wenn man kauft; es sammelt
  sich beim Händler. Was ein Händler kauft, verschwindet. Es gibt keine
  Weltkasse, kein Weltlager, keine Regale und keine Steuer.
- **Ankauf im Gespräch:** `sag zu händler ankauf` nennt, was er kauft;
  `gib händler fell` verkauft. Gekauft wird nach dem Rohstoff eines Dings,
  also auch der Rest eines zerlegten Stücks. Erstklassiges bringt das
  Anderthalbfache, Minderwertiges die Hälfte.
- **Der Händler** (`HAENDLER`, `world/nereid/npcs/baumbar.py`) verkauft
  einfaches Werkzeug und kauft Rohstoffe. **Der Wirt** stellt weiter nach
  der Zahlung her und führt **Brot** als Grundversorgung.
- Bekannte Schwäche, bewusst hingenommen: Wer viel verkauft, wird
  ungebremst reich. Die Zahlen, die sich beim Spielen zeigen, braucht das
  Konzept unten später.

## Das zurückgestellte Konzept

Besprochen am 16. und 17.12.2026. Gebaut ist davon nichts außer dem Geld
als Ding (`typeclasses/money.py`).

Markierungen: **(entschieden)** vom Besitzer festgelegt, **(Vorschlag)**
von Claude, wartet auf seine Entscheidung, **(offen)** noch ohne Idee.
Zahlen sind Vorlagen und Überschläge, keine Messungen.

## Grundsatz: geschlossener Kreislauf

**Die Geldmenge ist stabil** (entschieden). Es gibt eine feste Menge
Lapis. Alle NPCs teilen sich eine **Weltkasse**:

- Was Spieler bei NPCs ausgeben, fließt hinein.
- Was Trader für Ware zahlen, kommt heraus.
- Auch das Geld in der Beute der Gegner kommt heraus (Vorschlag).

Spielergeld und Weltkasse zusammen bleiben immer gleich. Ist die
Weltkasse leer, zahlen Trader nichts und Gegner tragen kein Geld, bis
Spieler wieder etwas ausgeben. Neues Geld gibt es nur mit Absicht, etwa
als Startbetrag je neuer Figur (Vorschlag).

Ein NPC kann so kein Geld erschaffen, gleich wie er Preise setzt. Preise
lenken nur und bestimmen, wie schnell Geld zurückfließt.

**Herrenloses Geld** (am Boden, in Leichen) fällt nach einer Frist an die
Weltkasse zurück (entschieden; die Frist ist offen).

## Händler: zwei Typen

Besprochen am 16.12.2026; die Typen hat der Besitzer vorgegeben.

| Typ | kauft von Spielern | verkauft | Lager |
|---|---|---|---|
| **Crafter** (der Wirt) | nichts | was er herstellt | eigenes Regal je Produkt |
| **Trader** | fertige Produkte und Rohstoffe | dieselben Produkte und Rohstoffe | eigenes Regal für Produkte, das Weltlager für Rohstoffe |

**Crafter** (entschieden):

- Er hat je Produkt ein Regal mit Höchstzahl und **füllt es immer, wenn
  möglich**: Ist Platz und liegen die Rohstoffe im Weltlager, stellt er
  eines her und verbraucht sie, in einem Takt, bis das Regal voll oder
  das Weltlager leer ist. Verkauft wird aus dem Regal; ist es leer, gibt
  es nichts. (Das ersetzt das Herstellen nach der Zahlung, das heute
  gebaut ist; die Schritte sieht man dann, wenn er von sich aus
  herstellt.)
- Er zahlt für die Rohstoffe nichts (alle NPCs teilen die Weltkasse), er
  verbraucht sie nur.
- Brauchen mehrere Produkte denselben Rohstoff, stellt er reihum her
  (Vorschlag).
- NPCs stellen nichts her, was Spieler nicht auch lernen können, und
  immer in normaler Güte. Selbst herstellen ist deshalb günstiger; der
  NPC verkauft Bequemlichkeit und Zugang zu Waren fremder Gilden.

**Trader** (entschieden):

- Er kauft **Produkte** von Spielern und verkauft genau diese; im Regal
  liegen die echten Dinge, mit ihrer Güte. So kommt Spielerware, auch
  erstklassige, an andere Spieler, ohne dass beide zugleich da sind.
- Er handelt auch mit **Rohstoffen**, in beide Richtungen, über das
  Weltlager. Einen eigenen Typ „Ankäufer“ gibt es damit nicht mehr.
- Was er annimmt, steht in einer Liste je Trader; alles andere gibt er
  zurück.
- **Ist sein Regal voll, zerlegt er das Produkt:** Eine Einheit seines
  Rohstoffs landet im Weltlager (dieselbe Regel wie `zerlege`), und er
  zahlt nur den Rohstoffwert. Was keinen Rohstoff hat (Speisen, Tränke),
  lehnt er dann ab.
- **Beute** der Gegner darf verkauft werden. Ob sie immer zerlegt wird
  und ob Gegner für ihre Ausrüstung Rohstoffe verbrauchen: siehe „Noch
  festzulegen“.

**Brot** ist das einzige Produkt, das einfach entsteht: ohne Rohstoffe,
immer zu kaufen, fester Preis (entschieden). Es ist die Grundversorgung.

## Das Weltlager

Ein Lager für alle NPCs (entschieden). Trader legen hinein, was Spieler
an Rohstoffen verkaufen und was beim Zerlegen anfällt; Crafter
verbrauchen daraus. Je Rohstoff zwei Zahlen: **Grundpreis** und
**Sollbestand**.

Das Weltlager wächst nicht von selbst (Vorschlag; es füllt sich nur
durch Spieler). Die Vorkommen und Gegner in der Welt wachsen nach wie
bisher. Offen ist, wie es am Anfang gefüllt ist, siehe „Noch
festzulegen“.

## Preise

**Ankauf von Rohstoffen nach Bestand** (entschieden): Der Trader zahlt zwischen dem
Doppelten (Weltlager leer) und der Hälfte (überfüllt) des Grundpreises;
beim doppelten Soll nimmt er nichts mehr. Beispiel Leder, Grundpreis 10,
Soll 20:

| Bestand im Weltlager | Trader zahlt |
|---|---|
| 0 | 20 |
| 10 | 15 |
| 20 | 10 |
| 30 und mehr | 5 |
| 40 | nimmt nichts mehr |

- **Güte** (entschieden): Erstklassiges bringt das Anderthalbfache,
  Minderwertiges die Hälfte. Im Weltlager zählt jedes Stück als eine
  Einheit.
- **Reste aus `zerlege`** nimmt ein Trader als ihren Rohstoff an
  (entschieden): ein zerbrochenes Schwert als Eisen.
- Die Weltkasse begrenzt mit: Ist sie leer, zahlt niemand.

**Verkauf gemischt** (entschieden):

- **Grundversorgung fest:** Brot verbraucht nichts aus dem Weltlager und
  kostet immer dasselbe. Das ist das Netz für Anfänger.
- **Alles aus Rohstoffen abgeleitet:** Preis = aktueller Wert der
  Rohstoffe mal Aufschlag, mit **gedämpfter Schwankung**: Der
  Verkaufspreis macht nur die halbe Bewegung des Rohstoffwerts mit.
  Beispiel Eintopf aus 2 Gemüse (Grundpreis 15), Aufschlag 3: 90 am
  Soll, etwa 67 bei überfülltem und 135 bei leerem Weltlager.

**Produkte beim Trader** (Vorschlag): Der Wert eines Produkts ist der
abgeleitete Preis (Rohstoffwert mal Aufschlag). Der Trader verkauft zu
diesem Wert, mit der Güte verrechnet, und kauft für einen Teil davon, je
nach Füllung seines Regals: drei Viertel bei leerem, ein Viertel bei
fast vollem. Der Ankaufspreis muss über dem Wert der verbrauchten
Rohstoffe liegen, sonst lohnt Herstellen für den Verkauf nicht. Beispiel
Lederwams aus drei Leder zu je 10, Aufschlag 3: Wert 90, Ankauf 45 bei
halb vollem Regal, gegenüber 30 für die rohen Leder.

**Rohstoffe aus dem Weltlager an Spieler** (entschieden): Ein Trader
verkauft sie zum Anderthalbfachen des aktuellen Ankaufspreises. Weil
jeder Kauf den Bestand senkt und den Preis hebt, verliert man bei Kaufen
und Zurückverkaufen immer. So handeln ein Jäger und ein Schneider über
das Weltlager miteinander, ohne zur selben Zeit da zu sein.

**Im Gespräch** (Vorschlag): Auf ein Stichwort wie „ankauf“ nennt ein
Trader, was er kauft und was er gerade zahlt. Verkauft wird, indem man
ihm die Ware gibt; er zahlt oder gibt sie zurück.

## Vermögenssteuer

Täglich fällig, progressiv (entschieden). Sie ist der garantierte
Rückfluss in die Weltkasse: von Gehortetem, von Selbstversorgern und von
Spielern, die nicht mehr kommen.

- **Je Konto über alle Figuren** (entschieden), damit mehrere Figuren
  nicht mehrere Freibeträge geben.
- **Auch bei Abwesenheit** (entschieden).
- **Eine Meldung** sagt dem Spieler, was abgezogen wurde (entschieden);
  den Text und die Begründung in der Welt liefert der Besitzer.
- Besteuert wird nur Lapis, kein Besitz. Wer Geld in Waren steckt, hat
  es ausgegeben; das ist erwünscht.

Stufen (entschieden als Vorlage); besteuert wird der Teil in der Stufe:

| Vermögen in Lapis | Steuer je Tag |
|---|---|
| bis 500 | frei |
| 500 bis 2 000 | 1 % |
| 2 000 bis 10 000 | 2 % |
| über 10 000 | 5 % |

Überschlag, wo ein Spieler sich einpendelt (Steuer gleich Überschuss):

| Überschuss je Tag | Vermögen im Gleichgewicht |
|---|---|
| 100 | etwa 6 250 |
| 200 | etwa 10 500 |
| 1 000 | etwa 26 500 |

Überschlag für 10 000 Lapis eines Spielers, der aufhört: nach einem
Monat etwa 5 500, nach vier Monaten 2 000, nach einem Jahr 650; unter
500 fällt niemand.

Die Stufen hängen am Preisniveau und müssen mit den Preisen für
Ausrüstung abgestimmt werden (offen).

## Überschlag: Einnahmen und Ausgaben heute

Annahmen von Claude, nicht gemessen:

- **Überleben** kostet etwa 90 Lapis je Spielstunde: rund eine Nahrung
  (50) und gut ein Getränk (30) je Stunde.
- **Einnahmen:** Nur Rattensoldaten tragen Geld, im Schnitt 40 Lapis;
  bei drei je Stunde 120 Lapis.
- Es bleiben etwa 30 Lapis je Stunde. Ein Anfänger, der noch keine
  Soldaten schafft, verdient nichts. Der Ankauf von Fellen aus dem oberen
  Keller wäre seine Einnahme.
- Der Eintopf für 200 ist je Sättigungspunkt fast dreimal so teuer wie
  die Nahrung; passender wären etwa 90.

## Noch festzulegen

- **Beute:** Soll sie beim Verkauf immer zerlegt werden, statt ins Regal
  zu kommen (Frage des Besitzers; Rat von Claude: ja, sonst verdrängt
  billige Beute die Ware der Spieler aus dem Regal)? Dafür bräuchte die
  Ausrüstung der Gegner eine Marke.
- **Verbrauchen Gegner Rohstoffe** aus dem Weltlager, wenn ihre
  Ausrüstung entsteht (Frage des Besitzers; Rat von Claude: nein, Gegner
  sind eine Quelle wie die Vorkommen, sonst hinge die Stärke der Gegner
  am Stand des Weltlagers)?
- **Durst:** Brot stillt nur Hunger. Was gibt es immer zu trinken?
- **Der Anfang:** Ohne Nachwachsen braucht das Weltlager einen
  Anfangsbestand, und einfaches Werkzeug muss zu haben sein, sonst kann
  niemand mit dem Sammeln beginnen (der Schmied braucht Eisen für die
  Spitzhacke, der Spieler die Spitzhacke für das Erz).
- Wie groß die Weltkasse am Anfang ist und ob es einen Startbetrag je
  neuer Figur gibt (Vorschlag: 10 000 und 200, der Startbetrag als neues
  Geld).
- Grundpreis und Sollbestand je Rohstoff, Höchstzahl und Takt je Regal
  (Claude legt Vorlagen an).
- Die Frist für herrenloses Geld und die Uhrzeit der Steuer.
- Welche Crafter und Trader es außer dem Wirt gibt und was sie führen.

## Reihenfolge beim Bauen (Vorschlag)

Je ein Pull Request, jeder erst auf das Wort des Besitzers:

1. Weltkasse und Weltlager als Buchhaltung; Händler zahlen ein, Beute
   kommt heraus, herrenloses Geld fällt zurück.
2. Der Trader für Rohstoffe: Ankauf und Verkauf über das Weltlager, Preis
   nach Bestand, Güte, Reste.
3. Der Trader für Produkte: Regal, Zerlegen bei vollem Regal.
4. Der Crafter mit Regal, das er aus dem Weltlager füllt; abgeleitete
   Preise; Brot.
5. Die Vermögenssteuer.
