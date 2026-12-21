# murias

Ein deutschsprachiges MUD auf Basis von [Evennia](https://www.evennia.com)
(entwickelt mit 6.1.0).

*murias* braucht den Evennia-Fork `peddn/evennia` mit dem Contrib
`base_systems/german` (Branch `feature/german`). Von dort kommen Artikel,
Fälle, die Suche nach gebeugten Formen und die Befehle `schau` und
`grammatik`. Einrichtung: [docs/entwicklungsumgebung.md](docs/entwicklungsumgebung.md).

## Aufbau

Ausführlich, Teil für Teil: [docs/wildlands.md](docs/wildlands.md).

- `world/wildlands/` – Mechanik für eine handgezeichnete Wildnis, aufbauend auf
  dem Evennia-Contrib `grid/wilderness`. Enthält keinen Weltinhalt.
- `world/nereid/` – Testwelt: Kartenebenen (`maps/*.map`), Biome, Regionen,
  Überlagerungen und Texte.
- `world/chargen.py` – das Menü, in dem eine neue Spielfigur entsteht: Volk,
  Charakteristiken, Fertigkeiten, Startausrüstung, zuletzt der Name. Ein Konto hat bis zu
  drei Figuren; die Befehle dazu (`erschaffe`, `spiele`) stehen in
  `commands/figuren.py`, die übrigen kommen aus dem Contrib `german`.
- `world/regeln.py` – die Spielregeln für Figuren als reine Funktionen:
  Trefferpunkte, Schadensbonus, Grundwerte der Fertigkeiten, die Probe mit
  dem W100, Völker und die Punkte bei der Erschaffung. Alle Zahlen stehen
  hier.
- `world/traits.py`, `typeclasses/characters.py` – die Werte an der Figur,
  aufbauend auf Evennias Contribs `rpg/traits` und `rpg/dice`.
- `commands/werte.py` – `spielstand`, `charakteristiken`, `attribute`,
  `fertigkeiten` zeigen einer Figur ihre Werte.
- `typeclasses/gear.py`, `world/prototypes.py` – Ausrüstung: Waffen, Schilde
  und Rüstungen als Prototypen (`spawn KURZSCHWERT`).
- `commands/ausruestung.py` – `rüste <ding> aus`, `entferne <ding>`,
  `ausrüstung`; was man bei sich trägt, zeigt `besitz` aus dem Contrib.
- `world/kampf.py`, `commands/kampf.py` – der Kampf im Takt von drei
  Sekunden: `attackiere <ziel>`, `aufgeben`.
- `world/gegnertexte.py` – Beschreibungen und zufällige Raummeldungen der
  Gegner; reiner Text, den der Besitzer schreibt. `world/ambient.py` zeigt
  die Raummeldungen.
- `world/nereid/baumbar.py` – die Karten der Baumbar und des Kellers
  darunter (zwei Ebenen), bisher als Gerüst mit Platzhaltern.
- `docs/welt.md` – Welt und Hintergrundgeschichte.
- `typeclasses/mobs.py` – Gegner mit Stufe, Erfahrungswert und Beute
  (`spawn RIESENRATTE`, `FLEDERMAUS`, `RIESENASSEL`,
  `RIESENTAUSENDFUESSLER`, `RATTENSOLDAT`, `RIESENSPINNE`, `RATTE`, `ORK`).
  Riesenratte und Riesentausendfüßler greifen von selbst an, wer ihren Raum
  betritt;
  Rattensoldaten stehen einander und der Riesenspinne bei.
- `typeclasses/corpse.py` – Leichen mit Beute, die nach einer Weile
  zerfallen; `plündere <leiche>` räumt sie aus.
- `commands/handwerk.py` – `verwerte <leiche>` gewinnt aus Tierleichen ein
  Fell (Handwerk Jagen, wächst durch Gebrauch; nur für die Jägergilde),
  `zerlege <ding>` macht Ausrüstung zu Rohstoff (nur, wer in der Gilde ist,
  die das Stück herstellt). Reste und Felle sind als Zutaten für Evennias
  Contrib `crafting` markiert. Gilden sind Marken an der Figur; Plan für
  Gilden, Rohstoffe und Handel in `docs/rohstoffe.md`. Dazu die
  Sammelbefehle `hacke`, `schürfe`, `pflücke` und `ernte` für Vorkommen.
- `commands/herstellen.py` und `world/rezepte.py` – Herstellen über
  Evennias Contrib `game_systems/crafting`: `gerbe`, `fertige`, `nähe`,
  `schmelze`, `schmiede`, `koche` und `braue`, je nur für die Gilde des
  Verbs. Ohne Angabe zeigt ein Verb seine Rezepte; Zutaten und Werkzeug
  trägt man bei sich, die Werkstatt steht im Raum. Herstellen dauert
  und läuft in Schritten ab; Mitglieder der Gilde sehen genau, was
  geschieht, andere nur Ungefähres. `abbrechen` hört auf. Die Güte folgt
  der Probe auf das Herstellungshandwerk der Gilde.
- `world/quests.py` und `commands/quests.py` – Quests: einmal
  beschrieben unter `world/nereid/quests/`, angenommen und abgeschlossen
  im Gespräch mit NPCs; der Sieg über das Ziel wird gemerkt, den Lohn
  gibt es einmal. `quests` zeigt den Stand. Die erste ist der Auftrag des
  Wirts Naldor.
- `typeclasses/npcs.py` und `world/npcs.py` – NPCs: Personen, mit denen
  man über `sag zu <wen> <text>` spricht. Was sie tun, steht als Liste
  von Auslösern (`addressed`, `said`, `enters`, `receives`, `attacked`)
  mit einfachen Abläufen (`says`, `does`, `wait`, `gives`, `attacks`) in
  ihrer Klasse
  unter `world/nereid/npcs/`; die Anleitung steht in `world/npcs.py`.
- Händler (`Merchant` in `typeclasses/npcs.py`, `world/handel.py`):
  Gekauft wird im Gespräch. `sag zu wirt angebot` nennt die Waren,
  `sag zu wirt will eintopf` bestellt, der Wirt nennt den Preis und
  wartet kurz auf `gib wirt 200 lapis`. Erst nach der Zahlung stellt er
  her und gibt die Ware. Ein Händler kann auch kaufen:
  `sag zu händler ankauf` nennt, was er nimmt, `gib händler fell`
  verkauft, zu festen Preisen.
- `typeclasses/money.py` – Geld als Ding: ein Haufen mit Betrag („300
  Lapis“), der mit anderem Geld am selben Ort verschmilzt und sich mit
  einer Zahl teilen lässt (`gib wirt 250 lapis`).
- Der Anfang: Eine neue Figur steht in der Geburtsstätte ihres Volks
  (`BIRTHPLACES` in den Einstellungen, Karten in
  `world/nereid/karten/geburtsstaetten.json`) mit einem Kittel und zwei
  Broten. Kleidung und Schmuck (`Clothing` in `typeclasses/gear.py`)
  trägt man zusätzlich zur Rüstung: zwei Stücke am Torso, Ringe, Bänder.
- Die Wildnis lebt: Der Verwalter der Bestände setzt auch auf Felder der
  Karte (`world/nereid/bestaende.py`). Beerenbüsche und Pilze sind freie
  Nahrung, die jeder mit `sammle` sammelt; schwache Kobolde im Wald
  tragen das erste Geld. Die Vorkommen der Gilden wachsen in ihrem Biom
  (Holz im Wald, Erz im Fels, Kräuter im Moor, Gemüse auf Wiese); Hasen
  und Wildschweine lassen sich verwerten. Bei den Gildenmeistern (`GuildMaster`,
  `world/nereid/npcs/gilden.py`) tritt man im Gespräch einer Gilde bei,
  höchstens zweien.
- Freies Trinken: `trink wasser` an einem See der Wildnis (auf dem Feld
  oder daneben) und in Räumen mit dem Attribut `drinking_water`.
- Hunger und Durst: Sättigung und Wasser sinken mit der Zeit und mit
  jeder Tat und senken je Stufe die Charakteristiken; `iss` und `trink`
  (`commands/versorgung.py`) füllen sie auf, `spielstand` zeigt die Stufe.
  Die Zahlen stehen in `world/regeln.py` (`NEEDS`).
- `world/wirkungen.py` – Wirkungen von Essen und Tränken über Evennias
  Contrib `rpg/buffs`: Zuschläge auf Werte, langsamerer Hunger, Heilung
  über die Zeit; höchstens drei zugleich, nur in Spielzeit.
- `typeclasses/deposits.py` und `world/vorkommen.py` – Vorkommen: Rohstoffe
  im Raum, die nur Mitglieder ihrer Gilden erkennen; der Raum zeigt sie
  als Sätze je Art. Sie wachsen über die Bestände nach.
- Besserwerden: Erfahrung für besiegte Gegner, Stufen, Wachstumspunkte;
  `steigere` gibt sie aus, `spielstand` zeigt den Stand. Die Zahlen stehen
  in `world/regeln.py`.
- `tools/karteneditor/` – Karteneditor für das XYZGrid (Vue, gebaut mit
  Vite), auf der Webseite des Spiels unter `/karteneditor/` (nur für
  Builder); Bauen und Bedienung in `docs/karteneditor.md`.
- `world/karten.py` – liest die Kartendateien des Editors
  (`world/nereid/karten/*.json`) und baut daraus, was das XYZGrid braucht.
- `tools/play.py` – kleiner Telnet-Client, um einen laufenden Server per Skript
  zu bespielen.

## Karte

Jede Ebene ist eine Textdatei mit einem Zeichen pro Feld, die erste Zeile ist
Norden. `(0, 0)` ist die linke untere Ecke.

| Datei | Inhalt |
|---|---|
| `biome.map` | Geländeart. Leerzeichen = Feld existiert nicht. |
| `height.map` | Höhenlevel 0–9. Leer = Standardhöhe des Bioms. |
| `region.map` | Benannte Gebiete. |
| `overlay.map` | Straßen, Brücken und Ähnliches über dem Biom. |

Karte anzeigen und prüfen:

    python -m world.wildlands.check world.nereid

## Wetter

Das Wetter wird aus Ort und Spielzeit berechnet (`world/wildlands/weather.py`),
gespeichert wird nichts. Rauschfelder aus `opensimplex` werden mit festem Wind
über die Karte geschoben. Die Stellschrauben stehen als `WeatherConfig` in
`world/nereid/__init__.py`, die Sätze mit ihren Bedingungen in
`world/nereid/sentences.py`.

Wetterkarte über die Zeit ansehen:

    python -m world.wildlands.weathermap world.nereid --start 0 --frames 4 --step 3

Im Spiel: `wetter` für alle, `@wetter` zeigt Buildern die Rohwerte,
`@wetter/vor <stunden>` spult die Wetterzeit vor, `@wetter/reset` zurück.

## Orte

Städte, Höhlen und Dungeons sind Gebiete aus normalen Räumen auf Karten des
Contribs `grid/xyzgrid`. Die Räume (`world/wildlands/places.py`) verbinden
XYZRoom mit ExtendedRoom. Ein Gebiet legt in den `options` seiner Karte fest,
von welcher Wildniskoordinate es sein Wetter bekommt und welches Klima gilt.
Drinnen oder draußen wird pro Raum im Prototyp gesetzt. Beispiel:
`world/nereid/places.py`.

In der Wildnis belegt ein Ort Felder der Biom-Ebene: `x` Mauer, `o` Tor. Zu
jedem Tor gehört ein Zugang in `world/nereid/portals.py`, der sagt, aus
welcher Richtung man in welchen Raum kommt.

Karten registrieren und Räume erzeugen (auch nach Änderungen):

    evennia xyzgrid add world.nereid.places
    evennia xyzgrid add world.nereid.baumbar
    evennia xyzgrid add world.nereid.geburtsstaetten
    evennia xyzgrid spawn

Beim Serverstart werden die Wildnis angelegt und die Ausgänge der Tore zurück
in die Wildnis abgeglichen (`WILDLANDS_WORLDS` in den Einstellungen).

## Starten und testen

    pip install -r requirements.txt     # dazu scipy für das XYZGrid
    evennia migrate
    evennia start                       # legt beim ersten Mal Konto und Limbo an
    evennia xyzgrid add world.nereid.places
    evennia xyzgrid add world.nereid.baumbar
    evennia xyzgrid add world.nereid.geburtsstaetten
    evennia xyzgrid spawn
    evennia reload
    evennia test --settings settings.py world

Bei leerer Datenbank muss `evennia start` vor `evennia xyzgrid spawn` laufen:
Das Gitter braucht den Raum Limbo (`#2`), den erst der erste Start anlegt.
Nach dem Klonen fehlt außerdem `server/conf/secret_settings.py`. Die ganze
Einrichtung Schritt für Schritt: [docs/entwicklungsumgebung.md](docs/entwicklungsumgebung.md).

Im Spiel (als Builder): `@wildnis nereid = 16,17`. Danach `schau`,
`schau <detail>`, Richtungen (`n`, `no`, `o`, `so`, `s`, `sw`, `w`, `nw`),
`klettere <richtung>` und `schwimme <richtung>`.

## Spielregeln und Quellenvermerk

Die Regeln für Figuren (`world/regeln.py`) folgen einem frei lizenzierten
Regelwerk. Dessen Lizenz verlangt diesen Vermerk im Wortlaut:

> This work is based on the OpenQuest System Resource Document (found at
> https://openquestrpg.com/srd), a D101 Games product developed, authored by
> Newt Newport with Paul Mitchener. OpenQuest System Resource Document © 2021
> by Newt Newport with Paul Mitchener is licensed under Attribution 4.0
> International. To view a copy of this license, visit
> http://creativecommons.org/licenses/by/4.0/
