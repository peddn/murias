# Wirtschaft

Plan für Geld, Handel und Händler, besprochen am 16.12.2026. Gebaut sind
bisher das Geld als Ding (`typeclasses/money.py`) und der Wirt als
Verkäufer (`Merchant` in `typeclasses/npcs.py`, `world/handel.py`); alles
Weitere hier ist **geplant, nicht gebaut**. Stand und Reihenfolge stehen
am Ende.

Markierungen: **(entschieden)** vom Besitzer festgelegt, **(Vorschlag)**
von Claude, wartet auf seine Entscheidung, **(offen)** noch ohne Idee.
Zahlen sind Vorlagen und Überschläge, keine Messungen.

## Grundsatz: geschlossener Kreislauf

**Die Geldmenge ist stabil** (entschieden). Es gibt eine feste Menge
Lapis. Alle NPCs teilen sich eine **Weltkasse**:

- Was Spieler bei NPCs ausgeben, fließt hinein.
- Was Ankäufer zahlen, kommt heraus.
- Auch das Geld in der Beute der Gegner kommt heraus (Vorschlag).

Spielergeld und Weltkasse zusammen bleiben immer gleich. Ist die
Weltkasse leer, zahlen Ankäufer nichts und Gegner tragen kein Geld, bis
Spieler wieder etwas ausgeben. Neues Geld gibt es nur mit Absicht, etwa
als Startbetrag je neuer Figur (Vorschlag).

Ein NPC kann so kein Geld erschaffen, gleich wie er Preise setzt. Preise
lenken nur und bestimmen, wie schnell Geld zurückfließt.

**Herrenloses Geld** (am Boden, in Leichen) fällt nach einer Frist an die
Weltkasse zurück (entschieden; die Frist ist offen).

## Händler: drei Fähigkeiten

Ein Händler kann eines oder mehreres davon (Vorschlag: Angaben je Ware,
keine getrennten Klassen):

| Fähigkeit | Was sie tut | Beispiel |
|---|---|---|
| stellt her (Crafter) | macht Ware auf Bestellung, mit Schritten und Dauer | Wirt |
| hat Bestand (Trader) | verkauft fertige Ware aus einem Vorrat | Krämer mit Werkzeug |
| kauft an (Ankäufer) | nimmt Rohstoffe gegen Geld | Gerber, der Felle kauft |

- **Trader:** Jeder Artikel hat einen Bestand mit Höchstzahl, der in
  einem Takt nachwächst (Vorschlag; ein Cooldown je Artikel wäre der
  Sonderfall Höchstzahl 1).
- **Crafter** stellen erst nach der Zahlung her (entschieden, gebaut).
- NPCs stellen nichts her, was Spieler nicht auch lernen können, und
  immer in normaler Güte. Selbst herstellen ist deshalb günstiger; der
  NPC verkauft Bequemlichkeit und Zugang zu Waren fremder Gilden. Der
  NPC-Preis ist die Obergrenze, der Ankaufspreis der Rohstoffe die
  Untergrenze; dazwischen liegt der Handel unter Spielern.

## Das Weltlager

Ein Lager für alle NPCs (entschieden). Ankäufer legen hinein, was Spieler
verkaufen; Crafter **verbrauchen** daraus, was ihre Ware braucht, ohne zu
zahlen (sie teilen ja die Weltkasse). Ist ein Rohstoff nicht da, kann der
Crafter die Ware nicht herstellen.

Je Rohstoff drei Zahlen:

- **Grundpreis**,
- **Sollbestand**,
- **Grundbestand**, bis zu dem das Weltlager von selbst nachwächst
  (gedachte Lieferanten). Was Spieler liefern, kommt obendrauf.

Waren entstehen so aus dem Nichts, Geld nicht.

## Preise

**Ankauf nach Bestand** (entschieden): Der Ankäufer zahlt zwischen dem
Doppelten (Weltlager leer) und der Hälfte (überfüllt) des Grundpreises;
beim doppelten Soll nimmt er nichts mehr. Beispiel Leder, Grundpreis 10,
Soll 20:

| Bestand | Ankäufer zahlt |
|---|---|
| 0 | 20 |
| 10 | 15 |
| 20 | 10 |
| 30 und mehr | 5 |
| 40 | nimmt nichts mehr |

- **Güte** (entschieden): Erstklassiges bringt das Anderthalbfache,
  Minderwertiges die Hälfte. Im Weltlager zählt jedes Stück als eine
  Einheit.
- **Reste aus `zerlege`** nimmt ein Ankäufer als ihren Rohstoff an
  (entschieden): ein zerbrochenes Schwert als Eisen.
- Die Weltkasse begrenzt mit: Ist sie leer, zahlt niemand.

**Verkauf gemischt** (entschieden):

- **Grundversorgung fest:** „Nahrung“ und „Getränk“ haben kein Rezept,
  verbrauchen nichts aus dem Weltlager und kosten immer dasselbe. Das ist
  das Netz für Anfänger.
- **Alles aus Rohstoffen abgeleitet:** Preis = aktueller Wert der
  Rohstoffe mal Aufschlag, mit **gedämpfter Schwankung**: Der
  Verkaufspreis macht nur die halbe Bewegung des Rohstoffwerts mit.
  Beispiel Eintopf aus 2 Gemüse (Grundpreis 15), Aufschlag 3: 90 am
  Soll, etwa 67 bei überfülltem und 135 bei leerem Weltlager.

**Rohstoffe aus dem Weltlager an Spieler** (entschieden): Ein Trader
verkauft sie zum Anderthalbfachen des aktuellen Ankaufspreises. Weil
jeder Kauf den Bestand senkt und den Preis hebt, verliert man bei Kaufen
und Zurückverkaufen immer. So handeln ein Jäger und ein Schneider über
das Weltlager miteinander, ohne zur selben Zeit da zu sein.

**Im Gespräch** (Vorschlag): Auf ein Stichwort wie „ankauf“ nennt ein
Ankäufer, was er kauft und was er gerade zahlt. Verkauft wird, indem man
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

- Wie groß die Weltkasse am Anfang ist und ob es einen Startbetrag je
  neuer Figur gibt (Vorschlag: ja, als neues Geld).
- Grundpreis, Soll- und Grundbestand je Rohstoff (Claude legt Vorlagen
  an).
- Die Frist für herrenloses Geld und die Uhrzeit der Steuer.
- Wer was ankauft und anbietet: welche NPCs es außer dem Wirt gibt.

## Reihenfolge beim Bauen (Vorschlag)

Je ein Pull Request, jeder erst auf das Wort des Besitzers:

1. Weltkasse und Weltlager als Buchhaltung; Händler zahlen ein, Beute
   kommt heraus, herrenloses Geld fällt zurück.
2. Der Ankäufer: Preis nach Bestand, Güte, Reste.
3. Der Trader: Bestand, der nachwächst; Rohstoffe aus dem Weltlager.
4. Crafter verbrauchen aus dem Weltlager; abgeleitete Preise.
5. Die Vermögenssteuer.
