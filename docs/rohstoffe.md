# Gilden und Rohstoffe

Plan für Paket 4 (Gilden, Vorkommen, Herstellen), Stand 14.12.2026.
Gebaut sind die Gilden als Marken, die Sperre für `verwerte` und die Regel
für `zerlege` (Schritt 1), die Vorkommen und die Sammelbefehle
(Schritt 2, Abschnitt „Vorkommen“) und das Herstellen (Schritt 3,
Abschnitt „Herstellen“).
Was der Besitzer entschieden hat, steht zusätzlich dort unter
„Entschieden“.

Markierungen: **(entschieden)** vom Besitzer festgelegt, **(Vorschlag)**
von Claude, wartet auf seine Entscheidung, **(offen)** noch ohne Idee.

## Grundsatz

**Die Grundstufe kommt aus eigener Hand, höhere Stufen gibt es nur mit
anderen Gilden** (entschieden). Jede Gilde kann allein anfangen; das ist
wichtig, solange wenige Spieler gleichzeitig da sind. Gute Ware braucht den
Handel. Was ein Spieler zum Überleben braucht, gibt es auch ohne Gilde:
Einfache Nahrung lässt sich an vielen Stellen kaufen oder finden, Zutaten
nicht; wirklich gute Nahrung kommt nur von Köchen (entschieden).

Man wählt höchstens zwei Gilden, im Gespräch mit einem Gildenmeister
(entschieden; gebaut am 20.12.2026): `sag zu gildenmeister ich will
beitreten`. Die Gildenmeister stehen an festen Feldern der Wildnis
(`world/nereid/bestaende.py`). Austreten gibt es nicht.

## Die Gilden

Eine Gilde hat ein oder mehrere Sammelhandwerke und genau ein
Herstellungshandwerk (entschieden). Jedes Handwerk beginnt bei 0 und wächst
durch Gebrauch. Das Verb entscheidet, welches Handwerk geprüft und
trainiert wird.

| Gilde | Marke | Grundprodukte | Sammeln | Herstellen |
|---|---|---|---|---|
| Jägergilde | `jäger` | Leder, Fernwaffen (Kurzbogen, Langbogen, Schleuder) | Jagen: `verwerte` Leichen → Fell, Chitin, Seide (Werkzeug: Jagdmesser oder Dolch); Holzfällen: `hacke` → Holz (Werkzeug: Axt oder Streitaxt) | Jagdhandwerk: `gerbe` (Leder), `fertige` (Bögen, Schleuder) |
| Schneider | `schneider` | Rüstung aus Stoff und Leder, Kleidung; wozu Kleidung dient (offen) | Fasern für Stoff: Pflanze und Verb (offen) | Schneidern: `nähe` |
| Schmiede | `schmiede` | Waffen und Rüstungen: alles aus Metall, Nahkampfwaffen aus Holz, Schilde | Bergbau: `schürfe` → Eisenerz, Salz (Werkzeug: Spitzhacke) | Schmieden: `schmelze` (Eisen), `schmiede` |
| Köche | `köche` | Speisen und Getränke gegen Hunger und Durst | Ernten: `ernte` Gemüse, Beeren, einige Kräuter | Kochen: `koche` |
| Alchemisten | `alchemisten` | Heil- und Magietränke, Buffs und Boosts | Kräuterkunde: `pflücke` Kräuter, etwa Sanguon, Winterreu, Dost | Alchemie: `braue` |

Sammelverben, Namen der Sammelhandwerke und Werkzeug sind entschieden.
Ein Vorkommen kann mehreren Gilden gehören, etwa ein Kraut, das Köche und
Alchemisten ernten dürfen.

Gute Nahrung und Tränke sollen sich nicht überschneiden (Vorschlag):
Essen der Köche sättigt länger und gibt einen milden Bonus, der lange
hält; Tränke der Alchemisten geben starke Boni, die nur kurz halten.

## Wer wem etwas liefert

Jede Zeile liefert an die Gilde in der Spalte. In Klammern, wie sehr der
Empfänger darauf angewiesen ist: **nötig** für ein Grundprodukt, **höher**
nur für höhere Stufen, **Werkzeug** einmal gebraucht, ein einfaches gibt
es auch beim Händler.

| liefert ↓ an → | Jägergilde | Schneider | Schmiede | Köche | Alchemisten | alle Spieler |
|---|---|---|---|---|---|---|
| **Jägergilde** | – | Leder, Seide (nötig) | Holz (nötig) | Fleisch (höher) | tierische Zutaten (höher) | |
| **Schneider** | Bogensehnen aus Seide (höher) | – | Polster für Metallrüstung (höher) | | | Säcke und Taschen, sobald die Traglast zählt |
| **Schmiede** | Messer, Axt (Werkzeug) | | – | Salz (höher) | Kessel; ein besserer für stärkere Tränke (Werkzeug) | |
| **Köche** | | | | – | Kräuter, die nur Köche ernten (höher) | Speisen und Getränke |
| **Alchemisten** | Gerbstoff für besseres Leder (höher) | | Zutaten für hohe Waffen und Rüstungen (höher) | | – | Heil- und Magietränke, Buffs, Boosts |

Bilanz: Die Jägergilde liefert an 4 Gilden und braucht 3, die Schneider
liefern an 2 und brauchen 1, die Schmiede 3 und 3, die Köche 1 und 2, die
Alchemisten 2 und 3. Die Köche liefern dafür allen Spielern. Keine Gilde
ist nur Abnehmer, und fast alle Abhängigkeiten betreffen nur höhere
Stufen. Wie viel wovon ein Rezept braucht, wird in Schritt 3 abgestimmt.

## Woher jeder Rohstoff kommt

Rohes kommt aus Leichen, Vorkommen und zerlegter Beute; Leder und Eisen
entstehen durch Herstellen. Salz und Stoff haben noch keine Quelle.

| Rohstoff | Quelle heute | Quelle geplant | verarbeitet |
|---|---|---|---|
| Fell | Ratte, Riesenratte, Rattensoldat, Fledermaus; in der Wildnis Hase und Wildschwein (`verwerte`) | unverändert | Jägergilde, gerbt es mit `gerbe` zu Leder |
| Leder | `gerbe` aus Fell; zerlegte Lederrüstung | besser mit Gerbstoff | Schneider; Jägergilde für Bögen und die Schleuder |
| Seide | Riesenspinne (`verwerte`) | unverändert | Schneider, auch Bogensehnen |
| Chitin | Riesenassel, Riesentausendfüßler (`verwerte`) | unverändert | wer? (offen) |
| Holz | Holzvorkommen, `hacke`; zerlegter Langspeer des Rattensoldaten | unverändert | Jägergilde (Bögen), Schmiede (Nahkampfwaffen, Schilde) |
| Eisenerz | Erzvorkommen, `schürfe` | unverändert | Schmiede, schmilzt es mit `schmelze` zu Eisen |
| Eisen | `schmelze` aus Eisenerz; zerlegte Metallausrüstung | unverändert; `zerlege` bleibt die Abkürzung | Schmiede |
| Salz | keine | Vorkommen, `schürfe` (noch kein Vorkommen angelegt) | Köche |
| Stoff | keine | Fasern als Vorkommen (offen) | Schneider |
| Gemüse, Beeren | Gemüsevorkommen, `ernte` | dazu Beeren | Köche |
| Kräuter | Kräutervorkommen, `pflücke` | manche auch mit `ernte` | Alchemisten, manche auch Köche |
| Edelstein | Riesenspinne (immer), Bretterraum | – | wird verkauft; Händler kaufen ihn (entschieden, 20.12.2026) |

## Vorkommen

Gebaut in Schritt 2 (geprüft, 12.12.2026, Wegwerf-Server). Ein Vorkommen
ist ein Ding im Raum (`typeclasses/deposits.py`) mit drei Angaben im
Prototyp:

- `kind`: die **Art**, ein Schlüssel von `ARTEN` in `world/vorkommen.py`.
- `guilds`: die **Gilden**, die es sehen und sammeln dürfen. Wer in keiner
  davon ist, findet es nicht (Sperrfunktion `guild_member` in
  `server/conf/lockfuncs.py`).
- `yields`: der Prototyp des **Ertrags**, der beim Sammeln entsteht.

Im Raum steht ein Vorkommen nicht unter „Du siehst“. Der Raum zeigt je Art
Sätze: Wer etwas erkennt, liest den Satz für Kenner (`known`) mit den
Namen der erkannten Vorkommen an der Stelle `{liste}`; wer etwas nicht
erkennt, liest den nichtssagenden Satz (`unknown`). Beides kann
nebeneinander stehen. Das gilt in Orten aus Kartendateien und in der
Wildnis.

In der Wildnis wachsen die Vorkommen der Gilden seit dem 21.12.2026 je in
ihrem Biom (`world/nereid/bestaende.py`; Zahlen als Vorlagen): 12
Holzvorkommen im Wald, 10 Erzvorkommen im Fels, 6 Kräutervorkommen im
Moor, 20 Gemüsevorkommen auf Wiese, Nachwachsen nach 10 Minuten.

Gesammelt wird mit dem Verb einer Gilde (`regeln.GATHERING`): eine Probe
auf das Sammelhandwerk dieses Verbs, die es trainiert. Kritisch gibt es
einen erstklassigen Ertrag, bei Erfolg einen normalen, bei einem
Fehlschlag einen minderwertigen, bei einem Patzer nichts. Danach ist das
Vorkommen weg. Steht es in einem Bestand, wächst nach der Wartezeit ein
neues in einem zufälligen Raum des Reviers nach, in dem gerade kein
Spieler steht.

**Was der Besitzer schreibt** (bisher Platzhalter, je Verb einer):

- die Arten mit ihren zwei Sätzen in `world/vorkommen.py`;
- die Vorkommen (`HOLZVORKOMMEN` usw.) und ihre Erträge (`HOLZ`,
  `EISENERZ`, `KRAUT`, `GEMUESE`) in `world/prototypes.py`: Namen,
  Grammatik, Beschreibung, Art, Gilden, Ertrag;
- die Bestände im Karteneditor: Revier, Vorkommen, Sollzahl, Wartezeit.

Axt und Spitzhacke (`AXT`, `SPITZHACKE`) gibt es vorerst nur mit
`spawn`; kaufen oder herstellen kann man sie noch nicht.

## Herstellen

Gebaut in Schritt 3 (14.12.2026; nur durch Tests geprüft). Jede Gilde hat
ein Herstellungshandwerk und ein oder mehrere Verben dafür (entschieden):
`gerbe` und `fertige` (Jagdhandwerk), `nähe` (Schneidern), `schmelze` und
`schmiede` (Schmieden), `koche` (Kochen), `braue` (Alchemie). Ein Verb
ohne Angabe zeigt seine Rezepte; `koche gemüseeintopf` stellt her (ein
Teil des Namens genügt).

Herstellen dauert (entschieden, 14.12.2026): Ein Rezept läuft in
Schritten über seine Dauer ab, 10 Sekunden als Vorlage, 20 für
Ausrüstung. Jeder Schritt hat drei Meldungen: für den Hersteller, für
Mitglieder seiner Gilde im Raum, die genau sehen, was geschieht, und
eine nichtssagende für alle anderen. Wer `abbrechen` eingibt, weggeht
oder in einen Kampf gerät, hört auf und behält die Zutaten.

Ein gelungenes Stück bringt Erfahrung für die Stufe der Figur, Sammeln
und Verwerten nicht (entschieden, 14.12.2026). Jedes Rezept hat dafür
einen Wert und eine Stufe (`xp_value`, `level`); wer über der Stufe des
Rezepts steht, bekommt weniger.

Zutaten und Werkzeug trägt man bei sich, die Werkstatt steht im Raum.
Eine Probe auf das Handwerk entscheidet über die Güte, wie beim Sammeln:
kritisch erstklassig, Erfolg normal, Fehlschlag minderwertig, Patzer
nichts; die Zutaten sind immer verbraucht (entschieden). Bei Essen und
Tränken wirkt die Güte (erstklassig 1,5-fach, minderwertig halb, auf
Sättigung, Durst, sofortige Punkte und die Dauer der Wirkung), bei
Ausrüstung vorerst nur im Namen (entschieden).

| Verb | Rezept | Zutaten | Werkzeug, Werkstatt |
|---|---|---|---|
| `gerbe` | Leder | 1 Fell | Gerbbottich |
| `fertige` | Kurzbogen | 2 Holz, 1 Leder | Jagdmesser |
| `nähe` | Lederwams | 3 Leder | Nähnadel |
| `schmelze` | Eisen | 2 Eisenerz | Esse |
| `schmiede` | Dolch | 1 Eisen | Schmiedehammer, Esse |
| `koche` | Gemüseeintopf | 2 Gemüse | Kochtopf, Feuerstelle |
| `koche` | Kräutersuppe (hält länger satt) | 1 Gemüse, 1 Kraut | Kochtopf, Feuerstelle |
| `braue` | Heiltrank | 2 Kraut | Kessel |

**Was der Besitzer schreibt** (bisher einfache Vorlagen):

- die Rezepte in `world/rezepte.py`: je Rezept eine kleine Klasse mit
  Verb, Zutaten, Werkzeug, Werkstatt, Prototyp des Erzeugnisses,
  Dauer (`duration`), Erfahrungswert und Stufe (`xp_value`, `level`);
- die Meldungen der Schritte, dort in `STEPS` je Verb oder mit `steps`
  je Rezept, immer in drei Fassungen;
- die Erzeugnisse, das Werkzeug (`KOCHTOPF`, `KESSEL`, `NAEHNADEL`,
  `SCHMIEDEHAMMER`) und die Werkstätten (`FEUERSTELLE`, `ESSE`,
  `GERBBOTTICH`) in `world/prototypes.py`: Namen, Grammatik,
  Beschreibung, Zahlen;
- wo Werkstätten stehen: als festes Ding im Karteneditor.

Werkzeug und Werkstätten gibt es vorerst nur mit `spawn` oder im Editor.
Die Schneider haben noch keine eigene Quelle: Stoff fehlt, Leder kommt
von der Jägergilde (offen).

## Freie Nahrung

In der Wildnis wachsen Beerenbüsche (auf Wiese) und Pilze (im Wald). Sie
gehören keiner Gilde: Jeder sieht sie und sammelt sie mit `sammle beeren`
oder `sammle pilze`, ohne Probe und ohne Werkzeug (entschieden,
20.12.2026). Wo und wie viele wachsen, steht in
`world/nereid/bestaende.py`; die Zahlen sind Vorlagen.

## Zerlegen

`zerlege` darf nur, wer in der Gilde ist, die das Stück herstellt
(entschieden): Fernwaffen die Jägergilde, Rüstung aus Stoff und Leder die
Schneider, alles andere die Schmiede, also Metall, Nahkampfwaffen aus Holz
und Schilde. Die Regel steht in `regeln.gear_guild`; die Gilde eines
Stücks folgt aus seinem Rohstoff und steht nicht in der Datenbank, deshalb
gilt sie auch für Stücke, die schon im Spiel liegen.

## Wirkungen

Was die Köche und Alchemisten herstellen, kann eine Wirkung haben
(Paket 7, gebaut; Beschreibung in `docs/offene-punkte.md`). Beide teilen
sich dieselben drei Plätze: die Köche mit langen, milden Wirkungen, die
Alchemisten mit kurzen, starken. Ob ein Trank Durst stillt (und damit
ohne Durst nicht zu trinken ist), legt jeder Trank selbst fest
(`hydration`).

## Noch zu klären

- Werkzeug (Messer, Axt, Spitzhacke) stellen später die Schmiede her
  (Vorschlag).
- Wozu dient Kleidung?
- Ein Händler, der einfache Rohstoffe und Werkzeug teuer verkauft.
- Woher kommt Stoff: welche Faser, welches Verb?
- Wer verarbeitet Chitin?

## Ausprobieren

Eine Figur kommt mit Evennias Befehl `tag` in eine Gilde und wieder
heraus:

```
tag me = Jäger:gilde
tag/del me = Jäger:gilde
```

Evennia schreibt Marken klein, die Großschreibung beim Tippen ist also
egal. `fertigkeiten` zeigt die Gilden und ihre Handwerke.

Ein Vorkommen zum Ausprobieren legt ein Builder mit `spawn
KRAEUTERVORKOMMEN` in einen Raum aus einer Kartendatei; Werkzeug mit
`spawn AXT` und `spawn SPITZHACKE`.

Herstellen zum Ausprobieren, hier als Koch:

```
tag me = Köche:gilde
spawn FEUERSTELLE
spawn KOCHTOPF
spawn GEMUESE
spawn GEMUESE
nimm kochtopf
nimm gemüse
nimm gemüse
koche
koche gemüseeintopf
```

**Als Superuser greifen Sperren nicht:** Der Besitzer sieht `verwerte`
auch ohne Gilde. Um das Spiel wie ein Spieler zu sehen, vorher `quell`
eingeben, danach `unquell`. Die Regel für `zerlege` gilt auch für den
Superuser, weil sie im Befehl selbst steht und keine Sperre ist.
