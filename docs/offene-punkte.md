# Offene Punkte und bekannte Schwachstellen

Gesammelt beim gemeinsamen Durchgehen des Contribs `german` und beim
Einschalten in *murias* (06.12.2026). Nichts davon ist dringend; es ist die
Merkliste für später. Wird ein Punkt erledigt oder entschieden, hier
streichen oder nach unten zu „Entschieden“ verschieben.

Markierungen: **(geprüft)** heißt, das Verhalten wurde ausprobiert.
**(aus dem Code)** heißt, es folgt aus dem Quelltext und wurde nicht
ausprobiert.

## 0. Als Nächstes (Übergabe vom 21.12.2026)

**Stand:** Alles Besprochene ist gemergt (zuletzt peddn/murias#76 und
peddn/evennia#20); nichts liegt halb fertig, kein Pull Request ist
offen. *murias* hat 544 Tests (etwa 260 s), dazu 117 im Karteneditor
(`npm test` in `tools/karteneditor`); im Fork hat `feature/german` 101
Tests im Contrib.

**Ziel seit dem 20.12.2026** (Entscheidung des Besitzers): eine voll
spielbare Fassung, danach das Balancing. Neue Konzepte stehen dahinter
zurück. Zurückgestellt und archiviert sind das Konzept der Wirtschaft
(`docs/wirtschaft.md`; bis dahin gelten feste Preise) und ein Gedächtnis
der NPCs jenseits der Quests (unter „Weg zur spielbaren Fassung“).

**Als Nächstes:** offen; der Besitzer sagt es. Zuletzt gebaut (21.12.2026)
sind die Vorkommen der Gilden und die Tiere der Wildnis, siehe unter „Weg
zur spielbaren Fassung“. Den Hinweis für Neulinge in der Geburtsstätte
baut der Besitzer selbst. Was sonst zur spielbaren Fassung fehlt, steht
unter „Weg zur spielbaren Fassung“.

**Am 14. bis 21.12.2026 dazugekommen** (Einzelheiten in den Abschnitten
darunter und unter „Entschieden“):

- **Herstellen** (#66 bis #68): sieben Verben, Rezepte über Evennias
  Contrib `crafting`, mit Dauer, Schritten in drei Fassungen und
  Erfahrung.
- **NPCs mit Auslösern** (peddn/evennia#18, #69): `sag zu <wen> <text>`;
  Auslöser und Abläufe als Liste in der Klasse des NPCs, in englischen
  Wörtern (`world/npcs.py`).
- **Geld als Ding** (peddn/evennia#19, #70): „Lapis“ als Haufen mit
  Betrag, der verschmilzt und sich teilen lässt.
- **Händler** (#71 bis #73): Kaufen im Gespräch, erst zahlen, dann
  herstellen; Ankauf von Rohstoffen zu festen Preisen; Naldor und ein
  Händler als Gerüste.
- **Quests** (#74): `world/quests.py`, Befehl `quests`, Naldors Auftrag.
- **Der Anfang einer Figur** (#75, #76): Geburtsstätte je Volk, Start
  nur mit Kittel und zwei Broten, Kleidung und Schmuck an eigenen
  Plätzen, die Baumbar aus der Wildnis erreichbar.
- **Die Wildnis lebt** (#76): Der Verwalter der Bestände setzt auf Felder
  der Karte; Beerenbüsche und Pilze (`sammle`), schwache Kobolde mit
  Lapis, Gildenmeister an festen Feldern, freies Trinken am See.
- **Vorkommen der Gilden und Tiere in der Wildnis** (21.12.): Holz, Erz,
  Kräuter und Gemüse je in ihrem Biom, dazu Hasen und Wildschweine zum
  Verwerten.
- **Zwei Probeläufe am Wegwerf-Server** (20. und 21.12.), mit den
  Befunden unter „Weg zur spielbaren Fassung“.

**Was der Besitzer gerade tut:** Er plant mit Claude die Spielsysteme und
lässt sie bauen; die Welt schreibt er selbst (Karten im Editor, Texte,
eigene Raumklassen). Auf der VM hat er seit dem Herstellen nichts
ausprobiert; alles Neue ist durch Tests und an Claudes Wegwerf-Server
geprüft, nicht auf der VM. Von seinen Inhalten fehlt für die spielbare
Fassung: Naldor und der Händler stehen in keinem Raum, Werkstätten und
Bestände der Gilden fehlen in den Karten, die Geburtsstätten sind je ein
Platzhalter-Raum, alle Plätze auf der Karte sind Platzhalter. Bei jedem
Commit, den er selbst macht, die Befehle zeigen (`CLAUDE.md`, Abschnitt
Git). Das gemeinsame Durchgehen von Code ruht weiter. Karten committet
er auf der VM selbst nach `main`; vor jeder Arbeit an Kartendateien den
Stand von `main` holen.

**So arbeitet er mit Claude:** Erst besprechen, dann bauen; gebaut wird
auf sein Wort („bau“ oder eine klare Anweisung). Je Baustein ein Pull
Request, den er selbst merged; der nächste Baustein erst danach. Braucht
eine Änderung das Contrib, kommt erst der Pull Request im Fork gegen
`feature/german`, dann der in *murias*. Er bekommt Vorschläge mit einer
Empfehlung und wenigen klaren Fragen; ohne Antwort gelten Claudes
Vorschläge als Vorlage. Zahlen und Texte sind immer Vorlagen, die er
überschreibt.

**Einrichten einer Sitzung** (geprüft, 21.12.2026): im Fork auf
`feature/german` wechseln; eine eigene Python-Umgebung anlegen und den
Fork mit `uv pip install -e` hineininstallieren, dazu
`requirements.txt` von *murias* sowie `black` und `isort`; Tests mit
`evennia test --settings settings.py world` im Ordner von *murias*; die
Tests des Contribs in einem Wegwerf-Spielverzeichnis (`evennia --init`)
mit `evennia test evennia.contrib.base_systems.german`. Formatiert wird
mit `black -l 100` und `isort --profile black -l 100`, aber nur die
Dateien, die man selbst angefasst hat (die Dateien des Besitzers unter
`world/nereid/` und `world/wildlands/` sind anders formatiert).

**Wegwerf-Server** (geprüft, 21.12.2026; siehe auch weiter unten): Kopie
von *murias* in den Scratchpad, darin `server/conf/secret_settings.py`
mit eigenen Ports, `evennia migrate`, mit `EVENNIA_SUPERUSER_USERNAME`,
`EVENNIA_SUPERUSER_PASSWORD` und `EVENNIA_SUPERUSER_EMAIL` starten, dann
`evennia xyzgrid add` für `world.nereid.places`, `world.nereid.baumbar`
und `world.nereid.geburtsstaetten`, `evennia xyzgrid spawn` (mit `yes |`
davor) und `evennia reload`. Gespielt wird per Telnet aus einem kleinen
Skript; ein neues Konto entsteht mit `registriere <Name> <Passwort>` und
`j`. Der Verwalter der Bestände setzt Büsche, Pilze, Kobolde, die
Vorkommen der Gilden, Hasen, Wildschweine und Gildenmeister etwa zehn
Sekunden nach dem Start. Naldor und den Händler
stellt man als Builder mit `tel (0,1,baumbar)`, `spawn WIRT` und `spawn
HAENDLER` hin.

### NPCs und Wirtschaft (Plan vom 14.12.2026)

Idee des Besitzers: eine NPC-Klasse, die spricht und sich „programmieren“
lässt; auf ihr baut der Wirt auf, und der Wirt steht für ein
Wirtschaftssystem. Geplant in zwei Schritten, danach der Auftrag des
Wirts.

**Schritt A: NPCs mit Auslösern – gebaut am 14.12.2026.** Geprüft durch
die Tests (`world/test_npcs.py`, im Contrib `test_sag_zu…`), nicht am
laufenden Server.

- **Sprechen statt fragen** (Entscheidung des Besitzers): Mit NPCs redet
  man über `sag` und `sag zu <wen> <text>`, etwa `sag zu wirt was ist das
  problem im keller`. `sag zu` ist neu im Contrib `german`: Der Name endet
  dort, wo die Wörter nach „zu“ genau eine Person am Ort nennen (längste
  Folge zuerst, nur volle Namen, auch „zum“ und „zur“); sonst ist es
  gewöhnliches Sprechen. Alle im Raum hören es („Char sagt zum Wirt: …“).
- **Auslöser und Abläufe** (`world/npcs.py`; dort steht die Anleitung):
  Ein NPC hat eine Liste von Auslösern, jeder mit Ereignis, Stichwörtern
  und Ablauf. Die Wörter dieser Sprache sind seit dem 20.12.2026 englisch
  (Entscheidung des Besitzers; vorher `angesprochen`, `sagt`, `ablauf=`
  und so weiter). Ereignisse: `addressed`, `said` (alles im Raum),
  `enters`, `receives`, `attacked`. Schritte: `says`, `does`, `wait`,
  `gives`, `attacks`, `calls` (eigene Funktion), dazu `accepts` und
  `completes` für Quests. Bedingungen mit `when=`: `quest_is`, `has`,
  `lacks`. Beim Handel entsprechend `sell(...)` und `buy(...)` mit
  `recipe=`, `steps=`, `duration=`. Beides, auf alles
  Gesagte hören und auf Ansprache, steht jedem NPC offen (Entscheidung
  des Besitzers). Es gilt der erste passende Auslöser; einer ohne
  Stichwörter am Ende ist die Ausweichantwort. Nur ganze Wörter zählen,
  Varianten („keller“, „kellers“) schreibt man einzeln hin.
- **Die Klasse `Npc`** (`typeclasses/npcs.py`) steht auf `Mob`: Werte,
  Ausrüstung, Kampf. Friedlich und nicht angreifbar, bis `greift_an` sie
  umschaltet oder die Klasse `attackable = True` setzt. Beschreibung
  (`desc`) und gelegentliche Sätze (`ambient`, über das Skript der
  Raummeldungen) stehen in der Klasse. Ein besiegter NPC stirbt wie ein
  Gegner; als festes Wesen im Karteneditor wächst er nach.
- **Eigene NPCs** sind Unterklassen in `world/nereid/npcs/<ort>.py` mit
  einem Prototyp in `world/prototypes.py`; im Karteneditor stehen sie in
  der Liste der Gegner. Als Gerüst gibt es `Wirt` (`spawn WIRT`) mit drei
  einfachen Auslösern; Texte und Auslöser schreibt der Besitzer.
- **Regeln der Abläufe:** einer zur Zeit je NPC, was währenddessen
  auslöst, verfällt; nur ein Angriff unterbricht. Geht das Gegenüber aus
  dem Raum, bricht der Ablauf ab. NPCs reagieren nicht auf andere NPCs
  und Gegner. Abläufe liegen im Speicher (`delay`); ein Neustart beendet
  sie.
- **Offen:** ein Gedächtnis je Spieler (wem der Wirt den Auftrag schon
  gab); ein Auslöser, der von Zeit zu Zeit einen ganzen Ablauf startet
  (bisher nur einzelne Sätze über `ambient`); `greift_an` gilt nur dem
  Auslöser, der NPC wird nicht dauerhaft angriffslustig; was ein NPC
  bekommt, behält er (es läge in seiner Leiche).

**Schritt B1: Geld als Ding – gebaut am 14.12.2026.** Geprüft durch die
Tests (`world/test_geld.py`, im Contrib `test_piles…`, `test_gib…`), nicht
am laufenden Server.

- **Geld ist ein Ding mit Betrag** (Entscheidung des Besitzers), nicht
  eine Zahl an der Figur: ein Haufen „300 Lapis“
  (`typeclasses/money.py`, Prototyp `LAPIS`). Kommt ein Haufen an einen
  Ort, an dem schon einer liegt (Inventar, Boden, Leiche), verschmelzen
  sie. `nimm`, `leg` und `gib` mit einer Zahl spalten einen Teil ab:
  `gib wirt 250 lapis` lässt von 1000 noch 750.
- **Die Währung heißt vorerst „Lapis“**; größere Münzen gibt es nicht
  (Entscheidung des Besitzers).
- **Im Contrib `german`:** Die drei Befehle kennen „Haufen“, ein Ding mit
  der Methode `split_off(zahl)`, und benennen, was sie bewegen, vor der
  Bewegung (sonst nennte die Meldung nach dem Verschmelzen die Summe).
  Neu ist `gib <wem> <was>`, der Empfänger zuerst und ohne „an“.
- **Beim Tod** bleibt Geld wie der übrige Besitz in der Leiche
  (Entscheidung des Besitzers); dafür war nichts zu bauen.
- **Erste Quelle** (Entscheidung des Besitzers): Rattensoldaten lassen
  Geld fallen, als Vorlage immer 20 bis 60 Lapis. Beute kann dafür einen
  Betrag von–bis nennen (`Mob.loot`).
- Für Code: `create_money(betrag, ort)` legt Geld hin, `money_of(wer)`
  zählt es. Ein Builder bekommt Geld mit `spawn LAPIS` und
  `set lapis/amount = 500`.
- **Offen:** Geld im Karteneditor als festes Ding hat immer den Betrag 1
  (kein Feld für den Betrag); `plündere` nimmt immer alles.

**Schritt B2: der Wirt als Händler – gebaut am 15.12.2026.** Geprüft
durch die Tests (`world/test_handel.py`), nicht am laufenden Server.
Vorgegeben vom Besitzer am 14.12.2026:

- **Kaufen ist ein Gespräch**, kein Befehl (`Merchant` in
  `typeclasses/npcs.py`, Angebot in `world/handel.py`; dort steht die
  Anleitung):
  1. `sag zu wirt zeig mir dein angebot`: Das Stichwort „angebot“ löst
     aus; der Wirt nennt seine Waren mit Nummer und Preis.
  2. `sag zu wirt will 3` oder `sag zu wirt will eintopf`: bestellen, nach
     Nummer im Angebot oder nach Namen (auch ein Teil davon).
  3. Der Wirt nennt den Preis („Gemüseeintopf: 200 Lapis bitte.“) und
     **wartet 10 Sekunden** (`handel.PAYMENT_WAIT`) auf
     `gib wirt 200 lapis`.
  4. Gezahlt: Er gibt zu viel Gezahltes zurück. Bei zu wenig gibt er das
     Geld zurück, nennt den Preis noch einmal und wartet weiter.
  5. **Erst nach der Zahlung stellt er her** (Entscheidung des Besitzers,
     15.12.2026; vorher umgekehrt), angezeigt in Schritten über die
     Dauer. Eine Ware kann **eigene Schritte** haben; sonst gelten die
     ihres Rezepts, und ohne beides holt er sie hervor. Mitglieder seiner
     Gilde (`guild`, beim Wirt die Köche) sehen die genaue Fassung.
  6. Er sagt seinen Satz und gibt die Ware.
  7. Nicht gezahlt, oder der Gast geht vorher: Die Bestellung verfällt
     („Dann nicht.“), ohne Folgen. Das Beleidigtsein ist gestrichen
     (Entscheidung des Besitzers, 15.12.2026): Es gibt keine verschwendete
     Ware mehr.
  8. Gezahlt und gegangen, bevor die Ware fertig ist: Er macht sie
     fertig, packt sie beiseite (sie liegt in seinem Inventar) und gibt
     sie dem Gast, sobald der zurückkommt und ihn anspricht (Vorschlag
     von Claude). Das übersteht einen Neustart des Servers.
- **Nur der Besteller zahlt.** Alles andere, was man ihm gibt, gibt er
  zurück (Geld wie Dinge), außer ein Auslöser `bekommt` will es haben.
- Er bedient **einen Gast zur Zeit**; wer währenddessen bestellt oder
  nach dem Angebot fragt, hört „Einen Moment.“, und seine Auslöser ruhen.
  Ein Angriff beendet die Bestellung; wer schon gezahlt hat, bekommt
  sein Geld zurück.
- „will“ ohne passende Ware („ich will wissen, was im Keller ist“) geht
  erst an die Auslöser; greift keiner, sagt er „Das habe ich nicht.“
- **Was der Besitzer schreibt:** das Angebot mit Preisen, Schritten und
  Dauern (`wares` in der Klasse des Händlers) und seine Sätze beim
  Handeln (`trade_texts`; die Vorlagen stehen in `Merchant.TRADE_TEXTS`).
  Der Wirt bietet als Vorlage Getränk 30, Nahrung 50 und Gemüseeintopf
  200 Lapis an. Ein Rattensoldat trägt 20 bis 60: Das Verhältnis ist
  noch abzustimmen.
- **Offen:** Das eingenommene Geld sammelt sich beim Händler (in seiner
  Leiche, wenn er stirbt); eine Kasse mit Zweck gibt es noch nicht. Eine
  laufende Bestellung liegt im Speicher: Ein Neustart des Servers
  löscht sie, auch wenn schon gezahlt ist. Mehrere Stück auf einmal lassen sich
  nicht bestellen.
- **Der Ankauf, einfache Fassung – gebaut am 17.12.2026** (KISS,
  Entscheidung des Besitzers): Ein Händler kauft Rohstoffe zu festen
  Preisen (`buys` in seiner Klasse, `handel.ankauf`). `sag zu händler
  ankauf` nennt sie; `gib händler fell` verkauft, auch mehrere auf einmal
  und auch Reste aus `zerlege`. Güte: anderthalbfach und halb
  (`regeln.purchase_price`). Das Gekaufte verschwindet, das Geld entsteht
  neu. Als Gerüst gibt es `Haendler` (`spawn HAENDLER`): Werkzeug im
  Angebot, Rohstoffe im Ankauf, alle Preise Vorlagen. Der Wirt führt
  jetzt Brot (`BROT`, 40 Lapis) statt „Nahrung“.
- **Zurückgestellt:** das Konzept mit Weltkasse, Weltlager, Regalen,
  Preisen nach Bestand und Vermögenssteuer (`docs/wirtschaft.md`).
- Offen in der einfachen Fassung: Heile Ausrüstung kauft der Händler
  nicht, nur Rohstoffe und Reste; Beute muss also erst ein Gildenmitglied
  zerlegen. Bei mehreren Stücken auf einmal kommt je Stück eine Meldung.

**Quests und Naldors Auftrag – gebaut am 20.12.2026.** Geprüft durch die
Tests (`world/test_quests.py`), nicht am laufenden Server.

- **Eine Quest wird einmal beschrieben** (`world/quests.py`, dort steht
  die Anleitung; Inhalte in `world/nereid/quests/<ort>.py`, die Dateien
  stehen in den Einstellungen unter `QUEST_MODULES`): Schlüssel, Titel,
  Ziel, Lohn (`xp`, `lapis`, `items`) und die Texte je Stand.
- **Stand je Figur** (`db.quests`): nie angenommen, `accepted`, `done`
  (Ziel erreicht), `rewarded` (abgeschlossen). Den Lohn gibt es einmal
  je Figur (Entscheidung des Besitzers).
- **Ziel `defeat(prototyp, count)`:** Der Sieg wird gemerkt (Entscheidung
  des Besitzers): Er zählt für jeden, der beteiligt war und die Quest
  angenommen hat (`quests.note_defeat`, gerufen aus `world/kampf.py`).
  Etwas zu bringen braucht kein eigenes Ziel; dafür reicht der Auslöser
  `receives` mit `completes`.
- **NPCs** verweisen nur auf die Quest: Bedingung `quest_is(...)` an den
  Auslösern, Schritte `accepts` und `completes`.
- **Der Befehl `quests`** zeigt laufende Quests mit Titel, Text zum Stand
  und Fortschritt, darunter die abgeschlossenen.
- **Jede Quest gibt Erfahrung** (Entscheidung des Besitzers; ein Test
  prüft es für alle beschriebenen Quests).
- **Naldors Auftrag** (`keller`): Der Wirt heißt Naldor (Prototyp weiter
  `WIRT`, Klasse weiter `Wirt`; „Wirt“ findet ihn als Alias). Wer zusagt
  (`sag zu naldor ich helfe`; Stichwörter „helfe“, „helfen“, „ja“),
  bekommt den Kellerschlüssel. Ersatz gibt es auf „schlüssel“ für jeden,
  der einmal zugesagt hat und gerade keinen trägt, auch nach dem
  Abschluss; so bleibt der Dungeon zugänglich (Entscheidung des
  Besitzers). Erfüllt ist die Quest mit dem Sieg über die Riesenspinne;
  den Lohn gibt Naldor, wenn man ihn danach auf den Keller anspricht:
  als Vorlage 50 Erfahrung, 300 Lapis und eine Flasche Balsamico
  (`BALSAMICO`, bisher ohne Wirkung).
- **Die Riesenspinne** lässt immer den Edelstein fallen und keinen
  Schlüssel mehr; der Händler kauft den Edelstein (Vorlage 100 Lapis).
  Dafür ist „Edelstein“ ein Rohstoff in `regeln.MATERIALS`.
- **Offen:** mehrstufige Quests, Voraussetzungen (Quest B erst nach A),
  Mindeststufen, wiederholbare Quests, weitere Ziele (jemanden
  ansprechen, einen Ort erreichen). Vor der Zusage gibt Naldor keinen
  Schlüssel; wer die Quest nie annimmt, kommt nicht durch die Holztür in
  den Gängen.

### Weg zur spielbaren Fassung (Vorschlag von Claude, 20.12.2026)

Der Besitzer will eine voll spielbare Fassung erreichen und dann ins
Balancing einsteigen. Was dafür fehlt, nach Durchsicht des Codes:

- **Am laufenden Server ausprobiert (geprüft, 20.12.2026,
  Wegwerf-Server):** ein Durchgang per Telnet als neuer Spieler:
  Konto anlegen, Figur erschaffen, bei Naldor und beim Händler kaufen,
  sammeln, kochen (mit Wartezeit und `abbrechen`), eine Ratte besiegen,
  verwerten, Fell verkaufen, Naldors Quest von der Zusage bis zum Lohn,
  Ersatzschlüssel, sterben und die eigene Leiche plündern. Im Protokoll
  des Servers stand kein Fehler. Dabei gefunden und behoben:
  - **Kampf hing fest:** Wer einen Kampf verließ (weggehen oder
    abmelden) und zurückkam, las „Du greifst … schon an“, aber keine
    Runde lief mehr. Jetzt lässt los, wer den Raum oder das Spiel
    verlässt, und ein Ziel ohne laufenden Takt lässt sich neu angreifen.
  - **Mehrere gleiche Dinge** verlangten eine Nummer („ernte 1.
    gemüsevorkommen“, auch bei zwei Broten). `iss`, `trink`, die
    Sammelbefehle, `verwerte`, `zerlege`, `plündere` und `rüste … aus`
    nehmen jetzt das erste (`Command.find`); `plündere` nimmt von
    mehreren Leichen die erste, in der etwas liegt.
  - „Naldor holt Brot hervor.“ nennt die Ware jetzt mit Artikel.
  Dabei gesehen, nicht behoben:
  - **Neue Figuren stehen im „Limbus“** (Evennias Platzhalterraum), ohne
    Ausgang, und kehren nach dem Tod auch dorthin zurück, ohne ihre Habe
    und ohne Weg zur Leiche. Siehe „Der Anfang einer Figur“ unten.
  - Die abgeschlossene Holztür mit der Kennung `kellertuer` liegt in den
    Gängen (Ebene 2); der Vorratskeller selbst ist offen.
  - Evennias deutsche Übersetzung schreibt im Menü „versuche 'help‘“,
    mit zwei verschiedenen Anführungszeichen und dem englischen Wort
    (`evennia/locale/de`, im Fork zu berichtigen).
  - Mit einem Handwerk bei 0 % misslingt fast alles; ob das für Anfänger
    so bleiben soll, gehört ins Balancing.
  Nicht ausprobiert: Gerben, Schmelzen, Schmieden, Nähen, Brauen,
  Hunger und Durst über längere Zeit, mehrere Spieler zugleich.
- **Der Anfang einer Figur – gebaut am 20.12.2026** (Entscheidungen des
  Besitzers vom selben Tag). Geprüft durch die Tests und am
  Wegwerf-Server: eine Elfe erschaffen, in der Geburtsstätte stehen,
  nach Süden in die Wildnis, zur Baumbar laufen, hinein und hinaus.
  - **Kleidung und Schmuck sind etwas anderes als Rüstung** und werden
    zusätzlich getragen, an eigenen Plätzen (`regeln.WEAR_SLOTS`, Klasse
    `Clothing` in `typeclasses/gear.py`): je ein Kleidungsstück an Kopf,
    Armen und Beinen, **zwei am Torso** (etwa Kittel und Jacke), dazu
    **zwei Ringe, zwei Bänder am Handgelenk und eines um den Hals**. Die
    erste Fassung (ein Kleidungsstück je Zone) reichte dem Besitzer
    nicht: Hose, Hemd und Jacke zugleich und Schmuck gingen nicht. Ein
    Stück nimmt den ersten freien Platz seiner Art. `rüste … aus` zieht
    Kleidung an und legt Schmuck an, `entferne` zieht aus oder legt ab;
    von mehreren gleichen Stücken nimmt der Befehl eines, das noch frei
    ist. `ausrüstung` zeigt von Kleidung und Schmuck nur, was getragen
    wird; `spielstand` hat die Zeilen „Kleidung“ und „Schmuck“. Nichts
    davon schützt oder wirkt. Figuren von vorher bekommen die Plätze beim
    nächsten Betreten des Spiels. Vorlagen: `KITTEL`, `JACKE`, `HOSE`,
    `MUETZE`, `RING`, `ARMBAND`, `HALSBAND`. Die Reihenfolge der
    Schichten am Torso hat keine Bedeutung, und mehr als zwei Stücke dort
    gehen nicht; weitere Plätze (Füße, Hände, Gürtel, Umhang) sind eine
    Zeile in `regeln.WEAR_SLOTS`.
  - **Start ohne Ausrüstung:** Eine neue Figur trägt einen Kittel und
    hat zwei Brote, sonst nichts (`chargen.START_ITEMS`). Die Wahl der
    Startausrüstung im Menü ist entfernt.
  - **Geburtsstätten:** je Volk ein Raum des XYZGrid (`BIRTHPLACES` in
    den Einstellungen). Dort beginnt die Figur, und dorthin kehrt sie
    nach dem Tod zurück (ihr Heimatort). Die Karten stehen in
    `world/nereid/karten/geburtsstaetten.json` (Modul
    `world/nereid/geburtsstaetten.py`), je ein einzelner Raum mit
    sachlicher Beschreibung; der Besitzer baut sie im Karteneditor aus.
  - **Platzhalter auf der Karte** (`biome.map`, `portals.py`), je ein
    Tor-Feld, das man von Süden betritt: Geburtsstätte der Menschen bei
    (12, 4) westlich von Furtheim, die der Elfen bei (30, 17) im
    Düsterwald, die **Baumbar** bei (34, 13) am Südrand des Waldes. Der
    Besitzer verschiebt sie.
  - **Auf der VM nötig:** `evennia xyzgrid add
    world.nereid.geburtsstaetten`, `evennia xyzgrid spawn`, `evennia
    reload`.
  - Dabei gefunden und behoben: Ein Zugang zu einem Raum mit eigener
    Klasse (die Baumbar ist ein `Bretterraum`) bekam beim Serverstart
    keinen Ausgang zurück, weil die Suche nach dem Raum nur Klassen
    fand, deren Modul schon geladen war (`find_place_room` sucht jetzt
    über die Marken der Koordinate).
  - Figuren von vorher behalten ihren alten Heimatort (den Limbus).
  - Evennias Contrib `clothing` wird nicht benutzt (geprüft am Code):
    ein zweites Trage-System, Befehle und Meldungen englisch und fest im
    Code, Zusammenstoß mit `german` bei „Du siehst“.
- **Leben in der Wildnis, erster Teil – gebaut am 20.12.2026.** Geprüft
  durch die Tests (`world/test_wildnis.py`) und am Wegwerf-Server: 30
  Büsche und 15 Stellen mit Pilzen wuchsen, blieben über ein Neuladen
  erhalten, Pilze gesammelt und gegessen.
  - **Der Verwalter der Bestände kennt die Wildnis.** Ein Bestand der
    Wildnis steht in der Welt selbst (`world/nereid/bestaende.py`,
    gebaut mit `bestaende.wild_stock`); sein Revier ist ein Biom oder
    eine Region der Karte. Gesetzt wird auf ein zufälliges Feld davon,
    auf dem gerade kein Spieler steht. Zählen, Nachwachsen und das
    Melden eines Todes sind dieselben wie in den Orten.
  - **Freie Vorkommen:** Ein Vorkommen ohne Gilden sieht jeder
    (`guild_member` in `server/conf/lockfuncs.py`), und jeder sammelt es
    mit **`sammle`**, ohne Probe und Werkzeug. Es gibt mehrere Stücke
    her (`amount`). `BEERENBUSCH` gibt drei Beeren (je 6 Sättigung),
    `PILZE` zwei Pilze (je 10).
  - **Das Feld zeigt, was dort wächst,** als Satz wie in den Orten
    („Hier wachsen Pilze: Pilze.“). Vom Nachbarfeld aus sieht man es
    nicht (Entscheidung des Besitzers).
  - **Vorlage für die Dichte:** 30 Beerenbüsche auf Wiese (etwa einer je
    15 Felder), 15 Stellen mit Pilzen im Wald (etwa eine je 8 Felder),
    Nachwachsen nach 10 Minuten.
  - Offen: Die Sätze „Hier wachsen Beeren: Beerenbusch.“ sind hölzern;
    die Texte der Arten stehen in `world/vorkommen.py` und sind Sache
    des Besitzers. Freies Trinken gibt es nicht; Getränke kauft man bei
    Naldor.
- **Das erste Geld: schwache Kobolde im Wald – gebaut am 20.12.2026**
  (Entscheidung des Besitzers: Tiere tragen kein Lapis, Kobolde schon;
  es muss eine sehr schwache Sorte geben, die man mit Fäusten schafft).
  Geprüft durch die Tests und am Wegwerf-Server: eine Elfe ohne Waffe
  und Rüstung besiegte einen Kobold in sieben Runden, verlor drei
  Trefferpunkte und plünderte 8 Lapis.
  - `Kobold` in `typeclasses/mobs.py` (Prototyp `KOBOLD`): 4
    Trefferpunkte, Nahkampf 20 %, Ausweichen 10 %, Hieb 1W2, greift
    nicht von selbst an, 3 Erfahrung, immer 3 bis 8 Lapis in der Leiche.
    Er ist kein Tier: Es gibt nichts zu verwerten.
  - Bestand in `world/nereid/bestaende.py`: zehn Kobolde im Wald, Ersatz
    nach 5 Minuten. Alle Zahlen sind Vorlagen.
  - Leichen in der Wildnis bleiben auf ihrem Feld und lassen sich dort
    plündern (geprüft).
  - Der Text des Kobolds in `world/gegnertexte.py` ist eine sachliche
    Vorlage ohne Raummeldungen.
  - Offen: stärkere Sorten von Kobolden.
- **Vorkommen der Gilden und Tiere in der Wildnis – gebaut am
  21.12.2026.** Geprüft durch die Tests (`world/test_wildnis.py`,
  `world/test_gegner.py`) und am Wegwerf-Server: Alle sechs Bestände
  standen in voller Zahl und nur in ihrem Biom. Eine neue Figur sah das
  Holz ohne Gilde nicht („Hier stehen Bäume.“) und hatte `hacke` nicht;
  als Mitglied der jeweiligen Gilde Holz gehackt, Erz geschürft (ein
  Patzer, nichts gewonnen), Kräuter gepflückt, Gemüse geerntet. Einen
  Hasen mit der Faust besiegt (sechs Runden, kein Schaden genommen), ein
  Wildschwein mit der Axt (zehn Runden, 3 Schaden genommen); beide
  Leichen waren leer, als Jäger verwertet, die Felle beim Händler
  verkauft. Im Protokoll des Servers stand kein Fehler.
  - **Bestände** in `world/nereid/bestaende.py` (die Wildnis hat 443
    Felder Wiese, 124 Wald, 97 Fels, 36 Moor): 12 Holzvorkommen im Wald,
    10 Erzvorkommen im Fels, 6 Kräutervorkommen im Moor, 20
    Gemüsevorkommen auf Wiese, Nachwachsen je nach 10 Minuten; 20 Hasen
    auf Wiese (Ersatz nach 5 Minuten), 6 Wildschweine im Wald (nach 10).
  - **`Hase`** (Prototyp `HASE`): 3 Trefferpunkte, Nahkampf 15 %,
    Ausweichen 40 %, Biss 1W2, 2 Erfahrung, gibt ein `HASENFELL`.
    **`Wildschwein`** (`WILDSCHWEIN`): Stufe 2, 11 Trefferpunkte,
    Nahkampf 45 %, Ausweichen 30 %, Hauer 1W6, 14 Erfahrung, gibt ein
    `WILDSCHWEINFELL`. Beide greifen nicht von selbst an und tragen
    nichts; die Felle sind Rohstoff Fell.
  - **Felle sind keine Beute:** `plündere` findet in der Leiche eines
    Tiers nichts. Das Fell entsteht erst durch `verwerte`, und den
    Befehl hat nur die Jägergilde (mit Jagdmesser oder Dolch).
  - Alle Zahlen und Texte („Ein Hase.“, „Ein Wildschwein.“) sind
    Vorlagen. Fleisch gibt es weiter nicht (Entscheidung des Besitzers,
    21.12.2026: weglassen).
  - Offen: Tiere bleiben auf ihrem Feld stehen und fliehen nicht. Die
    Sätze der Arten in der Wildnis („Hier lässt sich Holz schlagen:
    Holzvorkommen.“) sind die Platzhalter aus `world/vorkommen.py`.
- **Einer Gilde beitreten: die Gildenmeister – gebaut am 20.12.2026.**
  Geprüft durch die Tests (`world/test_gilden.py`) und am
  Wegwerf-Server: zum Gildenmeister der Köche gegangen, im Gespräch
  beigetreten, danach `koche` und die Handwerke in `fertigkeiten`.
  - **Beitritt im Gespräch:** `sag zu gildenmeister ich will beitreten`
    (Stichwörter „beitreten“, „beitritt“, „aufnehmen“, „aufnahme“,
    „mitglied“, „ja“). Höchstens zwei Gilden (`regeln.MAX_GUILDS`,
    `regeln.join_problem`, `Character.join_guild`). Von da an hat die
    Figur die Befehle der Gilde und sieht ihre Vorkommen.
  - **`GuildMaster`** (`typeclasses/npcs.py`): ein NPC mit einer Gilde
    und einer Vorlage von Auslösern (`guild_master_triggers`), friedlich
    und nicht angreifbar. Je Gilde eine Klasse in
    `world/nereid/npcs/gilden.py`; eigene Sätze bekommt ein Meister,
    indem seine Klasse `triggers` selbst setzt. Alle heißen
    „Gildenmeister“ („Meister“ findet sie auch); welche Gilde es ist,
    sagen sie und ihre Beschreibung.
  - Neu in der Auslösersprache: der Schritt `joins(gilde)`, die
    Bedingungen `member_of(gilde)` und `can_join(gilde)`.
  - **Feste Plätze in der Wildnis** über den Verwalter der Bestände
    (`bestaende.wild_fixed`, Einträge in `world/nereid/bestaende.py`):
    Fehlt ein Meister, kommt er auf sein Feld zurück. Platzhalter, die
    der Besitzer verschiebt: Jägergilde (28, 15) im Düsterwald,
    Schneider (22, 5) östlich von Furtheim, Schmiede (26, 4), Köche
    (35, 12) neben dem Eingang der Baumbar, Alchemisten (30, 8).
  - Offen: Austreten gibt es nicht; die Wahl gilt für immer. Der
    Beitritt kostet nichts und hat keine Voraussetzung.
- **Durchgang als Neuling (geprüft, 21.12.2026, Wegwerf-Server):** Ein
  frisch erschaffener Mensch, von der Geburtsstätte bis zum ersten Dolch
  und zur ersten Ratte im Keller, ohne Hilfe eines Builders (nur Naldor
  und der Händler waren vorher in die Baumbar gestellt). Kein Fehler im
  Protokoll des Servers. Der Ablauf: Beeren gesammelt, drei Kobolde im
  Wald westlich der Geburtsstätte mit der Faust besiegt, quer über die
  Karte zum Düsterwald, beim Gildenmeister der Jägergilde beigetreten,
  Pilze gesammelt, acht weitere Kobolde, in der Baumbar Naldors Quest
  angenommen und den Dolch gekauft, im Keller eine Ratte besiegt,
  verwertet und das Fell verkauft.
  - **Zahlen:** elf Kobolde brachten 62 Lapis in etwa 20 Minuten. Nach
    einer halben Stunde mit rund 60 Schritten stand die Sättigung bei
    81, das Wasser bei 71 („durstig“). Die Figur hatte 54 % im
    waffenlosen Kampf (30 Punkte bei der Erschaffung) und verlor in elf
    Kämpfen keinen Trefferpunkt; eine Figur ohne diese Punkte braucht
    länger (die Elfe vom 20.12. sieben Runden für einen Kobold).
  - **Hakstellen:**
    - Ein Neuling erfährt nirgends, was er tun kann: Die Geburtsstätte
      sagt nichts, und `hilfe` listet deutsche und englische Befehle
      durcheinander.
    - **Durst:** Es gab kein freies Trinken. Nach dem Kauf des Dolchs
      blieben 2 Lapis; ein Getränk kostet 30. Behoben am 21.12.2026,
      siehe „Freies Trinken“.
    - **Die Gilde nützt in der Wildnis nichts:** Als Jäger fand die Figur
      dort nichts zu hacken und nichts zu verwerten. Vorkommen der Gilden
      und Tiere gibt es nur, wo der Besitzer sie in Karten einträgt; in
      der Wildnis könnten sie über `world/nereid/bestaende.py` wachsen.
      Behoben am 21.12.2026, siehe „Vorkommen der Gilden und Tiere in
      der Wildnis“.
    - `gib händler pilz` fragte bei zwei gleichen Pilzen nach einer
      Nummer; behoben im Contrib (peddn/evennia#20).
    - Zwei Bestände können auf demselben Feld landen (zwei Büsche, zwei
      Kobolde); das stört nicht.
    - Lange Wege tippt man Schritt für Schritt; eine Karte der Wildnis
      sieht der Spieler nicht.
- **Freies Trinken – gebaut am 21.12.2026** (Vorschlag von Claude, vom
  Besitzer angenommen). Geprüft durch die Tests und am Wegwerf-Server.
  `trink wasser` trinkt, wo Wasser in Reichweite ist, bis der Durst
  gestillt ist; es kostet nichts.
  - **In der Wildnis** an einem See: auf dem Feld selbst oder einem der
    acht Nachbarfelder (`Biome.drinkable`, `WorldDefinition.has_water`).
    In Nereid sind das 36 von 736 begehbaren Feldern, alle am See in der
    Mitte der Karte. Flüsse kennt die Karte nicht.
  - **In Orten** in jedem Raum mit dem Attribut `drinking_water`, etwa
    einem Brunnen: `set here/drinking_water = True`. Ein Feld dafür im
    Karteneditor gibt es noch nicht.
  - Trägt die Figur etwas, das „Wasser“ heißt, trinkt sie das.
  - Offen: Vom See zur Geburtsstätte der Menschen und in den Düsterwald
    sind es einige Felder; ob das fürs Balancing reicht oder weitere
    Wasserstellen nötig sind, zeigt das Spielen. Die Beschreibung eines
    Feldes sagt nicht eigens, dass man hier trinken kann; man sieht den
    See als Nachbarfeld.
- **Beute zu Geld:** Der Händler kauft nur Rohstoffe und Reste. Wer in
  keiner passenden Gilde ist, kann die Ausrüstung der Gegner nicht zu
  Geld machen.
- **Magie:** Es gibt Magiepunkte und die Fertigkeit, aber keinen Zauber.
  Für die spielbare Fassung weglassen oder ein Minimum bauen?
- **Inhalte des Besitzers** (Karteneditor und Texte): Naldor und der
  Händler stehen noch in keinem Raum; Werkstätten (Feuerstelle, Esse,
  Gerbbottich) und Bestände von Vorkommen fehlen in den Karten; mehr
  Rezepte und Ausrüstung zum Kaufen.

**Zurückgestellt (20.12.2026):** ein Gedächtnis der NPCs je Figur
jenseits der Quests. Vorschlag von Claude dazu: Merker, die ein Ablauf
setzt und eine Bedingung abfragt (`remembers("x", seconds=…)`,
`forgets`, `knows`, `knows_not`), je NPC-Art an der Figur gespeichert,
auf Wunsch mit gemeinsamem Namensraum für mehrere NPCs; Zähler und
Ansehen später. Ebenfalls zurückgestellt: das Konzept der Wirtschaft
(`docs/wirtschaft.md`).

### Fahrplan

Immer nur eine Baustelle, jede erst auf sein Wort, die nächste erst, wenn
die vorige gemergt ist (Vorschlag von Claude vom 12.12.2026).

1. Gilden (Paket 4, Schritt 1) – gebaut (#61).
2. Vorkommen und Sammelbefehle (Paket 4, Schritt 2) – gebaut (#62, #63);
   die Inhalte (Arten, Vorkommen, Erträge, Bestände) sind einfache
   Vorlagen, die der Besitzer überschreibt (`docs/rohstoffe.md`,
   Abschnitt „Vorkommen“).
3. Hunger und Durst (Paket 6) – gebaut (#64); Beschreibung unten.
4. Wirkungen von Essen und Tränken (Paket 7) – gebaut (#64); Beschreibung
   unten.
5. Herstellen (Paket 4, Schritt 3) – gebaut (#66), dazu der Ablauf mit
   Dauer; Beschreibung unten. Rezepte, Werkzeug, Werkstätten, Dauern und
   die Meldungen der Schritte sind einfache Vorlagen, die der Besitzer
   überschreibt.
6. **Händler und Wirt:** einfache Nahrung, einfache Rohstoffe und
   Werkzeug, teuer; die Grundstufe für alle, die nicht handeln können.
   Plan oben unter „NPCs und Wirtschaft“: NPCs, Geld und der Wirt als
   Verkäufer sind gebaut; der Ankauf und weitere Händler fehlen.

**Herstellen (Paket 4, Schritt 3, gebaut am 14.12.2026).** Geplant und
entschieden am selben Tag. Geprüft durch die Tests
(`world/test_herstellen.py`), **nicht** am laufenden Server ausprobiert;
die Tests ersetzen den Zeitgeber bis auf An- und Abmelden, das echte
Warten ist also ungeprüft.

- **Verben** (`regeln.CRAFTING`, `commands/herstellen.py`): Je Gilde ein
  Herstellungshandwerk, aber womöglich mehrere Verben; jedes Rezept gehört
  zu einem Verb. Ohne Argument zeigt ein Verb seine Rezepte (Zutaten,
  Werkzeug, Werkstatt); mit Namen (`koche eintopf`, ein Teil des Namens
  genügt) stellt es her. Befehle nur für Mitglieder
  (`regeln.guild_lock`).

  | Gilde | Verben | Handwerk (`regeln.CRAFTS`) |
  |---|---|---|
  | Jägergilde | `gerbe` (Leder), `fertige` (Bögen, Schleuder) | Jagdhandwerk (`huntcraft`) |
  | Schneider | `nähe` | Schneidern (`tailoring`) |
  | Schmiede | `schmelze` (Eisen), `schmiede` (Waffen, Rüstung) | Schmieden (`smithing`) |
  | Köche | `koche` | Kochen (`cooking`) |
  | Alchemisten | `braue` | Alchemie (`alchemy`) |

- **Rezepte** (`world/rezepte.py`): je Rezept eine kleine Klasse auf der
  gemeinsamen Klasse `Recipe` (Evennias Contrib
  `game_systems/crafting`; Einstellung `CRAFT_RECIPE_MODULES`). Ein neues
  Rezept ist eine neue Klasse dort mit Verb, Zutaten, Werkzeug, Werkstatt
  und Prototyp des Erzeugnisses; das Verb zeigt es von selbst an. Mit
  `penalty` bekommt ein schwieriges Rezept einen Abschlag auf die Probe
  (noch von keinem benutzt). Alle Rezepte der eigenen Gilde sind von
  Anfang an bekannt.

  | Verb | Rezept | Zutaten | Werkzeug, Werkstatt |
  |---|---|---|---|
  | `gerbe` | Leder | 1 Fell | Gerbbottich |
  | `fertige` | Kurzbogen | 2 Holz, 1 Leder | Jagdmesser |
  | `nähe` | Lederwams | 3 Leder | Nähnadel |
  | `schmelze` | Eisen (ein Eisenbarren) | 2 Eisenerz | Esse |
  | `schmiede` | Dolch | 1 Eisen | Schmiedehammer, Esse |
  | `koche` | Gemüseeintopf | 2 Gemüse | Kochtopf, Feuerstelle |
  | `koche` | Kräutersuppe (Wirkung: Hunger wächst eine Stunde halb so schnell) | 1 Gemüse, 1 Kraut | Kochtopf, Feuerstelle |
  | `braue` | Heiltrank | 2 Kraut | Kessel |

- **Eingaben:** Das Rezept bekommt alles, was die Figur trägt, und aus
  dem Raum nur die Werkstätten des Rezepts; ein Werkzeug am Boden zählt
  also nicht. Fehlt etwas, nennt die Meldung alles Fehlende („Dafür fehlt
  dir noch: 1× Gemüse, Kochtopf, Feuerstelle.“), und nichts beginnt.
  Verbraucht wird nur, was das Rezept braucht.
- **Ablauf mit Dauer** (Idee des Besitzers, 14.12.2026; `Making` in
  `commands/herstellen.py`): Ein Rezept läuft in Schritten ab, in
  gleichen Abständen über seine Dauer verteilt (`duration`; Vorlage
  `regeln.CRAFT_DURATION` = 10 Sekunden, Kurzbogen, Lederwams und Dolch
  20). Der erste Schritt kommt sofort; erst nach dem letzten Abstand
  würfelt das Rezept die Probe auf das Handwerk (`Character.craft_test`),
  verbraucht die Zutaten und erzeugt das Stück. Der Vorgang hängt an der
  Figur (`ndb.making`) und läuft über Evennias `delay`; ein Neustart des
  Servers beendet ihn, ohne dass etwas verbraucht ist.
- **Meldungen je Schritt in drei Fassungen** (Entscheidung des Besitzers,
  14.12.2026): für den Hersteller; für Mitglieder der Gilde des Verbs im
  Raum, die genau sehen, was geschieht („Char gibt Gemüse und Kräuter in
  den Topf.“); für alle anderen nichtssagend („Char gibt etwas in einen
  Topf.“). `rezepte.STEPS` hält je Verb eine Folge als Vorlage; ein
  Rezept nennt mit `steps` eine eigene. `{zutaten}` wird zu den
  Rohstoffen des Rezepts, `{erzeugnis}` zum Namen des Erzeugnisses. Die
  Texte schreibt der Besitzer.
- **Erfahrung für die Stufe** (Entscheidung des Besitzers, 14.12.2026):
  Herstellen bringt sie, Sammeln und Verwerten nicht. Jedes Rezept hat
  wie ein Gegner einen Wert (`xp_value`) und eine Stufe (`level`);
  Erfahrung gibt es nur für Gelungenes (Erfolg, kritischer Erfolg), und
  je Stufe, die die Figur über dem Rezept steht, zwei Zehntel weniger,
  mindestens ein Zehntel (`regeln.recipe_xp`, dieselbe Rechnung wie
  `xp_award`). Vorlage: Leder, Eisen, Gemüseeintopf 2; Kräutersuppe,
  Heiltrank 3; Kurzbogen, Lederwams, Dolch 4; alle Stufe 1. Zum
  Vergleich: Eine Ratte ist 5 wert. Die Erfahrung im Handwerk selbst
  (`regeln.CRAFT_XP`) bleibt davon unberührt.
- **Abbruch:** mit `abbrechen` (auch `brich ab`), beim Weggehen, im Kampf
  und wenn vor einem Schritt Zutat, Werkzeug oder Werkstatt fehlt. Die
  Zutaten bleiben erhalten. Währenddessen gehen alle anderen Befehle;
  nur ein zweites Herstellen nicht. Kampf und Fehlendes fallen erst beim
  nächsten Schritt auf, Weggehen sofort.
- **Zwei Eigenheiten des Contribs, die `Recipe` ausgleicht:** Erlaubt man
  überzählige Eingaben (`exact_consumables = False`), meldet das Contrib
  Fehlendes gar nicht; und es ruft `post_craft` auch nach einer
  gescheiterten Prüfung auf und hält dann alle Rohstoffe der Figur für
  Zutaten (mit `consume_on_fail` wären sie alle weg). Deshalb prüft
  `Recipe.pre_craft` selbst (`regeln.missing_inputs`) und verbraucht erst,
  wenn alles da war.
- **Güte wie beim Sammeln** (`regeln.GATHER_QUALITY`): kritisch
  erstklassig, Erfolg normal, Fehlschlag minderwertig, Patzer nichts; die
  Zutaten sind immer verbraucht. Bei Essen und Tränken wirkt die Güte
  (`regeln.with_quality`): erstklassig 1,5-fach, minderwertig halb, auf
  `nutrition`, `hydration`, `restores` und die Dauer von `effect`,
  kaufmännisch gerundet. Bei Ausrüstung vorerst nur der Name. Wer ein
  Handwerk bei 0 % hat, schafft wie beim Sammeln nur Minderwertiges.
- **Werkzeug** (Marke in `crafting_tool`, trägt man bei sich;
  `regeln.CRAFT_TOOLS`): `KOCHTOPF`, `KESSEL`, `NAEHNADEL`,
  `SCHMIEDEHAMMER`; als Jagdmesser zählt der Dolch. **Werkstätten** (Ding
  im Raum, nicht mitzunehmen; `regeln.WORKSHOPS`): `FEUERSTELLE`, `ESSE`,
  `GERBBOTTICH`. Beides vorerst nur per `spawn` oder als festes Ding im
  Karteneditor (sie stehen dort in der Liste der Dinge), bis es Händler
  gibt.
- **Rohstoffe:** Der Fledermausflügel ist jetzt Fell; Leder (`LEDER`)
  entsteht durch `gerbe`, Eisen (`EISEN`, ein Eisenbarren) durch
  `schmelze`. `zerlege` liefert weiter Leder und Eisen: Ein zerlegtes
  Stück zählt als eine Einheit seines Rohstoffs.
- **Offen und Annahmen von Claude:**
  - Herstellen zehrt an Hunger und Durst so viel wie die Dauer des
    Rezepts in Sekunden (Vorschlag von Claude, vom Besitzer angenommen),
    zusätzlich zur Zeit, die dabei ohnehin vergeht.
  - Die genaue Fassung der Meldungen nennt die Rohstoffe des Rezepts
    („Kräuter“), nicht die einzelnen Dinge („Sanguon“): Welche Dinge
    verbraucht werden, steht erst am Ende fest. Sobald es benannte
    Kräuter gibt, wäre das nachzuziehen.
  - Während des Herstellens kann man weiter sammeln, verwerten, essen
    und sich ausrüsten; ob das so bleiben soll, ist offen.
  - Die Güte der Zutaten spielt keine Rolle, und welche von mehreren
    passenden Zutaten verbraucht wird, lässt sich nicht steuern: Auch ein
    erstklassiges Holz oder ein zerlegtes Stück kann draufgehen.
  - Die Beschreibung des Heiltranks nennt Zahlen (3 Trefferpunkte, eine
    Minute); bei einem erstklassigen oder minderwertigen stimmen sie
    nicht. Die neuen Speisen nennen deshalb keine Zahlen.
  - Fledermausflügel, die schon im Spiel liegen, tragen weiter die Marke
    `leder`; nur neue sind Fell.
  - Die Schneider haben noch keine eigene Quelle (Stoff fehlt, Leder
    kommt von der Jägergilde); offen in `docs/rohstoffe.md`.
  - Für `fertige` gibt es erst den Kurzbogen (Langbogen und Schleuder
    fehlen), für `schmiede` nur den Dolch; Werkzeug lässt sich noch nicht
    herstellen.

**Hunger und Durst (Paket 6, gebaut am 12.12.2026).** Was der Besitzer
entschieden hat, steht unter „Entschieden“ (12.12.2026). So ist es gebaut:

- Zwei Vorräte an der Spielerfigur, Sättigung (`food`) und Wasser
  (`water`), je 0 bis 100, als Gauge-Traits aus Evennias Contrib `traits`
  (`Character.need`; eine Figur von vorher bekommt sie beim ersten Zugriff
  voll). Gegner haben keine.
- **Zeit:** Den Verbrauch rechnet der Trait selbst über seine `rate`.
  Satt hält 30 Minuten, ausgehungert nach 2 Stunden; Durst anderthalbmal so
  schnell (durstig nach 20, ausgedörrt nach 80 Minuten). Zahlen in
  `regeln.NEEDS`. Nur solange jemand die Figur spielt: `at_post_puppet`
  stellt die Uhr an, `at_post_unpuppet` hält sie an (`pace_needs`).
  Haken in Evennia: Die Uhr eines Gauge-Traits läuft nicht, solange der
  Stand an einem Rand liegt; ein voller Vorrat würde nie sinken. Deshalb
  geht der Trait bis 101, und „voll“ ist 100.
- **Taten** (`regeln.NEED_ACTIONS`, `Character.spend`): Gehen kostet so viel
  wie 5 Sekunden, Sammeln und Verwerten wie 1 Minute, jede Kampfrunde wie
  6 Sekunden; Dauerkampf zehrt also dreimal so schnell.
- **Umgebung:** Faktor je Vorrat am Raum, Attribut `need_factors`, etwa
  `set here/need_factors = {"water": 2}` für doppelten Durst. Gilt ab dem
  Betreten. Offen: ein Feld dafür im Karteneditor (Raum oder Vorlage) und
  ob das Wetter der Wildnis mitspielt.
- **Stufen:** satt, hungrig (90 %), sehr hungrig (75 %), ausgehungert
  (50 %); kein Durst, durstig, sehr durstig, ausgedörrt. Hunger senkt
  Stärke, Konstitution und Gewandtheit, Durst Intelligenz, Seelenkraft und
  Charisma, über den Multiplikator `mult` der Charakteristiken;
  Fertigkeiten, Trefferpunkte, Magiepunkte und Schadensbonus folgen von
  selbst. Ein Zeitgeber prüft alle 30 Sekunden (`check_needs`), Taten und
  Essen sofort; eine Meldung gibt es nur beim Wechsel der Stufe.
  `spielstand` zeigt die Stufen.
- **Essen und Trinken:** `iss <ding>` und `trink <ding>`
  (`commands/versorgung.py`); ein Ding sättigt um sein Attribut
  `nutrition` und stillt Durst um `hydration`. Platzhalter `NAHRUNG` und
  `GETRAENK` (je 40), vorerst nur mit `spawn` oder als festes Ding im
  Editor. Kaufen (Händler, Wirt) und Herstellen (Köche) kommt später.
- Ungeprüft: was beim Herunterfahren des Servers mit einer gespielten
  Figur geschieht (ob die Uhr anhält wie beim Abmelden).

**Wirkungen von Essen und Tränken (Paket 7, gebaut am 12.12.2026).** Was
der Besitzer entschieden hat, steht unter „Entschieden“ (12.12.2026). So
ist es gebaut:

- Ein Ding kann im Attribut `effect` eine Wirkung tragen: Name, Dauer und
  was sie tut (`stats`: Zuschlag auf Charakteristiken oder Fertigkeiten;
  `needs`: Faktor für das Tempo von Hunger oder Durst; `regen`: Punkte
  alle 10 Sekunden). Aufbau in `regeln.py` bei `EFFECT_SLOTS`. Sofort
  wirkt `restores` (etwa `{"hp": 3}`), ohne Platz.
- Jede Wirkung ist ein Buff aus Evennias Contrib `rpg/buffs`
  (`world/wirkungen.py`), mit dem kleingeschriebenen Namen des Dings als
  Schlüssel. `Character.take_effect` gibt sie; höchstens drei zugleich.
  Läuft die Wirkung desselben Dings schon, läuft sie unverändert weiter
  (nicht über `refresh = False`: Das Contrib setzt dabei die Startzeit
  neu und verlängert sie doch).
- Buffs ändern keinen Wert von selbst. `Character.refresh_effects`
  schreibt bei Beginn, Ende und Pause einer Wirkung die Summe der
  Zuschläge in das Feld `mod` der Charakteristiken und Fertigkeiten;
  Hunger und Durst wirken weiter über `mult`, also
  (Grundwert + Zuschlag) × Anteil. Das Tempo von Hunger und Durst
  rechnet `_need_factor` aus Raum und Wirkungen.
- Nur Spielzeit: Der BuffHandler hat `autopause`; beim Abmelden pausiert
  er die Wirkungen, beim Anmelden laufen sie weiter. Dafür entsteht er
  schon in `at_init`.
- `iss` und `trink`: Essbar ist, was `nutrition` hat, trinkbar, was
  `hydration` hat, auch mit 0. Die Sperre bei vollem Vorrat gilt nur, wenn
  das Ding ihn auch füllt (`regeln.is_full`). Im Kampf braucht man eine
  freie Hand (`Character.free_hands`). Sind alle Plätze belegt: „Du spürst
  keine weitere Wirkung.“
- `spielstand` zeigt „Wirkungen: gestärkt (noch 42 Min)“.
- Vorlagen: `KRAFTMAHLZEIT` (Stärke +1 und halber Hunger für eine Stunde)
  und `HEILTRANK` (sofort 3 TP, dann eine Minute lang alle 10 Sekunden
  1 TP, stillt keinen Durst). Namen, Texte und Zahlen überschreibt der
  Besitzer.

**Kleine offene Punkte:** eine Meldung, wenn ein Gegner erscheint; ein
Befehl für Builder, der Bestände, Wartezeiten und den Plan der Resets
zeigt (Name entscheidet der Besitzer); Gegner, die umherlaufen (nur im
Revier); eine Probe beim Klettern. Der Wirt steht jetzt im Fahrplan.

**Für später:** Bestände und Vorkommen in der Wildnis (feste Objekte,
`preserve_items` an; vorher am Server prüfen, siehe Paket 2); die Wildnis
im Editor (Biome und Regionen malen, mit `BrushPicker` und
`ColorLegend`); Furtheim und der Wachturm als Kartendateien; eine Anzeige
für `git` im Editor.

**Auf der VM nach einem Mergen:** `git status`; liegen geänderte Dateien
herum (meist die Karte), erst `git stash`, nach dem Holen `git stash
pop`. Dann `git switch main && git pull`; hat sich der Editor geändert,
in `tools/karteneditor` `npm ci` und `npm run build`; dann `evennia
reload`, bei neuen Adressen der Webseite oder geänderten Einstellungen
`evennia reboot`. Karten bringt er mit dem Knopf „Ins Spiel bringen“ ins
Spiel (von Hand: `evennia xyzgrid add world.nereid.baumbar`,
`evennia xyzgrid spawn`, `evennia reload`).

**Fehlersuche, die sich am 11.12. bewährt hat:** Bei Problemen im Spiel
erst Daten holen, nicht raten: `examine here`, die Zeilen zum Thema aus
`server/logs/server.log` (auf die Zeitstempel achten), und für den Reset
eine `py`-Zeile, die `reset.territories()`, `reset.collect_resets()`,
das Revier des Raums und `GLOBAL_SCRIPTS.bestaende.db.next_reset`
ausgibt. Kann Evennia eine Klasse beim Start nicht laden, nimmt es still
`DefaultObject`; der Grund steht im Log.

**Arbeitsweise, die sich bewährt hat:**

- Jede Änderung am Spiel auch am laufenden Wegwerf-Server ausprobieren:
  Kopie des Repositorys in den Scratchpad (ohne `node_modules`, `.git`,
  Datenbank), `evennia migrate`, mit `EVENNIA_SUPERUSER_USERNAME` und
  `EVENNIA_SUPERUSER_PASSWORD` starten, den Editor im Browser des
  Containers (Playwright) bedienen, im Spiel mit `tools/play.py` und
  `MURIAS_PASSWORT` nachsehen. Die Anmeldeseite der Webseite lädt
  Bootstrap und jQuery von fremden Servern; diese Fehler in der Konsole
  sind nicht die des Editors.
- So wie auf der VM prüfen: erst den alten Stand ins Spiel, dann den neuen
  darüber, und **zweimal** „Ins Spiel bringen“. Zwei Fehler hat erst das
  gezeigt (alte Daten in der Datenbank; doppelte Ausgänge, weil
  `evennia xyzgrid spawn` als eigener Prozess nicht alle Klassen geladen
  hatte).
- Evennia schreibt Marken (Tags) klein; `spawn` ersetzt bei `tags` und
  `attrs` im Prototyp alles, und lässt Werte stehen, die im Prototyp
  fehlen. Deshalb setzen Räume ihre Marke selbst (`at_object_post_spawn`)
  und Prototypen nennen alle Angaben, auch leere.

**Das Figurensystem** aus der älteren Fassung des Spiels ist eingebaut;
die folgenden Punkte beschreiben es Stufe für Stufe.

- **Der alte Code** liegt unverändert auf dem Branch `archiv/alte-fassung`
  im Ordner `alt/` (nicht nach `main` mergen). Nachlesen mit
  `git show origin/archiv/alte-fassung:alt/<pfad>`. Der Besitzer hat
  erlaubt, ihn beim Einbau zu verbessern und Doppeltes zusammenzufassen.
- **Lizenz (geprüft am Text des SRD, Fassung 1.2):** CC BY 4.0. Der
  Quellenvermerk steht wörtlich im `README.md` und muss dort bleiben.
  Benutzt wird nur das SRD, nichts aus dem gedruckten Regelbuch. Der Name
  „OpenQuest“ darf außerhalb des Vermerks nicht im Spiel auftauchen
  (Spielname, Begrüßung, Hilfetexte); Logo und Spielwelt des Regelwerks
  sind tabu.
- **Stufe 1 ist gebaut** (Werte, Erschaffung, Anzeigebefehle) und am
  laufenden Server ausprobiert (geprüft, 07.12.2026, Wegwerf-Server):
  - `world/regeln.py` – Formeln, Probe, Völker, Punkteregeln; reine
    Funktionen. Hier stehen alle Zahlen an einer Stelle.
  - `world/traits.py` und `typeclasses/characters.py` – die Werte an der
    Figur, mit Evennias Contribs `rpg/traits` und `rpg/dice`.
  - `world/chargen.py` – Menü: Begrüßung → Volk → Charakteristiken →
    Abwehr → Kampf → Name → Bestätigung → Ende.
  - `commands/werte.py` – `charakteristiken` (`char`), `attribute`
    (`attr`), `fertigkeiten` (`fert`), dazu `spielstand` (`sp`) als
    Übersicht in wenigen Zeilen.
- **Stufe 2 ist gebaut** (Ausrüstung und Waffen) und am laufenden Server
  ausprobiert (geprüft, 07.12.2026, Wegwerf-Server):
  - `typeclasses/gear.py` – `Gear`, `Weapon`, `Shield`, `Armour`; die
    Werte stehen in Attributen mit Vorgaben.
  - `world/prototypes.py` – 13 Waffen und 3 Schilde nach dem SRD, dazu
    die Rüstungsteile (siehe unten), mit Grammatik. Ein Builder erzeugt
    sie mit `spawn KURZSCHWERT`.
  - `typeclasses/characters.py` – Plätze `haupthand`, `nebenhand`,
    `kopf`, `torso`, `arme`, `beine` in `db.slots`; `equip`, `unequip`,
    `equipped`. Was die Figur weggibt oder fallen lässt, ist nicht mehr
    angelegt.
  - `commands/ausruestung.py` – `rüste <ding> aus` (auch mit
    `in <platz> [und <platz>]` oder mit mehreren Dingen:
    `rüste schwert und schild aus`), `entferne <ding>`, `ausrüstung`
    (`ausr`).
  - `world/chargen.py` – Schritt Startausrüstung vor dem Namen:
    Kampfstil (zweihändig oder mit Schild), Nahkampfwaffe, Schild,
    Fernwaffe; dazu immer vier Rüstungsteile aus Leder und ein Dolch. Die
    Dinge entstehen erst am Schluss; Rüstung, Waffe und Schild sind dann
    angelegt.
- **Rüstungsteile und Trefferzonen sind gebaut** (geprüft, 09.12.2026,
  Wegwerf-Server: ausrüsten mit mehreren Stücken, `ausrüstung`,
  `spielstand`, Kampf gegen einen Ork mit Zonenmeldung). Entscheidungen
  des Besitzers vom 09.12.2026; das SRD kennt nur eine Rüstung für den
  ganzen Körper und keine Zonen.
  - **Vier Zonen** (`regeln.ZONES`): Kopf, Torso, Arme, Beine. Jede ist
    ein Platz für ein Rüstungsteil. Teile lassen sich frei mischen.
  - **Jeder Treffer würfelt eine Zone aus** (`regeln.hit_zone`,
    Häufigkeit in `regeln.ZONE_CHANCES`: Torso 40 %, Beine 30 %, Arme
    20 %, Kopf 10 %). Nur das Teil dort schützt, mit seinem vollen Wert
    (`Character.armour_at`). Die Zone wählt nur die Rüstung; eigene
    Trefferpunkte je Zone gibt es nicht. Ein Volltreffer geht weiter an
    der Rüstung vorbei.
  - **Sechs Stufen** (`regeln.ARMOUR_GRADES`): Stoff 1, Leder 2,
    Ringpanzer 3, Schuppenpanzer 4, Kettenhemd 5, Plattenpanzer 6; nach
    oben offen. Stoff ist ein neuer Rohstoff.
  - **24 Prototypen** `<STUFE>_<ZONE>`, etwa `LEDER_BEINE`,
    `PLATTEN_KOPF` (Stufen STOFF, LEDER, RING, SCHUPPEN, KETTEN, PLATTEN;
    Zonen KOPF, TORSO, ARME, BEINE). Die alten fünf Rüstungen
    (`LEDERRUESTUNG` bis `PLATTENPANZER`) gibt es nicht mehr.
  - **Eigene Stücke:** Die Teile stehen in `_ARMOUR_PIECES` in
    `world/prototypes.py`, je Zeile Prototyp, Stufe, Zone, Name,
    Geschlecht, Mehrzahl, Beschreibung. Die Werte kommen aus Stufe und
    Zone; es kann beliebig viele Stücke mit denselben Werten und anderem
    Namen und anderer Beschreibung geben (eine weitere Zeile mit eigenem
    Prototyp, etwa `REITHOSE`). Das gewöhnliche Stück je Stufe und Zone
    heißt `<STUFE>_<ZONE>` und muss bleiben. Die Tests hängen nicht an
    den Namen.
  - **Namen und Beschreibungen der 24 Teile hat Claude geschrieben**,
    ausnahmsweise und mit Erlaubnis des Besitzers (09.12.2026), etwa
    „Lederhose“, „Eisenhelm“, „Kettenhemd“. Die Regel in `CLAUDE.md`
    (Inhalte schreibt der Besitzer) gilt sonst weiter.
  - **Kampfmeldungen nennen die Zone** („trifft dich mit einem Biss am
    Arm“), aber nur bei Wesen mit `has_zones`: Spielerfiguren, Ork,
    Rattensoldat. Tiere haben ihren natürlichen Wert in jeder Zone.
  - **Gegner:** Rattensoldat und Ork tragen Leder in allen vier Zonen
    (wie vorher Rüstung 2 überall). Folge für die Beute: Sie hinterlassen
    vier Teile statt einer Rüstung, also bis zu vier Einheiten Leder als
    Rohstoff statt einer. Nicht neu ausbalanciert.
  - **Alte Figuren** bekommen die neuen Plätze von selbst, wenn sie
    betreten werden oder `ausrüstung` aufrufen (`ensure_slots`); was in
    den Händen ist, bleibt dort. Eine alte Rüstung bleibt im Besitz, ist
    nicht mehr angelegt und lässt sich nicht wieder anlegen. Alte Gegner
    in der Welt mit einer ganzen Rüstung sind ungeschützt; neu erzeugen.
  - **Offen:** die Last je Teil (verteilt nach der Größe der Zone, nicht
    ausgewertet); `spawn/update` für alte Stücke; Probekämpfe sind nicht
    neu gerechnet (bei Leder überall ändert sich im Schnitt nichts).
- **Stufe 3 ist gebaut** (Kampf) und am laufenden Server ausprobiert
  (geprüft, 07.12.2026, Wegwerf-Server, gegen Ratte und Ork):
  - `world/kampf.py` – der Ablauf: `start_attack`, `run_round` und das
    Skript `CombatManager`, das am Raum hängt, alle 3 Sekunden eine Runde
    auslöst und sich löscht, wenn niemand mehr kämpft. Wen jemand
    angreift, steht an ihm in `db.combat_target`.
  - `world/regeln.py` – `resolve_attack` (die Tabelle Angriff gegen
    Abwehr), Schaden, Wahl der Abwehr, Erholung.
  - `typeclasses/characters.py` – womit eine Figur angreift und pariert,
    Rüstungspunkte, `at_defeat`.
  - `typeclasses/mobs.py` – `Mob` mit `Ratte` und `Ork`; ein Builder
    erzeugt sie mit `spawn RATTE`, `spawn ORK`.
  - `commands/kampf.py` – `attackiere <ziel>` (`atta`), `aufgeben`
    (`aufg`).
- **Im Kampf selbst entschieden, vom Besitzer noch nicht bestätigt:**
  - Spielerfiguren lassen sich nicht angreifen (Sperre `attack:false()`
    an der Figur; ein Builder kann sie je Figur ändern). Gegner schon.
  - Die Abwehr wählt das Spiel: Parade oder Ausweichen, was höher ist;
    jede weitere Abwehr in der Runde 20 schwerer (SRD).
  - Ein Patzer kostet die nächste eigene Aktion (das SRD lässt die Folge
    dem Spielleiter).
  - Fernwaffen: Schuss nur, solange niemand einen im Nahkampf bedrängt;
    gegen Geschosse keine Abwehr. Ein Raum kennt keine Entfernung.
  - Wer den Raum verlässt, ist entkommen; das SRD verlangt dafür eine
    Probe.
- **Erholung** (geprüft, 07.12.2026, Wegwerf-Server, auch über einen
  `reload`): Wer verletzt ist, bekommt außerhalb eines Kampfs alle paar
  Sekunden einen Punkt zurück und liest `TP +1 (10 von 13)`; ebenso
  `MP +1`. Der Abstand ist `regeln.RECOVERY_BASE` (120 Sekunden, seit dem
  09.12.2026; vorher 60) geteilt durch ein Viertel der Konstitution bzw.
  Seelenkraft: mit Konstitution 12 genau 40 Sekunden je Punkt, von null
  auf voll etwa acht Minuten. Gebaut mit Evennias
  `TickerHandler`: Die Figur meldet sich an, wenn sie Schaden nimmt oder
  betreten wird, und ab, wenn sie voll ist (`start_recovery`,
  `recover`, `stop_recovery` in `typeclasses/characters.py`). Die Rate
  des Contribs `traits` wird dafür nicht benutzt.
- **Stufe 4 ist gebaut** (Besserwerden im MUD-Stil, Leichen und Beute)
  und am laufenden Server ausprobiert (geprüft, 07.12.2026,
  Wegwerf-Server). Das SRD bleibt der Unterbau; davon abgewichen wird
  hier bewusst:
  - **Erfahrung und Stufen:** Ein besiegter Gegner bringt Erfahrung
    (`xp_value` seiner Klasse), geteilt unter allen, die ihn angegriffen
    haben; je Stufe, die er unter dem Sieger liegt, 20 % weniger,
    mindestens 10 %. Die erste Stufe kostet 100, jede weitere das
    Anderthalbfache, ohne Obergrenze. Stufe, Erfahrung und
    Wachstumspunkte stehen als Attribute an der Figur (`level`, `xp`,
    `growth_points`); `spielstand` zeigt sie.
  - **Trefferpunkte und Magiepunkte wachsen:** je Stufe über der ersten
    ein Fünftel des Grundwerts dazu. Auch Gegner haben eine Stufe
    (`mob_level`): Ratte 1, Ork 3.
  - **Steigern:** je Stufe 5 Wachstumspunkte, ausgegeben mit `steigere`
    nach der Kostentabelle des SRD (Fertigkeit +5 für 1 bis 5 Punkte, der
    Schritt auf 100 für 10, Charakteristik +1 für 5; Statur nie; Grenze
    der Charakteristiken ist die der Erschaffung plus 3). Jederzeit außer
    im Kampf.
  - **Meister:** Wer 100 % hat, scheitert nie, hat aber nur mit Pasch
    einen kritischen Erfolg (SRD: immer).
  - **Tod einer Spielerfigur:** Sie kehrt am Heimatort ins Leben zurück,
    verliert ein Viertel der Erfahrung der laufenden Stufe (nie eine
    Stufe), und alles, was sie trug, liegt in ihrer Leiche am Ort des
    Kampfs.
  - **Leichen** (`typeclasses/corpse.py`): Ein Gegner hinterlässt eine
    Leiche. In ihr liegt alles, was er trug (`gear` seiner Klasse:
    Prototyp und Wahrscheinlichkeit, dass das Stück unbrauchbar wird):
    jedes Stück heil oder als Rest. Ein Rest (`Gear.ruin`) heißt wie das
    Stück mit einem Eigenschaftswort davor („zerbrochenes Krummschwert“,
    „gespaltener Schild“, „zerfetzte Lederrüstung“), lässt sich nicht
    anlegen und ist eine Einheit Rohstoff (siehe Handwerk unten). Dazu kommt Beute, die
    erst in der Leiche entsteht (`loot`: Prototyp und Wahrscheinlichkeit);
    bisher ein Edelstein beim Ork zu 10 %. `plündere <leiche>` (`plü`)
    nimmt alles heraus. Nach `regeln.CORPSE_DECAY` (300 Sekunden)
    zerfällt die Leiche, der Rest liegt am Boden.
- **Laufendes Vorhaben: der erste Dungeon** (mit dem Besitzer geplant,
  08.12.2026). Fünf Pakete in dieser Reihenfolge, jedes mit eigenem Pull
  Request:
  1. **Gegner** – **gebaut**, siehe unten.
  2. **Bestände:** ein Verwalter (ein einziges Skript) für das
     Nachwachsen, für alle Reviere nutzbar. Eine Regel je Bestand: Revier
     (Räume mit derselben Marke), Prototyp, Sollzahl, Wartezeit. Ein Tod
     wird dem Bestand gemeldet; gezählt wird über Marken an den Gegnern.
     Die Bevölkerung eines Reviers hält der Verwalter und setzt Ersatz in
     einen Raum, in dem kein Spieler steht; besondere Gegner werden von
     Hand an einen festen Platz gesetzt und dürfen auch vor Spielern
     wiederkommen.
     **Für die Wildnis später** (Vorgaben des Besitzers, 10.12.2026; die
     frühere Notiz „Tiere erst entstehen lassen, wenn ein Spieler in die
     Nähe kommt“ ist damit hinfällig): Ein Gegner oder Vorkommen muss nach
     Verlassen und Wiederbetreten eines Feldes als dasselbe Objekt wieder
     dort sein; Entstehen und Verschwinden je nach Nähe scheidet aus.
     Bestände haben also auch in der Wildnis feste Zahlen, mit demselben
     Verwalter; ein Revier ist dort eine Menge von Koordinaten (etwa eine
     eigene Kartenebene), gesetzt wird mit `move_obj` des Contribs auf ein
     Feld ohne Spieler. Die Wildnis bekommt dafür `preserve_items` an: Ein
     Feld, auf dem etwas liegt oder steht, behält seinen Raum (mit acht
     Ausgängen, also neun Objekte je belegtem Feld). Ein Raum je Tier oder
     Vorkommen ist für den Besitzer in Ordnung. So haben Gegner immer
     einen Ort und können umherlaufen. Aus dem Code des Contribs gelesen,
     ungeprüft: Mit `preserve_items` aus bleiben Dinge ebenfalls dieselben
     Objekte, haben aber ohne Spieler keinen Ort; Räume der Wildnis
     überstehen ein Neuladen (`at_server_start` des Skripts).
     **Vor dem Bauen am Server prüfen:** wie sich `preserve_items` an der
     vorhandenen Wildnis einschalten lässt (es steht am Skript, gesetzt
     beim Anlegen); was mit Leichen, Resten und abgelegten Dingen
     geschieht (jedes hält seinen Raum, bis es verschwindet; braucht wohl
     ein Aufräumen); und was umherlaufende Gegner kosten: Das Contrib
     speichert die Koordinaten aller Dinge in einem einzigen Attribut, das
     bei jedem Schritt ganz neu geschrieben wird.
     **Mit dem Karteneditor** (Entscheidungen des Besitzers, 10.12.2026):
     Die Regeln stehen in der Kartendatei, nicht in Python: je Datei eine
     Liste der Bestände (Revier, Gegnerart, Sollzahl, Wartezeit), je Raum
     sein Revier und wahlweise ein fester Gegner. Das Revier bekommt ein
     Raum über ein Werkzeug zum Anklicken, wie „Übertragen“ bei den
     Vorlagen; im Gitter mit eigener Farbe je Revier. Die Räume tragen ihr
     Revier im Spiel als Marke (Entscheidung des Besitzers, 10.12.2026).
     „Revier“ statt „Gebiet“, weil „Gebiet“ im Wildlands-System schon einen
     ganzen Ort meint (ebenfalls entschieden am 10.12.2026). Reihenfolge: erst
     der Verwalter im Spiel, am Keller ausprobiert, mit Regeln von Hand in
     der Kartendatei; dann der Editor dafür; dann Tür und Loch (im Editor
     als Wege mit Zusatz); dann die Vorkommen.
     **Der Verwalter ist gebaut** (10.12.2026), **der Editor dafür
     auch** (10.12.2026, siehe unten beim Karteneditor):
     - Kartendatei Version 3: `stocks` je Datei (`territory`, `prototype`,
       `count`, `delay` in Sekunden), je Raum `territory` und `fixed` (Liste
       aus `prototype` und `delay`). `karten.check` prüft sie,
       `karten.rules` macht daraus Regeln, das Kartenmodul stellt sie als
       `RULES` bereit (`world/nereid/baumbar.py`).
     - `world/bestaende.py`: ein weltweites Skript (`GLOBAL_SCRIPTS
       ["bestaende"]`, alle 10 Sekunden). Welche Kartenmodule es gibt,
       weiß es aus dem XYZGrid (`module_path` je Karte). Die Räume eines
       Reviers findet er über ihre Marke in der Gruppe `revier`, den Raum
       eines festen Gegners über seine Koordinaten.
     - Die Marke setzt der Raum selbst: `karten.prototypes` gibt jedem
       Raum sein Revier als Attribut `territory` mit (leer, wenn er keines
       hat; sonst bliebe beim Aktualisieren eine alte Marke stehen), und
       `PlaceRoom.at_object_post_spawn` macht daraus die Marke. Evennia
       ruft den Haken nach jedem `spawn`, der den Raum anlegt oder ändert.
       Die Marke steht nicht im Prototyp, weil Tags im Prototyp beim
       Aktualisieren alle Tags des Raums ersetzen, auch die seiner
       Koordinaten.
     - Jeder gesetzte Gegner trägt die Kennung seiner Regel als Marke in
       der Gruppe `bestand` (Evennia schreibt sie klein), etwa
       `world.nereid.baumbar:keller/ratte`. `Mob.at_defeat` meldet den Tod
       (`note_death`); der Ersatz ist nach der Wartezeit fällig. Fehlt ein
       Gegner ohne gemeldeten Tod (erster Start, von Hand gelöscht), kommt
       der Ersatz sofort. Bestände setzen nur in Räume ohne Spieler; feste
       Gegner kommen auch vor Spielern zurück. Was nicht geht (kein freier
       Raum, unbekannter Prototyp), wird beim nächsten Takt wieder
       versucht; ein unbekannter Prototyp steht einmal im Log.
     - Am Wegwerf-Server mit Testregeln in einer Kopie der Datei
       ausprobiert (zwei Ratten und eine Fledermaus im Keller, 20 Sekunden;
       die Spinne fest in der Höhle, 30 Sekunden): Der Keller füllt sich
       nach dem Start, eine getötete Ratte fehlt nach 12 Sekunden noch und
       ist nach 34 wieder da, die Spinne kehrt zurück, während ein Spieler
       angemeldet in der Höhle steht. In `baumbar.json` des Repositorys
       stehen noch keine Regeln; im Spiel entsteht also noch nichts.
     - Offen: Ein Gegner erscheint ohne Meldung, auch vor Spielern. Ein
       Befehl, der Bestände und Wartezeiten zeigt, fehlt (Name entscheidet
       der Besitzer). Vorhandene Gegner, die von Hand gesetzt wurden,
       zählen nicht mit. Wird eine Regel gestrichen, bleiben ihre Gegner
       stehen, wachsen aber nicht nach.
  3. **Der Dungeon** auf zwei Karten im XYZGrid: Ebene 1 ein
     Vorratskeller unter einer Wirtschaft, erreichbar über eine
     Kellertreppe und eine schwere, nicht abgeschlossene Tür (der Wirt und
     ein Schlüssel später). Ebene 2 ein von Goblins gegrabenes, teils
     ausgebautes Höhlensystem; man erreicht es durch ein Loch im
     eingebrochenen Boden eines Kellerraums, mit `klettere loch runter`
     (eigener Befehl, unabhängig vom Klettern der Wildlands). Die Gegner
     sind nur Schädlinge (Entscheidung vom 08.12.2026, die Goblins sind
     gestrichen). Ebene 1, der Keller der Wirtschaft: Ratten, Fledermäuse
     und Riesenasseln, die nicht von selbst angreifen, und Riesenratten,
     die es tun. Ebene 2, von den Ratten gegrabene Gänge:
     Riesentausendfüßler (angriffslustig) und Rattensoldaten, am Ende die
     Riesenspinne in ihrer Höhle, bewacht von Rattensoldaten. Die
     Geschichte dazu steht in
     `docs/welt.md`. Türen baut *murias* selbst auf
     Evennias `grid/simpledoor` auf, mit `öffne` und `schließe`; nicht im
     Contrib `german`, das nur vom Kern abhängen soll.
     **Türen und Durchgänge sind gebaut** (10.12.2026; Entscheidungen
     des Besitzers: eine Tür ist am Anfang geschlossen, Gegner kommen nicht
     durch eine geschlossene Tür; statt fester Löcher allgemeine
     Durchgänge mit frei gewählten Eingaben, nur über diese Eingaben und
     nicht über die Richtung, Gegner je Durchgang erlaubt oder nicht;
     `öffne`/`schließe` bleiben, das Wort der Tür ist frei; abschließen mit
     `schließe tür ab`/`auf` und einem passenden Schlüssel; Klettern
     vorerst ohne Probe):
     - Kartendatei Version 4: ein Weg trägt `feature`. `door` mit `noun`,
       `gender`, `closed`, `key`, `locked`; `passage` mit `commands`,
       `mobs`, `text_self`, `text_others`, `text_arrive`. `karten.exits`
       macht daraus Prototypen für die Ausgänge an den Enden des Wegs,
       `(x, y, richtung)` mit der Himmelsrichtung vom Raum zum Weg, wie
       das XYZGrid sie benennt (auch bei `u` und `d`). Alle Angaben stehen
       immer im Prototyp, auch leer, sonst ließe `spawn` alte stehen.
     - `typeclasses/exits.py`: `DoorExit` (Zustand in `db.closed` und
       `db.locked`, ohne ihn gilt der Anfang aus der Datei; Gegenseite über
       das Ziel; hält jeden auf, auch Superuser, anders als die Sperren
       von `simpledoor`; Artikel und „geschlossen“ nach dem Geschlecht des
       Worts). `PassageExit` (nicht unter „Ausgänge“, `hidden`; bringt
       keinen Befehl für die Richtung mit, `create_exit_cmdset`; Texte mit
       `{Wer}` über `world/ambient.render`). Schlüssel tragen die Kennung
       als Marke in der Gruppe `schluessel` (`_schluessel` in
       `world/prototypes.py`).
     - Die Eingaben der Durchgänge erkennt `commands/parser.py`, eingestellt
       als `COMMAND_PARSER`: Gehört eine Eingabe zu einem Durchgang im
       Raum, ist sie `CmdPassage`, sonst entscheidet Evennias eigene
       Zuordnung. Das Modul lädt alles erst beim Aufruf, weil Evennia es
       beim Start seiner Befehlsverarbeitung lädt (sonst ein Kreis).
     - Wird aus einem vorhandenen Ausgang eine Tür oder ein Durchgang,
       schreibt Evennias `spawn` nur den Namen der Klasse.
       `PlaceExit.at_object_post_spawn` tauscht sie sofort aus
       (`swap_typeclass`) und gleicht die Stichwörter ab
       (`feature_words`, gemerkt in `db.feature_words`). Ein erster Versuch
       über `at_init` scheiterte: Dort darf beim Laden nichts geschrieben
       werden.
     - Am Wegwerf-Server wie auf der VM ausprobiert: Karten erst ohne
       Zusätze im Spiel, dann im Editor eine Tür mit Schlüssel und zwei
       Durchgänge gesetzt und ins Spiel gebracht; per Telnet ab- und
       aufgeschlossen, durchgegangen, beide Eingaben eines Durchgangs und
       andere Schreibweise.
     - Nachgebaut (10.12.2026, Wunsch des Besitzers): eine Tür hat eine
       Beschreibung (`desc`, bei `schau tür` vor dem Zustand); ein
       Durchgang ist für die Suche gesperrt (`PassageExit.access` für
       `search`, auch für Superuser), `schau runter` verrät ihn nicht.
     - Fehler im ersten gemergten Stand, behoben am 10.12.2026: Beim
       zweiten „Ins Spiel bringen“ legte das XYZGrid neben jeder Tür und
       jedem Durchgang einen zweiten Ausgang an. Es erkennt vorhandene
       Ausgänge nur unter den Unterklassen von `XYZExit`, die Python schon
       geladen hat, und `evennia xyzgrid spawn` läuft als eigener Prozess,
       in dem `typeclasses/exits.py` nicht geladen war. `karten.build` lädt
       die Klassen jetzt; die doppelten Ausgänge löscht das XYZGrid beim
       nächsten `spawn` selbst („deleting duplicate“), die ältere Tür mit
       ihrem Zustand bleibt. Am Wegwerf-Server nachgestellt und geprüft.
     - Offen: der Wirt; eine Probe beim Klettern; was Gegner an Türen und
       Durchgängen tun, sobald sie umherlaufen. `runter` an einem
       Durchgang ergibt Evennias „Der Befehl 'runter' ist nicht
       verfügbar“, mit Vorschlägen.
  4. **Vorkommen:** Dinge im Raum (Pilze, Moos, später Erz), an denen man
     mit einem Befehl wie `sammle` abbaut; gleich für alle Raumarten,
     Nachwachsen über die Bestände, derselbe Kern wie `verwerte`.
     Ein Ressourcensystem der Wildlands gibt es nur als Erwähnung in
     `world/wildlands/noise.py`; es wird neu entworfen.
     **Mit dem Karteneditor** (Entscheidung des Besitzers, 10.12.2026):
     Vorkommen stehen am Raum und auch an Vorlagen; eine Vorlage bringt
     ihre Vorkommen in jeden Raum mit, der sie benutzt.
  5. **Herstellen:** Evennias `game_systems/crafting` einbinden, erste
     Rezepte, zeitlich begrenzte Wirkungen (Contrib `rpg/buffs` prüfen).
     Handwerke: zum Gewinnen Jagen und Kräuterkunde (später Bergbau), zum
     Herstellen Kochen, Alchemie und Schmieden, alle drei von Anfang an
     angelegt. Heilung ist Alchemie (ein Trank, kein Verband).
  **Leitgedanke:** Ein einzelner Kampf ist zu schaffen, eine Reihe nicht;
  die Abnutzung macht das Handwerk nötig. Ebene 1 liefert Zutaten für
  Heilung und schnellere Erholung, damit schafft man Ebene 2; Ebene 2
  liefert Zutaten für Verstärkung (mehr Schaden, mehr Rüstung), damit
  schafft man den Häuptling.
- **Das Gerüst zum Schreiben ist gebaut** (geprüft, 08.12.2026,
  Wegwerf-Server). Inhalte schreibt der Besitzer selbst (siehe
  `CLAUDE.md`); von Claude kommen nur Gerüste mit nichtssagenden
  Platzhaltern. Wo er schreibt:
  - **`world/gegnertexte.py`** – je Gegnerart Beschreibung (`desc`) und
    Raummeldungen (`ambient`). Die Beschreibung wird bei `schau` frisch
    gelesen, nicht am Gegner gespeichert; nach `evennia reload` gilt ein
    neuer Text für alle. Was ein Builder einem einzelnen Gegner mit `desc`
    gibt, geht vor. In der Beschreibung gelten dieselben Platzhalter wie
    in den Raummeldungen. Alle acht Arten haben seit dem 08.12.2026
    Beschreibung, Raummeldungen und Varianten vom Besitzer.
  - **Raummeldungen** (`world/ambient.py`): ein weltweites Skript
    (`GLOBAL_SCRIPTS["ambient"]`) sieht alle 20 Sekunden nach und lässt in
    jedem Raum mit Spielern mit einem Drittel Wahrscheinlichkeit einen
    Gegner, der nicht kämpft, einen seiner Sätze zeigen; etwa eine Meldung
    je Minute und Raum. Platzhalter in den Sätzen: `{Wer}`, `{wer}`,
    `{wen}`, `{wem}`, `{wessen}`.
  - **Varianten** (`variants` je Gegnerart in `world/gegnertexte.py`):
    Für jeden neuen Gegner wird eine ausgelost. Sie gibt ihm ein
    Eigenschaftswort im Namen (das Feld `adjective` des Contribs
    `german`, gebeugt von selbst: „die graue Riesenratte“) und wahlweise
    eigene Beschreibung und Raummeldungen; die Werte bleiben die der Art.
    Suche und Kampfmeldungen benutzen das Wort, gleiche Gegner lassen
    sich so unterscheiden (geprüft am Wegwerf-Server mit Testwörtern, die
    nicht im Repository stehen).
  - **Karten der Baumbar** – drei Karten im XYZGrid: `baumbar` (ein
    Raum), `baumbar_keller` (Ebene 1, drei Räume), `baumbar_gaenge`
    (Ebene 2, drei Räume, der letzte die Höhle), verbunden durch Übergänge
    nach unten und oben. Sie stehen in `world/nereid/karten/baumbar.json`
    und werden im Karteneditor auf der Webseite des Spiels bearbeitet
    (`/karteneditor/`, Anleitung `docs/karteneditor.md`); das Spiel liest
    die Datei selbst. Ins Spiel bringen: `evennia xyzgrid add
    world.nereid.baumbar`, dann `evennia xyzgrid spawn`, dann
    `evennia reload`.
  - **`world/prototypes.py`** – Beschreibungen von Edelstein, Rattenfell,
    Fledermausflügel, Chitinplatte und Spinnenseide.
  - **`world/regeln.py`**, `FOLKS` – der Satz je Volk im Menü der
    Erschaffung.
  - **`docs/welt.md`** – die Geschichte.
- **Noch von Claude formuliert**, falls der Besitzer auch das selbst
  schreiben will: alle Meldungen der Spielmechanik (Kampf, Menü der
  Erschaffung, Hilfetexte der Befehle), die Beschreibung eines Rests („Zu
  nichts mehr zu gebrauchen.“) und der Zusatz an einer verwerteten Leiche.
  Die Beschreibung der Leiche selbst („Die übel zugerichtete Leiche …“)
  folgt dem alten Code des Besitzers. Die Texte von Furtheim und dem
  Wachturm in `world/nereid/places.py` stammen aus früheren Sitzungen;
  ob er sie behält, ist nicht besprochen.
- **Reihenfolge ab hier** (mit dem Besitzer abgestimmt, 08.12.2026):
  Gerüst zum Schreiben (erledigt), dann Bestände und Nachwachsen, dann
  Tür und Loch. Dabei mit erledigen: der Weg, alte Ausrüstung an
  ihren Prototyp anzugleichen (`spawn/update` prüfen; alten Stücken
  fehlen Material, Rest-Wort und beim Dolch die Marke `jagdmesser`).
- **Paket 1, Gegner, ist gebaut** (geprüft, 08.12.2026, Wegwerf-Server):
  - Neue Klassen in `typeclasses/mobs.py`, als Prototypen `RIESENRATTE`,
    `FLEDERMAUS`, `RIESENASSEL`, `RIESENTAUSENDFUESSLER`, `RATTENSOLDAT`,
    `RIESENSPINNE`. Alle sind Tiere mit natürlichen Waffen; nur der
    Rattensoldat trägt Ausrüstung (Langspeer und Leder in allen vier Zonen):

    | Gegner | Ebene | Stufe | TP | Nahkampf | Ausweichen | Schaden | Rüstung | Erfahrung | greift an | liefert |
    |---|---|---|---|---|---|---|---|---|---|---|
    | Ratte | 1 | 1 | 6 | 35 | 40 | 1W4−1W6 | 0 | 5 | nein | Rattenfell |
    | Fledermaus | 1 | 1 | 4 | 45 | 65 | 1W4 | 0 | 4 | nein | Fledermausflügel (Leder) |
    | Riesenassel | 1 | 1 | 10 | 45 | 20 | 1W6 | 3 | 8 | nein | Chitinplatte |
    | Riesenratte | 1 | 1 | 10 | 55 | 45 | 1W6+1 | 0 | 12 | ja | Rattenfell |
    | Riesentausendfüßler | 2 | 2 | 11 | 40 | 50 | 1W6 | 2 | 18 | ja | Chitinplatte |
    | Rattensoldat | 2 | 3 | 14 | 55 | 45 | 1W8 (Speer) | 2 (Leder) | 30 | nein | Rattenfell, dazu Speer und Rüstung |
    | Riesenspinne | 2 | 5 | 24 | 75 | 50 | 1W8+1W4 | 5 | 120 | nein | Spinnenseide |

    Riesenratte und Riesenassel sind am 08.12.2026 auf Wunsch des
    Besitzers verstärkt worden (vorher 50 % mit 1W6 bzw. 8 TP, 35 %, 1W4,
    Rüstung 2).
  - Neue Rohstoffe: Chitin (`CHITINPLATTE`) und Seide (`SPINNENSEIDE`);
    Fledermausflügel zählen als Leder. Holz und weiteres Leder kommen nur
    von Speer und Rüstung der Rattensoldaten, Eisen im Dungeon gar nicht.
    Die Rezepte aus Paket 5 müssen damit und mit dem auskommen, was die
    Vorkommen liefern.
  - **Angriffslust** (`aggressive`): Der Gegner greift an, wer seinen
    Raum betritt oder dort das Spiel betritt (`kampf.provoke`, gerufen aus
    `Character.at_post_move` und `at_post_puppet`). Von sich aus greifen
    die Riesenratte und der Riesentausendfüßler an. Verliert er sein Ziel, sucht er sich
    die nächste Spielerfigur im Raum.
  - **Zusammenhalt** (`pack`, `helps_pack`): Wird ein Gegner angegriffen,
    greifen die anderen seines Trupps im Raum mit an, sofern sie ihrem
    Trupp beistehen. Rattensoldaten und Riesenspinne bilden den Trupp
    `spinnenbrut`; die Soldaten helfen einander und der Spinne, die Spinne
    hilft niemandem.
  - Alles lässt sich am einzelnen Gegner überschreiben
    (`set <gegner>/aggressive = True`, `set <gegner>/pack = <name>`,
    `set <gegner>/helps_pack = True`).
  - **Wen Gegner von selbst angreifen** (`Character.is_prey`): nur
    Figuren, die gerade gespielt werden, und nicht in den 60 Sekunden
    nach einem Tod (`regeln.REVIVE_GRACE`). Gegner dürfen Spielerfiguren
    angreifen; die Sperre `attack:false()` schützt nur Spieler
    voreinander.
  - Kleine Tiere beißen ohne den Abzug für Schwache
    (`uses_damage_modifier`).
  - `attackiere` nimmt bei mehreren gleichen Gegnern den ersten, den man
    noch nicht angreift, statt nachzufragen.
  - **Probekämpfe** (je 5 000 bis 6 000, eigenes Skript außerhalb des
    Repositorys, ohne Fernwaffen), Siegchance gegen einen einzelnen
    Gegner:

    | Gegner | Kämpfer Stufe 1 | Elf-Fechter Stufe 1 | ohne Kampfpunkte |
    |---|---|---|---|
    | Ratte | 100 % | 100 % | 100 % |
    | Riesenassel | 97 % | 82 % | 45 % |
    | Riesenratte | 93 % | 77 % | 34 % |
    | Riesentausendfüßler | 98 % | 89 % | 56 % |
    | Rattensoldat | 80 % | 48 % | 12 % |
    | Riesenspinne | 7 % | 1 % | 0 % |

    Die Spinne schafft ein Kämpfer der Stufe 3 zu 23 %, der Stufe 5 zu
    55 %; mit angenommener Verstärkung (+3 Schaden, +2 Rüstung) 52 % und
    80 %, jeweils ohne ihre Wachen gerechnet. Zwei Rattensoldaten schlägt
    ein Kämpfer der Stufe 1 zu 26 %. Tausendfüßler, Rattensoldat und
    Spinne sind mit den Werten gerechnet, die zuerst für Goblin,
    Goblinsoldat und Goblinhäuptling galten; Mehrfachkämpfe gegen die
    verstärkte Riesenratte und Riesenassel sind nicht neu gerechnet.
- **Aufgefallen, nicht behoben:**
  - Die Auswahlliste bei mehreren Treffern („1. Riesenratte, 2.
    Riesenratte“) nennt weiter nur den bloßen Namen; das macht Evennias
    Kern über `get_display_name`.
  - Die Kampfmeldungen unterscheiden gleiche Gegner nicht.
  - Die Riesenspinne kann laut Geschichte sprechen und zaubern; im Spiel
    beißt sie nur. Gift kennt der Kampf noch nicht.
- **Handwerk ist begonnen** (geprüft, 07.12.2026, Wegwerf-Server):
  - **Rohstoffe:** Jeder Prototyp für Ausrüstung nennt sein `material`
    (Eisen, Holz, Leder; `regeln.MATERIALS`) und das Wort für seinen Rest
    (`ruined_adjective`; ohne Angabe „zerstört“). Ein Rest trägt das
    Material als Marke in der Gruppe `crafting_material`, seine
    Beschreibung nennt es („Rohstoff: Leder“). Das ist die Gruppe, in der
    Evennias Contrib `game_systems/crafting` Zutaten sucht; der Contrib
    selbst ist noch nicht eingebunden, Rezepte gibt es keine.
  - **`zerlege <ding>`** macht aus einem heilen Stück im Besitz seinen
    Rest.
  - **Art eines Gegners:** `kind` der Klasse (`tier`, `humanoid`) als
    Marke in der Gruppe `art`, auch an der Leiche. Was sich verwerten
    lässt, stellt `harvest` der Klasse ein (Prototyp und das Wort für die
    verwertete Leiche), unabhängig von der Art; bisher nur die Ratte
    (`RATTENFELL`, „abgezogen“).
  - **`verwerte <leiche>`** (`commands/handwerk.py`): braucht ein
    Werkzeug mit der Marke `jagdmesser` in der Gruppe `crafting_tool`
    (der Dolch trägt sie), nicht im Kampf, jede Leiche einmal. Probe auf
    Jagen: kritisch ein makelloses Fell, Erfolg ein Fell, Fehlschlag ein
    zerschnittenes Fell, Patzer nichts und 1 Schaden (nie tödlich). Das
    Fell ist das Material `fell`.
  - **Jagen** ist ein Handwerk (`regeln.CRAFTS`), keine Fertigkeit aus
    den Charakteristiken: Es beginnt bei 0, steigt nicht mit `steigere`,
    sondern durch Gebrauch. Je Versuch Erfahrung (Fehlschlag 1, Erfolg 2,
    kritisch 3, Patzer 0); ein Prozent kostet 1, je volle 10 % des Werts
    1 mehr, also 150 bis 50 % und 550 bis 100 %. Stand in
    `db.crafts` der Figur, Anzeige unter `fertigkeiten`.
- **Für später notiert** (Wünsche des Besitzers, 07.12.2026):
  - Lehrmeister, bei denen man steigert, statt jederzeit.
  - Fertigkeiten über 100; der Überschuss könnte die Abwehr des Gegners
    senken.
  - `nimm <ding> aus <leiche>` für einzelne Stücke; gehört ins Contrib
    `german`.
  - Geld und ein Wirtschaftssystem: besprochen am 08.12.2026 und
    zurückgestellt. Festgehalten als Ideen: Geld als Zahl an der Figur
    statt als Münzen; Quellen Beute und Verkauf, Senken Ausrüstung,
    Lehrmeister, Verbrauchsgüter; Händler mit festen Preisen und
    begrenztem Ankauf; gute Ausrüstung nur über Handwerk und Beute;
    Handeln als Handwerk; Evennias Contrib `barter` für den Tausch
    unter Spielern.
  - Fliehen als Eigenschaft der Gegner: Bisher entkommt, wer den Raum
    verlässt; manche Gegner sollen später folgen.
  - Gegner sollen später umherlaufen können (Wunsch des Besitzers,
    10.12.2026), in Orten wie in der Wildnis. Naheliegend: nur innerhalb
    ihres Reviers (in Orten über die Marke `revier` am Zielraum), feste
    Gegner nicht. Ein angriffslustiger Gegner, der in einen Raum mit
    Spielern kommt, müsste dann selbst angreifen; bisher löst nur die
    Bewegung eines Spielers den Angriff aus.
  - Mehr als eine Einheit Rohstoff je Rest (ein Plattenpanzer gibt mehr
    Eisen als ein Dolch).
  - `zerlege` an ein Handwerk und ein Werkzeug binden; bisher gelingt es
    immer.
  - Ein eigenes Jagdmesser mit Bonus; bisher zählt der Dolch.
- **Bekannte Lücken der Stufe 4** (aus dem Code):
  - Jeder kann jede Leiche plündern, auch die eines anderen Spielers.
  - Der Aufstieg füllt Trefferpunkte und Magiepunkte nicht auf; sie
    erholen sich im üblichen Takt.
  - Erfahrung gibt es nur für besiegte Gegner, nicht für Aufgaben.
  - Die Zahlen (Erfahrung der Gegner, Schwellen, Zuschläge) sind
    geschätzt und nicht eingespielt; alle stehen in `world/regeln.py`
    und `typeclasses/mobs.py`.
- **Idee des Besitzers, noch nicht gebaut:** Verbrauchsgüter wie Bier
  oder ein Trank verkürzen den Abstand der Erholung für eine Weile.
- **Bekannte Lücken der Stufe 3** (aus dem Code):
  - Gegner greifen nie von sich aus an und laufen nicht umher; sie
    wehren sich nur.
  - Keine besonderen Aktionen des SRD (Rundumschlag, Sturmangriff,
    Entwaffnen, Halten und Werfen im waffenlosen Kampf), keine Munition,
    keine Reichweite, Schilde wehren keine Geschosse ab.
  - Die Meldungen nennen den Schaden als Zahl; eine ständige Anzeige
    der Trefferpunkte im Kampf (Prompt) gibt es nicht, nur `spielstand`
    und `attr`.
  - Wer mitten im Kampf den Raum wechselt, behält `db.combat_target`,
    bis er wieder kämpft; es stört nicht, weil nur der Raum mit dem
    Skript Runden spielt.
- **Als Nächstes denkbar:** Zauber (Persönliche Magie hat schon einen
  Wert), Wachstum, Gegner mit eigenem Antrieb, Last, Geld.
- **Bekannte Lücken der Stufe 2** (aus dem Code):
  - Die Last (`encumbrance`) steht an jedem Stück, wird aber nicht
    ausgewertet. Bis dahin spricht bei der Startausrüstung nichts gegen
    Zweihänder und Langbogen.
  - Kein Geld, keine Pfeile, kein Rucksack mit Proviant aus dem SRD.
  - `besitz` unterscheidet nicht, was angelegt ist; `schau <figur>` zeigt
    die Ausrüstung anderer nicht.
  - Das alte `leere <platz>` gibt es nicht; `entferne <ding>` genügt
    bisher.
  - Waffen ohne Gegenstand (Faust, Biss) kommen mit dem Kampf.
  - Figuren von vor Stufe 2 haben keine Plätze (`db.slots`); die
    Befehle scheitern bei ihnen. Löschen und neu erschaffen.
- **Bekannte Lücken der Stufe 1** (aus dem Code):
  - Figuren, die vor dem Einbau entstanden sind, haben keine Werte; die
    drei Befehle scheitern bei ihnen. Entschieden ist: löschen und neu
    erschaffen, kein Nachtrag.
  - Der Abgleich mit dem alten Menü: Statt vier Knoten je Wert (wählen,
    erhöhen/senken, Betrag, bestätigen) tippt der Spieler `stärke 14`
    oder `ausweichen 20`. Der Besitzer hat das noch nicht gesehen.
  - Die Texte zu den Völkern in `regeln.FOLKS` sind Platzhalter von
    einem Satz.
  - „Persönliche Magie“ hat einen Wert, aber es gibt noch keine Zauber
    und keine Punkte dafür. Trefferpunkte und Magiepunkte erholen sich
    noch nicht von selbst.
  - Elfen bekommen bei der Erschaffung als Obergrenze den größten
    erwürfelbaren Wert, nicht „plus drei“ wie eine Lesart des SRD.

**Was eine neue Sitzung wissen muss:**

- Das gemeinsame Durchgehen des Codes ruht (siehe `CLAUDE.md`). Der
  Durchgang der Befehle `nimm` bis `ende` ist einmal geliefert, Fragen des
  Besitzers dazu sind offen geblieben.
- Eine Änderung am Contrib braucht fast immer zwei Pull Requests: erst im
  Fork nach `feature/german`, dann in *murias* nach `main`, in dieser
  Reihenfolge zu mergen. Der Besitzer merged selbst und meldet sich.
- Tests des Contribs: im Fork ein Spielverzeichnis anlegen (`uv run
  evennia --init .test_game_dir`, dort `uv run evennia migrate`), dann
  dort `uv run evennia test --keepdb evennia.contrib.base_systems.german`.
  Tests von *murias* gegen den Fork: in *murias* `uv run --project
  ../evennia evennia test --settings settings.py world` (vorher einmal
  `secret_settings.py` erzeugen und `evennia migrate`, siehe
  `docs/entwicklungsumgebung.md`).
- Tests, die Gegner erzeugen, hängen nicht an den Texten des Besitzers:
  Das Mixin `NeutralTexts` (`world/testhilfe.py`) gibt allen Arten für die
  Dauer eines Tests nichtssagende Texte ohne Varianten. Eine neue
  Testklasse mit Gegnern bekommt es als erste Basisklasse.
- **Der Karteneditor** (`tools/karteneditor`, Anleitung
  `docs/karteneditor.md`) ist seit dem 10.12.2026 auf Wunsch des Besitzers
  in Vue geschrieben, mit Pinia (zentraler Stand), Vue Router (eine
  Adresse je Karte), Tailwind (Aussehen) und Vite (Bauen und Testen). Die
  erste Fassung vom 08.12.2026 war eine einzelne HTML-Datei.
  - Aufbau: `src/lib/karten.js` (reine Funktionen: Format prüfen,
    Hinweise), `src/lib/api.js` (Karten auf dem Server lesen und
    speichern), `src/stores/editor.js` (der Stand und alles, was
    ihn ändert), `src/components` und `src/views` (die Oberfläche),
    `src/lib/files.js` (Öffnen, Speichern, Zwischenablage).
  - Tests: `npm test` in `tools/karteneditor` (Vitest, 117 Tests für
    Logik, Stand und die Anbindung an den Server). Die Oberfläche hat keine Tests im Repository; sie wurde
    am Wegwerf-Server mit dem Browser des Containers (Playwright)
    durchgespielt, das Skript lag außerhalb des Repositorys.
  - Der gebaute Editor (`dist`) steht nicht im Repository (Entscheidung
    des Besitzers, 10.12.2026); gebaut wird auf der VM, die dafür
    Node.js braucht. Ob Alpine 3.25 eine passende Version mitbringt, ist
    ungeprüft.
  - Die Webseite liefert ihn unter `/karteneditor/` aus, nur für Builder
    (`web/website/views/karteneditor.py`, Tests in
    `world/test_karteneditor.py`). Im Menü der Webseite ist er nicht
    verlinkt.
  - Einzelheiten: Liste zum Aufklappen, Wörter als einzelne Marken,
    Abgleich mit der Beschreibung des Raums (10.12.2026).
  - Rückgängig und Wiederholen (10.12.2026): Der Stand merkt sich bis zu
    100 frühere Fassungen des Projekts als Text (`record`, `undo`, `redo`
    in `src/stores/editor.js`); eine Tippfolge zählt als ein Schritt.
    Der Verlauf übersteht kein Neuladen der Seite.
  - **Das Spiel liest die JSON-Datei selbst** (10.12.2026):
    `world/karten.py` prüft eine Kartendatei und baut daraus Zeichnung,
    Prototypen und Übergänge; `world/nereid/baumbar.py` ruft das nur noch
    auf. Die Blöcke zum Kopieren und die „Vorsilbe der Blöcke“ je Karte
    gibt es nicht mehr. Die Klassen der Übergänge entstehen beim Laden
    und werden in das Kartenmodul eingetragen, weil das XYZGrid die
    Karten in der Datenbank ablegt und Klassen dort nur über Modul und
    Namen wiederfindet; für Übergänge, die die Datenbank noch kennt, das
    Modul aber nicht mehr, gibt es einen Ersatz
    (`karten.missing_transition`). Ohne den Ersatz ist der ganze
    gespeicherte Wert unlesbar, und `evennia xyzgrid add` scheitert mit
    „'str' object does not support item assignment“. So geschehen auf
    der VM am 10.12.2026 beim Umstieg von den von Hand geschriebenen
    Klassen (`BaumbarToKeller`): Der Ersatz kannte zuerst nur die neuen
    Namen. Behoben und an einer nachgestellten Datenbank geprüft.
  - **Speichern auf dem Server** (10.12.2026): Der Editor lädt und
    schreibt die Dateien in `world/nereid/karten` über
    `/karteneditor/api/karten/` (nur Builder; geschrieben wird nur, was
    `karten.check` annimmt). Committet und gepusht wird von der VM aus,
    von Hand.
  - **Die Datei auf dem Server ist die Quelle** (10.12.2026, Wunsch des
    Besitzers): Der Editor merkt sich im Browser nur noch den Namen der
    zuletzt offenen Datei (`murias-karteneditor-datei` im
    `localStorage`) und lädt sie beim Öffnen frisch (`start` in
    `src/stores/editor.js`; die Seite wird erst danach gezeigt, damit die
    Adresse einer Karte stehen bleibt). Vorher merkte er sich den ganzen
    Stand und zeigte nach einem `git pull` auf der VM den alten; ein
    Speichern hätte die neuere Datei ohne Warnung überschrieben. Aus dem
    alten Eintrag `murias-karteneditor` wird nur der Dateiname gelesen,
    der Eintrag selbst bleibt unangetastet. Ungespeichertes schützt die
    Rückfrage des Browsers beim Verlassen (`beforeunload` in
    `src/App.vue`), nicht mehr eine Kopie.
  - **Abgleich beim Speichern** (10.12.2026): Der Server nennt zu jeder
    Datei eine Prüfsumme ihres Inhalts im Kopf `ETag`; der Editor schickt
    sie beim Speichern als `If-Match` zurück. Hat sich die Datei seitdem
    geändert, antwortet der Server mit 412 und speichert nicht; der
    Editor fragt dann, ob er trotzdem überschreiben soll (Entscheidung
    des Besitzers: fragen, nicht nur ablehnen), und schickt dafür die
    Anfrage ohne `If-Match`. Am Wegwerf-Server im Browser des Containers
    ausprobiert (18 Prüfungen: Datei von außen ändern bei offenem
    Editor, ablehnen, überschreiben, Neuladen mit Ungespeichertem, alter
    Eintrag im Browser), danach die gespeicherte Datei ins Spiel
    gebracht.
  - Am Wegwerf-Server von Anfang bis Ende ausprobiert (10.12.2026): im
    Editor laden, ändern, speichern, `evennia xyzgrid add`, `spawn`,
    `reload`, im Spiel nachsehen und durch die Übergänge gehen.
  - **Ins Spiel bringen per Knopf** (10.12.2026; Entscheidungen des
    Besitzers: nur mit der Berechtigung Developer, Ungespeichertes wird
    vorher gespeichert). `POST /karteneditor/api/karten/<name>/ins-spiel/`
    (`api_publish` in `web/website/views/karteneditor.py`) führt im
    Ordner des Spiels `python -m evennia xyzgrid add world.nereid.<name>`
    und `… xyzgrid spawn` (mit `Y` als Eingabe) als eigene Prozesse aus,
    genau wie von Hand, und lädt den Server eine Sekunde nach der Antwort
    neu (`portal_restart_server`, wie `reload` im Spiel). Erfolg erkennt
    er an den Sätzen „Added (or readded)“ und „spawn complete“ in der
    Ausgabe, weil der Launcher auch bei Fehlern mit 0 endet. Zu einer
    Datei gehört das Modul gleichen Namens in `world.nereid`
    (`MAP_PACKAGE`). Der Editor wartet, bis die Liste der Dateien eine
    andere Kennung des Servers nennt (`SERVER_INSTANCE`, entsteht bei
    jedem Start neu), höchstens zwei Minuten. Am Wegwerf-Server im
    Browser ausprobiert (frische Datenbank, Raum geändert, Knopf, nach
    8 Sekunden „ist im Spiel“, im Spiel nachgesehen, Übergang in den
    Keller benutzt). Nicht am laufenden Server geprüft: der graue Knopf
    für ein Konto ohne Developer (nur in den Tests).
  - **Vorlagen für Räume** (10.12.2026; Entscheidungen des Besitzers:
    echte Vorlagen statt bloßem Kopieren, je Datei statt für alle Dateien
    gemeinsam, das Werkzeug „Übertragen“ leert die eigenen Texte des
    Raums). Dateiformat Version 2: `templates` (Name, `key`, `desc`,
    `details`) und je Raum `template`; Version 1 wird weiter gelesen. Ein
    Raum übernimmt Name und Beschreibung, wenn sie bei ihm leer sind, und
    die Einzelheiten der Vorlage, soweit er ihre Wörter nicht selbst
    belegt (`resolveRoom` in `src/lib/karten.js`, `resolve` in
    `world/karten.py`, dieselbe Regel). Im Spiel steht der fertige Text;
    Evennias Eltern-Prototypen werden dafür nicht benutzt, weil die
    Vorlagen dann als Prototypen im ganzen Spiel angemeldet sein müssten.
    Am Wegwerf-Server im Browser durchgespielt (Raum zur Vorlage machen,
    übertragen, geerbte Einzelheit anpassen, umbenennen, speichern, ins
    Spiel bringen) und im Spiel per Telnet nachgesehen.
  - **Reviere, Bestände, feste Gegner** (10.12.2026): Werkzeug „Revier“
    zum Malen (`BrushPicker.vue`, gemeinsam mit „Vorlage“; gedacht auch
    für Biome und Regionen der Wildnis), Farben je Revier im Gitter
    (`src/lib/palette.js`, `ColorLegend.vue` als Legende), Liste der
    Bestände (`StockList.vue`), Revier und feste Gegner am Raum
    (`RoomSpawns.vue`). Die Gegnerarten holt der Editor vom Server
    (`GET /karteneditor/api/prototypen/`: alle Prototypen mit einer
    Klasse aus `typeclasses/mobs.py`); kennt er sie, meldet er unbekannte.
    Wartezeiten stehen in Sekunden, daneben lesbar (`formatDelay`).
    Umbenennen und Löschen eines Reviers über den Knopf „…“ in der
    Legende (`TerritoryLegend.vue`; Löschen nimmt es allen Räumen und
    streicht seine Bestände, `deleteTerritory`). Am
    Wegwerf-Server mit frischer Datenbank im Browser durchgespielt
    (Revier malen, Bestand mit Riesenasseln, Spinne fest in der Höhle,
    speichern, ins Spiel bringen) und im Spiel nachgesehen: zwei
    Riesenasseln im Keller, die Spinne in der Höhle.
  - **Aufgeräumt** (10.12.2026, Wunsch des Besitzers): dunkles, neutrales
    Farbschema (Tailwinds „neutral“, Bernstein nur für Auswahl und
    Ungespeichertes; Bausteine `.btn`, `.btn-primary`, `.btn-danger`,
    `.btn-ghost`, `.field`, `.panel` in `src/style.css`). Rückfragen in
    einem eigenen Fenster statt `confirm` und `prompt` des Browsers
    (`src/stores/dialog.js`, `src/components/AppDialog.vue`); nur die
    Rückfrage beim Verlassen der Seite bleibt die des Browsers, anders
    geht es dort nicht. Die Abläufe rund um Dateien stehen in
    `src/composables/fileActions.js`, die Kopfzeile zeigt nur noch Knöpfe;
    Datei, „ungespeichert“ und Meldungen stehen in `StatusBar.vue`. Raum
    und Vorlage teilen sich die Felder (`TextFields.vue`). Werkzeuge in
    drei Gruppen (Werkzeug, Wege, Vorlage).
  - Nebenbei gefunden: Evennias Tests geben dem Testkonto die Berechtigung
    Developer; die Tests „nur für Builder“ liefen deshalb bisher als
    Developer. `builder()` in `world/test_karteneditor.py` leert jetzt
    vorher die Berechtigungen.
  - **Denkbar als Nächstes, erst auf Zuruf des Besitzers:** ein Knopf
    oder eine Anzeige für `git`; die Wildnis (Wildlands) im Editor, dafür
    ist der Router da; eine aus der Datei gestrichene Karte beim Ins-Spiel-
    Bringen mit `xyzgrid delete` aus dem Spiel nehmen.
  - Schwachstelle: Wird eine ganze Karte aus der Datei gestrichen, ohne
    sie vorher mit `evennia xyzgrid delete` aus dem Spiel zu nehmen,
    scheitert das XYZGrid beim nächsten Neuladen an der Karte, die es
    noch in der Datenbank hat (Verhalten des Contribs, im Editor nicht
    abgefangen).
  - Offen: Die Karten von Furtheim und dem Wachturm
    (`world/nereid/places.py`) haben keine JSON-Datei; der Editor kennt
    weder `$state(...)` noch die Angabe `outdoor` je Raum, die dort
    vorkommen.
- Die meisten Tests laufen mit Evennias Vorgaben statt mit den
  Einstellungen des Spiels (englische Meldungen). Wer die Einstellungen
  braucht, nimmt `EvenniaCommandTest` statt `BaseEvenniaCommandTest`.
- Am laufenden Server ausprobieren geht auch im Container: mit
  `EVENNIA_SUPERUSER_USERNAME` und `EVENNIA_SUPERUSER_PASSWORD` in der
  Umgebung `evennia start`, dann `tools/play.py` über Telnet, am Ende
  `evennia stop`. Befehle mit Rückfrage und Menüs lassen sich so wirklich
  prüfen.
- Namen deutscher Befehle entscheidet der Besitzer; vorher fragen.
- Der Arbeits-Branch der Sitzung wird nach jedem Mergen auf `main`
  zurückgesetzt und neu gepusht; in *murias* wie im Fork (dort auf
  `feature/german`).
- Für das Balancing gab es ein Skript, das Kämpfe nach `world/regeln.py`
  tausendfach durchrechnet. Es lag außerhalb des Repositorys und ist mit
  der Sitzung verloren; die Ergebnisse stehen oben bei den Gegnern. Wer
  wieder rechnen will, schreibt es neu (rund 80 Zeilen: zwei Kämpfer mit
  Trefferpunkten, Angriff, Ausweichen, Parade, Würfeln, Rüstung; Runde
  für Runde `skill_test`, `best_defence`, `resolve_attack`,
  `damage_taken`, `max_damage`).
- Der Besitzer spielt auf der VM `gaming` und meldet, was ihm auffällt.
  Nach einem Mergen braucht er die Schritte für die VM: `git pull`, dann
  `evennia reload`, bei geänderten Einstellungen `evennia reboot`, bei
  geänderten Karten `evennia xyzgrid add …` und `evennia xyzgrid spawn`.
  Ob Figuren neu erschaffen werden müssen, dazusagen.

**Aufgeschoben, in dieser Reihenfolge besprochen:**

- Auf der VM ausprobieren, nach `evennia reboot`: Anmelden mit den dort
  vorhandenen Konten, Übersicht, `erschaffe`, `spiele`, `verlasse`,
  `lösche`, `registriere`. Gelaufen ist das nur auf einem Wegwerf-Server
  mit leerer Datenbank.
- Die sichtbare Karte.
- Der Begrüßungsbildschirm (`server/conf/connection_screens.py`): Der
  Besitzer bearbeitet ihn selbst; er nennt noch `create`.

## 1. Contrib `german` (im Fork `peddn/evennia`, `evennia/contrib/base_systems/german/`)

### Grammatik (`grammar.py`)

- **Nur Adjektive reichen nicht.** „nimm den rostigen“ wird nicht gefunden,
  es muss ein Nomen folgen. (geprüft)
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

- **`schau an` findet „Anna“**, weil Evennias Suche auch Wortanfänge
  findet und „an“ der Anfang des Namens ist. (geprüft)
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

- **Ein Detail ist unerreichbar, solange ein gleichnamiges Ding in
  Reichweite ist**, auch im eigenen Inventar. Evennias `look` aus
  `extended_room` verhält sich genauso. Details sollten Namen bekommen, die
  kein Ding trägt. (geprüft)
- **Figuren verlieren ihre Umlaute.** Evennia wandelt den Namen einer Figur
  beim Anlegen in lateinische Buchstaben um: Aus „Händler“ wurde im Versuch
  „Handler“, danach fand `gib … an den Händler` niemanden. Das trifft auch
  Spielernamen wie „Jörg“. Evennia sieht dafür eine überschreibbare Methode
  vor (`DefaultCharacter.normalize_name`); eine deutsche Fassung, die ä, ö,
  ü und ß behält, gehört ins Contrib. (geprüft; die Methode nur gelesen)
- **Wer etwas tut, wird uneinheitlich genannt.** `nimm` und `leg` nennen den
  Handelnden mit seinem bloßen Namen („Händler nimmt …“), `gib` mit Artikel
  („der alte Händler gibt dir …“), und dann beginnt der Satz mit einem
  Kleinbuchstaben („der dicke Wirt gibt dir einen rostigen Dolch.“). Für
  Spielerfiguren ohne Grammatik fällt beides nicht auf. (geprüft)
- **Ein Ding ohne das Mixin wird in deutschen Sätzen englisch benannt**
  („Du nimmst a sword.“), weil dann Evennias eigene Benennung greift.
  (aus dem Code)
- **Geschweifte Klammern in einem Namen** lassen `nimm` und `leg` mit
  einem Fehler abbrechen (`KeyError`), weil der Name in die Vorlage für die
  Umstehenden eingesetzt wird. Das Ding ist dann schon bewegt, die
  Umstehenden erfahren nichts. (geprüft mit „Topf {klein}“)
- **Gemischte Stapel werden falsch benannt.** Evennia hält Dinge für
  gleich, wenn der Name gleich ist; die Grammatik sieht es nicht. Liegen
  ein roter und ein grüner Apfel da, meldet `nimm 2 Äpfel` „Du nimmst zwei
  rote Äpfel.“ Benannt wird nach dem ersten. `besitz` zählt richtig
  getrennt. (geprüft)
- **`flüster` beugt den Empfänger nicht:** „Du flüsterst Wirt zu“, nicht
  „dem dicken Wirt“. Den Satz baut Evennia (`at_say`) mit dem bloßen
  Namen. Mehrere Empfänger stehen mit Komma und in zufälliger Reihenfolge
  da („Char, Wirt“). (geprüft)
- **Wer mehr verlangt, als da ist, bekommt, was da ist:** `nimm 5 Äpfel`
  bei dreien nimmt drei, ohne Hinweis. So macht es auch Evennias `get`.
  (geprüft)
- **`ende/alle` verabschiedet nur die Verbindung, die den Befehl gab.** Die
  anderen werden ohne Text getrennt. So macht es auch Evennias `quit/all`.
  (aus dem Code)
- **`rechte` zeigt eine leere Zeile,** wenn die Figur keine eigenen
  Berechtigungen hat („Figur Tom: “). Das ist der Normalfall, die Rechte
  hängen am Konto. So macht es auch Evennias `access`. (geprüft)
- **Noch englisch:** am Konto die Kanal-Befehle (`@channel`), `option`
  und einige weitere, und die Befehle vor dem Anmelden außer
  `registriere` (`connect`, `quit`, `look`, …), darunter das dortige
  `help`. Die rund 50 Befehle für Builder und Verwaltung bleiben bewusst
  englisch.
- **`kürzel` ist eine Nachbildung von Evennias `nick`,** kein Aufsatz:
  Dessen Texte stehen fest im Ablauf. Ändert Evennia `nick`, muss
  `kürzel` von Hand nachgezogen werden.
- **Rückfragen von `say` und `pose` sind englisch** („Say what?“), weil die
  Kurzformen `"`, `'` und `:` bei den englischen Befehlen geblieben sind.
- **Zahlwörter werden nicht verstanden:** `nimm 2 Äpfel` geht, `nimm zwei
  Äpfel` nicht. (aus dem Code)
- **Dinge ohne Grammatik haben keine Mehrzahl:** Zwei „Apfel“ ohne Angaben
  erscheinen als „zwei Apfel“. (geprüft)
- **`gib` meldet nur den Beteiligten,** nicht den Umstehenden. So macht es
  auch Evennias `give`.
- **`hilfe` übersetzt drei Sätze am Wortlaut.** „There is no help topic
  matching …“, der Hinweis auf Treffer in den Texten und „No help entry
  found for …“ entstehen mitten im Ablauf von Evennias `help` und werden
  in `hilfe` am englischen Text erkannt und ersetzt (`_HELP_TEXTS`).
  Formuliert Evennia sie um, erscheinen sie wieder englisch; die Tests
  bemerken das. Die Alternative wäre eine Kopie von rund 200 Zeilen
  Ablauf. (geprüft, dass es jetzt greift)
- **Die Links im Index von `hilfe`** entstehen ebenso: Evennia baut sie
  mit `help`, `hilfe` tauscht das Wort im fertigen Text aus. (geprüft)
- **`hilfe` zeigt deutsche und englische Befehle nebeneinander,** die
  deutschen unter „Allgemein“, die englischen unter „General“ und
  „System“; `nimm` und `get` stehen also beide da. (geprüft)
- **`?` zeigt die englische Hilfe,** weil das Alias bei `help` geblieben
  ist. So entschieden, siehe „Entschieden“. (aus dem Code)
- **Der Seitenumbruch langer Hilfetexte ist englisch:** Die Fußzeile
  („more … [n]ext …“) und die Tasten `n`, `p`, `t`, `e`, `q` stehen fest
  in Evennias `evmore.py`. Abschaltbar mit `HELP_MORE_ENABLED = False`.
  (aus dem Code)
- **`nachricht` ist eine Nachbildung von Evennias `page`,** wie `kürzel`
  von `nick`: Dessen Texte stehen fest im Ablauf. Ändert Evennia `page`,
  muss `nachricht` von Hand nachgezogen werden.
- **Die meisten Tests von *murias* laufen mit Evennias Vorgaben,** nicht
  mit den Einstellungen des Spiels: `BaseEvenniaCommandTest` setzt alle
  Einstellungen zurück, deshalb steht dort „Could not find“ statt „Kann …
  nicht finden“. Nur `TestTimeZone` benutzt `EvenniaCommandTest` und damit
  `server/conf/settings.py`. (geprüft)
- **Ältere Nachrichten tragen englische Monatsnamen** („Dec 7“). Das Datum
  formt Evennia (`datetime_format`). (aus dem Code)
- **Ein Empfänger, dessen Name wie der Anfang des Textes lautet,** wird
  bei `nachricht` ohne Gleichheitszeichen als Empfänger genommen:
  `nachricht Tom ist da` schreibt „ist da“ an Tom, auch wenn es als Text an
  den letzten Empfänger gemeint war. So macht es auch `page`. (aus dem
  Code)
- **`:` am Anfang einer Nachricht** macht daraus eine Handlung, dann steht
  der Name doppelt: „Tom schreibt dir: Tom winkt“. (geprüft)
- **`passwort` zeigt das Passwort beim Tippen,** altes wie neues, wie
  jeder Befehl mit Klartext-Angaben; Evennias `password` ebenso.
- **`verbindungen` hängt am Konto, Evennias `sessions` an der
  Verbindung.** Im Spiel macht das keinen Unterschied; nur wer angemeldet
  ist, hat das Konto. (aus dem Code)
- **Eine einzelne Rubrik bekommt im Index keine Überschrift.** Gibt es
  unter „Spiel & Welt“ nur eine Rubrik, stehen die Themen ohne deren
  Namen da. So macht es auch Evennias `help`. (geprüft)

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

- **Tests, die an Inhalten des Besitzers hängen** (bewusst stehen
  gelassen, 11.12.2026): `test_texte` legt Namen der Karten, die Zahl der
  Gegnerarten (8) und Werte der Riesenratte fest; die Wildlands-Tests
  zitieren Texte von Nereid; `test_values`/`test_bites` in `test_gegner`
  und die Materialien und Wörter in `test_ausruestung` legen Werte der
  Gegner und Ausrüstung fest. Ändert er diese Inhalte, scheitern Tests,
  ohne dass etwas kaputt ist; dann den Test anpassen. Ebenfalls offen:
  den Stufenaufstieg als reine Funktion (`regeln.apply_xp`) herausziehen,
  dann braucht `test_gain_xp_and_level_up` keine Datenbank mehr.

- **Reset der Reviere, offen:** ob Spieler etwas vom Reset merken sollen,
  außer an Türen; feste Dinge auch an Vorlagen; feste Dinge in Truhen
  statt auf dem Boden. Die Meldungen „Der Schlüssel ist verbraucht.“ und
  die der Tür sind Meldungen der Spielmechanik und können vom Besitzer
  ersetzt werden.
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
- **`at_traverse` des Ausgangs ersetzt Evennias Fassung ganz**, statt sie zu
  erweitern. Ändert Evennia dort etwas, bekommt *murias* es nicht mit.
- **`klettere` und `schwimme` suchen den Ausgang selbst**, mit einer eigenen
  Schleife statt mit Evennias Suche.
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
- **Zwei Stellen fangen weiterhin jeden Fehler ab** (`PlaceRoom.area` und
  `find_place_room`, jeweils `except Exception`). Tippfehler in den
  Einstellungen eines Ortes meldet inzwischen `check_areas` beim
  Serverstart; andere Fehler an diesen Stellen blieben unbemerkt.
- **Builder sehen die Raumnummer doppelt:** „Am Nordtor[#23(2,4,furtheim)](#23)“,
  einmal von `xyzgrid`, einmal von Evennia.
- **Nach `xyzgrid spawn` fehlen die Tore, bis der Server neu lädt.** Der
  Abgleich läuft nur beim Serverstart.
- **`TestPlaces` baut für jeden Test alle Orte neu auf** und braucht 20 der
  35 Sekunden. Beim Aufräumen (Paket 3) bewusst nicht angefasst: Die Orte
  einmal je Klasse aufzubauen, verträgt sich schlecht mit Evennias
  Zwischenspeicher für Objekte und könnte Tests wackelig machen.
- **Mechanik und Testwelt sind in den Tests verwoben.** Die Tests benutzen
  feste Koordinaten von Nereid; wer die Testkarte umzeichnet, muss sie
  nachziehen.
- **Nicht getestet:** das Skript `WeatherWatch` selbst (nur die Funktion,
  die die Meldungen auswählt), die Wetterkarte und `tools/play.py`.
- **Gemischte Sprache bei den Feldnamen von `Site`:** `biom`, `bewegung`,
  `ueberlagerung` neben `height`, `moisture`, `shelter`.
- **Die Weltbeschreibung hält auch Zustand:** die Verschiebung der
  Wetterzeit (`time_offset`) liegt an `WorldDefinition`, obwohl die Klasse
  sonst nur beschreibt.
- **Karten werden nur einmal gelesen.** Nach einer Änderung an einer
  `.map`-Datei braucht es ein `evennia reload`.
- **Eigene Meldungen benutzen den nackten Namen** (fünf Stellen in
  `rooms.py` und `places.py`, z.B. „… verlässt den Ort durch das Nordtor“).
  Für Spielercharaktere stimmt das. Ein Wesen mit Grammatik stünde dort als
  „Wolf verlässt …“ statt „Ein Wolf verlässt …“.
- **Mehrere Namen für ein Detail** (`"gras;wiese;halme"`) gibt es nur in der
  Wildnis. In den Orten hat jedes Detail genau einen Namen.
- **`look` und `schau` sind zwei Befehle** nebeneinander.
- ***murias* startet nicht ohne den Fork** mit dem Contrib `german`.
- **Altlast auf der VM `gaming`:** Dinge, die vor der Korrektur an der
  Wildnis dort abgelegt wurden, haben keinen Ort mehr.

### Mehrere Spielfiguren je Konto

Gebaut am 07.12.2026 (siehe „Erledigt“). Was dabei offen geblieben ist:

- **Im Menü sind Evennias Menüwörter englisch:** `help` zeigt „Befehle:
  <menu option>, help, quit“, und `quit`, `q` oder `exit` beenden das Menü
  wie `abbrechen`. Sie stehen fest in Evennias `evmenu.py`. Als Name
  eingetippt wirken sie als Befehl; als Name wären „Help“, „Quit“ und
  „Exit“ sonst erlaubt. (geprüft für `help`, der Rest aus dem Code)
- **Eine unfertige Figur ohne Namen kann der Spieler nicht löschen.** Sie
  trägt einen zufälligen Platzhalter, den die Übersicht nicht zeigt, und
  zählt als eine der drei Figuren. Er kann sie nur fertig erstellen. Hat
  sie schon einen Namen (unterbrochen bei der Bestätigung), geht `lösche
  <Name>`. (aus dem Code)
- **Ein gewählter, aber nicht bestätigter Name bleibt vergeben,** solange
  die unfertige Figur liegt, auch über Wochen. (aus dem Code)
- **Namen:** nur Buchstaben (a–z, ä, ö, ü, ß), 3 bis 20, erster groß,
  Rest klein. „McDonald“, „Anna-Lena“ oder „Tom der Große“ gehen nicht.
  Die Regel stammt nicht vom Besitzer, sondern ist eine erste Setzung;
  sie steht in `world/chargen.py` (`name_problem`, `tidy_name`).
- **Umlaute in Namen:** Im Menü bleiben sie erhalten („Jörg“, geprüft).
  Der Vergleich „schon vergeben“ sieht bei Umlauten aber nur gleiche
  Schreibung: SQLite vergleicht Groß und Klein nur für a–z. Weil das Menü
  die Schreibung vereinheitlicht, fällt das erst auf, wenn die Verwaltung
  eine Figur „JÖRG“ von Hand anlegt. (aus dem Code)
- **Namen von Figuren und Konten sind getrennt.** Eine Figur darf heißen
  wie ein fremdes Konto. (aus dem Code)
- **Bestehende Konten** behalten ihre Figur und stehen nach dem Anmelden
  in der Übersicht; `spiele` ohne Namen nimmt die zuletzt gespielte.
  (aus dem Code, auf der VM nicht ausprobiert)
- **Neue Figuren beginnen im Limbo** (`START_LOCATION`, Vorgabe „#2“),
  wie bisher neue Konten. (geprüft)
- **`erschaffe` gibt es nur außerhalb einer Figur.** Wer gerade spielt,
  liest „Der Befehl 'erschaffe' ist nicht verfügbar. Meintest du
  vielleicht "flüstere"?“ und muss erst `verlasse` eingeben. So sperrt es
  Evennias Contrib (`is_ooc()`); der Verwalter ist davon ausgenommen.
  (geprüft)
- **Vor dem Anmelden ist nur `registriere` deutsch.** Englisch bleiben
  dort `connect`, `quit`, `look`, `help` (ein `hilfe` gibt es dort nicht:
  „Der Befehl 'hilfe registriere' ist nicht verfügbar“) und die drei
  Befehle für Client-Einstellungen. Deren Texte stehen wie bei `create`
  fest in Evennias `unloggedin.py`, ohne Markierung zum Übersetzen.
  (geprüft)
- **Der Begrüßungsbildschirm ist englisch und nennt `create`.**
  `server/conf/connection_screens.py`; der Besitzer bearbeitet ihn selbst
  (07.12.2026).
- **`registriere` zeigt das Passwort bei der Rückfrage im Klartext,** wie
  Evennias `create`. So gewollt, siehe „Entschieden“.
- **Höchstens zwei neue Konten in zehn Minuten von einer Adresse**
  (`CREATION_THROTTLE_LIMIT`, `CREATION_THROTTLE_TIMEOUT`, Evennias
  Vorgaben). Das dritte wird abgelehnt; die Meldung kommt aus Evennias
  Übersetzung. Trifft etwa zwei Spieler hinter demselben Anschluss nicht,
  eine Familie mit drei Neulingen schon. (die Grenze im Test erlebt, die
  deutsche Meldung nicht gesehen)
- **Die dritte Figur kann eine unfertige sein:** Dann steht „3/3“ da, und
  eine weitere geht erst, wenn die unfertige fertig erstellt oder eine
  andere gelöscht ist. (geprüft)
- **Außerhalb der Figur fehlen die deutschen Befehle der Figur,** etwa
  `kürzel`; `schau` gibt es dort jetzt. Englisch sind dort weiter die
  Kanal-Befehle und `option`.
- **`charcreate` und `ic` bleiben daneben erhalten;** `charcreate` führt
  in dasselbe deutsche Menü. (aus dem Code)
- **Das Menü fragt Volk, Werte und Namen, sonst nichts.** Grammatik für
  Figuren (Geschlecht für „er“/„sie“) und eine Beschreibung wären weitere
  Knoten; die Beschreibung setzt man bis dahin mit `beschreibe`.

## 3. Evennias deutsche Übersetzung (`evennia/locale/de`)

Stand 07.12.2026, gezählt mit `msgfmt --statistics`: 157 übersetzt, 82 leer,
7 als unsicher markiert; dazu etwa 3 Texte, die im Code stehen, aber in der
Datei fehlen.

Für Spieler sichtbar und noch englisch:

| Englisch | Wo |
|---|---|
| `somewhere`, `nowhere` | Ortsangaben in Meldungen |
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

## 4. Beiträge an Evennia

**Für den Beitrag des Contribs `german` gesondert zu entscheiden**
(14.12.2026): `nimm`, `leg` und `gib` kennen „Haufen“ (ein Ding mit
`split_off(zahl)`, in *murias* das Geld). Das ist nichts Sprachliches,
und Evennias eigene `get`, `drop` und `give` kennen es nicht; ein Prüfer
dort könnte danach fragen. Die Änderung ist ein eigener Commit
(peddn/evennia#19) und lässt sich für den Beitrag herauslassen oder
getrennt begründen. Nebenwirkung im Spiel: Die englischen Befehle teilen
nicht, `get 50 lapis` nimmt den ganzen Haufen.

Zwei weitere Fehler in Evennia, beim Bauen von `kürzel` gesehen, nicht
behoben und nicht gemeldet (07.12.2026, Stand `98b9df2`):

- `evennia/typeclasses/attributes.py`, Prüfung der `$`-Platzhalter eines
  Nicks: Verglichen wird nur, ob beide Seiten überhaupt Platzhalter haben,
  nicht welche. `nick bau $1 = create $1;$2` wird angenommen. (geprüft)
- `evennia/commands/default/general.py`, `CmdNick.func`: Der Block zum
  Anzeigen eines Nicks steht dreimal hintereinander; die zweite und dritte
  Fassung sind unerreichbar und benutzen eine Variable, die es nicht gibt.
  (gelesen)

Vier weitere, beim Bauen von `passwort`, `verbindungen` und `nachricht`
gesehen, ebenfalls nicht behoben und nicht gemeldet (07.12.2026, Stand
`98b9df2`); die deutschen Befehle haben sie nicht:

- `evennia/commands/default/account.py`, `CmdPassword.func`: Jede
  Beanstandung eines neuen Passworts erscheint so oft, wie es
  Beanstandungen gibt (bei „123“ dreimal drei Zeilen), weil die Schleife
  zweimal über dieselbe Liste läuft. (geprüft)
- `evennia/commands/default/account.py`, `CmdSessions.func`: Die Ausgabe
  steht in der Schleife über die Verbindungen. Bei zwei Verbindungen
  kommt die Tabelle zweimal, erst mit einer, dann mit zwei Zeilen; ohne
  Verbindung käme nichts. (gelesen)
- `evennia/commands/default/comms.py`, `CmdPage.func`: Die Nachricht wird
  gespeichert, bevor geprüft ist, ob der Empfänger Nachrichten annimmt.
  Wer sie ablehnt, hat sie trotzdem in seiner Liste, und der Absender
  liest „You paged  with: …“ mit leerem Namen. (gelesen)
- `evennia/commands/default/comms.py`, `CmdPage.func`: Die Liste der
  Nachrichten zeigt die Uhrzeit in der Zeitzone des Spiels, wählt aber im
  Vergleich mit der Weltzeit, ob Sekunden, Minuten oder das Datum
  erscheinen, weil `datetime_format` die Zeitzone nicht mitbekommt. In
  `nachricht` behoben und dort mit einem Test belegt. (gelesen)

Der Fork ist dafür so geordnet (07.12.2026): `main` ist eine Kopie des
Originals, `feature/german` der Arbeits-Branch mit allem zusammen. Der
Besitzer möchte das Contrib später einreichen.

Evennias Vorgaben (`docs/source/Contribs/Contribs-Guidelines.md`,
`.github/CONTRIBUTING.md` im Repository): Ein Contrib liegt nur in seinem
eigenen Ordner, soll möglichst nur vom Kern abhängen, braucht Tests und ein
README in fester Form; unzusammenhängende Beiträge kommen getrennt.
`feature/german` lässt sich deshalb nicht einreichen, wie er ist. Es werden
drei Beiträge, jeder auf einem eigenen Branch aus `main`:

| Beitrag | Inhalt | Stand |
|---|---|---|
| Wildnis-Korrektur | zwei Fehler in `wilderness.py`, mit Tests | Branch `fix/wilderness-move-hooks` fertig; Notiz: [upstream/wilderness-move-hooks.md](upstream/wilderness-move-hooks.md). Offen: Pull Request, Eintrag im Änderungsprotokoll, Evennias übrige Tests |
| Deutsche Übersetzung | die vier Einträge in `locale/de` („Ausgänge“, „Personen“, „Du siehst“, „und“) | Branch noch anzulegen |
| Contrib `german` | nur der Ordner `contrib/base_systems/german/`, als ein aufgeräumter Commit | Branch noch anzulegen, erst wenn das Contrib zur Ruhe gekommen ist (Befehle für Nehmen und Ablegen fehlen noch) |

Zu beachten: Ohne die vier Übersetzungen zeigt das Contrib „Exits:“ und
„You see:“. Entweder kommt die Übersetzung zuerst zu Evennia, oder das
README des Contribs nennt sie als Voraussetzung.

## Erledigt

- **Quests und Naldors Auftrag (20.12.2026):** `world/quests.py`, Befehl
  `quests`, Bedingungen an Auslösern, die Auslösersprache auf Englisch.
  Beschreibung in Abschnitt 0. Nur durch Tests geprüft.
- **Einfacher Ankauf (17.12.2026):** `buys` und `ankauf` für Händler,
  Gerüst `Haendler`, `BROT`. Beschreibung in Abschnitt 0 und
  `docs/wirtschaft.md`. Nur durch Tests geprüft.
- **Der Wirt als Händler (15.12.2026):** `Merchant` in
  `typeclasses/npcs.py`, `world/handel.py`; Kaufen im Gespräch mit
  Angebot, Bestellung, Herstellen, Zahlung und Beleidigtsein.
  Beschreibung in Abschnitt 0. Nur durch Tests geprüft.
- **Geld als Ding (14.12.2026):** `typeclasses/money.py`, Prototyp
  `LAPIS`; im Contrib `german` teilen `nimm`, `leg` und `gib` Haufen, dazu
  `gib <wem> <was>`. Rattensoldaten tragen Lapis. Beschreibung in
  Abschnitt 0. Nur durch Tests geprüft.
- **NPCs mit Auslösern (14.12.2026):** `sag zu` im Contrib `german`;
  `typeclasses/npcs.py`, `world/npcs.py`, Gerüst `Wirt`. Beschreibung in
  Abschnitt 0. Nur durch Tests geprüft.
- **Erfahrung fürs Herstellen (14.12.2026):** Ein gelungenes Stück
  bringt Erfahrung für die Stufe, nach Wert und Stufe des Rezepts;
  Sammeln und Verwerten bringen keine. Beschreibung in Abschnitt 0. Nur
  durch Tests geprüft.
- **Herstellen als Ablauf mit Dauer (14.12.2026):** Schritte über die
  Dauer des Rezepts, Meldungen in drei Fassungen (Hersteller, Gilde,
  andere), `abbrechen`, Abbruch beim Weggehen und im Kampf, Mühe nach
  der Dauer. Beschreibung in Abschnitt 0. Nur durch Tests geprüft.
- **Herstellen (Paket 4, Schritt 3; 14.12.2026):** sieben Verben
  (`commands/herstellen.py`, `regeln.CRAFTING`), acht Rezepte
  (`world/rezepte.py`) über Evennias Contrib `game_systems/crafting`,
  fünf Herstellungshandwerke, Güte nach dem Ausgang der Probe, Werkzeug
  und Werkstätten als Prototypen; Fledermausflügel ist Fell. Beschreibung
  in Abschnitt 0. Nur durch Tests geprüft. Dabei repariert:
  `world/test_texte.py` schlug seit den Karten vom 14.12.2026 fehl, weil
  Räume ohne eigenen Namen den ihrer Vorlage tragen.
- **Gilden (Paket 4, Schritt 1; 12.12.2026, #61):** fünf Gilden als Marke
  an der Figur in der Gruppe `gilde` (`regeln.GUILDS`, Figur: `guilds()`,
  `in_guild()`); Befehle einer Gilde über die Sperre
  `cmd:tag(<gilde>, gilde)` (`regeln.guild_lock`); `zerlege` nur für
  Stücke der eigenen Gilde (`Gear.guild()`, `regeln.gear_guild`);
  `fertigkeiten` zeigt die Gilden und nur deren Handwerke. Geprüft am
  Wegwerf-Server.
- **Vorkommen und Sammelbefehle (Paket 4, Schritt 2; 12.12.2026, #62,
  #63):** `typeclasses/deposits.py` mit Art, Gilden und Ertrag; sehen und
  finden nur Mitglieder der Gilden (Sperrfunktion `guild_member` in
  `server/conf/lockfuncs.py`); der Ortsraum zeigt die Vorkommen als Sätze
  je Art (`world/vorkommen.py`). Sammelbefehle `hacke` (Holzfällen, Axt
  oder Streitaxt), `schürfe` (Bergbau, Spitzhacke), `pflücke`
  (Kräuterkunde), `ernte` (Ernten) in `commands/handwerk.py`, Regeln in
  `regeln.GATHERING`. Nachwachsen über die Bestände; die Auswahl im
  Editor bietet auch Vorkommen an. Nur in Orten (Kartendateien), nicht in
  der Wildnis. Beschreibung in `docs/rohstoffe.md`. Geprüft am
  Wegwerf-Server.

- **Raumklassen und Raummeldungen (11.12.2026):** Raumklassen stehen im
  Ordner `world/nereid/raeume/`, eine Datei je Ort (der Bretterraum in
  `baumbar.py`); der Editor findet neue Dateien von selbst. Raummeldungen
  an Raum und Vorlage im Editor (Kartendatei Version 8), im Spiel als
  `room_messages` des Raums, abgespielt von `world/ambient.py` im Wechsel
  mit den Gegnern, nur wo jemand spielt.
- **Bretterraum (11.12.2026):** die erste Raumklasse, vom Besitzer selbst
  geschrieben (`hebe bretter`, Abklingzeit über das Contrib `cooldowns`).
  Getestet in `world/test_raeume.py` (12.12.2026, von Claude auf Wunsch
  des Besitzers): geprüft wird das Verhalten, nicht seine Texte.

- **Feld „Verhalten“ (11.12.2026):** Ein Raum kann im Karteneditor eine
  Raumklasse aus `world/nereid/raeume/` bekommen (`typeclass` in der
  Kartendatei, Version 7). Grundlage dafür, dass der Besitzer eigenen
  Python-Code schreibt; die Datei `raeume.py` ist angelegt, die Klassen
  schreibt er. Das Laden der Module vor dem `spawn` verhindert doppelte
  Räume; ein Raum tauscht seine Klasse sofort aus.

- **Reset der Reviere, Schritt 2 (11.12.2026):** feste Dinge am Raum
  (`items` in der Kartendatei, Version 6; im Editor am Raum). Vorläufig
  so gewählt, bis der Besitzer anders entscheidet: Ein festes Ding kommt
  zurück, wenn keines seines Prototyps mehr im Raum liegt (wer es
  mitnimmt, behält es); es liegt schon nach „Ins Spiel bringen“ da; nur
  Räume mit Revier werden zurückgesetzt.

- **Tests ausgedünnt (11.12.2026):** 317 statt 369 Tests, etwa 103 statt
  145 s. Doppelte Prüfungen zusammengelegt, Tabellen statt Einzeltests,
  Prüfungen ohne Datenbank in `SimpleTestCase`, die Tests des
  Karteneditors mit einem einzigen Konto (`setUpTestData`), `TestPlaces`
  baut einmal je Klasse, gemeinsame Hilfen in `world/testhilfe.py`.
  Dabei zwei Fehler gefunden, durch die sich Tests gegenseitig störten
  (Prototypen der Module nach `TestPlaces`, ein veraltetes Attribut im
  Zwischenspeicher). `Weapon.roll_damage` war ungenutzt und ist entfernt.

- **Paket 1, Fehler, die ein Spieler bemerkt (06.12.2026):** Die Suche
  prüft erst den genauen Namen, dann gebeugte Formen, dann Wortanfänge
  („Dolche“ findet den Dolch, nicht das Dolchetui). Dinge werden nur
  zusammengezählt, wenn Name und Grammatik gleich sind. In Namen aus
  mehreren Wörtern wird das erste Wort gebeugt („des Schwerts aus Stahl“).
  Zugänge haben ein Geschlecht (`Portal.gender`), Meldungen bilden daraus
  den Artikel. Ein Schritt auf ein gesperrtes Feld antwortet immer mit „In
  diese Richtung geht es nicht weiter.“ Die Befehle der Wildnis sprechen
  durchgehend Deutsch.
  Berichtigung dazu: Normale Spieler bekamen an der Steilwand schon vorher
  eine Antwort (Evennias „Du kannst da nicht hingehen.“); stumm war es nur
  für Superuser.

- **Paket 2, Fallen für den Autor (07.12.2026):** Das Prüfskript meldet
  jetzt Tippfehler in Sätzen (unbekannte Platzhalter, Bedingungen und
  Werte; das Vokabular steht als `STATE_VALUES` in `world.py`) und Zeichen,
  die in einer Tabelle doppelt vergeben sind. Die Einstellungen der Orte
  werden beim Serverstart geprüft (`check_areas`), Meldungen stehen im
  Protokoll. Der Hinweis am Ausgang fängt keine Fehler mehr pauschal ab.
  Die Beispielwelt des Contribs hinterlässt nichts mehr am Charakter und
  speichert keine leeren Beschreibungen.
  Dabei gelernt: `weather_at` eines Ortes muss kein betretbares Feld sein.
  Furtheim nimmt eine Stelle innerhalb seiner Mauern, wo die Biom-Ebene leer
  ist.

- **Paket 3, Aufräumen (07.12.2026):** Die 31 rechnenden Tests laufen ohne
  Datenbank (Gesamtlauf 35 statt 50 Sekunden). Die Zeile der Ausgänge baut
  eine gemeinsame Funktion `exits_line`. Das Intervall der Wettermeldungen
  steht nur noch im Skript. `scipy` ist auf 1.18.1 festgelegt.
  `tools/play.py` nimmt das Passwort aus `MURIAS_PASSWORT` oder fragt
  danach, und kennt `--host` und `--port`. `schau` sucht nur noch einmal.

- **Fork geordnet (07.12.2026):** `main` im Fork war durch einen Merge der
  alten Fassung des Contribs vier Commits vom Original abgewichen. Der
  Besitzer hat ihn von der VM aus auf den Stand des Originals (`98b9df2`)
  zurückgesetzt. Das war zugleich das erste Hochladen von der VM über den
  Deploy-Key; es funktioniert.

- **Deutsche Befehle der Gruppe 1 (07.12.2026):** `nimm`, `leg`, `gib`,
  `ausrüstung`, `sag`, `flüster`, `mime`, `beschreibe`, `kürzel`,
  `rechte` im Contrib. Mit `schau` sind damit alle Befehle der Figur
  übersetzt außer `help`. Dazu vom Konto `wer` und `ende`, in einem
  eigenen Befehlssatz `GermanAccountCmdSet`.
  Dinge stehen im Akkusativ, der Empfänger bei `gib` im Dativ. Die Sätze von
  `sag` und `flüster` baut Evennia selbst; das Deutsch kommt aus fünf neuen
  Einträgen der Übersetzung.
- **`sag` und `mime` verlangen ein Leerzeichen nach dem Befehlswort
  (07.12.2026, peddn/evennia#8):** Vorher sagte „sagt Hallo“ „t Hallo“ und
  „mimen wir“ zeigte „n wir“, weil beide von `say` und `pose` erbten, dass
  der Text direkt am Befehlswort hängen darf. Jetzt sind solche Eingaben
  kein Befehl mehr. `"Hallo` und `:lacht` gehen weiter über die englischen
  Befehle. Nebenwirkung: `mime's Hut fällt.` braucht jetzt ein Leerzeichen
  nach `mime`.
- **`hilfe` (07.12.2026):** Deutscher Hilfe-Befehl für Figur und Konto,
  im Contrib. Suche, Rubriken und Unterthemen kommen unverändert von
  Evennias `help`; überschrieben sind die beiden dafür vorgesehenen Hooks
  für das Aussehen (`format_help_entry`, `format_help_index`): deutsche
  Beschriftungen („Hilfe zu …“, „auch:“, „Unterthemen:“, „Weitere
  Vorschläge:“, „Befehle“, „Spiel & Welt“), und Links rufen `hilfe` auf.
  `help` und `?` bleiben daneben erhalten.
- **`nachricht`, `passwort`, `verbindungen` (07.12.2026):** Die deutschen
  Fassungen von `page`, `password` und `sessions`, im Contrib, am Konto.
  `nachricht` schickt private Nachrichten an Konten und listet die
  letzten auf (Schalter `/letzte`, `/liste`); wer keine Nachrichten
  annimmt, bekommt auch keine gespeichert. `passwort` lässt Django sagen,
  was an einem neuen Passwort nicht genügt; mit den Einstellungen von
  *murias* kommt das deutsch („Dieses Passwort ist zu kurz. …“), jede
  Beanstandung einmal. `verbindungen` zeigt die eigenen Verbindungen.
- **Deutsche Zeit (07.12.2026):** `TIME_ZONE = "Europe/Berlin"` in
  `server/conf/settings.py`. Zeitangaben des Spiels erscheinen in
  deutscher Zeit mit Sommerzeit; gespeichert wird weiter in Weltzeit.
  Ein Test prüft es an der Liste von `nachricht`. Auf der VM braucht es
  einen Neustart des Servers (`evennia reboot`); dort nicht ausprobiert.
- **Die vier neuesten Befehle sind aus dem Paket importierbar
  (07.12.2026, peddn/evennia#11):** `CmdHilfe`, `CmdNachricht`,
  `CmdPasswort` und `CmdVerbindungen` fehlten in `__init__.py` des
  Contribs. Ein Test prüft jetzt jeden Befehl der beiden Befehlssätze.
- **Form der Zeitangabe in `nachricht` (07.12.2026, peddn/evennia#12):**
  Ob Sekunden, nur Stunde und Minute oder das Datum erscheinen, richtet
  sich jetzt nach der Zeitzone des Spiels statt nach der Weltzeit. Ein
  Test mit festgehaltener Uhr prüft drei Fälle.
- **Mehrere Spielfiguren je Konto (07.12.2026):**
  - Im Contrib `german`: `GermanAccountMixin` macht die Übersicht
    außerhalb einer Figur deutsch; dazu am Konto `schau`, `spiele` (`ic`),
    `verlasse` (`ooc`), `erschaffe` (`charcreate`) und `lösche`
    (`chardelete`, löscht nur auf die Antwort „ja“).
  - In *murias*: Einstellungen (`AUTO_PUPPET_ON_LOGIN = False`,
    `AUTO_CREATE_CHARACTER_WITH_ACCOUNT = False`, `MAX_NR_CHARACTERS = 3`,
    `CHARGEN_MENU`), das Menü `world/chargen.py` für Evennias Contrib
    `character_creator`, und in `commands/figuren.py` die Fassungen von
    `erschaffe` (führt ins Menü) und `spiele` (führt bei einer unfertigen
    Figur zurück ins Menü statt ins Spiel).
  - Die Tests des Spiels laufen jetzt mit `evennia test --settings
    settings.py world`; `world.wildlands` allein ließe die Tests der
    Figuren aus.
- **`registriere` (07.12.2026):** Die deutsche Fassung von `create`, im
  Contrib, in einem eigenen Befehlssatz für die Zeit vor dem Anmelden
  (`GermanUnloggedinCmdSet`); in *murias* eingehängt. Rückfrage „Ist das
  so gewollt? [J]/N?“, nur „n“ oder „nein“ bricht ab. Was an Name oder
  Passwort nicht geht, sagen weiter Evennia und Django, mit den
  Einstellungen von *murias* auf Deutsch. Am laufenden Server
  durchgespielt.

## Entschieden (nicht wieder aufrollen, außer der Besitzer will es)

- **Der Anfang einer Figur** (20.12.2026): je Volk eine Geburtsstätte,
  mit der Wildnis verbunden; Start nur mit einem Kleidungsstück und zwei
  Broten, ohne Waffe, Rüstung und Geld; Rückkehr nach dem Tod in die
  Geburtsstätte. Kleidung ist etwas anderes als Rüstung und wird
  zusätzlich getragen; es müssen mehrere Stücke zugleich gehen (Hose,
  Hemd, Jacke) und Schmuck wie Ringe und Bänder. Bestände der Wildnis
  laufen über den Verwalter der Bestände; was dort wächst, sieht man
  nicht schon vom Nachbarfeld. Beeren und Pilze als freie Nahrung (`sammle`),
  Gildenmeister und Baumbar in der Wildnis. Das erste Geld kommt von
  schwachen Kobolden im Wald, die man mit der Faust besiegt; Tiere
  tragen kein Lapis. Das Contrib `clothing` wird nicht benutzt.

- **Quests** (20.12.2026): Der Sieg über das Ziel wird gemerkt, statt
  ein Beweisstück zu verlangen. Den Lohn gibt es einmal je Figur; den
  Kellerschlüssel bekommt man danach weiter. Jede Quest gibt Erfahrung.
  Der Befehl heißt `quests`. Die Wörter der Auslösersprache sind
  englisch.

- **Wirtschaft vorerst einfach** (17.12.2026): Das Konzept vom
  16.12.2026 (nächster Punkt) ist archiviert und wird später umgesetzt.
  Bis dahin gelten feste Preise ohne Kreislauf (`docs/wirtschaft.md`,
  Abschnitt „Was heute gilt“).

- **Wirtschaft, das zurückgestellte Konzept** (16.12.2026; Einzelheiten
  in `docs/wirtschaft.md`):
  geschlossener Kreislauf mit einer Weltkasse für alle NPCs; ein
  Weltlager, aus dem Crafter verbrauchen; Ankaufspreis nach Bestand,
  Güte anderthalbfach und halb, Reste aus `zerlege` zählen als Rohstoff;
  Verkaufspreise gemischt (Grundversorgung fest, sonst abgeleitet mit
  gedämpfter Schwankung); Rohstoffe aus dem Weltlager zum
  Anderthalbfachen an Spieler; tägliche progressive Vermögenssteuer je
  Konto, auch bei Abwesenheit, mit Meldung; herrenloses Geld fällt an die
  Weltkasse zurück.

- **Händler stellen erst nach der Zahlung her** (15.12.2026), und wer
  bestellt und nicht zahlt, hat keine Folgen zu tragen: Das Beleidigtsein
  (3 Minuten, 14.12.2026) ist gestrichen.

- **Das Teilen von Haufen bleibt im Contrib `german`** (14.12.2026), als
  Haken in `nimm`, `leg` und `gib`, und wird nicht in *murias* durch
  eigene Fassungen der drei Befehle ersetzt. Das Contrib weiß dabei nichts
  von *murias* oder Geld; der Geldhaufen selbst steht in *murias*.

- **NPCs und Geld** (14.12.2026): Mit NPCs spricht man über `sag` und
  `sag zu`, nicht über ein `frage`. Jeder NPC kann sowohl auf alles
  Gesagte als auch auf Ansprache hören, über Auslöser mit einfachen
  Abläufen, geschrieben als Liste in seiner Python-Klasse. Geld ist ein
  Ding mit Betrag, das verschmilzt und sich teilen lässt; die Währung
  heißt vorerst „Lapis“, größere Münzen gibt es nicht. Kaufen ist ein
  Gespräch, kein Befehl. Beim Tod wird Geld behandelt wie der übrige
  Besitz.

- **Erfahrung für die Stufe gibt das Herstellen, nicht das Sammeln**
  (14.12.2026). Stufen machen damit auch ohne Kampf stärker; die Werte
  der Rezepte liegen deshalb unter denen passender Gegner.

- Herstellen (14.12.2026; Plan oben in Abschnitt 0): Verben `gerbe` und
  `fertige` (Jägergilde, Jagdhandwerk), `nähe` (Schneider, Schneidern),
  `schmelze` und `schmiede` (Schmiede, Schmieden), `koche` (Köche,
  Kochen), `braue` (Alchemisten, Alchemie); eine Gilde hat ein
  Herstellungshandwerk, aber womöglich mehrere Verben. Werkzeug trägt man
  bei sich, manche Rezepte brauchen dazu eine Werkstatt im Raum. Güte wie
  beim Sammeln; sie wirkt bei Essen und Tränken (1,5-fach, halb), bei
  Ausrüstung vorerst nur im Namen. Fell und Leder werden getrennt, Erz und
  Eisen auch.

- Prototyp-Editor gestrichen (14.12.2026): Prototypen bleiben als
  Python-Code in `world/prototypes.py`; das reicht dem Besitzer.

- Wirkungen von Essen und Tränken (12.12.2026): Hunger und Durst und die
  Wirkungen sind getrennte Systeme. Ein Ding kann eine Wirkung haben;
  höchstens drei Wirkungen gleichzeitig, aus Essen und Tränken zusammen
  (wie in Spielen mit Plätzen für Essen). Dasselbe Ding noch einmal stillt
  Hunger oder Durst, die Wirkung läuft aber unverändert weiter, ohne neu
  zu beginnen. Sind alle Plätze belegt, bleibt die neue Wirkung aus. Wer
  satt ist oder keinen Durst hat, bekommt nichts hinunter, was den Vorrat
  füllen würde; ein Trank ohne Durstwert geht immer. Im Kampf essen und
  trinken geht mit mindestens einer freien Hand. Wirkungen laufen nur in
  Spielzeit. Ändern können sie Charakteristiken, Fertigkeiten, das Tempo
  von Hunger und Durst, Erholung über die Zeit und sofortiges Heilen.

- Texte von Claude (12.12.2026): Wo ein Gerüst Text braucht, schreibt
  Claude sehr einfache, sachliche, aber passende Beschreibungen statt
  nichtssagender Platzhalter; der Besitzer überschreibt sie später. Gilt
  auch rückwirkend (Prototypen, Völker, Sätze der Arten ersetzt; die
  Kartendatei der Baumbar und `baumbar.py` nicht, weil der Besitzer daran
  auf der VM arbeitet).

- Hunger und Durst, Zahlen (12.12.2026): vier Stufen je Vorrat mit 100,
  90, 75 und 50 %; satt hält 30 Minuten; Taten kosten wenig, Kampf mehr;
  gegessen und getrunken wird mit `iss <ding>` und `trink <ding>`, etwa
  „iss Apfel“, „trink wasser“. Später kauft man Nahrung oder stellt sie
  her.

- Sammelhandwerke (12.12.2026): Holzfällen (`hacke`), Bergbau
  (`schürfe`), Kräuterkunde (`pflücke`), Ernten (`ernte`). Werkzeug schon
  jetzt: Axt für `hacke` (die Streitaxt zählt auch, wie der Dolch als
  Jagdmesser), Spitzhacke für `schürfe`; `pflücke` und `ernte`
  brauchen keins. Arten und Vorkommen zuerst mit Platzhaltern, der
  Besitzer schreibt die Inhalte danach selbst.

- Gilden, zweiter Teil (12.12.2026; Plan und Tabellen in
  `docs/rohstoffe.md`): Fünf Gilden mit Marke in der Gruppe `gilde`:
  Jägergilde (`jäger`), Schneider (`schneider`), Schmiede (`schmiede`),
  Köche (`köche`), Alchemisten (`alchemisten`). Eine Gilde hat ein oder
  mehrere Sammelhandwerke und genau ein Herstellungshandwerk. Grundsatz:
  Die Grundstufe kommt aus eigener Hand, höhere Stufen gibt es nur mit
  anderen Gilden; die Lieferungen zwischen den Gilden stehen in
  `docs/rohstoffe.md`, Schneider und Köche liefern auch. Grundprodukte:
  Jägergilde Leder und Fernwaffen (auch die Schleuder), Schneider Rüstung
  aus Stoff und Leder und Kleidung, Schmiede Waffen und Rüstungen (Metall,
  Nahkampfwaffen aus Holz, Schilde), Köche Speisen und Getränke gegen
  Hunger und Durst, Alchemisten Heil- und Magietränke, Buffs und Boosts.
  Sammelverben: `verwerte` und `hacke` (Jägergilde), `schürfe` (Schmiede,
  auch Salz), `ernte` (Köche: Gemüse, Beeren, einige Kräuter), `pflücke`
  (Alchemisten). Die neuen Sammelbefehle kommen erst mit den Vorkommen.
  `zerlege` nur für Stücke der eigenen Gilde (Idee des Besitzers);
  `fertigkeiten` zeigt nur die Handwerke der eigenen Gilden. Einfache
  Nahrung lässt sich an vielen Stellen kaufen oder finden, Zutaten nicht;
  wirklich gute Nahrung kommt nur von Köchen.

- Hunger und Durst (12.12.2026, Idee des Besitzers): Jede Tat verbraucht
  Sättigung und Wasser, die Umgebung ändert den Verbrauch. Hunger senkt
  die körperlichen Charakteristiken, Durst die geistigen, ganz ausgehungert
  oder verdurstet bleiben 50 %. In Stufen, nicht gleitend: „satt“ hält
  eine Weile ohne Abzüge, „hungrig“ bringt mäßige Abzüge und so weiter.
  Taten ziehen sofort ab, statt erst gesammelt und beim nächsten Takt
  abgezogen zu werden.

- Gilden und Handwerke (12.12.2026): Jedes Handwerk ist eine Gilde, auch
  Jagen. Später wählt man höchstens zwei, und zwar im **Gespräch** mit
  einem Gildenmeister; das kommt erst mit den NPCs im Allgemeinen. Wer
  nicht in der Gilde ist, hat ihre Befehle nicht. Jede Gilde hat einen
  eigenen Sammelbefehl; welches Handwerk geprüft und trainiert wird,
  entscheidet das benutzte Verb (wählt ein Spieler das „falsche“, ist das
  seine Sache oder Absicht). Ein Vorkommen nennt selbst, welche Gilden es
  sehen und sammeln dürfen, damit später Beziehungen und Wettbewerb um
  Rohstoffe zwischen Gilden möglich sind. Wer etwas nicht erkennt, sieht
  immer einen nichtssagenden Satz; Satz für Kenner und nichtssagender
  Satz dürfen nebeneinander stehen. Rohstoffe wachsen nicht an derselben
  Stelle nach, sondern irgendwo im Gebiet (über Bestände im Revier); das
  ersetzt „Vorkommen am Raum und an Vorlagen“. Alte Figuren werden nicht
  umgestellt, es gibt nur Testfiguren.

- Kein Hinweis im Editor für eine Karte mit Reset-Zeit, auf der kein Raum
  in einem Revier liegt: Ein Revier ist nicht notwendig, also braucht es
  auch keine Warnung (12.12.2026).

- Verhalten gegen Inhalt (11.12.2026): Was Logik hat, steht als
  Raumklasse im Code (`world/nereid/raeume/`, eine Datei je Ort); Texte
  wie Raummeldungen stehen in der Kartendatei und im Editor. Für
  Handlungen, die nach einer Weile wieder gehen, eine Abklingzeit je Ding
  (Contrib `cooldowns`); der Reset der Reviere bleibt für den Zustand
  eines Ortes (Türen, feste Dinge). Klassen, die beim Neuladen nicht zu
  laden sind und zu `DefaultObject` werden, sind für den Besitzer kein
  Problem.

- Gebeugte Formen werden bei der Suche berechnet, nicht gespeichert.
- Globale Suchen kennen nur den Namen ohne Beugung.
- Befehle folgen Evennias Schema; kein nachgestelltes „an“ bei `schau`.
  Nachgestellte Wörter sonst möglichst vermeiden, aber erlaubt, wo sie der
  Sprachlichkeit dienen (12.12.2026; vorher nur einzelne Ausnahmen).
- Mehrere gleiche Dinge: Evennias Mechanik bleibt, die Form „2. Apfel“ kommt
  aus den Einstellungen.
- Beschriftungen der Raumbeschreibung kommen aus Evennias Übersetzung.
- `schau` zeigt Details über `get_detail`, ohne Meldung an die Umstehenden.
- `func` in `schau` bleibt, der Satz für „nirgendwo“ steht deutsch im Code.
- Hilfe-Rubriken: `schau` unter „Allgemein“, `grammatik` unter „Building“.
- Ausgänge werden mit „und“ aufgezählt.
- Das deutsche `nick` heißt `kürzel`; ohne Angaben zeigt es die Liste.
- Vom Konto wurden zuerst nur `who` und `quit` übersetzt (`wer`, `ende`);
  `look` am Konto kam mit den Spielfiguren dazu, `nick` am Konto ist
  weiter zurückgestellt.
- Mehrere Spielfiguren je Konto (07.12.2026): mit Erstellungsmenü
  (Contrib `character_creator`), höchstens drei Figuren je Konto, das
  Menü fragt in der ersten Fassung nur den Namen. Die Befehle heißen
  `spiele`, `verlasse`, `erschaffe` und `lösche`.
- `say` und `pose` bleiben erhalten: `sag` und `mime` nehmen ihnen die
  Kurzformen `"`, `'` und `:` nicht weg.
- Das deutsche `page` heißt `nachricht`, das deutsche `sessions` heißt
  `verbindungen` (07.12.2026).
- Das deutsche `create` heißt `registriere`. Die Rückfrage zeigt das
  Passwort im Klartext wie bei Evennia; das bleibt so. Den
  Begrüßungsbildschirm bearbeitet der Besitzer selbst (07.12.2026).
- `?` bleibt bei `help`; `hilfe` steht daneben und ersetzt `help` nicht
  (07.12.2026).
- Namen der deutschen Befehle: `leg` (mit `lege`) für Ablegen, `besitz`
  (mit `bes`) für das Inventar, bis 07.12.2026 `ausrüstung`. Übersetzt wird nur Gruppe 1 (Handeln in der
  Welt); Konto, Anmeldung und Verwaltung bleiben vorerst englisch, die
  Hilfe wird gesondert behandelt.
- Zugänge bekommen ein Geschlecht wie Dinge im Contrib, statt den Artikel
  fest im Namen zu tragen.
- Vor einem gesperrten Feld lautet die Antwort „In diese Richtung geht es
  nicht weiter.“
- Bearbeitet wird mit vim über SSH, nicht mit Zed.
- Im Fork bleibt `main` eine Kopie des Originals; gearbeitet wird auf
  `feature/german`.
- Figurensystem (07.12.2026): Regeln nach dem OpenQuest-SRD (CC BY 4.0).
  Erste Stufe sind Werte, Erschaffung und Anzeigebefehle; Ausrüstung und
  Kampf folgen getrennt. Im Menü kommt der Name zuletzt. Völker: Menschen
  und Elfen mit eigenen Grenzen: Menschen verteilen 40 Punkte ab
  Startwert 8, Elfen 10 Punkte ab den Durchschnittswerten des SRD,
  Grenzen sind der kleinste und größte erwürfelbare Wert. Höchstens 30
  Punkte je Fertigkeit. Im Spiel heißt es „Volk“. Wissens- und
  Alltagsfertigkeiten vorerst nicht. Befehle `charakteristiken`,
  `attribute` (kurz `attr`), `fertigkeiten`. Vorhandene Figuren werden
  bei Änderungen gelöscht und neu erschaffen, nicht nachgerüstet.
  `ingame_reports` bleibt vorerst draußen.
- Das Inventar heißt `besitz` (kurz `bes`); `ausrüstung` bleibt dem
  vorbehalten, was eine Figur angelegt hat (07.12.2026, ersetzt die
  frühere Wahl von `ausrüstung` für das Inventar).
- Der alte Code bleibt auf `archiv/alte-fassung` und kommt nicht nach
  `main` (07.12.2026).
- `rüste <ding> aus` behält sein nachgestelltes „aus“, als einzige
  Ausnahme vom Schema der Befehle; daneben `entferne <ding>` und
  `ausrüstung` (07.12.2026).
- Die Erschaffung vergibt Startausrüstung mit Auswahl im Menü
  (07.12.2026).
- Die Kampfbefehle heißen `attackiere` (kurz `atta`) und `aufgeben`
  (kurz `aufg`), wie im alten Code (07.12.2026).
- `spielstand` (kurz `sp`) zeigt Trefferpunkte, Magiepunkte, Angelegtes
  und den Gegner auf einen Blick; `attribute` bleibt daneben
  (07.12.2026).
- Erholung: ein Punkt auf einmal mit Meldung (`TP +1`), keine Erholung im
  Kampf (07.12.2026). `RECOVERY_BASE` ist 120 statt 60, weil die Erholung
  beim Spielen viel zu schnell war (09.12.2026).
- Rüstungsteile: Plätze Haupthand, Nebenhand, Arme, Beine, Torso, Kopf;
  Teile lassen sich frei mischen. Jeder Treffer würfelt eine der vier
  Zonen aus, nur das Teil dort schützt. Ein Teil schützt mit 1 bis 6
  (nach oben offen): Stoff 1, Leder 2, Ringpanzer 3, Schuppenpanzer 4,
  Kettenhemd 5, Plattenpanzer 6. Zonen: Torso 40 %, Beine 30 %, Arme
  20 %, Kopf 10 %; die Kampfmeldung nennt die Zone (09.12.2026). Gebaut;
  Einzelheiten in Abschnitt 0.
- `rüste` soll mehrere Gegenstände in einem Befehl anlegen können, etwa
  `rüste schwert und schild aus` (09.12.2026). Gebaut.
- Eine Kampfrunde dauert 3 Sekunden statt der 5 des SRD
  (`regeln.COMBAT_ROUND`, 07.12.2026).
- Besserwerden im klassischen MUD-Stil statt nach dem SRD (07.12.2026):
  Erfahrung für besiegte Gegner, Stufen ohne Obergrenze mit steigendem
  Bedarf, je Stufe Wachstumspunkte zum freien Verteilen (`steigere`),
  Trefferpunkte und Magiepunkte wachsen mit der Stufe. Fertigkeiten
  enden vorerst bei 100.
- Tod: Verlust eines Viertels der Erfahrung der laufenden Stufe; alles
  Getragene bleibt in der Leiche. Beute liegt in Leichen und darf von
  der Ausrüstung des Gegners abweichen; Leichen zerfallen. Der Befehl
  heißt `plündere` (07.12.2026).
- Beute (07.12.2026): Was ein Gegner trägt, liegt nach seinem Tod in der
  Leiche, heil oder als unbrauchbarer Rest; es bleibt immer etwas zurück.
  Die Lederrüstung des Orks geht zu 98 % kaputt. Zusätzliche Beute (ein
  Edelstein) entsteht mit einer Wahrscheinlichkeit. Kein Geld vorerst.
- Handwerk (07.12.2026): Reste sind Rohstoff nach ihrem Material; das
  Wort für den Rest steht im Prototyp, sonst „zerstört“; ein Rest behält
  den Namen des Stücks, der Hinweis „Rohstoff“ steht in der Beschreibung;
  eine Einheit je Rest. `zerlege` macht heile Stücke zu Rohstoff.
  `verwerte` gewinnt aus Tierleichen ein Fell, mit `jagdmesser` als Marke
  des Werkzeugs. Jagen beginnt bei null und steigt nur durch Gebrauch.
  Ob eine Leiche verwertbar ist, stellt jede Gegnerklasse selbst ein.
- Das Regelwerk des SRD ist für Welt und Balancing nur noch Anregung;
  Werte werden so gesetzt, wie sie sich gut spielen (08.12.2026).
- Die Riesenratte soll für Anfänger ein kleines Wagnis sein
  (08.12.2026).
- Dungeon (08.12.2026): Aufbau, Reihenfolge der Pakete und Handwerke wie
  im Plan oben. Befehle `öffne` und `schließe` für Türen,
  `klettere loch runter` für das Loch (zweite Ausnahme vom Schema ohne
  nachgestelltes Wort). Türen entstehen in *murias*, nicht im Contrib.
  Im Dungeon folgen Gegner nicht; die Leiche zerfällt dort wie überall.
- Gegner im Dungeon sind nur Schädlinge, keine Goblins; der Endgegner ist
  eine sprechende Riesenspinne mit Rattensoldaten, die ihr beistehen
  (08.12.2026, ersetzt den Goblinhäuptling). Ebene 1 ist der Keller der
  Wirtschaft, Ebene 2 von den Ratten gegraben, am Ende die Höhle der
  Spinne. Im Keller greift nur die Riesenratte von selbst an, unten der
  Riesentausendfüßler. Der Rattensoldat trägt Lederrüstung und Speer.
  Fledermäuse liefern Leder (Flügel), Riesenasseln Chitin, Ratten Fell.
- Inhalte schreibt der Besitzer selbst: Beschreibungen, Raummeldungen,
  Geschichte, Gestaltung. Von Claude nur Gerüste mit möglichst
  nichtssagenden Platzhaltern (08.12.2026).
- Die Wirtschaft über dem Keller ist eine Baumbar, nicht das Gasthaus in
  Furtheim (08.12.2026).
- Gegner derselben Art können Varianten haben, die nur das Aussehen
  ändern, nie die Werte; die Eigenschaftswörter kommen aus dem Contrib
  `german` (08.12.2026).
- Die Tests laufen nicht mehr vor jedem Commit; die Regel „Vor jedem
  Commit: `evennia test …`“ ist aus `CLAUDE.md` gestrichen (10.12.2026).
- Bestände und Vorkommen kommen in die Kartendatei und in den Editor:
  Reviere per Werkzeug; erst der Verwalter im Spiel, dann der Editor, dann
  Tür und Loch, dann Vorkommen (10.12.2026; „Vorkommen auch an Vorlagen“
  ist am 12.12.2026 durch „Nachwachsen im Revier“ ersetzt).
- Die Räume eines Bestands heißen „Revier“, nicht „Gebiet“ (das meint im
  Wildlands-System einen ganzen Ort); im Spiel trägt jeder Raum sein
  Revier als Marke in der Gruppe `revier` (10.12.2026).
- In der Wildnis sind Gegner und Vorkommen feste Objekte, die beim
  Wiederbetreten eines Feldes dieselben sind; kein Entstehen nach Nähe.
  Bestände haben dort feste Zahlen; die Wildnis bekommt `preserve_items`
  an, ein Raum je belegtem Feld ist in Ordnung (10.12.2026).
- Türen und Durchgänge: Eine Tür ist am Anfang geschlossen, Gegner kommen
  nicht durch eine geschlossene Tür. Durchgänge haben frei gewählte
  Eingaben (feste Sätze, eine Liste), nur über diese und nicht über die
  Richtung; ob Gegner hindurchdürfen, ist je Durchgang einstellbar.
  `öffne`/`schließe` bleiben, das Wort der Tür ist frei. Abschließen mit
  `schließe <tür> ab` und `schließe <tür> auf` (eine Ausnahme vom
  Schema „Befehlswort, dann Argumente“) und einem passenden Schlüssel.
  Klettern vorerst ohne Probe (10.12.2026).
- Reset der Reviere statt Einmal-Schlüssel und Zeitschaltung an der
  einzelnen Tür: Einheit ist das Revier; der Reset kommt auch, wenn dort
  Spieler stehen; Gegner setzt er nicht zurück. Schlüssel verfallen
  nicht, sondern sind nur einmal benutzbar: einmal ab- oder aufschließen,
  dann sind sie verbraucht; ein Schlüssel, der ewig hält, ist die Ausnahme
  (`single_use=False`) (10.12.2026).
- Die Zeit bis zum Reset steht je Karte (`reset` in der Kartendatei,
  Version 5), nicht je Revier; geht ein Revier über mehrere Karten, gilt
  die kürzeste (11.12.2026).
