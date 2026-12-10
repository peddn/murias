/**
 * Karten: reine Funktionen ohne Oberfläche.
 *
 * Ein Projekt ist der Inhalt einer JSON-Datei (Version 1):
 *
 *   {
 *     "format": "murias-karten", "version": 1,
 *     "maps": [{
 *       "zcoord": "baumbar_keller",      Name der Karte im XYZGrid
 *       "variable": "KELLER",            Vorsilbe der Blöcke: KELLER_MAP, …
 *       "rooms": [{"x": 0, "y": 1, "key": "…", "desc": "…",
 *                  "details": [{"words": ["fass"], "text": "…"}]}],
 *       "transitions": [{"x": 0, "y": 2, "symbol": "T",
 *                        "target": {"zcoord": "baumbar", "x": 0, "y": 1}}],
 *       "links": [{"gx": 1, "gy": 2, "symbol": "-"}]
 *     }]
 *   }
 *
 * Räume und Übergänge stehen auf ganzen Koordinaten (x, y). Wege stehen auf
 * dem feinen Gitter (gx, gy), in dem ein Raum (x, y) auf (2x, 2y) liegt; so
 * lässt sich jedes Zeichen der Karte genau festhalten.
 */

export const FORMAT = "murias-karten";
export const VERSION = 1;
/** Größte Karte: so viele Räume je Richtung. */
export const SIZE = 20;
/** Zeichen für Wege, wie sie das Contrib grid/xyzgrid kennt. */
export const LINKS = ["-", "|", "/", "\\", "x", "+", "u", "d", "v", "^", "<", ">"];
/** Zeichen für Übergänge: Großbuchstaben, die das Contrib nicht belegt (I ist vergeben). */
export const TRANSITIONS = "TLABCDEFGHJKMNOPQRSUVWXYZ".split("");

/** Eine leere Karte. */
export function emptyMap(zcoord, variable) {
  return { zcoord, variable, rooms: [], transitions: [], links: [] };
}

/** Ein leeres Projekt mit einer Karte. */
export function emptyProject() {
  return { format: FORMAT, version: VERSION, maps: [emptyMap("karte", "KARTE")] };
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
 * Prüft eingelesene Daten und bringt sie in die feste Form (Reihenfolge der
 * Felder, Sortierung). Wirft einen Fehler mit deutscher Meldung, wenn die
 * Daten nicht zum Format passen.
 */
export function normalize(data) {
  if (!data || data.format !== FORMAT) {
    fail(`Das ist keine Kartendatei (erwartet: "format": "${FORMAT}").`);
  }
  if (data.version !== VERSION) {
    fail(`Unbekannte Version ${JSON.stringify(data.version)}; dieser Editor kennt Version ${VERSION}.`);
  }
  if (!Array.isArray(data.maps) || !data.maps.length) fail("Die Datei enthält keine Karte.");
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
      const details = (room.details || []).map((detail) => ({
        words: (detail.words || []).map((word) => String(word)),
        text: String(detail.text || ""),
      }));
      return { x, y, key: String(room.key || ""), desc: String(room.desc || ""), details };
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
      return { gx, gy, symbol: link.symbol };
    });
    const byRow = (a, b) => b.y - a.y || a.x - b.x;
    rooms.sort(byRow);
    transitions.sort(byRow);
    links.sort((a, b) => b.gy - a.gy || a.gx - b.gx);
    return { zcoord: String(map.zcoord || ""), variable: String(map.variable || ""), rooms, transitions, links };
  });
  return { format: FORMAT, version: VERSION, maps };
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
 * Zeichnet die Karte als Text, so wie das Contrib sie einliest: zwei
 * Eckmarken `+` in derselben Spalte, danach und davor je eine Leerzeile,
 * Spalte x = 0 zwei Zeichen rechts der Marke, unterste Zeile y = 0.
 */
export function mapText(map) {
  const found = cells(map);
  let maxX = 0;
  let maxY = 0;
  for (const key of found.keys()) {
    const [gx, gy] = key.split(",").map(Number);
    maxX = Math.max(maxX, Math.ceil(gx / 2));
    maxY = Math.max(maxY, Math.ceil(gy / 2));
  }
  let header = " +";
  for (let x = 0; x <= maxX; x++) header += " " + (x % 10);
  const lines = [];
  for (let gy = 2 * maxY; gy >= 0; gy--) {
    let line = gy % 2 === 0 ? String(gy / 2).padStart(2) + " " : "   ";
    for (let gx = 0; gx <= 2 * maxX; gx++) line += found.get(`${gx},${gy}`) || " ";
    lines.push(line.trimEnd());
  }
  return ["", header, "", ...lines, "", header, ""].join("\n");
}

/**
 * Ein Text als Python-Zeichenkette, so wie `black` sie schreibt: in
 * doppelten Anführungszeichen, außer der Text enthält davon mehr als
 * einfache; dann in einfachen, weil das weniger Schrägstriche braucht.
 */
export function py(text) {
  const count = (char) => text.split(char).length - 1;
  const quote = count('"') > count("'") ? "'" : '"';
  let body = "";
  for (const char of text) {
    const code = char.codePointAt(0);
    if (char === "\\") body += "\\\\";
    else if (char === quote) body += "\\" + quote;
    else if (char === "\n") body += "\\n";
    else if (char === "\t") body += "\\t";
    else if (char === "\r") body += "\\r";
    else if (code < 32 || code === 127) body += "\\x" + code.toString(16).padStart(2, "0");
    else body += char;
  }
  return quote + body + quote;
}

/** Der Block `<VORSILBE>_MAP`. */
export function mapBlock(map) {
  return `${map.variable}_MAP = r"""${mapText(map)}"""\n`;
}

/** Der Block `<VORSILBE>_PROTOTYPES`, in der Form, die `black` stehen lässt. */
export function roomsBlock(map) {
  if (!map.rooms.length) return `${map.variable}_PROTOTYPES = _finish({})\n`;
  const out = [`${map.variable}_PROTOTYPES = _finish(`, "    {"];
  const rooms = [...map.rooms].sort((a, b) => b.y - a.y || a.x - b.x);
  for (const room of rooms) {
    out.push(`        (${room.x}, ${room.y}): {`);
    out.push(`            "key": ${py(room.key)},`);
    out.push(`            "desc": ${py(room.desc)},`);
    const entries = [];
    for (const detail of room.details) {
      for (const word of detail.words) entries.push([word, detail.text]);
    }
    if (entries.length) {
      out.push('            "attrs": [');
      out.push("                (");
      out.push('                    "details",');
      out.push("                    {");
      for (const [word, text] of entries) out.push(`                        ${py(word)}: ${py(text)},`);
      out.push("                    },");
      out.push("                ),");
      out.push("            ],");
    }
    out.push("        },");
  }
  out.push("    }", ")");
  return out.join("\n") + "\n";
}

/** "BAUMBAR_KELLER" -> "BaumbarKeller", für die Namen der Klassen. */
function camel(variable) {
  return variable
    .toLowerCase()
    .split("_")
    .filter(Boolean)
    .map((part) => part[0].toUpperCase() + part.slice(1))
    .join("");
}

/**
 * Die Namen der Klassen aller Übergänge: `<Von>To<Nach>`, bei mehreren
 * Übergängen zwischen denselben Karten mit dem Zeichen dahinter.
 *
 * @returns {Map} Übergang (Objekt) -> Name der Klasse.
 */
function transitionNames(project) {
  const variableOf = new Map(project.maps.map((map) => [map.zcoord, map.variable]));
  const names = new Map();
  const count = new Map();
  const plain = [];
  for (const map of project.maps) {
    for (const transition of map.transitions) {
      const target = transition.target ? variableOf.get(transition.target.zcoord) : "";
      const name = `${camel(map.variable)}To${camel(target || "Nirgendwo")}`;
      plain.push([transition, name]);
      count.set(name, (count.get(name) || 0) + 1);
    }
  }
  for (const [transition, name] of plain) {
    names.set(transition, count.get(name) > 1 ? name + transition.symbol : name);
  }
  return names;
}

/** Der Block mit den Klassen aller Übergänge und der Legende je Karte. */
export function transitionsBlock(project) {
  const names = transitionNames(project);
  const out = [];
  for (const map of project.maps) {
    for (const transition of map.transitions) {
      const target = transition.target;
      out.push(`class ${names.get(transition)}(xymap_legend.TransitionMapNode):`);
      out.push(
        `    """Auf der Karte \`${map.zcoord}\`: Übergang \`${transition.symbol}\` nach \`${target ? target.zcoord : "?"}\`."""`,
      );
      out.push("");
      out.push(`    symbol = ${py(transition.symbol)}`);
      out.push(
        target
          ? `    target_map_xyz = (${target.x}, ${target.y}, ${py(target.zcoord)})`
          : "    target_map_xyz = None  # Ziel fehlt",
      );
      out.push("", "");
    }
  }
  out.push('# Die Legende je Karte, für den Eintrag "legend" in ihrem Wörterbuch:');
  for (const map of project.maps) {
    const legend = map.transitions
      .map((transition) => `${py(transition.symbol)}: ${names.get(transition)}`)
      .join(", ");
    out.push(`# ${map.variable}: "legend": {${legend}},`);
  }
  return out.join("\n") + "\n";
}

/**
 * Sagt, ob ein Wort in einer Beschreibung vorkommt, ohne auf Groß- und
 * Kleinschreibung zu achten. Gesucht wird der Wortanfang, damit "fass"
 * auch "Fässer"-los "Fass" und "Fasses" trifft, aber nicht "Anfass".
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
 * Was an den Einzelheiten eines Raums auffällt, je Einzelheit.
 *
 * @returns {Array} Je Einzelheit `{ problems: [...], unmentioned: bool }`.
 *   `unmentioned` heißt: Keines ihrer Wörter kommt in der Beschreibung des
 *   Raums vor; ein Spieler findet sie dann kaum.
 */
export function detailHints(room) {
  const all = room.details.flatMap((detail) => detail.words);
  return room.details.map((detail) => {
    const problems = [];
    if (!detail.words.length) problems.push("Das Wort fehlt.");
    if (!detail.text.trim()) problems.push("Der Text fehlt.");
    for (const word of detail.words) {
      if (all.indexOf(word) !== all.lastIndexOf(word)) problems.push(`„${word}“ kommt doppelt vor.`);
      if (word !== word.toLowerCase()) problems.push(`„${word}“ muss kleingeschrieben sein.`);
    }
    const unmentioned = detail.words.length > 0 && !detail.words.some((word) => mentions(room.desc, word));
    return { problems: [...new Set(problems)], unmentioned };
  });
}

/** Was an einem Projekt noch nicht stimmt, als Liste von Sätzen. */
export function problems(project) {
  const found = [];
  const zcoords = project.maps.map((map) => map.zcoord);
  const variables = project.maps.map((map) => map.variable);
  project.maps.forEach((map, index) => {
    const name = map.zcoord || `Karte ${index + 1}`;
    if (!/^[a-z0-9_]+$/.test(map.zcoord)) {
      found.push(`${name}: Der Name der Karte darf nur Kleinbuchstaben, Ziffern und _ enthalten.`);
    }
    if (zcoords.indexOf(map.zcoord) !== index) found.push(`${name}: Der Name der Karte kommt doppelt vor.`);
    if (!/^[A-Z][A-Z0-9_]*$/.test(map.variable)) {
      found.push(`${name}: Die Vorsilbe der Blöcke darf nur Großbuchstaben, Ziffern und _ enthalten.`);
    }
    if (variables.indexOf(map.variable) !== index) {
      found.push(`${name}: Die Vorsilbe der Blöcke kommt doppelt vor.`);
    }
    const taken = cells(map);
    for (const room of map.rooms) {
      const at = `${name}, Raum (${room.x}, ${room.y})`;
      if (!room.key.trim()) found.push(`${at}: Der Name fehlt.`);
      if (!room.desc.trim()) found.push(`${at}: Die Beschreibung fehlt.`);
      const hints = detailHints(room);
      for (const problem of new Set(hints.flatMap((hint) => hint.problems))) {
        found.push(`${at}, Einzelheiten: ${problem}`);
      }
      let connected = false;
      for (let dx = -1; dx <= 1; dx++) {
        for (let dy = -1; dy <= 1; dy++) {
          if ((dx || dy) && taken.has(`${2 * room.x + dx},${2 * room.y + dy}`)) connected = true;
        }
      }
      if (!connected && map.rooms.length > 1) found.push(`${at}: Kein Weg führt hierher.`);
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
  });
  return found;
}
