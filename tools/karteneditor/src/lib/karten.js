/**
 * Karten: reine Funktionen ohne Oberfläche.
 *
 * Ein Projekt ist der Inhalt einer JSON-Datei (Version 8):
 *
 *   {
 *     "format": "murias-karten", "version": 8,
 *     "templates": [{"name": "Kellerraum", "key": "…", "desc": "…",
 *                    "details": [{"words": ["regal"], "text": "…"}]}],
 *     "stocks": [{"territory": "keller", "prototype": "RIESENRATTE",
 *                 "count": 2, "delay": 300}],
 *     "maps": [{
 *       "zcoord": "baumbar_keller",      Name der Karte im XYZGrid
 *       "reset": 1800,                   Sekunden bis zum Reset ihrer Reviere
 *       "rooms": [{"x": 0, "y": 1, "key": "…", "desc": "…",
 *                  "details": [{"words": ["fass"], "text": "…"}],
 *                  "template": "Kellerraum", "territory": "keller",
 *                  "fixed": [{"prototype": "RIESENSPINNE", "delay": 1800}],
 *                  "items": [{"prototype": "KELLERSCHLUESSEL"}],
 *                  "typeclass": "world.nereid.raeume.baumbar.Bretterraum"}],
 *       "transitions": [{"x": 0, "y": 2, "symbol": "T",
 *                        "target": {"zcoord": "baumbar", "x": 0, "y": 1}}],
 *       "links": [{"gx": 1, "gy": 2, "symbol": "-"},
 *                 {"gx": 4, "gy": 1, "symbol": "d", "feature": "passage",
 *                  "commands": ["klettere loch runter"]}]
 *     }]
 *   }
 *
 * Räume und Übergänge stehen auf ganzen Koordinaten (x, y). Wege stehen auf
 * dem feinen Gitter (gx, gy), in dem ein Raum (x, y) auf (2x, 2y) liegt; so
 * lässt sich jedes Zeichen der Karte genau festhalten.
 *
 * Vorlagen gelten für alle Karten der Datei. Ein Raum mit einer Vorlage
 * übernimmt von ihr, was er selbst leer lässt (`resolveRoom`).
 *
 * Raummeldungen (`messages`, an Raum und Vorlage) sind Sätze, von denen ab
 * und zu einer im Raum erscheint, solange dort jemand spielt
 * (`world/ambient.py`). Ein Raum ohne eigene übernimmt die seiner Vorlage.
 *
 * Bestände (`stocks`) sagen, wie viele Gegner einer Art in einem Revier
 * leben (Sollzahl) und nach wie vielen Sekunden ein getöteter ersetzt ist
 * (Wartezeit). Ein Revier sind alle Räume der Datei mit demselben `territory`.
 * Ein fester Gegner (`fixed`) steht in genau einem Raum. Im Spiel kümmert
 * sich `world/bestaende.py` darum. Feste Dinge (`items`) liegen in einem
 * Raum und kommen mit dem Reset seines Reviers zurück, wenn sie fehlen.
 * Ein Raum mit eigenem Verhalten (`typeclass`) bekommt eine Raumklasse aus
 * dem Code des Spiels (`world/nereid/raeume/`, eine Datei je Ort).
 *
 * Eine Karte kann sagen, nach wie vielen Sekunden ihre Reviere zurückgesetzt
 * werden (`reset`; 0 heißt nie). Ohne Angabe gilt die Vorgabe des Spiels
 * (`world/reset.py`).
 *
 * Ein Weg kann einen Zusatz haben (`feature`), der die Ausgänge an seinen
 * Enden verändert: "door" eine Tür (wahlweise `noun`, `gender`, `closed`,
 * `key`, `locked`, `desc`), "passage" ein Durchgang, durch den man nur mit einer
 * seiner Eingaben kommt (`commands`; wahlweise `mobs`, `text_self`,
 * `text_others`, `text_arrive`).
 *
 * Versionen 1 (ohne Vorlagen), 2 (ohne Bestände), 3 (ohne Zusätze an
 * Wegen), 4 (ohne Reset-Zeit), 5 (ohne feste Dinge), 6 (ohne Verhalten)
 * und 7 (ohne Raummeldungen) werden weiter gelesen.
 *
 * Das Spiel liest dieselbe Datei mit `world/karten.py`; dort steht das
 * Format noch einmal, und dort wird beim Speichern auf dem Server geprüft.
 */

export const FORMAT = "murias-karten";
export const VERSION = 8;
/** Diese Versionen lassen sich lesen. */
export const VERSIONS = [1, 2, 3, 4, 5, 6, 7, 8];
/** Größte Karte: so viele Räume je Richtung. */
export const SIZE = 20;
/** Zeichen für Wege, wie sie das Contrib grid/xyzgrid kennt. */
export const LINKS = ["-", "|", "/", "\\", "x", "+", "u", "d", "v", "^", "<", ">"];
/** Zusätze an Wegen. */
export const FEATURES = { door: "Tür", passage: "Durchgang" };
/** Das Geschlecht des Worts einer Tür, mit dem Artikel zur Wahl. */
export const GENDERS = { m: "der", f: "die", n: "das" };
/** Die Angaben eines Durchgangs, die Texte sind. */
export const PASSAGE_TEXTS = ["text_self", "text_others", "text_arrive"];
/** Wege, die keinen Zusatz tragen können: Kreuzungen. */
export const CROSSINGS = ["x", "+"];
/** Zeichen für Übergänge: Großbuchstaben, die das Contrib nicht belegt (I ist vergeben). */
export const TRANSITIONS = "TLABCDEFGHJKMNOPQRSUVWXYZ".split("");

/** Eine leere Karte. */
export function emptyMap(zcoord) {
  return { zcoord, rooms: [], transitions: [], links: [] };
}

/** Ein leeres Projekt mit einer Karte. */
export function emptyProject() {
  return { format: FORMAT, version: VERSION, templates: [], stocks: [], maps: [emptyMap("karte")] };
}

function fail(message) {
  throw new Error(message);
}

function coordinate(value, limit, what) {
  if (!Number.isInteger(value) || value < 0 || value >= limit) {
    fail(`${what}: ${JSON.stringify(value)} ist keine Koordinate von 0 bis ${limit - 1}.`);
  }
  return value;
}

/**
 * Name, Beschreibung, Einzelheiten und Raummeldungen eines Raums oder einer
 * Vorlage in fester Form. Leere Raummeldungen fallen weg, keine heißt: kein
 * Feld in der Datei.
 */
function texts(holder) {
  const details = (holder.details || []).map((detail) => ({
    words: (detail.words || []).map((word) => String(word)),
    text: String(detail.text || ""),
  }));
  const result = { key: String(holder.key || ""), desc: String(holder.desc || ""), details };
  const messages = cleanMessages(holder.messages);
  if (messages.length) result.messages = messages;
  return result;
}

/** Raummeldungen ohne leere Zeilen und ohne Leerzeichen am Rand. */
function cleanMessages(messages) {
  return (messages || []).map((text) => String(text).trim()).filter(Boolean);
}

/** Der Zusatz eines Wegs mit seinen Angaben, in fester Form; leere fallen weg. */
function featureOf(link) {
  if (link.feature === "door") {
    const result = { feature: "door" };
    for (const field of ["closed", "locked"]) {
      if (typeof link[field] === "boolean") result[field] = link[field];
    }
    for (const field of ["noun", "gender", "key", "desc"]) {
      if (link[field]) result[field] = String(link[field]);
    }
    return result;
  }
  if (link.feature === "passage") {
    const result = {
      feature: "passage",
      commands: (link.commands || []).map((text) => String(text).trim()).filter(Boolean),
    };
    if (typeof link.mobs === "boolean") result.mobs = link.mobs;
    for (const field of PASSAGE_TEXTS) {
      if (link[field]) result[field] = String(link[field]);
    }
    return result;
  }
  return {};
}

/**
 * Prüft eingelesene Daten und bringt sie in die feste Form (Reihenfolge der
 * Felder, Sortierung, jetzige Version). Wirft einen Fehler mit deutscher
 * Meldung, wenn die Daten nicht zum Format passen.
 */
export function normalize(data) {
  if (!data || data.format !== FORMAT) {
    fail(`Das ist keine Kartendatei (erwartet: "format": "${FORMAT}").`);
  }
  if (!VERSIONS.includes(data.version)) {
    fail(`Unbekannte Version ${JSON.stringify(data.version)}; dieser Editor kennt bis Version ${VERSION}.`);
  }
  if (!Array.isArray(data.maps) || !data.maps.length) fail("Die Datei enthält keine Karte.");
  const templates = (data.templates || []).map((template) => ({
    name: String(template.name || ""),
    ...texts(template),
  }));
  const stocks = (data.stocks || []).map((stock) => ({
    territory: String(stock.territory || ""),
    prototype: String(stock.prototype || ""),
    count: stock.count,
    delay: stock.delay,
  }));
  const fine = 2 * SIZE - 1;
  const maps = data.maps.map((map, index) => {
    const where = `Karte ${index + 1}`;
    const taken = new Set();
    const claim = (gx, gy, what) => {
      const key = `${gx},${gy}`;
      if (taken.has(key)) fail(`${where}: Feld (${gx / 2}, ${gy / 2}) ist doppelt belegt (${what}).`);
      taken.add(key);
    };
    const rooms = (map.rooms || []).map((room) => {
      const x = coordinate(room.x, SIZE, `${where}, Raum`);
      const y = coordinate(room.y, SIZE, `${where}, Raum`);
      claim(2 * x, 2 * y, "Raum");
      const result = { x, y, ...texts(room) };
      if (room.template) result.template = String(room.template);
      if (room.territory) result.territory = String(room.territory);
      if (room.fixed?.length) {
        result.fixed = room.fixed.map((fixed) => ({ prototype: String(fixed.prototype || ""), delay: fixed.delay }));
      }
      if (room.items?.length) {
        result.items = room.items.map((item) => ({ prototype: String(item.prototype || "") }));
      }
      if (room.typeclass) result.typeclass = String(room.typeclass);
      return result;
    });
    const transitions = (map.transitions || []).map((transition) => {
      const x = coordinate(transition.x, SIZE, `${where}, Übergang`);
      const y = coordinate(transition.y, SIZE, `${where}, Übergang`);
      claim(2 * x, 2 * y, "Übergang");
      if (!TRANSITIONS.includes(transition.symbol)) {
        fail(`${where}: "${transition.symbol}" ist kein Zeichen für einen Übergang.`);
      }
      const target = transition.target
        ? { zcoord: String(transition.target.zcoord || ""), x: transition.target.x, y: transition.target.y }
        : null;
      return { x, y, symbol: transition.symbol, target };
    });
    const links = (map.links || []).map((link) => {
      const gx = coordinate(link.gx, fine, `${where}, Weg`);
      const gy = coordinate(link.gy, fine, `${where}, Weg`);
      claim(gx, gy, "Weg");
      if (!LINKS.includes(link.symbol)) fail(`${where}: "${link.symbol}" ist kein Zeichen für einen Weg.`);
      return { gx, gy, symbol: link.symbol, ...featureOf(link) };
    });
    const byRow = (a, b) => b.y - a.y || a.x - b.x;
    rooms.sort(byRow);
    transitions.sort(byRow);
    links.sort((a, b) => b.gy - a.gy || a.gx - b.gx);
    // die "variable" aus Dateien der ersten Fassung des Editors entfällt
    const reset = map.reset === undefined || map.reset === null ? {} : { reset: map.reset };
    return { zcoord: String(map.zcoord || ""), ...reset, rooms, transitions, links };
  });
  return { format: FORMAT, version: VERSION, templates, stocks, maps };
}

/** Der Text der JSON-Datei zu einem Projekt. */
export function toJson(project) {
  return JSON.stringify(normalize(project), null, 2) + "\n";
}

/** Alle belegten Felder einer Karte auf dem feinen Gitter: "gx,gy" -> Zeichen. */
export function cells(map) {
  const found = new Map();
  for (const room of map.rooms) found.set(`${2 * room.x},${2 * room.y}`, "#");
  for (const transition of map.transitions) {
    found.set(`${2 * transition.x},${2 * transition.y}`, transition.symbol);
  }
  for (const link of map.links) found.set(`${link.gx},${link.gy}`, link.symbol);
  return found;
}

/**
 * Was ein Raum im Spiel ist, mit dem, was er von seiner Vorlage übernimmt.
 * Dieselbe Regel steht in `resolve` in `world/karten.py`.
 *
 * @returns {object} `template` (die Vorlage oder `null`), `key`, `desc` und
 *   `messages`, wie sie gelten, `keyInherited`, `descInherited` und
 *   `messagesInherited` (ob sie aus der Vorlage kommen) und `inherited`: die
 *   Einzelheiten der Vorlage, soweit der Raum ihre Wörter nicht selbst belegt.
 */
export function resolveRoom(room, templates) {
  const template = (room.template && templates.find((entry) => entry.name === room.template)) || null;
  const keyInherited = Boolean(template && !room.key.trim());
  const descInherited = Boolean(template && !room.desc.trim());
  const ownMessages = cleanMessages(room.messages);
  const messagesInherited = Boolean(template && !ownMessages.length);
  const own = new Set(room.details.flatMap((detail) => detail.words));
  const inherited = template
    ? template.details
        .map((detail) => ({ words: detail.words.filter((word) => !own.has(word)), text: detail.text }))
        .filter((detail) => detail.words.length)
    : [];
  return {
    template,
    key: keyInherited ? template.key : room.key,
    desc: descInherited ? template.desc : room.desc,
    messages: messagesInherited ? cleanMessages(template.messages) : ownMessages,
    keyInherited,
    descInherited,
    messagesInherited,
    inherited,
  };
}

/**
 * Sagt, ob ein Wort in einer Beschreibung vorkommt, ohne auf Groß- und
 * Kleinschreibung zu achten. Gesucht wird der Wortanfang, damit "fass"
 * auch "Fass" und "Fasses" trifft, aber nicht "Anfass".
 */
export function mentions(desc, word) {
  const needle = word.trim().toLowerCase();
  if (!needle) return false;
  const text = desc.toLowerCase();
  let at = text.indexOf(needle);
  while (at !== -1) {
    const before = at === 0 ? "" : text[at - 1];
    if (!/[a-zäöüß0-9]/.test(before)) return true;
    at = text.indexOf(needle, at + 1);
  }
  return false;
}

/**
 * Was an den Einzelheiten eines Raums oder einer Vorlage auffällt, je
 * Einzelheit.
 *
 * @param {object} holder Der Raum oder die Vorlage.
 * @param {string} [desc] Die Beschreibung, die gilt; bei einem Raum, der sie
 *   von seiner Vorlage übernimmt, deren Beschreibung.
 * @returns {Array} Je Einzelheit `{ problems: [...], unmentioned: bool }`.
 *   `unmentioned` heißt: Keines ihrer Wörter kommt in der Beschreibung vor;
 *   ein Spieler findet sie dann kaum.
 */
export function detailHints(holder, desc = holder.desc) {
  const all = holder.details.flatMap((detail) => detail.words);
  return holder.details.map((detail) => {
    const problems = [];
    if (!detail.words.length) problems.push("Das Wort fehlt.");
    if (!detail.text.trim()) problems.push("Der Text fehlt.");
    for (const word of detail.words) {
      if (all.indexOf(word) !== all.lastIndexOf(word)) problems.push(`„${word}“ kommt doppelt vor.`);
      if (word !== word.toLowerCase()) problems.push(`„${word}“ muss kleingeschrieben sein.`);
    }
    const unmentioned = detail.words.length > 0 && !detail.words.some((word) => mentions(desc, word));
    return { problems: [...new Set(problems)], unmentioned };
  });
}

/** Die Sätze zu den Einzelheiten eines Raums oder einer Vorlage, je Problem einmal. */
function detailProblems(holder, at, desc) {
  const hints = detailHints(holder, desc);
  return [...new Set(hints.flatMap((hint) => hint.problems))].map((problem) => `${at}, Einzelheiten: ${problem}`);
}

/** Die Reviere einer Datei, aus Räumen und Beständen, sortiert. */
export function territories(project) {
  const names = [
    ...project.maps.flatMap((map) => map.rooms.map((room) => room.territory)),
    ...(project.stocks || []).map((stock) => stock.territory),
  ];
  return [...new Set(names.filter(Boolean))].sort();
}

/** Ob ein Wert als Sollzahl oder Wartezeit taugt: eine ganze Zahl ab 0. */
function isCount(value) {
  return Number.isInteger(value) && value >= 0;
}

/** Was an Bestand oder festem Gegner nicht stimmt, als Sätze. */
function spawnProblems(entry, at, known) {
  const found = [];
  if (!entry.prototype.trim()) found.push(`${at}: Der Prototyp fehlt.`);
  else if (known && !known.includes(entry.prototype)) {
    found.push(`${at}: Eine Gegnerart „${entry.prototype}“ gibt es nicht.`);
  }
  if ("count" in entry && !isCount(entry.count)) found.push(`${at}: Die Sollzahl muss eine ganze Zahl ab 0 sein.`);
  if (!isCount(entry.delay)) found.push(`${at}: Die Wartezeit muss eine ganze Zahl ab 0 sein.`);
  return found;
}

/**
 * Was an einem Projekt noch nicht stimmt, als Liste von Sätzen.
 *
 * @param {object} project Das Projekt.
 * @param {string[]} [known] Die Gegnerarten, die es auf dem Server gibt
 *   (Namen der Prototypen); ohne sie werden die Gegnerarten nicht geprüft.
 * @param {string[]} [knownItems] Ebenso die Dinge für feste Dinge.
 * @param {string[]} [knownRooms] Ebenso die Raumklassen (Python-Pfade) für
 *   das Verhalten eines Raums.
 */
export function problems(project, known = null, knownItems = null, knownRooms = null) {
  return problemEntries(project, known, knownItems, knownRooms).map((entry) => entry.text);
}

/**
 * Wie `problems`, aber je Hinweis mit der Karte, zu der er gehört.
 *
 * @returns {{map: number|null, text: string}[]} `map` ist die Nummer der
 *   Karte; `null` bei Hinweisen zur ganzen Datei (Bestände, Vorlagen).
 */
export function problemEntries(project, known = null, knownItems = null, knownRooms = null) {
  const found = [];
  const mapOf = [];
  const territories = new Set(project.maps.flatMap((map) => map.rooms.map((room) => room.territory).filter(Boolean)));
  const stockKeys = (project.stocks || []).map((stock) => `${stock.territory}/${stock.prototype}`);
  (project.stocks || []).forEach((stock, index) => {
    const at = `Bestand „${stockKeys[index]}“`;
    if (stockKeys.indexOf(stockKeys[index]) !== index) found.push(`${at} kommt doppelt vor.`);
    if (!territories.has(stock.territory)) found.push(`${at}: Kein Raum gehört zum Revier „${stock.territory}“.`);
    found.push(...spawnProblems(stock, at, known));
  });
  const templates = project.templates || [];
  const names = templates.map((template) => template.name);
  templates.forEach((template, index) => {
    if (!template.name.trim()) {
      found.push("Eine Vorlage hat keinen Namen.");
      return;
    }
    const at = `Vorlage „${template.name}“`;
    if (names.indexOf(template.name) !== index) found.push(`${at}: Der Name kommt doppelt vor.`);
    found.push(...detailProblems(template, at));
  });
  const zcoords = project.maps.map((map) => map.zcoord);
  project.maps.forEach((map, index) => {
    const first = found.length;
    const name = map.zcoord || `Karte ${index + 1}`;
    if (!/^[a-z0-9_]+$/.test(map.zcoord)) {
      found.push(`${name}: Der Name der Karte darf nur Kleinbuchstaben, Ziffern und _ enthalten.`);
    }
    if (zcoords.indexOf(map.zcoord) !== index) found.push(`${name}: Der Name der Karte kommt doppelt vor.`);
    if ("reset" in map && !isCount(map.reset)) {
      found.push(`${name}: Die Zeit bis zum Reset muss eine ganze Zahl ab 0 sein.`);
    }
    const taken = cells(map);
    for (const room of map.rooms) {
      const at = `${name}, Raum (${room.x}, ${room.y})`;
      const resolved = resolveRoom(room, templates);
      if (room.template && !resolved.template) found.push(`${at}: Die Vorlage „${room.template}“ gibt es nicht.`);
      if (room.territory && !/^[a-z0-9_]+$/.test(room.territory)) {
        found.push(`${at}: Das Revier „${room.territory}“ darf nur Kleinbuchstaben, Ziffern und _ enthalten.`);
      }
      (room.fixed || []).forEach((fixed, number) => {
        found.push(...spawnProblems(fixed, `${at}, fester Gegner ${number + 1}`, known));
      });
      (room.items || []).forEach((item, number) => {
        const where = `${at}, festes Ding ${number + 1}`;
        if (!item.prototype.trim()) found.push(`${where}: Der Prototyp fehlt.`);
        else if (knownItems && !knownItems.includes(item.prototype)) {
          found.push(`${where}: Ein Ding „${item.prototype}“ gibt es nicht.`);
        }
      });
      if (room.typeclass && knownRooms && !knownRooms.includes(room.typeclass)) {
        found.push(`${at}: Ein Verhalten „${room.typeclass}“ gibt es nicht.`);
      }
      if (room.items?.length && !room.territory) {
        found.push(`${at}: Feste Dinge kommen nur mit dem Reset eines Reviers zurück; der Raum hat kein Revier.`);
      }
      if (!resolved.key.trim()) found.push(`${at}: Der Name fehlt.`);
      if (!resolved.desc.trim()) found.push(`${at}: Die Beschreibung fehlt.`);
      found.push(...detailProblems(room, at, resolved.desc));
      let connected = false;
      for (let dx = -1; dx <= 1; dx++) {
        for (let dy = -1; dy <= 1; dy++) {
          if ((dx || dy) && taken.has(`${2 * room.x + dx},${2 * room.y + dy}`)) connected = true;
        }
      }
      if (!connected && map.rooms.length > 1) found.push(`${at}: Kein Weg führt hierher.`);
    }
    for (const link of map.links) {
      const at = `${name}, Weg bei (${link.gx / 2}, ${link.gy / 2})`;
      if (link.feature && CROSSINGS.includes(link.symbol)) {
        found.push(`${at}: Auf einer Kreuzung kann keine Tür und kein Durchgang sein.`);
      }
      if (link.feature === "passage" && !(link.commands || []).some((text) => text.trim())) {
        found.push(`${at}: Ein Durchgang braucht mindestens eine Eingabe.`);
      }
      if (link.feature === "door" && link.locked && link.closed === false) {
        found.push(`${at}: Abgeschlossen sein kann nur eine geschlossene Tür.`);
      }
    }
    const symbols = map.transitions.map((transition) => transition.symbol);
    map.transitions.forEach((transition, position) => {
      const at = `${name}, Übergang ${transition.symbol} (${transition.x}, ${transition.y})`;
      if (symbols.indexOf(transition.symbol) !== position) {
        found.push(`${at}: Das Zeichen kommt auf dieser Karte doppelt vor; jeder Übergang braucht ein eigenes.`);
      }
      const target = transition.target;
      const other = target && project.maps.find((candidate) => candidate.zcoord === target.zcoord);
      if (!target || !other) {
        found.push(`${at}: Das Ziel fehlt.`);
      } else if (!other.rooms.some((room) => room.x === target.x && room.y === target.y)) {
        found.push(`${at}: Am Ziel (${target.x}, ${target.y}) auf ${target.zcoord} steht kein Raum.`);
      } else if (!other.transitions.some((back) => back.target && back.target.zcoord === map.zcoord)) {
        found.push(`${at}: Von ${target.zcoord} führt kein Übergang zurück.`);
      }
    });
    for (let position = first; position < found.length; position++) mapOf[position] = index;
  });
  return found.map((text, position) => ({ map: mapOf[position] ?? null, text }));
}
