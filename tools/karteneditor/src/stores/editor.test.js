import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as api from "../lib/api.js";
import { toJson } from "../lib/karten.js";
import { HISTORY_LIMIT, POLL_INTERVAL, RELOAD_TIMEOUT, TYPING_PAUSE, useEditorStore } from "./editor.js";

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

  it("setzt die Zeit bis zum Reset und nimmt sie wieder weg", () => {
    store.setReset(600);
    expect(store.map.reset).toBe(600);
    store.setReset(null);
    expect("reset" in store.map).toBe(false);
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

const LIST = [{ name: "baumbar", maps: ["keller"], module: "world.nereid.baumbar" }];

describe("Karten auf dem Server", () => {
  const FILE = {
    format: "murias-karten",
    version: 1,
    maps: [{ zcoord: "keller", rooms: [{ x: 0, y: 0, key: "Raum", desc: "x", details: [] }], transitions: [], links: [] }],
  };

  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(api, "listFiles").mockResolvedValue({ files: LIST, developer: false, instance: "1" });
  });

  it("merkt sich, was gespeichert ist", async () => {
    store.markSaved();
    expect(store.dirty).toBe(false);
    click("room", 0, 0);
    expect(store.dirty).toBe(true);
    const write = vi.spyOn(api, "writeFile").mockResolvedValue({ version: '"v1"' });
    expect(await store.saveToServer("neu")).toBe("saved");
    // eine neue Datei: keine Fassung, die sie haben müsste
    expect(write).toHaveBeenCalledWith("neu", toJson(store.project), "");
    expect(store.dirty).toBe(false);
    expect([store.serverName, store.filename, store.serverVersion]).toEqual(["neu", "neu.json", '"v1"']);
    expect(store.status).toBe("Auf dem Server gespeichert: neu.json");
    expect(store.files).toEqual(LIST);
    // ohne Namen speichert es wieder dorthin, mit der Fassung von eben
    store.selectedRoom.key = "Anders";
    expect(store.dirty).toBe(true);
    write.mockResolvedValue({ version: '"v2"' });
    await store.saveToServer();
    expect(write).toHaveBeenLastCalledWith("neu", toJson(store.project), '"v1"');
    expect(store.serverVersion).toBe('"v2"');
  });

  it("speichert nicht unter einem unpassenden Namen und meldet die Absage des Servers", async () => {
    const write = vi.spyOn(api, "writeFile").mockRejectedValue(new Error("Das Ziel fehlt."));
    expect(await store.saveToServer("Neu!")).toBe("failed");
    expect(write).not.toHaveBeenCalled();
    click("room", 0, 0);
    expect(await store.saveToServer("neu")).toBe("failed");
    expect(store.status).toBe("Nicht gespeichert: Das Ziel fehlt.");
    expect(store.dirty).toBe(true);
    expect(store.serverName).toBe("");
  });

  it("lädt eine Datei vom Server", async () => {
    vi.spyOn(api, "readFile").mockResolvedValue({ data: FILE, version: '"v1"' });
    click("room", 4, 4);
    expect(await store.loadFromServer("baumbar")).toBe(true);
    expect(store.map.zcoord).toBe("keller");
    expect([store.serverName, store.filename, store.dirty]).toEqual(["baumbar", "baumbar.json", false]);
    expect(store.serverVersion).toBe('"v1"');
    expect(store.status).toBe("„baumbar“ vom Server geladen.");
  });

  it("überschreibt nicht, was sich auf dem Server seit dem Laden geändert hat", async () => {
    vi.spyOn(api, "readFile").mockResolvedValue({ data: FILE, version: '"v1"' });
    await store.loadFromServer("baumbar");
    store.map.rooms[0].key = "Anders";
    const changed = Object.assign(new Error("Die Datei hat sich auf dem Server geändert."), { status: api.CHANGED });
    const write = vi.spyOn(api, "writeFile").mockRejectedValue(changed);
    expect(await store.saveToServer()).toBe("changed");
    expect(write).toHaveBeenCalledWith("baumbar", toJson(store.project), '"v1"');
    expect(store.dirty).toBe(true);
    expect(store.serverVersion).toBe('"v1"');
    // wer es will, überschreibt: ohne Fassung
    write.mockResolvedValue({ version: '"v3"' });
    expect(await store.saveToServer("baumbar", { overwrite: true })).toBe("saved");
    expect(write).toHaveBeenLastCalledWith("baumbar", toJson(store.project), "");
    expect([store.dirty, store.serverVersion]).toEqual([false, '"v3"']);
  });

  it("behält den Stand, wenn das Laden scheitert", async () => {
    vi.spyOn(api, "readFile").mockRejectedValue(new Error("Der Server ist nicht erreichbar."));
    click("room", 4, 4);
    expect(await store.loadFromServer("baumbar")).toBe(false);
    expect(store.map.rooms).toHaveLength(1);
    expect(store.status).toBe("Nicht geladen: Der Server ist nicht erreichbar.");
    api.readFile.mockResolvedValue({ data: { format: "anders" }, version: '"v1"' });
    expect(await store.loadFromServer("baumbar")).toBe(false);
    expect([store.serverName, store.serverVersion]).toEqual(["", ""]);
  });

  it("beginnt mit der zuletzt offenen Datei, frisch vom Server", async () => {
    const read = vi.spyOn(api, "readFile").mockResolvedValue({ data: FILE, version: '"v1"' });
    await store.start("baumbar");
    expect(read).toHaveBeenCalledWith("baumbar");
    expect([store.map.zcoord, store.serverName, store.dirty, store.canUndo]).toEqual(["keller", "baumbar", false, false]);
    expect(store.files).toEqual(LIST);
  });

  it("beginnt leer, ohne Datei oder wenn sie sich nicht laden lässt", async () => {
    await store.start("");
    expect([store.map.rooms, store.serverName, store.dirty]).toEqual([[], "", false]);
    vi.spyOn(api, "readFile").mockRejectedValue(new Error("Eine Kartendatei „weg“ gibt es nicht."));
    await store.start("weg");
    expect([store.map.rooms, store.serverName, store.dirty]).toEqual([[], "", false]);
    expect(store.status).toBe("Nicht geladen: Eine Kartendatei „weg“ gibt es nicht.");
  });

  it("kommt ohne Server aus", async () => {
    api.listFiles.mockRejectedValue(new Error("Der Server ist nicht erreichbar."));
    await store.refreshFiles();
    expect([store.files, store.mayPublish]).toEqual([[], false]);
    expect(store.status).toContain("nicht zu erreichen");
  });

  it("eine eingelesene Datei gehört noch nicht zum Server", () => {
    store.serverName = "baumbar";
    store.serverVersion = '"v1"';
    expect(store.load(toJson(FILE), "eigene.json")).toBe(true);
    expect([store.serverName, store.serverVersion, store.dirty]).toEqual(["", "", false]);
    store.serverName = "baumbar";
    store.serverVersion = '"v1"';
    store.reset();
    expect([store.serverName, store.serverVersion, store.dirty]).toEqual(["", "", false]);
  });
});

describe("Rückgängig und Wiederholen", () => {
  /** Tut etwas und lässt den Verlauf es bemerken, wie es im Editor von selbst geschieht. */
  function change(action) {
    action();
    store.record();
  }

  function rooms() {
    return store.map.rooms.map((room) => [room.x, room.y]);
  }

  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(0);
    store.record();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("nimmt Schritte auf der Karte einzeln zurück und stellt sie wieder her", () => {
    expect([store.canUndo, store.canRedo]).toEqual([false, false]);
    change(() => click("room", 0, 0));
    change(() => click("room", 2, 0));
    change(() => click("auto", 1, 0));
    expect(store.canUndo).toBe(true);
    store.undo();
    expect(store.map.links).toEqual([]);
    expect(rooms()).toEqual([[0, 0], [1, 0]]);
    store.undo();
    expect(rooms()).toEqual([[0, 0]]);
    expect([store.canUndo, store.canRedo]).toEqual([true, true]);
    store.redo();
    store.redo();
    expect(store.map.links).toEqual([{ gx: 1, gy: 0, symbol: "-" }]);
    expect(store.canRedo).toBe(false);
    store.redo();
    expect(rooms()).toEqual([[0, 0], [1, 0]]);
    expect(store.status).toBe("Es gibt nichts wiederherzustellen.");
  });

  it("hat am Anfang nichts zurückzunehmen", () => {
    store.undo();
    expect(store.status).toBe("Es gibt nichts zurückzunehmen.");
    expect(rooms()).toEqual([]);
  });

  it("verwirft das Wiederherstellbare, sobald etwas Neues geschieht", () => {
    change(() => click("room", 0, 0));
    change(() => click("room", 2, 0));
    store.undo();
    change(() => click("room", 4, 4));
    expect(store.canRedo).toBe(false);
    expect(rooms()).toEqual([[0, 0], [2, 2]]);
    store.undo();
    expect(rooms()).toEqual([[0, 0]]);
  });

  it("fasst eine Tippfolge zu einem Schritt zusammen", () => {
    change(() => click("room", 0, 0));
    const type = (text) => change(() => (store.selectedRoom.key = text));
    type("K");
    vi.advanceTimersByTime(200);
    type("Ke");
    vi.advanceTimersByTime(200);
    type("Keller");
    // eine Pause beendet die Folge
    vi.advanceTimersByTime(TYPING_PAUSE + 1);
    type("Keller unten");
    store.undo();
    expect(store.map.rooms[0].key).toBe("Keller");
    store.undo();
    expect(store.map.rooms[0].key).toBe("");
    store.undo();
    expect(rooms()).toEqual([]);
  });

  it("trennt einen Klick von der Tippfolge davor", () => {
    change(() => click("room", 0, 0));
    change(() => (store.selectedRoom.key = "Keller"));
    change(() => click("room", 2, 0));
    store.undo();
    expect(store.map.rooms).toHaveLength(1);
    expect(store.map.rooms[0].key).toBe("Keller");
  });

  it("bemerkt nichts, wenn sich nichts geändert hat", () => {
    change(() => click("room", 0, 0));
    change(() => click("select", 6, 6));
    change(() => (store.tool = "erase"));
    store.undo();
    expect(rooms()).toEqual([]);
    expect(store.canUndo).toBe(false);
  });

  it("hält Auswahl und gezeigte Karte gültig", () => {
    change(() => click("room", 0, 0));
    change(() => store.show(store.addMap()));
    change(() => click("room", 2, 2));
    expect(store.selectedRoom).not.toBeNull();
    store.undo();
    expect(store.selectedRoom).toBeNull();
    store.undo();
    expect(store.project.maps).toHaveLength(1);
    expect(store.current).toBe(0);
  });

  it("gilt auch als ungespeicherte Änderung, in beide Richtungen", () => {
    store.markSaved();
    change(() => click("room", 0, 0));
    expect(store.dirty).toBe(true);
    store.undo();
    expect(store.dirty).toBe(false);
    store.redo();
    expect(store.dirty).toBe(true);
  });

  it("beginnt neu, wenn eine Datei geladen oder alles verworfen wird", () => {
    change(() => click("room", 0, 0));
    const text = toJson(store.project);
    change(() => click("room", 2, 0));
    change(() => store.load(text, "x.json"));
    expect([store.canUndo, store.canRedo]).toEqual([false, false]);
    change(() => click("room", 4, 0));
    change(() => store.reset());
    expect(store.canUndo).toBe(false);
    store.undo();
    expect(rooms()).toEqual([]);
  });

  it("merkt sich nur eine begrenzte Zahl von Schritten", () => {
    for (let step = 0; step < HISTORY_LIMIT + 5; step++) {
      change(() => store.renameMap(`karte_${step}`));
      vi.advanceTimersByTime(TYPING_PAUSE + 1);
    }
    let undone = 0;
    while (store.canUndo) {
      store.undo();
      undone++;
    }
    expect(undone).toBe(HISTORY_LIMIT);
    expect(store.map.zcoord).toBe("karte_4");
  });
});

describe("Ins Spiel bringen", () => {
  const FILE = {
    format: "murias-karten",
    version: 1,
    maps: [{ zcoord: "keller", rooms: [{ x: 0, y: 0, key: "Raum", desc: "x", details: [] }], transitions: [], links: [] }],
  };

  beforeEach(async () => {
    vi.restoreAllMocks();
    vi.useFakeTimers();
    vi.spyOn(api, "listFiles").mockResolvedValue({ files: LIST, developer: true, instance: "alt" });
    vi.spyOn(api, "readFile").mockResolvedValue({ data: FILE, version: '"v1"' });
    await store.start("baumbar");
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("weiß, ob die Datei ins Spiel kann und ob das Konto es darf", async () => {
    expect([store.mayPublish, store.publishable, store.serverInstance]).toEqual([true, true, "alt"]);
    api.listFiles.mockResolvedValue({ files: [{ ...LIST[0], module: null }], developer: false, instance: "alt" });
    await store.refreshFiles();
    expect([store.mayPublish, store.publishable]).toEqual([false, false]);
    store.reset();
    expect(store.publishable).toBe(false);
  });

  it("bringt die Datei ins Spiel und wartet, bis der Server neu geladen hat", async () => {
    const publish = vi
      .spyOn(api, "bringIntoGame")
      .mockResolvedValue({ done: "baumbar", output: "$ evennia xyzgrid add …", instance: "alt" });
    const fresh = vi.spyOn(store, "refreshPrototypes").mockResolvedValue();
    const running = store.bringIntoGame();
    await vi.advanceTimersByTimeAsync(0);
    expect(publish).toHaveBeenCalledWith("baumbar");
    expect(store.publishing).toBe(true);
    expect(store.status).toContain("lädt neu");
    // eine Weile antwortet noch der alte Server, dann keiner, dann der neue
    await vi.advanceTimersByTimeAsync(POLL_INTERVAL);
    api.listFiles.mockRejectedValue(new Error("Der Server ist nicht erreichbar."));
    await vi.advanceTimersByTimeAsync(POLL_INTERVAL);
    expect(store.publishing).toBe(true);
    api.listFiles.mockResolvedValue({ files: LIST, developer: true, instance: "neu" });
    await vi.advanceTimersByTimeAsync(POLL_INTERVAL);
    expect(await running).toBe("done");
    expect([store.publishing, store.serverInstance]).toEqual([false, "neu"]);
    expect(store.status).toBe("„baumbar“ ist im Spiel.");
    expect(store.output).toBe("$ evennia xyzgrid add …");
    // der neu geladene Server kennt vielleicht andere Gegner, Dinge und Raumklassen
    expect(fresh).toHaveBeenCalledTimes(1);
  });

  it("meldet, wenn ein Befehl scheitert, mit seiner Ausgabe", async () => {
    const failed = Object.assign(new Error("evennia xyzgrid spawn ist gescheitert."), { status: 500, output: "Traceback" });
    vi.spyOn(api, "bringIntoGame").mockRejectedValue(failed);
    expect(await store.bringIntoGame()).toBe("failed");
    expect(store.status).toBe("Nicht ins Spiel gebracht: evennia xyzgrid spawn ist gescheitert.");
    expect([store.output, store.publishing]).toEqual(["Traceback", false]);
  });

  it("gibt das Warten irgendwann auf", async () => {
    vi.spyOn(api, "bringIntoGame").mockResolvedValue({ done: "baumbar", output: "", instance: "alt" });
    const running = store.bringIntoGame();
    await vi.advanceTimersByTimeAsync(RELOAD_TIMEOUT + POLL_INTERVAL);
    expect(await running).toBe("failed");
    expect(store.status).toContain("evennia status");
    expect(store.publishing).toBe(false);
  });

  it("nur eine Datei, die auf dem Server liegt", async () => {
    const publish = vi.spyOn(api, "bringIntoGame");
    store.reset();
    expect(await store.bringIntoGame()).toBe("failed");
    expect(publish).not.toHaveBeenCalled();
    expect(store.status).toContain("Erst");
  });
});

describe("Vorlagen", () => {
  /** Ein Raum auf der gezeigten Karte, gesetzt mit dem Werkzeug Raum. */
  function roomAt(x, y) {
    click("room", 2 * x, 2 * y);
    return store.map.rooms.find((room) => room.x === x && room.y === y);
  }

  it("legt eine Vorlage an, nur mit einem freien Namen", () => {
    expect(store.addTemplate("Gasse")).toBe(true);
    expect(store.project.templates).toEqual([{ name: "Gasse", key: "", desc: "", details: [] }]);
    expect(store.selectedTemplate).toBe(store.project.templates[0]);
    expect(store.templateNameError("Gasse")).toContain("gibt es schon");
    expect(store.templateNameError("  ")).toContain("braucht einen Namen");
    expect(store.templateNameError("Gasse", "Gasse")).toBe("");
    expect(store.addTemplate("Gasse")).toBe(false);
    expect(store.project.templates).toHaveLength(1);
  });

  it("macht aus einem Raum eine Vorlage; der Raum übernimmt dann alles von ihr", () => {
    const room = roomAt(0, 0);
    Object.assign(room, { key: "Gasse", desc: "Eng.", details: [{ words: ["mauer"], text: "Hoch." }] });
    expect(store.templateFromRoom(room, "Gasse")).toBe(true);
    expect(store.project.templates[0]).toEqual({
      name: "Gasse",
      key: "Gasse",
      desc: "Eng.",
      details: [{ words: ["mauer"], text: "Hoch." }],
    });
    expect(room).toMatchObject({ key: "", desc: "", details: [], template: "Gasse" });
    // die Vorlage ist eine Kopie, kein Verweis auf die Einzelheiten des Raums
    room.details.push({ words: ["tür"], text: "Zu." });
    expect(store.project.templates[0].details).toHaveLength(1);
    // die Auswahl bleibt beim Raum
    expect(store.selectedRoom).toBe(room);
  });

  it("überträgt eine Vorlage mit dem Werkzeug auf Räume, wie „Format übertragen“", () => {
    const first = roomAt(0, 0);
    const second = roomAt(1, 0);
    click("transition", 4, 0);
    store.addTemplate("Gasse");
    // ohne gewählte Vorlage geschieht nichts
    store.brush = "";
    click("template", 0, 0);
    expect(first).not.toHaveProperty("template");
    expect(store.status).toContain("Erst eine Vorlage wählen");
    store.brush = "Gasse";
    click("template", 0, 0);
    click("template", 2, 0);
    expect([first.template, second.template]).toEqual(["Gasse", "Gasse"]);
    expect(store.templateUse).toEqual({ Gasse: 2 });
    click("template", 4, 0);
    expect(store.status).toContain("Nur Räume");
    // von Hand entfernen
    store.assignTemplate(second, null);
    expect(second).not.toHaveProperty("template");
    expect(store.templateUse).toEqual({ Gasse: 1 });
  });

  it("benennt um und zieht Räume, Auswahl und Werkzeug nach", () => {
    const room = roomAt(0, 0);
    store.addTemplate("Gasse");
    store.addTemplate("Höhle");
    store.assignTemplate(room, "Gasse");
    store.brush = "Gasse";
    store.selectTemplate("Gasse");
    expect(store.renameTemplate("Gasse", "Höhle")).toBe(false);
    expect(store.status).toContain("gibt es schon");
    expect(store.renameTemplate("Gasse", " Straße ")).toBe(true);
    expect([room.template, store.brush, store.selectedTemplate.name]).toEqual(["Straße", "Straße", "Straße"]);
  });

  it("löscht eine Vorlage; ihre Räume behalten, was sie selbst haben", () => {
    const room = roomAt(0, 0);
    room.key = "Eigener Name";
    store.addTemplate("Gasse");
    store.assignTemplate(room, "Gasse");
    store.brush = "Gasse";
    store.deleteTemplate("Gasse");
    expect(store.project.templates).toEqual([]);
    expect(room).not.toHaveProperty("template");
    expect(room.key).toBe("Eigener Name");
    expect([store.brush, store.selectedTemplate]).toEqual(["", null]);
  });

  it("hält die Auswahl einer Vorlage beim Wechsel der Karte", () => {
    store.addMap();
    store.addTemplate("Gasse");
    store.show(1);
    expect(store.selectedTemplate.name).toBe("Gasse");
  });
});

describe("Einzelheiten aus der Vorlage anpassen", () => {
  it("legt eine Einzelheit mit Wörtern und Text an", () => {
    click("room", 0, 0);
    const room = store.selectedRoom;
    expect(store.addDetail(room, "mauer, mauern", "Hoch.")).toBe(0);
    expect(room.details).toEqual([{ words: ["mauer", "mauern"], text: "Hoch." }]);
  });

  it("überträgt keine Vorlage, die es nicht mehr gibt", () => {
    click("room", 0, 0);
    store.brush = "Weg";
    click("template", 0, 0);
    expect(store.selectedRoom).not.toHaveProperty("template");
  });
});

describe("Vorlagen und Rückgängig", () => {
  it("vergisst eine Vorlage im Werkzeug, die es nach Rückgängig nicht mehr gibt", () => {
    store.record();
    store.addTemplate("Alt");
    store.record();
    store.renameTemplate("Alt", "Neu");
    store.record();
    expect(store.brush).toBe("");
    store.brush = "Neu";
    store.undo();
    expect(store.project.templates[0].name).toBe("Alt");
    expect(store.brush).toBe("");
  });

  it("vergisst die Vorlage im Werkzeug beim Laden und bei „Neu“", () => {
    store.addTemplate("Alt");
    store.brush = "Alt";
    store.load(toJson(store.project), "x.json");
    expect(store.brush).toBe("");
    store.brush = "Alt";
    store.reset();
    expect(store.brush).toBe("");
  });
});

describe("Übertragen mit dem Werkzeug", () => {
  it("leert die eigenen Texte des Raums; er übernimmt alles von der Vorlage", () => {
    click("room", 0, 0);
    const room = store.selectedRoom;
    Object.assign(room, { key: "Raum 1", desc: "Text.", details: [{ words: ["wort"], text: "Text." }] });
    store.addTemplate("Gasse");
    store.brush = "Gasse";
    click("template", 0, 0);
    expect(room).toEqual({ x: 0, y: 0, key: "", desc: "", details: [], template: "Gasse" });
  });

  it("die Auswahl im Raum lässt die eigenen Texte stehen", () => {
    click("room", 0, 0);
    const room = store.selectedRoom;
    room.key = "Ausnahme";
    store.addTemplate("Gasse");
    store.assignTemplate(room, "Gasse");
    expect([room.key, room.template]).toEqual(["Ausnahme", "Gasse"]);
  });
});

describe("Vorlage zum Übertragen wählen", () => {
  it("wählt Vorlage und Werkzeug und sagt, was geschieht", () => {
    store.paint("Gasse");
    expect([store.brush, store.tool]).toEqual(["Gasse", "template"]);
    expect(store.status).toContain("geleert");
  });
});

describe("Reviere", () => {
  function roomAt(x, y) {
    click("room", 2 * x, 2 * y);
    return store.map.rooms.find((room) => room.x === x && room.y === y);
  }

  it("malt mit dem Werkzeug ein Revier auf Räume und nimmt es wieder weg", () => {
    const first = roomAt(0, 0);
    const second = roomAt(1, 0);
    click("transition", 4, 0);
    store.paintTerritory("keller");
    expect([store.tool, store.territoryBrush]).toEqual(["territory", "keller"]);
    click("territory", 0, 0);
    click("territory", 2, 0);
    expect([first.territory, second.territory]).toEqual(["keller", "keller"]);
    expect(store.territoryUse).toEqual({ keller: 2 });
    expect([...store.territoryColors.keys()]).toEqual(["keller"]);
    click("territory", 4, 0);
    expect(store.status).toContain("Nur Räume");
    // ohne Revier im Werkzeug wird es weggenommen
    store.paintTerritory("");
    click("territory", 2, 0);
    expect(second).not.toHaveProperty("territory");
    // die eigenen Texte bleiben dabei unberührt
    expect(first.key).toBe("");
  });

  it("prüft neue Namen und benennt mit Bestand und Werkzeug um", () => {
    const room = roomAt(0, 0);
    store.setTerritory(room, "keller");
    store.addStock("keller");
    store.paintTerritory("keller");
    expect(store.territoryNameError("Keller!")).toContain("Kleinbuchstaben");
    expect(store.territoryNameError("keller")).toContain("gibt es schon");
    expect(store.territoryNameError("gang")).toBe("");
    expect(store.renameTerritory("keller", "gang")).toBe(true);
    expect([room.territory, store.project.stocks[0].territory, store.territoryBrush]).toEqual(["gang", "gang", "gang"]);
  });

  it("legt Bestände und feste Gegner an und entfernt sie", () => {
    const room = roomAt(0, 0);
    expect(store.addStock("keller")).toBe(0);
    expect(store.project.stocks).toEqual([{ territory: "keller", prototype: "", count: 1, delay: 300 }]);
    store.removeStock(0);
    expect(store.project.stocks).toEqual([]);
    expect(store.addFixed(room)).toBe(0);
    expect(room.fixed).toEqual([{ prototype: "", delay: 600 }]);
    store.removeFixed(room, 0);
    expect(room).not.toHaveProperty("fixed");
    store.setBehavior(room, "a.b.Raum");
    expect(room.typeclass).toBe("a.b.Raum");
    store.setBehavior(room, null);
    expect(room).not.toHaveProperty("typeclass");
    expect(store.addItem(room)).toBe(0);
    expect(room.items).toEqual([{ prototype: "" }]);
    store.removeItem(room, 0);
    expect(room).not.toHaveProperty("items");
  });

  it("holt Gegnerarten und Dinge vom Server und prüft damit", async () => {
    vi.spyOn(api, "listPrototypes").mockResolvedValue({
      prototypes: [{ key: "RATTE", name: "Ratte" }],
      items: [{ key: "DOLCH", name: "Dolch" }],
      rooms: [{ key: "a.b.Raum", name: "Raum", doc: "" }],
      roomErrors: ["a.c lässt sich nicht laden"],
    });
    await store.refreshPrototypes();
    expect(store.prototypes).toEqual([{ key: "RATTE", name: "Ratte" }]);
    expect(store.items).toEqual([{ key: "DOLCH", name: "Dolch" }]);
    expect(store.roomClasses).toEqual([{ key: "a.b.Raum", name: "Raum", doc: "" }]);
    expect(store.roomErrors).toEqual(["a.c lässt sich nicht laden"]);
    store.addStock("keller");
    store.project.stocks[0].prototype = "DRACHE";
    const room = roomAt(0, 0);
    store.addItem(room);
    room.items[0].prototype = "ZAUBERSTAB";
    expect(store.problems.join()).toContain("„DRACHE“ gibt es nicht");
    expect(store.problems.join()).toContain("Ein Ding „ZAUBERSTAB“ gibt es nicht");
    api.listPrototypes.mockRejectedValue(new Error("Der Server ist nicht erreichbar."));
    await store.refreshPrototypes();
    // ohne Liste wird nicht geprüft
    expect(store.prototypes).toEqual([]);
    expect(store.items).toEqual([]);
    expect(store.roomClasses).toEqual([]);
    expect(store.problems.join()).not.toContain("gibt es nicht");
  });
});

describe("Hinweise je Karte", () => {
  it("zeigt die Hinweise der gezeigten Karte und der ganzen Datei, auf Wunsch alle", () => {
    click("room", 0, 0);
    store.show(store.addMap());
    click("room", 0, 0);
    store.addTemplate("Gang");
    store.project.templates[0].name = "";
    const texts = () => store.shownProblems.map((entry) => entry.text);
    expect(store.problemScope).toBe("map");
    expect(texts().every((text) => !text.startsWith("karte,"))).toBe(true);
    expect(texts()).toContain("Eine Vorlage hat keinen Namen.");
    expect(texts().some((text) => text.startsWith(`${store.map.zcoord},`))).toBe(true);
    store.problemScope = "all";
    expect(texts()).toEqual(store.problems);
  });
});

describe("Revier löschen", () => {
  it("nimmt es allen Räumen auf allen Karten und streicht seine Bestände", () => {
    click("room", 0, 0);
    const first = store.selectedRoom;
    store.addMap();
    store.show(1);
    click("room", 0, 0);
    const second = store.selectedRoom;
    store.setTerritory(first, "keller");
    store.setTerritory(second, "keller");
    store.addStock("keller");
    store.addStock("gang");
    store.paintTerritory("keller");
    expect(store.territoryStocks("keller")).toBe(1);
    store.deleteTerritory("keller");
    expect(first).not.toHaveProperty("territory");
    expect(second).not.toHaveProperty("territory");
    expect(store.project.stocks.map((stock) => stock.territory)).toEqual(["gang"]);
    expect(store.territories).toEqual(["gang"]);
    expect(store.territoryBrush).toBe("");
  });
});

describe("Wege mit Zusatz", () => {
  it("wählt einen Weg aus und gibt ihm einen Zusatz mit seinen Angaben", () => {
    click("room", 0, 0);
    click("room", 2, 0);
    click("-", 1, 0);
    click("select", 1, 0);
    const link = store.selectedLink;
    expect(link).toEqual({ gx: 1, gy: 0, symbol: "-" });
    store.setFeature(link, "door");
    expect(link.feature).toBe("door");
    // Vorgaben stehen nicht in der Datei
    store.setLinkFlag(link, "closed", false);
    store.setLinkFlag(link, "locked", true);
    expect([link.closed, link.locked]).toEqual([false, true]);
    store.setLinkFlag(link, "closed", true);
    store.setLinkFlag(link, "locked", false);
    expect(link).not.toHaveProperty("closed");
    expect(link).not.toHaveProperty("locked");
    link.noun = "Luke";
    // ein anderer Zusatz nimmt alle Angaben des alten mit
    store.setFeature(link, "passage");
    expect(link).toEqual({ gx: 1, gy: 0, symbol: "-", feature: "passage", commands: [] });
    store.setCommands(link, "zwänge durch spalt\n\n  Zwänge mich durch den Spalt ");
    expect(link.commands).toEqual(["zwänge durch spalt", "Zwänge mich durch den Spalt"]);
    store.setLinkFlag(link, "mobs", true);
    expect(link.mobs).toBe(true);
    store.setFeature(link, null);
    expect(link).toEqual({ gx: 1, gy: 0, symbol: "-" });
    click("select", 5, 5);
    expect(store.selectedLink).toBe(null);
  });
});
