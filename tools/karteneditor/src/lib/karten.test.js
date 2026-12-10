// @vitest-environment node
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

import * as karten from "./karten.js";

/** Die echte Kartendatei des Spiels. */
const BAUMBAR = JSON.parse(
  readFileSync(new URL("../../../../world/nereid/karten/baumbar.json", import.meta.url), "utf8"),
);

function room(x, y, more = {}) {
  return { x, y, key: "Raum", desc: "Text.", details: [], ...more };
}

function project(...maps) {
  return { format: karten.FORMAT, version: karten.VERSION, maps };
}

describe("normalize", () => {
  it("lässt die Datei des Spiels unverändert", () => {
    expect(karten.normalize(BAUMBAR)).toEqual(BAUMBAR);
    expect(karten.toJson(BAUMBAR)).toBe(JSON.stringify(BAUMBAR, null, 2) + "\n");
  });

  it("füllt Fehlendes auf und sortiert von oben nach unten, von links nach rechts", () => {
    const map = { zcoord: "a", variable: "A", rooms: [{ x: 1, y: 0 }, { x: 0, y: 2 }, { x: 0, y: 0 }] };
    const result = karten.normalize(project(map)).maps[0];
    expect(result.rooms.map((entry) => [entry.x, entry.y])).toEqual([[0, 2], [0, 0], [1, 0]]);
    expect(result.rooms[0]).toEqual({ x: 0, y: 2, key: "", desc: "", details: [] });
    expect(result.links).toEqual([]);
  });

  it.each([
    [{ format: "anders" }, "keine Kartendatei"],
    [{ format: karten.FORMAT, version: 2, maps: [] }, "Unbekannte Version"],
    [{ format: karten.FORMAT, version: 1, maps: [] }, "keine Karte"],
    [project({ rooms: [{ x: 20, y: 0 }] }), "keine Koordinate"],
    [project({ rooms: [{ x: 0.5, y: 0 }] }), "keine Koordinate"],
    [project({ rooms: [{ x: 0, y: 0 }, { x: 0, y: 0 }] }), "doppelt belegt"],
    [project({ rooms: [{ x: 1, y: 0 }], links: [{ gx: 2, gy: 0, symbol: "-" }] }), "doppelt belegt"],
    [project({ links: [{ gx: 1, gy: 0, symbol: "#" }] }), "kein Zeichen für einen Weg"],
    [project({ transitions: [{ x: 0, y: 0, symbol: "I" }] }), "kein Zeichen für einen Übergang"],
  ])("lehnt ab, was nicht zum Format passt (%#)", (data, message) => {
    expect(() => karten.normalize(data)).toThrow(message);
  });
});

describe("mapText", () => {
  it("zeichnet den Keller wie in baumbar.py", () => {
    const keller = BAUMBAR.maps.find((map) => map.zcoord === "baumbar_keller");
    expect(karten.mapBlock(keller)).toBe(
      ['KELLER_MAP = r"""', " + 0 1 2", "", " 2 T", "   u", " 1 #-#-#", "       d", " 0     L", "", " + 0 1 2", '"""', ""].join(
        "\n",
      ),
    );
  });

  it("hält Eckmarken, Leerzeilen und Spalten ein, auch bei zweistelligen Koordinaten", () => {
    const map = karten.emptyMap("a", "A");
    map.rooms.push(room(0, 0), room(12, 11));
    map.links.push({ gx: 1, gy: 1, symbol: "\\" });
    const lines = karten.mapText(map).split("\n");
    expect(lines[1]).toBe(" + 0 1 2 3 4 5 6 7 8 9 0 1 2");
    expect(lines[2]).toBe("");
    expect(lines[3]).toBe("11" + " ".repeat(25) + "#");
    expect(lines.at(-4)).toBe(" 0 #");
    expect(lines.at(-5)).toBe("    \\");
    expect(lines.at(-3)).toBe("");
    expect(lines.at(-2)).toBe(lines[1]);
    // zwischen zwei Raumzeilen steht immer genau eine Zeile für Wege
    expect(lines.length).toBe(1 + 1 + 1 + 23 + 1 + 1 + 1);
  });

  it("zeichnet eine leere Karte", () => {
    expect(karten.mapText(karten.emptyMap("a", "A"))).toBe("\n + 0\n\n 0\n\n + 0\n");
  });
});

describe("py", () => {
  it.each([
    ["einfach", '"einfach"'],
    ['mit "Anführung"', "'mit \"Anführung\"'"],
    ["mit 'Strich'", "\"mit 'Strich'\""],
    ["beides \"a\" und 'b' und 'c'", "\"beides \\\"a\\\" und 'b' und 'c'\""],
    ["Zeile\nzwei\tTab", '"Zeile\\nzwei\\tTab"'],
    ["Schräg\\strich", '"Schräg\\\\strich"'],
    ["äöüß „so“", '"äöüß „so“"'],
    ["\u0001", '"\\x01"'],
  ])("schreibt %j als Python-Zeichenkette", (text, expected) => {
    expect(karten.py(text)).toBe(expected);
  });
});

describe("roomsBlock", () => {
  it("schreibt Räume und Einzelheiten, ein Eintrag je Wort", () => {
    const map = karten.emptyMap("a", "A");
    map.rooms.push(
      room(0, 0, { key: "Unten", desc: "u" }),
      room(0, 1, {
        key: "Oben",
        desc: "Absatz eins.\n\nAbsatz zwei.",
        details: [{ words: ["fass", "fässer"], text: "Ein Fass." }],
      }),
    );
    expect(karten.roomsBlock(map)).toBe(
      [
        "A_PROTOTYPES = _finish(",
        "    {",
        "        (0, 1): {",
        '            "key": "Oben",',
        '            "desc": "Absatz eins.\\n\\nAbsatz zwei.",',
        '            "attrs": [',
        "                (",
        '                    "details",',
        "                    {",
        '                        "fass": "Ein Fass.",',
        '                        "fässer": "Ein Fass.",',
        "                    },",
        "                ),",
        "            ],",
        "        },",
        "        (0, 0): {",
        '            "key": "Unten",',
        '            "desc": "u",',
        "        },",
        "    }",
        ")",
        "",
      ].join("\n"),
    );
    expect(karten.roomsBlock(karten.emptyMap("a", "A"))).toBe("A_PROTOTYPES = _finish({})\n");
  });
});

describe("transitionsBlock", () => {
  it("nennt die Klassen der Baumbar wie in baumbar.py", () => {
    const block = karten.transitionsBlock(BAUMBAR);
    for (const name of ["BaumbarToKeller", "KellerToBaumbar", "KellerToGaenge", "GaengeToKeller"]) {
      expect(block).toContain(`class ${name}(xymap_legend.TransitionMapNode):`);
    }
    expect(block).toContain('    target_map_xyz = (2, 1, "baumbar_keller")');
    expect(block).toContain('# KELLER: "legend": {"T": KellerToBaumbar, "L": KellerToGaenge},');
  });

  it("unterscheidet mehrere Übergänge zwischen denselben Karten und markiert fehlende Ziele", () => {
    const a = karten.emptyMap("a", "A");
    const b = karten.emptyMap("b", "B_C");
    a.transitions.push(
      { x: 0, y: 0, symbol: "T", target: { zcoord: "b", x: 0, y: 0 } },
      { x: 1, y: 0, symbol: "L", target: { zcoord: "b", x: 1, y: 0 } },
      { x: 2, y: 0, symbol: "A", target: null },
    );
    const block = karten.transitionsBlock(project(a, b));
    expect(block).toContain("class AToBCT(");
    expect(block).toContain("class AToBCL(");
    expect(block).toContain("class AToNirgendwo(");
    expect(block).toContain("target_map_xyz = None  # Ziel fehlt");
  });
});

describe("mentions und detailHints", () => {
  it("findet ein Wort am Wortanfang, ohne auf die Schreibung zu achten", () => {
    const desc = "An der Wand steht ein Fass, daneben zwei Fässer.";
    expect(karten.mentions(desc, "fass")).toBe(true);
    expect(karten.mentions(desc, "fässer")).toBe(true);
    expect(karten.mentions(desc, "wand")).toBe(true);
    expect(karten.mentions(desc, "regal")).toBe(false);
    expect(karten.mentions("Nicht anfassen.", "fass")).toBe(false);
    expect(karten.mentions(desc, " ")).toBe(false);
  });

  it("meldet je Einzelheit, was fehlt, und ob die Beschreibung darauf hinweist", () => {
    const hints = karten.detailHints(
      room(0, 0, {
        desc: "Ein Fass.",
        details: [
          { words: ["fass"], text: "Rund." },
          { words: ["regal", "fass"], text: "" },
          { words: [], text: "x" },
          { words: ["Tür"], text: "x" },
        ],
      }),
    );
    expect(hints[0]).toEqual({ problems: ["„fass“ kommt doppelt vor."], unmentioned: false });
    expect(hints[1].problems).toEqual(["Der Text fehlt.", "„fass“ kommt doppelt vor."]);
    expect(hints[2]).toEqual({ problems: ["Das Wort fehlt."], unmentioned: false });
    expect(hints[3]).toEqual({ problems: ["„Tür“ muss kleingeschrieben sein."], unmentioned: true });
  });
});

describe("problems", () => {
  it("findet an der Datei des Spiels nichts", () => {
    expect(karten.problems(BAUMBAR)).toEqual([]);
  });

  it("meldet, was an Karten, Räumen und Übergängen nicht stimmt", () => {
    const a = karten.emptyMap("A b", "klein");
    a.rooms.push(room(0, 0, { key: "", desc: " " }), room(3, 3));
    a.transitions.push(
      { x: 1, y: 0, symbol: "T", target: null },
      { x: 2, y: 0, symbol: "T", target: { zcoord: "b", x: 5, y: 5 } },
    );
    const b = karten.emptyMap("b", "B");
    b.rooms.push(room(0, 0));
    const c = karten.emptyMap("b", "B");
    const found = karten.problems(project(a, b, c)).join("\n");
    for (const part of [
      "Der Name der Karte darf nur",
      "Die Vorsilbe der Blöcke darf nur",
      "Der Name der Karte kommt doppelt vor",
      "Die Vorsilbe der Blöcke kommt doppelt vor",
      "Raum (0, 0): Der Name fehlt.",
      "Raum (0, 0): Die Beschreibung fehlt.",
      "Raum (3, 3): Kein Weg führt hierher.",
      "Übergang T (1, 0): Das Ziel fehlt.",
      "Das Zeichen kommt auf dieser Karte doppelt vor",
      "Am Ziel (5, 5) auf b steht kein Raum.",
    ]) {
      expect(found).toContain(part);
    }
  });

  it("meldet einen fehlenden Rückweg", () => {
    const a = karten.emptyMap("a", "A");
    a.rooms.push(room(0, 1));
    a.links.push({ gx: 0, gy: 1, symbol: "d" });
    a.transitions.push({ x: 0, y: 0, symbol: "T", target: { zcoord: "b", x: 0, y: 0 } });
    const b = karten.emptyMap("b", "B");
    b.rooms.push(room(0, 0));
    expect(karten.problems(project(a, b))).toEqual([
      "a, Übergang T (0, 0): Von b führt kein Übergang zurück.",
    ]);
  });
});
