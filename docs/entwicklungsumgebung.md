# Entwicklungsumgebung

Wie man *murias*, den Evennia-Fork und das Contrib `german` auf einem Rechner
zum Entwickeln einrichtet. Beschrieben ist die Einrichtung auf der VM `gaming`
(Alpine 3.25, Python 3.14, Konto `gaming`); auf einem anderen Linux ändern sich
nur der Paketbefehl in Schritt 3 und die Pfade.

Dieses Dokument wird aktuell gehalten, es ist kein Protokoll. Ändert sich ein
Branch, ein Befehl oder eine Einstellung, wird es hier nachgezogen.

**Stand der Prüfung (06.12.2026):** Die Schritte 3, 5, 6 und 9 bis 11 liefen in
einem Container mit Alpine 3.25.0 und Python 3.14.10 durch, ohne Compiler. Die
Schritte 7 und 8 habe ich unter Alpine 3.24.4 durchgespielt. Nicht geprüft:
das Hochladen über die Deploy-Keys, der Fingerabdruck von GitHub in Schritt 4
und Teil F (Zed über SSH).

## Ziel

Am Ende liegt unter `/home/gaming/mud`:

| Ordner | Inhalt | Herkunft |
|---|---|---|
| `venv/` | Python-Umgebung (*venv*) mit Evennia und allen Paketen | neu angelegt |
| `evennia/` | der Fork von Evennia mit dem Contrib `german`, **bearbeitbar** installiert | `github.com/peddn/evennia` |
| `spielwiese/` | leeres Spiel nur zum Ausprobieren des Contribs | `evennia --init`, nicht auf GitHub |
| `murias/` | dein MUD, Branch `orte` | `github.com/peddn/murias` |

**Bearbeitbar installiert** (`pip install -e`) heißt: Python benutzt den Ordner `evennia/` direkt. Was du dort änderst, gilt nach einem `evennia reload` sofort, ohne neue Installation.

Die beiden Spiele benutzen dieselben Ports. Es läuft **immer nur eines**: das eine mit `evennia stop` anhalten, bevor das andere startet.

| Port | Dienst | Aufruf |
|---|---|---|
| 4000 | Telnet | MUD-Client oder `telnet gaming.lan.seegson.net 4000` |
| 4001 | Webseite und Webclient | `http://gaming.lan.seegson.net:4001` |
| 4002 | WebSocket des Webclients | benutzt der Browser von selbst |

⚠️ Die Ports sind aus dem ganzen LAN erreichbar und **nicht verschlüsselt** (kein HTTPS). Für eine Testumgebung im eigenen Netz ist das vertretbar, wenn du für das Evennia-Konto ein **eigenes Passwort** nimmst, das du nirgends sonst benutzt.

Dauer: etwa 45 Minuten.

## Teil A – Bestandsaufnahme und Aufräumen

### Schritt 1 – Nachsehen (als `gaming`)

Vom Desktop aus `ssh gaming@gaming.lan.seegson.net`, dann:

```bash
cat /etc/alpine-release; python3 --version
command -v git gcc doas
ls -la /home/gaming /home/gaming/mud
df -h /home
netstat -tln | grep -E ':400[0-6] '
rc-status | grep -i -E 'iptables|nftables|awall'
```

**Woran du es erkennst:**

- `3.25.0` und `Python 3.14.10`,
- `command -v` nennt für jedes vorhandene Programm den Pfad; fehlt `git`, kommt es in Schritt 3,
- `df`: mindestens **2 GB frei** (die Python-Umgebung braucht etwa 400 MB),
- `netstat` und `rc-status` geben **nichts** aus: Auf den Ports läuft nichts, und es gibt keine Firewall auf der VM, die sie sperren würde. Gibt `rc-status` etwas aus, läuft eine Firewall: Dann erst klären, ob sie die Ports 4000 bis 4002 durchlässt.

### Schritt 2 – Alten Ordner zur Seite legen (als `gaming`)

Nur nötig, wenn es `/home/gaming/mud` schon gibt. Auf `gaming` liegt dort eine alte Python-Umgebung für Python 3.12, die nicht mehr läuft, und das alte Spiel `nyx`; beides bleibt als Kopie erhalten.

```bash
mv /home/gaming/mud /home/gaming/mud.alt
mkdir /home/gaming/mud
```

**Woran du es erkennst:** `ls /home/gaming/mud.alt` zeigt `venv` und `nyx`, `/home/gaming/mud` ist leer.

### Schritt 3 – `git` installieren (als root, nur wenn es in Schritt 1 fehlte)

```bash
apk add git
```

**Woran du es erkennst:** `git --version` nennt eine Version. Einen Compiler brauchst du nicht.

## Teil B – Zugang zu GitHub

Beide Repositories sind öffentlich: Zum **Holen** braucht die VM keinen Zugang, zum **Hochladen** (`git push`) schon. Dafür bekommt jedes Repository einen eigenen **Deploy-Key** mit Schreibrecht: ein SSH-Schlüssel, der nur für ein einzelnes GitHub-Repository gilt. So liegt auf `gaming` kein Schlüssel, der auf dein ganzes GitHub-Konto wirkt.

### Schritt 4 – Zwei Schlüssel erzeugen und bei GitHub eintragen (als `gaming`)

```bash
ssh-keygen -t ed25519 -N "" -C "gaming evennia" -f ~/.ssh/github_evennia
ssh-keygen -t ed25519 -N "" -C "gaming murias" -f ~/.ssh/github_murias
```

Datei `/home/gaming/.ssh/config` (mit vim; gibt es sie schon, die Zeilen anhängen):

```
Host github-evennia
    HostName github.com
    User git
    IdentityFile ~/.ssh/github_evennia
    IdentitiesOnly yes

Host github-murias
    HostName github.com
    User git
    IdentityFile ~/.ssh/github_murias
    IdentitiesOnly yes
```

```bash
chmod 600 ~/.ssh/config
cat ~/.ssh/github_evennia.pub
cat ~/.ssh/github_murias.pub
```

Die beiden Namen `github-evennia` und `github-murias` sind Kurznamen nur auf dieser VM: Über sie weiß SSH, welcher Schlüssel zu welchem Repository gehört.

Bei GitHub im Browser (Oberfläche englisch), je Repository einmal: **Settings → Deploy keys → Add deploy key**. *Title* `gaming`, bei *Key* die passende `.pub`-Zeile einfügen, **Allow write access** ankreuzen.

- `github_evennia.pub` → `peddn/evennia`
- `github_murias.pub` → `peddn/murias`

Die `.pub`-Zeilen sind öffentlich. Die Dateien ohne `.pub` verlassen die VM nie.

Prüfen:

```bash
ssh -T github-evennia
ssh -T github-murias
```

**Woran du es erkennst:** Beim ersten Mal fragt SSH nach dem Fingerabdruck von GitHub – vergleiche ihn mit der Seite von GitHub (Link unter „Quellen“; für ED25519 sollte dort `SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU` stehen – dieser Wert ist nicht nachgeprüft), erst dann `yes`. Danach antwortet GitHub mit `Hi peddn/evennia! You've successfully authenticated …` beziehungsweise `Hi peddn/murias! …`.

Einmalig den Namen für Commits setzen (die Adresse steht später öffentlich in jedem Commit; GitHub bietet dafür unter *Settings → Emails* eine `…@users.noreply.github.com`-Adresse an):

```bash
git config --global user.name "peddn"
git config --global user.email "DEINE-ADRESSE"
```

## Teil C – Evennia und das Contrib

### Schritt 5 – Fork holen und installieren (als `gaming`)

```bash
cd /home/gaming/mud
git clone -b claude/optimistic-mccarthy-bjmxxo git@github-evennia:peddn/evennia.git
python3 -m venv venv
. venv/bin/activate
pip install --upgrade pip
pip install -e ./evennia
evennia --version
```

**Woran du es erkennst:** Vor der Eingabezeile steht `(venv)`. `pip` endet mit `Successfully installed … evennia-6.1.0 …`, `evennia --version` nennt `Evennia 6.1.0`, `Python: 3.14.10`, `Django: 6.0.x`.

- Zeilen wie `Building wheel for evennia`, `anything` und `zope-interface` mit `finished with status 'done'` sind in Ordnung: Das sind reine Python-Pakete, dafür braucht es keinen Compiler.
- Bricht `pip` mit einem **Fehler zu `gcc`** ab, fehlt für ein Paket die fertige Fassung für dieses System. Dann hier anhalten; die letzten 30 Zeilen zeigen, welches Paket es ist.

**Merken:** In jeder neuen SSH-Sitzung zuerst `. /home/gaming/mud/venv/bin/activate` – sonst gibt es den Befehl `evennia` nicht.

ℹ️ Der Branch `claude/optimistic-mccarthy-bjmxxo` ist `feature/german` plus zwei Commits vom 06.12.2026 (Suche berechnet statt gespeichert; Raumbeschreibung über Evennias Übersetzung). Sind sie in `feature/german` übernommen, wechselst du mit `git switch feature/german && git pull`.

### Schritt 6 – Spielwiese anlegen und die Tests des Contribs laufen lassen

```bash
cd /home/gaming/mud
evennia --init spielwiese
cd spielwiese
evennia migrate
evennia test evennia.contrib.base_systems.german
```

**Woran du es erkennst:** `Found 24 test(s).`, am Ende `OK`. Das ist ab jetzt dein Prüflauf nach jeder Änderung am Contrib (etwa 20 Sekunden).

### Schritt 7 – Das Contrib in der Spielwiese einschalten

Datei `/home/gaming/mud/spielwiese/typeclasses/objects.py` – zwei Stellen ändern. Die Import-Zeile oben ergänzen:

```python
from evennia.contrib.base_systems.german import GermanObjectMixin
from evennia.objects.objects import DefaultObject
```

und die Klasse `ObjectParent` vom Mixin erben lassen:

```python
class ObjectParent(GermanObjectMixin):
```

Datei `/home/gaming/mud/spielwiese/commands/default_cmdsets.py` – oben eine Import-Zeile dazu:

```python
from evennia import default_cmds
from evennia.contrib.base_systems.german import GermanCmdSet
```

und in `CharacterCmdSet.at_cmdset_creation` nach den Kommentarzeilen eine Zeile (8 Leerzeichen eingerückt):

```python
        super().at_cmdset_creation()
        #
        # any commands you add below will overload the default ones.
        #
        self.add(GermanCmdSet)
```

Datei `/home/gaming/mud/spielwiese/server/conf/settings.py` – die empfohlenen Einstellungen aus dem README des Contribs. Die vier Zeilen kommen **vor** den Block `try: … secret_settings …` am Ende:

```python
USE_I18N = True
LANGUAGE_CODE = "de"
SEARCH_MULTIMATCH_REGEX = r"^(?P<number>[0-9]+)\.\s*(?P<name>.*)(?P<args>)$"
SEARCH_MULTIMATCH_TEMPLATE = " {number}. {name}{aliases}{info}\n"
```

Die ersten beiden schalten Evennias eigene Übersetzung ein: Die Meldungen des Evennia-Kerns kommen auf Deutsch (`Kann 'Besen' nicht finden.`, `Ausgänge:`, `Du siehst:`). Die letzten beiden ändern, wie man eines von mehreren gleichen Dingen auswählt: `2. Apfel` statt `Apfel-2`. Die Übersetzung ist unvollständig: Von 263 Texten sind 91 noch leer, und die englischen Standardbefehle (`get`, `inventory`, `help`) bleiben englisch – dafür ist das Contrib da.

### Schritt 8 – Starten und ausprobieren

```bash
evennia start
```

Beim ersten Start fragt Evennia nach **Benutzername, E-Mail (leer lassen) und Passwort** für das Verwaltungskonto (*Superuser*). Eigenes Passwort, siehe oben.

**Woran du es erkennst:** `evennia status` zeigt `Portal: RUNNING` und `Server: RUNNING`. Evennia läuft im Hintergrund weiter, auch wenn du die SSH-Sitzung schließt.

Im Browser am Desktop `http://gaming.lan.seegson.net:4001` öffnen, **Play Online**, anmelden. Dann im Spiel:

```
batchcode base_systems.german.example_world
schau
schau den rostigen alten Dolch
schau die Äpfel
schau den 2. Apfel
norden
schau den kleinen Drachen
grammatik Schwert
```

**Woran du es erkennst:** Nach `batchcode` stehst du auf dem Marktplatz und liest `Ausgänge: Norden` und `Du siehst: drei rote Äpfel, einen alten rostigen Dolch, zwei Lampen, Stein und eine schwere Truhe`. `schau die Äpfel` antwortet mit `Mehr als ein Treffer für ‚Äpfel‘ …` und der Liste `1. Apfel`, `2. Apfel`, `3. Apfel`; `schau den 2. Apfel` zeigt dann einen davon.

Der Arbeitsablauf am Contrib:

1. Datei in `/home/gaming/mud/evennia/evennia/contrib/base_systems/german/` ändern,
2. `evennia test evennia.contrib.base_systems.german`,
3. im Spiel `reload` (oder in der Shell `evennia reload`) und ausprobieren,
4. `git add`, `git commit`, `git push` im Ordner `evennia/`.

Fehlermeldungen stehen in `spielwiese/server/logs/server.log`; `evennia --log` zeigt das Protokoll laufend an (Ende mit Strg+C).

Zum Schluss anhalten, damit die Ports für *murias* frei sind:

```bash
evennia stop
```

## Teil D – *murias*

### Schritt 9 – Holen und einrichten

```bash
cd /home/gaming/mud
git clone -b orte git@github-murias:peddn/murias.git
cd murias
pip install -r requirements.txt
python -c "import secrets; print('SECRET_KEY = ' + repr(secrets.token_urlsafe(50)))" > server/conf/secret_settings.py
evennia migrate
```

Die Datei `secret_settings.py` enthält den Schlüssel, mit dem Evennia Sitzungen im Browser signiert. Sie steht in `.gitignore` und gehört nicht ins Repository – deshalb fehlt sie nach dem Klonen und wird hier neu erzeugt.

**Woran du es erkennst:** `pip` endet mit `Successfully installed numpy-… opensimplex-0.4.5.1 scipy-…`; `evennia migrate` endet mit `Applying typeclasses.0018_tag_unique_constraint... OK`.

💡 Die vier Einstellungen aus Schritt 7 sind in *murias* noch nicht gesetzt. Die 50 Tests laufen damit weiter durch (geprüft 06.12.2026).

ℹ️ Der Branch `orte` ist der am weitesten fortgeschrittene Stand (die drei Pull Requests in `peddn/murias` bauen aufeinander auf und sind noch offen). Sind sie gemergt, wechselst du mit `git switch main && git pull`.

### Schritt 10 – Erster Start, dann die Orte erzeugen

**Die Reihenfolge ist wichtig:** Erst der erste Start legt den Raum *Limbo* (`#2`) an, den das XYZ-Gitter als Heimatort braucht.

```bash
evennia start
evennia xyzgrid add world.nereid.places
evennia xyzgrid spawn
evennia reload
```

`evennia start` fragt wieder nach dem Verwaltungskonto (eigene Datenbank, eigenes Konto). `evennia xyzgrid spawn` fragt `Do you want to continue? [Y]/N?` – mit Enter bestätigen.

**Woran du es erkennst:** `Loaded and linked 2 map(s).`, später `... spawn complete!`, dann `... Server reloaded.`

### Schritt 11 – Ausprobieren und Tests

Im Browser (`http://gaming.lan.seegson.net:4001`) oder per Telnet anmelden, dann:

```
@wildnis nereid = 16,17
look
wetter
```

**Woran du es erkennst:** Du stehst auf `Wiese (16,17 h2)` mit einer Beschreibung samt Wetter und Ausgängen wie `Norden (klettern)`.

Die Tests von *murias* (etwa eine Minute, der Server darf dabei laufen):

```bash
evennia test --settings settings.py world.wildlands
```

**Woran du es erkennst:** `Ran 50 tests`, `OK`.

## Teil E – Täglicher Gebrauch

| Was | Befehl (immer zuerst `. /home/gaming/mud/venv/bin/activate`, dann in den Spielordner wechseln) |
|---|---|
| starten · anhalten · Zustand | `evennia start` · `evennia stop` · `evennia status` |
| Code neu laden, Spieler bleiben verbunden | `evennia reload` (im Spiel: `reload`) |
| Protokoll mitlesen | `evennia --log` |
| Python-Konsole mit geladenem Spiel | `evennia shell` |
| Datenbank der Spielwiese wegwerfen | `evennia stop`, `rm server/evennia.db3`, `evennia migrate`, `evennia start` |
| neuesten Stand von GitHub holen | `git pull` im jeweiligen Ordner, danach `evennia reload` |

Nach einem **Neustart der VM** läuft Evennia nicht von selbst wieder an – für eine Testumgebung ist das Absicht. Starten wie oben.

Das Contrib ist in *murias* noch **nicht** eingeschaltet (`typeclasses/objects.py` dort erbt nicht vom Mixin). Das ist der nächste inhaltliche Schritt und gehört in einen eigenen Branch von *murias*, weil die Räume der Wildnis ihre Beschreibung selbst zusammensetzen.

## Teil F – 💡 Am Desktop in Zed arbeiten (freiwillig, nicht ausprobiert)

Zed kann einen Ordner auf einem anderen Rechner über SSH öffnen (*Remote Development*): Du arbeitest am Desktop, die Dateien und das Terminal liegen auf `gaming`.

1. In Zed: **File → Open Remote** (Befehlspalette: `projects: open remote`), **Connect New Server**, `ssh gaming@gaming.lan.seegson.net`.
2. Ordner `/home/gaming/mud` öffnen. Zed lädt beim ersten Mal ein Hilfsprogramm nach `~/.zed_server` auf die VM.
3. Im Terminal von Zed wie gewohnt `. venv/bin/activate`.

Bekannte Einschränkung auf Alpine (Zed, Issue 57730): Die Sprachunterstützung für Python braucht Node.js, und das Node.js, das Zed selbst herunterlädt, läuft unter Alpine nicht. Abhilfe laut Zed: als root `apk add nodejs npm` (Alpine 3.25 liefert Node.js 26.13.1). Ohne das funktionieren Bearbeiten, Suchen und Terminal trotzdem, nur ohne Fehlerhinweise und Sprung zur Definition.

Klappt die Verbindung nicht, bleibt vim über SSH – oder du bearbeitest einen Klon am Desktop und holst die Änderungen auf der VM mit `git pull`.

## Wenn etwas hakt

Für die Fehlersuche helfen: die Ausgabe von Schritt 1, die Antworten von
`ssh -T` aus Schritt 4, `evennia --version`, die letzten Zeilen eines
Testlaufs und der Schluss von `server/logs/server.log`.

Nie weitergeben: Passwörter, den Inhalt von `secret_settings.py`, private
Schlüssel (die Dateien ohne `.pub`).

## Offene Punkte

- Das Contrib `german` in *murias* einschalten (eigener Branch).
- `/home/gaming/mud.alt` löschen, wenn aus dem alten Spiel `nyx` nichts mehr
  gebraucht wird.
- Wenn das MUD dauerhaft laufen soll: Autostart als OpenRC-Dienst und nginx
  mit HTTPS davor.

## Quellen

- README des Contribs: `evennia/contrib/base_systems/german/README.md` im Fork
- Zed, Issue 57730 (Node.js auf Alpine) und Issue 38712 (BusyBox-`wget`, behoben): https://github.com/zed-industries/zed/issues/57730 · https://github.com/zed-industries/zed/issues/38712
- Zed, Remote Development (nicht gelesen): https://zed.dev/docs/remote-development
- Evennia, Installation (nicht gelesen): https://www.evennia.com/docs/latest/Setup/Installation.html
- GitHub, Fingerabdrücke der SSH-Schlüssel (nicht gelesen): https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints
