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
  return { format: karten.FORMAT, version: karten.VERSION, templates: [], stocks: [], maps };
}

function template(name, more = {}) {
  return { name, key: "Gasse", desc: "Eine Gasse mit Pflaster.", details: [], ...more };
}

/** Die Datei des Spiels in der jetzigen Fassung des Formats. */
const BAUMBAR_NOW = {
  format: BAUMBAR.format,
  version: karten.VERSION,
  templates: BAUMBAR.templates ?? [],
  stocks: BAUMBAR.stocks ?? [],
  maps: BAUMBAR.maps,
};

describe("normalize", () => {
  it("lässt die Datei des Spiels unverändert, bis auf die Fassung des Formats", () => {
    expect(karten.normalize(BAUMBAR)).toEqual(BAUMBAR_NOW);
    expect(karten.toJson(BAUMBAR)).toBe(JSON.stringify(BAUMBAR_NOW, null, 2) + "\n");
  });

  it("liest Vorlagen und schreibt die Vorlage eines Raums nur, wenn er eine hat", () => {
    const data = project({ zcoord: "a", rooms: [{ x: 0, y: 0, template: "Gasse" }, { x: 1, y: 0, template: "" }] });
    data.templates = [{ name: "Gasse", key: "G" }];
    const result = karten.normalize(data);
    expect(result.templates).toEqual([{ name: "Gasse", key: "G", desc: "", details: [] }]);
    expect(result.maps[0].rooms[0]).toEqual({ x: 0, y: 0, key: "", desc: "", details: [], template: "Gasse" });
    expect(result.maps[0].rooms[1]).not.toHaveProperty("template");
    // Dateien der ersten Fassung haben keine Vorlagen
    expect(karten.normalize({ ...data, version: 1, templates: undefined }).templates).toEqual([]);
  });

  it("füllt Fehlendes auf und sortiert von oben nach unten, von links nach rechts", () => {
    const map = { zcoord: "a", variable: "ALT", rooms: [{ x: 1, y: 0 }, { x: 0, y: 2 }, { x: 0, y: 0 }] };
    const result = karten.normalize(project(map)).maps[0];
    expect(result.rooms.map((entry) => [entry.x, entry.y])).toEqual([[0, 2], [0, 0], [1, 0]]);
    expect(result.rooms[0]).toEqual({ x: 0, y: 2, key: "", desc: "", details: [] });
    expect(result.links).toEqual([]);
    // die Vorsilbe der Blöcke aus der ersten Fassung des Editors entfällt
    expect(result).not.toHaveProperty("variable");
  });

  it.each([
    [{ format: "anders" }, "keine Kartendatei"],
    [{ format: karten.FORMAT, version: 9, maps: [] }, "Unbekannte Version"],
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

  it("sucht die Wörter in der Beschreibung, die gilt, auch wenn sie aus der Vorlage kommt", () => {
    const own = room(0, 0, { desc: "", details: [{ words: ["pflaster"], text: "Grau." }] });
    expect(karten.detailHints(own)[0].unmentioned).toBe(true);
    expect(karten.detailHints(own, "Eine Gasse mit Pflaster.")[0].unmentioned).toBe(false);
  });
});

describe("Bestände in der Datei", () => {
  it("behält Bestände, Reviere und feste Gegner", () => {
    const data = project({
      zcoord: "a",
      rooms: [
        { x: 0, y: 0, territory: "keller", fixed: [{ prototype: "RIESENSPINNE", delay: 600 }] },
        { x: 1, y: 0, territory: "", fixed: [] },
      ],
    });
    data.stocks = [{ territory: "keller", prototype: "RATTE", count: 2, delay: 300 }];
    const result = karten.normalize(data);
    expect(result.stocks).toEqual([{ territory: "keller", prototype: "RATTE", count: 2, delay: 300 }]);
    expect(result.maps[0].rooms[0]).toEqual({
      x: 0,
      y: 0,
      key: "",
      desc: "",
      details: [],
      territory: "keller",
      fixed: [{ prototype: "RIESENSPINNE", delay: 600 }],
    });
    // leer heißt: nicht in die Datei
    expect(result.maps[0].rooms[1]).not.toHaveProperty("territory");
    expect(result.maps[0].rooms[1]).not.toHaveProperty("fixed");
    // Dateien der zweiten Fassung haben keine Bestände
    expect(karten.normalize({ ...data, version: 2, stocks: undefined }).stocks).toEqual([]);
  });

  it("meldet, was an Beständen und festen Gegnern nicht stimmt", () => {
    const a = karten.emptyMap("a");
    a.rooms.push(room(0, 0, { territory: "Keller!", fixed: [{ prototype: "", delay: -1 }] }));
    const data = project(a);
    data.stocks = [
      { territory: "keller", prototype: "RATTE", count: 2, delay: 300 },
      { territory: "keller", prototype: "RATTE", count: 1.5, delay: "x" },
      { territory: "leer", prototype: "", count: 1, delay: 0 },
    ];
    const found = karten.problems(data);
    expect(found).toEqual(
      expect.arrayContaining([
        "a, Raum (0, 0): Das Revier „Keller!“ darf nur Kleinbuchstaben, Ziffern und _ enthalten.",
        "a, Raum (0, 0), fester Gegner 1: Der Prototyp fehlt.",
        "a, Raum (0, 0), fester Gegner 1: Die Wartezeit muss eine ganze Zahl ab 0 sein.",
        "Bestand „keller/RATTE“: Kein Raum gehört zum Revier „keller“.",
        "Bestand „keller/RATTE“ kommt doppelt vor.",
        "Bestand „keller/RATTE“: Die Sollzahl muss eine ganze Zahl ab 0 sein.",
        "Bestand „keller/RATTE“: Die Wartezeit muss eine ganze Zahl ab 0 sein.",
        "Bestand „leer/“: Der Prototyp fehlt.",
      ]),
    );
  });
});

describe("Raummeldungen", () => {
  it("behält die Meldungen von Raum und Vorlage, ohne leere Zeilen, und lässt keine weg", () => {
    const data = project({
      zcoord: "a",
      rooms: [
        { x: 0, y: 0, messages: ["Es tropft. ", "", "  ", "Es zieht."] },
        { x: 1, y: 0, messages: ["", " "] },
      ],
    });
    data.templates = [template("Gang", { messages: ["Wind."] })];
    const result = karten.normalize(data);
    expect(result.maps[0].rooms[0].messages).toEqual(["Es tropft.", "Es zieht."]);
    expect(result.maps[0].rooms[1]).not.toHaveProperty("messages");
    expect(result.templates[0].messages).toEqual(["Wind."]);
  });
});

describe("Verhalten eines Raums", () => {
  it("behält die Klasse und lässt eine leere weg", () => {
    const data = project({
      zcoord: "a",
      rooms: [
        { x: 0, y: 0, typeclass: "world.nereid.raeume.baumbar.Bretterraum" },
        { x: 1, y: 0, typeclass: "" },
      ],
    });
    const rooms = karten.normalize(data).maps[0].rooms;
    expect(rooms[0].typeclass).toBe("world.nereid.raeume.baumbar.Bretterraum");
    expect(rooms[1]).not.toHaveProperty("typeclass");
  });

  it("meldet ein Verhalten, das es nicht gibt, wenn die Liste bekannt ist", () => {
    const a = karten.emptyMap("a");
    a.rooms.push(room(0, 0, { typeclass: "a.b.Weg" }));
    expect(karten.problems(project(a), null, null, ["a.b.Raum"])).toEqual([
      "a, Raum (0, 0): Ein Verhalten „a.b.Weg“ gibt es nicht.",
    ]);
    expect(karten.problems(project(a))).toEqual([]);
  });
});

describe("Feste Dinge", () => {
  it("behält die festen Dinge eines Raums und lässt eine leere Liste weg", () => {
    const data = project({
      zcoord: "a",
      rooms: [
        { x: 0, y: 0, territory: "keller", items: [{ prototype: "KELLERSCHLUESSEL" }] },
        { x: 1, y: 0, items: [] },
      ],
    });
    const rooms = karten.normalize(data).maps[0].rooms;
    expect(rooms[0].items).toEqual([{ prototype: "KELLERSCHLUESSEL" }]);
    expect(rooms[1]).not.toHaveProperty("items");
  });

  it("meldet ein Ding ohne Prototyp, ein unbekanntes und einen Raum ohne Revier", () => {
    const a = karten.emptyMap("a");
    a.rooms.push(room(0, 0, { items: [{ prototype: "" }, { prototype: "ZAUBERSTAB" }] }));
    expect(karten.problems(project(a), null, ["DOLCH"])).toEqual([
      "a, Raum (0, 0), festes Ding 1: Der Prototyp fehlt.",
      "a, Raum (0, 0), festes Ding 2: Ein Ding „ZAUBERSTAB“ gibt es nicht.",
      "a, Raum (0, 0): Feste Dinge kommen nur mit dem Reset eines Reviers zurück; der Raum hat kein Revier.",
    ]);
  });
});

describe("Türen und Durchgänge", () => {
  it("behält die Angaben einer Tür und eines Durchgangs", () => {
    const door = { gx: 1, gy: 0, symbol: "-", feature: "door", closed: false, noun: "Gitter", gender: "n", key: "k", desc: "Text.", locked: false };
    const passage = {
      gx: 3,
      gy: 0,
      symbol: "-",
      feature: "passage",
      commands: ["zwänge durch spalt", ""],
      mobs: true,
      text_self: "Du.",
      text_others: "{Wer}.",
      text_arrive: "",
    };
    const data = project({ zcoord: "a", links: [door, passage, { gx: 5, gy: 0, symbol: "-", feature: "" }] });
    const links = karten.normalize(data).maps[0].links;
    expect(links[0]).toEqual(door);
    // leere Eingaben und leere Texte fallen weg
    expect(links[1]).toEqual({ gx: 3, gy: 0, symbol: "-", feature: "passage", commands: ["zwänge durch spalt"], mobs: true, text_self: "Du.", text_others: "{Wer}." });
    expect(links[2]).toEqual({ gx: 5, gy: 0, symbol: "-" });
  });

  it("meldet, was an Türen und Durchgängen nicht stimmt", () => {
    const a = karten.emptyMap("a");
    a.links.push(
      { gx: 1, gy: 1, symbol: "x", feature: "door" },
      { gx: 3, gy: 0, symbol: "-", feature: "passage", commands: [] },
      { gx: 5, gy: 0, symbol: "-", feature: "door", closed: false, locked: true, key: "k" },
    );
    expect(karten.problems(project(a))).toEqual([
      "a, Weg bei (0.5, 0.5): Auf einer Kreuzung kann keine Tür und kein Durchgang sein.",
      "a, Weg bei (1.5, 0): Ein Durchgang braucht mindestens eine Eingabe.",
      "a, Weg bei (2.5, 0): Abgeschlossen sein kann nur eine geschlossene Tür.",
    ]);
  });
});

describe("problemEntries", () => {
  it("sagt je Hinweis, zu welcher Karte er gehört; Hinweise zur ganzen Datei zu keiner", () => {
    const data = project({ ...karten.emptyMap("a"), rooms: [room(0, 0, { key: "" })] }, {
      ...karten.emptyMap("b"),
      rooms: [room(0, 0, { desc: "" })],
    });
    data.templates = [template("")];
    expect(karten.problemEntries(data)).toEqual([
      { map: null, text: "Eine Vorlage hat keinen Namen." },
      { map: 0, text: "a, Raum (0, 0): Der Name fehlt." },
      { map: 1, text: "b, Raum (0, 0): Die Beschreibung fehlt." },
    ]);
    expect(karten.problems(data)).toEqual(karten.problemEntries(data).map((entry) => entry.text));
  });
});

describe("Reset-Zeit einer Karte", () => {
  it("behält die Zeit, auch 0, und lässt sie ohne Angabe weg", () => {
    const data = project({ zcoord: "a", reset: 600 }, { zcoord: "b", reset: 0 }, { zcoord: "c" });
    const maps = karten.normalize(data).maps;
    expect(maps.map((map) => map.reset)).toEqual([600, 0, undefined]);
    expect("reset" in maps[2]).toBe(false);
    expect(Object.keys(maps[0])).toEqual(["zcoord", "reset", "rooms", "transitions", "links"]);
  });

  it("meldet eine Zeit, die keine ganze Zahl ab 0 ist", () => {
    const a = { ...karten.emptyMap("a"), reset: -5 };
    expect(karten.problems(project(a))).toEqual(["a: Die Zeit bis zum Reset muss eine ganze Zahl ab 0 sein."]);
  });
});

describe("Reviere", () => {
  it("nennt die Reviere der Räume und der Bestände", () => {
    const a = karten.emptyMap("a");
    a.rooms.push(room(0, 0, { territory: "keller" }), room(1, 0, { territory: "gang" }), room(2, 0));
    const data = project(a);
    data.stocks = [{ territory: "leer", prototype: "RATTE", count: 1, delay: 0 }];
    expect(karten.territories(data)).toEqual(["gang", "keller", "leer"]);
  });

  it("meldet Gegnerarten, die es auf dem Server nicht gibt, wenn die Liste bekannt ist", () => {
    const a = karten.emptyMap("a");
    a.rooms.push(room(0, 0, { territory: "keller", fixed: [{ prototype: "DRACHE", delay: 0 }] }));
    const data = project(a);
    data.stocks = [{ territory: "keller", prototype: "RATTE", count: 1, delay: 0 }];
    expect(karten.problems(data, ["RATTE"])).toEqual([
      "a, Raum (0, 0), fester Gegner 1: Eine Gegnerart „DRACHE“ gibt es nicht.",
    ]);
    // ohne Liste wird das nicht geprüft
    expect(karten.problems(data)).toEqual([]);
  });
});

describe("resolveRoom", () => {
  const gasse = template("Gasse", {
    details: [
      { words: ["pflaster"], text: "Grau." },
      { words: ["mauer", "mauern"], text: "Hoch." },
    ],
  });

  it("übernimmt, was der Raum leer lässt", () => {
    const resolved = karten.resolveRoom(room(0, 0, { key: "", desc: " ", template: "Gasse" }), [gasse]);
    expect(resolved).toMatchObject({
      template: gasse,
      key: "Gasse",
      desc: "Eine Gasse mit Pflaster.",
      keyInherited: true,
      descInherited: true,
    });
    expect(resolved.inherited).toEqual(gasse.details);
    // Raummeldungen: die der Vorlage, solange der Raum keine eigenen hat
    const windig = { ...gasse, messages: ["Wind."] };
    const inherits = karten.resolveRoom(room(0, 0, { template: "Gasse", messages: ["", " "] }), [windig]);
    expect([inherits.messages, inherits.messagesInherited]).toEqual([["Wind."], true]);
    const own = karten.resolveRoom(room(0, 0, { template: "Gasse", messages: ["Regen."] }), [windig]);
    expect([own.messages, own.messagesInherited]).toEqual([["Regen."], false]);
  });

  it("eigene Felder und Wörter gehen vor", () => {
    const own = room(0, 0, {
      key: "Ecke",
      template: "Gasse",
      details: [{ words: ["mauer"], text: "Eingestürzt." }],
    });
    const resolved = karten.resolveRoom(own, [gasse]);
    expect([resolved.key, resolved.keyInherited, resolved.desc]).toEqual(["Ecke", false, "Text."]);
    // von „mauer, mauern“ bleibt nur „mauern“ geerbt
    expect(resolved.inherited).toEqual([
      { words: ["pflaster"], text: "Grau." },
      { words: ["mauern"], text: "Hoch." },
    ]);
  });

  it("ohne Vorlage oder mit einer, die es nicht gibt, gilt nur der Raum", () => {
    for (const entry of [room(0, 0), room(0, 0, { template: "Fehlt" })]) {
      const resolved = karten.resolveRoom(entry, [gasse]);
      expect([resolved.template, resolved.key, resolved.inherited]).toEqual([null, "Raum", []]);
    }
  });
});

describe("problems", () => {
  it("findet an der Datei des Spiels nichts", () => {
    expect(karten.problems(BAUMBAR)).toEqual([]);
  });

  it("meldet, was an Karten, Räumen und Übergängen nicht stimmt", () => {
    const a = karten.emptyMap("A b");
    a.rooms.push(room(0, 0, { key: "", desc: " " }), room(3, 3));
    a.transitions.push(
      { x: 1, y: 0, symbol: "T", target: null },
      { x: 2, y: 0, symbol: "T", target: { zcoord: "b", x: 5, y: 5 } },
    );
    const b = karten.emptyMap("b");
    b.rooms.push(room(0, 0));
    const c = karten.emptyMap("b");
    const found = karten.problems(project(a, b, c)).join("\n");
    for (const part of [
      "Der Name der Karte darf nur",
      "Der Name der Karte kommt doppelt vor",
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

  it("prüft Räume mit dem, was sie von der Vorlage übernehmen, und die Vorlagen selbst", () => {
    const a = karten.emptyMap("a");
    a.rooms.push(room(0, 0, { key: "", desc: "", template: "Gasse" }), room(1, 0, { template: "Fehlt" }));
    a.links.push({ gx: 1, gy: 0, symbol: "-" });
    const data = project(a);
    data.templates = [template("Gasse", { details: [{ words: ["Pflaster"], text: "" }] }), template(""), template("Doppelt"), template("Doppelt")];
    const found = karten.problems(data);
    expect(found).not.toContain("a, Raum (0, 0): Der Name fehlt.");
    expect(found).toEqual(
      expect.arrayContaining([
        "a, Raum (1, 0): Die Vorlage „Fehlt“ gibt es nicht.",
        "Eine Vorlage hat keinen Namen.",
        "Vorlage „Doppelt“: Der Name kommt doppelt vor.",
        "Vorlage „Gasse“, Einzelheiten: Der Text fehlt.",
        "Vorlage „Gasse“, Einzelheiten: „Pflaster“ muss kleingeschrieben sein.",
      ]),
    );
  });

  it("meldet einen fehlenden Rückweg", () => {
    const a = karten.emptyMap("a");
    a.rooms.push(room(0, 1));
    a.links.push({ gx: 0, gy: 1, symbol: "d" });
    a.transitions.push({ x: 0, y: 0, symbol: "T", target: { zcoord: "b", x: 0, y: 0 } });
    const b = karten.emptyMap("b");
    b.rooms.push(room(0, 0));
    expect(karten.problems(project(a, b))).toEqual([
      "a, Übergang T (0, 0): Von b führt kein Übergang zurück.",
    ]);
  });
});
