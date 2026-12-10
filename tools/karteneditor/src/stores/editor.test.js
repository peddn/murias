import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";

import { toJson } from "../lib/karten.js";
import { useEditorStore } from "./editor.js";

let store;

function click(tool, gx, gy) {
  store.tool = tool;
  store.clickCell(gx, gy);
}

beforeEach(() => {
  setActivePinia(createPinia());
  store = useEditorStore();
});

describe("Zeichnen", () => {
  it("setzt Räume, Wege und Übergänge und wählt aus", () => {
    click("room", 0, 2);
    click("room", 2, 2);
    expect(store.selected).toEqual({ kind: "room", x: 1, y: 1 });
    click("auto", 1, 2);
    click("d", 0, 1);
    click("transition", 0, 0);
    expect(store.selectedTransition.symbol).toBe("T");
    expect(store.map.rooms.map((room) => [room.x, room.y])).toEqual([[0, 1], [1, 1]]);
    expect(store.map.links).toEqual([
      { gx: 1, gy: 2, symbol: "-" },
      { gx: 0, gy: 1, symbol: "d" },
    ]);
    // ein zweiter Übergang bekommt das nächste freie Zeichen
    click("transition", 4, 0);
    expect(store.selectedTransition.symbol).toBe("L");
    // ein vorhandener Raum wird mit jedem Werkzeug ausgewählt
    click("auto", 0, 2);
    expect(store.selectedRoom).toBe(store.map.rooms[0]);
    click("select", 6, 6);
    expect(store.selected).toBeNull();
  });

  it("wählt das Zeichen eines Wegs nach der Lage und wechselt schräge durch", () => {
    click("auto", 1, 0);
    click("auto", 0, 1);
    expect(store.cells.get("1,0")).toBe("-");
    expect(store.cells.get("0,1")).toBe("|");
    for (const expected of ["/", "\\", "x", undefined]) {
      click("auto", 1, 1);
      expect(store.cells.get("1,1")).toBe(expected);
    }
    // dasselbe Zeichen noch einmal entfernt den Weg, ein anderes ersetzt ihn
    click("u", 1, 0);
    expect(store.cells.get("1,0")).toBe("u");
    click("u", 1, 0);
    expect(store.cells.has("1,0")).toBe(false);
  });

  it("weist ab, was nicht geht, und sagt warum", () => {
    click("room", 1, 0);
    expect(store.status).toBe("Räume und Übergänge stehen nur auf den gepunkteten Feldern.");
    click("-", 2, 0);
    click("room", 2, 0);
    expect(store.status).toBe("Hier läuft ein Weg durch. Erst den Weg löschen.");
    click("auto", 4, 4);
    expect(store.status).toContain("das Zeichen selbst wählen");
    expect(store.map.rooms).toEqual([]);
  });

  it("löscht, was auf dem Feld steht", () => {
    click("room", 0, 0);
    click("-", 1, 0);
    click("erase", 0, 0);
    click("erase", 1, 0);
    expect(store.map.rooms).toEqual([]);
    expect(store.map.links).toEqual([]);
    expect(store.selected).toBeNull();
  });
});

describe("Karten", () => {
  beforeEach(() => {
    // Karte 0 mit einem Raum, Karte 1 mit einem Übergang dorthin
    click("room", 0, 0);
    store.renameMap("oben");
    store.show(store.addMap());
    store.renameMap("unten");
    click("transition", 0, 0);
    store.setTarget(store.selectedTransition, { map: 0, x: 0, y: 0 });
  });

  it("zieht beim Umbenennen und Verschieben die Ziele der Übergänge nach", () => {
    expect(store.selectedTransition.target).toEqual({ zcoord: "oben", x: 0, y: 0 });
    const transition = store.selectedTransition;
    store.show(0);
    expect(store.selected).toBeNull();
    store.renameMap(" ganz_oben ");
    store.shift(1, 2);
    expect(transition.target).toEqual({ zcoord: "ganz_oben", x: 1, y: 2 });
    expect(store.map.rooms[0]).toMatchObject({ x: 1, y: 2 });
    store.setTarget(transition, null);
    expect(transition.target).toBeNull();
  });

  it("verschiebt nicht über den Rand und nimmt die Auswahl mit", () => {
    store.show(0);
    click("select", 0, 0);
    store.shift(-1, 0);
    expect(store.status).toBe("Dafür ist am Rand kein Platz.");
    store.shift(0, 1);
    expect(store.selectedRoom).toBe(store.map.rooms[0]);
  });

  it("löscht eine Karte, aber nie die letzte", () => {
    store.show(0);
    expect(store.deleteMap(1)).toBe(true);
    expect(store.project.maps.map((map) => map.zcoord)).toEqual(["oben"]);
    expect(store.current).toBe(0);
    expect(store.deleteMap()).toBe(false);
    expect(store.status).toBe("Die letzte Karte bleibt.");
  });

  it("zeigt nur Karten, die es gibt", () => {
    store.show(7);
    expect(store.current).toBe(1);
    store.show("abc");
    expect(store.current).toBe(0);
  });
});

describe("Einzelheiten", () => {
  it("nimmt Wörter kleingeschrieben und jedes im Raum nur einmal", () => {
    click("room", 0, 0);
    const room = store.selectedRoom;
    const first = store.addDetail(room, "Fass, Fässer ,");
    expect(room.details[first].words).toEqual(["fass", "fässer"]);
    const second = store.addDetail(room);
    store.addWords(room, room.details[second], "regal, FASS");
    expect(room.details[second].words).toEqual(["regal"]);
    expect(store.status).toBe("Schon vergeben in diesem Raum: „fass“.");
    store.removeWord(room.details[first], "fass");
    expect(room.details[first].words).toEqual(["fässer"]);
    store.removeDetail(room, first);
    expect(room.details).toHaveLength(1);
  });
});

describe("Laden", () => {
  it("lehnt Unpassendes ab und behält den Stand", () => {
    click("room", 0, 0);
    expect(store.load('{"format": "anders"}', "x.json")).toBe(false);
    expect(store.status).toContain("Nicht geladen");
    expect(store.load("kein json", "x.json")).toBe(false);
    expect(store.map.rooms).toHaveLength(1);
  });

  it("lädt, was es selbst geschrieben hat", () => {
    click("room", 2, 2);
    store.selectedRoom.key = "Raum";
    const text = toJson(store.project);
    store.reset();
    expect(store.map.rooms).toEqual([]);
    expect(store.load(text, "welt.json")).toBe(true);
    expect(store.filename).toBe("welt.json");
    expect(store.map.rooms[0].key).toBe("Raum");
    expect(toJson(store.project)).toBe(text);
  });
});
