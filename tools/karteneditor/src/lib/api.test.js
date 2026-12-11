import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as api from "./api.js";

// im Spiel /karteneditor/api/karten/; die Vorsilbe kommt aus der Einstellung von Vite
const BASE = import.meta.env.BASE_URL + "api/karten/";

function answer(status, data, etag = null) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: new Headers(etag ? { ETag: etag } : {}),
    json: data === undefined ? () => Promise.reject(new Error("kein JSON")) : () => Promise.resolve(data),
  };
}

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn());
  document.cookie = "csrftoken=abc123";
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("Karten auf dem Server", () => {
  it("liest die Liste der Dateien", async () => {
    const list = { files: [{ name: "baumbar", maps: ["baumbar"], module: "world.nereid.baumbar" }], developer: true, instance: "1" };
    fetch.mockResolvedValue(answer(200, list));
    expect(await api.listFiles()).toEqual(list);
    expect(fetch).toHaveBeenCalledWith(BASE, { credentials: "same-origin" });
  });

  it("liest die Gegnerarten und die Dinge", async () => {
    const data = {
      prototypes: [{ key: "RATTE", name: "Ratte" }],
      items: [{ key: "DOLCH", name: "Dolch" }],
      rooms: [{ key: "a.b.Raum", name: "Raum", doc: "" }],
      room_errors: ["a.c lässt sich nicht laden"],
    };
    fetch.mockResolvedValue(answer(200, data));
    expect(await api.listPrototypes()).toEqual({
      prototypes: data.prototypes,
      items: data.items,
      rooms: data.rooms,
      roomErrors: data.room_errors,
    });
    expect(fetch.mock.calls[0][0]).toBe(import.meta.env.BASE_URL + "api/prototypen/");
    // ein älterer Server ohne Dinge und Raumklassen
    fetch.mockResolvedValue(answer(200, { prototypes: [] }));
    expect(await api.listPrototypes()).toEqual({ prototypes: [], items: [], rooms: [], roomErrors: [] });
  });

  it("bringt eine Datei ins Spiel", async () => {
    fetch.mockResolvedValue(answer(200, { done: "baumbar", output: "…", instance: "1" }));
    expect(await api.bringIntoGame("baumbar")).toEqual({ done: "baumbar", output: "…", instance: "1" });
    const [url, options] = fetch.mock.calls[0];
    expect(url).toBe(BASE + "baumbar/ins-spiel/");
    expect(options).toMatchObject({ method: "POST", credentials: "same-origin" });
    expect(options.headers["X-CSRFToken"]).toBe("abc123");
    // scheitert ein Befehl, kommt seine Ausgabe mit
    fetch.mockResolvedValue(answer(500, { error: "evennia xyzgrid spawn ist gescheitert.", output: "Traceback" }));
    const failed = api.bringIntoGame("baumbar");
    await expect(failed).rejects.toThrow("evennia xyzgrid spawn ist gescheitert.");
    await expect(failed).rejects.toMatchObject({ status: 500, output: "Traceback" });
  });

  it("liest eine Datei samt dem Kennzeichen ihrer Fassung", async () => {
    fetch.mockResolvedValue(answer(200, { format: "murias-karten" }, '"v1"'));
    expect(await api.readFile("baumbar")).toEqual({ data: { format: "murias-karten" }, version: '"v1"' });
    expect(fetch.mock.calls[0][0]).toBe(BASE + "baumbar/");
  });

  it("speichert mit dem Kennzeichen von Django", async () => {
    fetch.mockResolvedValue(answer(200, { saved: "baumbar" }, '"v2"'));
    expect(await api.writeFile("baumbar", "{}\n")).toEqual({ version: '"v2"' });
    const [url, options] = fetch.mock.calls[0];
    expect(url).toBe(BASE + "baumbar/");
    expect(options).toMatchObject({ method: "PUT", body: "{}\n", credentials: "same-origin" });
    expect(options.headers["X-CSRFToken"]).toBe("abc123");
    // ohne Fassung keine Bedingung: Der Server überschreibt
    expect(options.headers).not.toHaveProperty("If-Match");
  });

  it("speichert nur, wenn die Datei noch die genannte Fassung hat", async () => {
    fetch.mockResolvedValue(answer(200, { saved: "baumbar" }, '"v2"'));
    await api.writeFile("baumbar", "{}\n", '"v1"');
    expect(fetch.mock.calls[0][1].headers["If-Match"]).toBe('"v1"');
    fetch.mockResolvedValue(answer(412, { error: "Die Datei hat sich geändert." }));
    const refused = api.writeFile("baumbar", "{}\n", '"v1"');
    await expect(refused).rejects.toThrow("Die Datei hat sich geändert.");
    await expect(refused).rejects.toMatchObject({ status: 412 });
  });

  it("reicht die Begründung des Servers weiter", async () => {
    fetch.mockResolvedValue(answer(400, { error: "Das Ziel fehlt." }));
    await expect(api.writeFile("baumbar", "{}")).rejects.toThrow("Das Ziel fehlt.");
  });

  it("meldet verständlich, wenn der Server nicht oder unlesbar antwortet", async () => {
    fetch.mockRejectedValue(new TypeError("Failed to fetch"));
    await expect(api.listFiles()).rejects.toThrow("Der Server ist nicht erreichbar.");
    fetch.mockResolvedValue(answer(502));
    await expect(api.listFiles()).rejects.toThrow("Der Server antwortet mit Fehler 502.");
    fetch.mockResolvedValue(answer(200));
    await expect(api.listFiles()).rejects.toThrow("nichts Lesbares");
  });

  it("kennt die erlaubten Namen", () => {
    expect(api.FILE_NAME.test("baumbar_2")).toBe(true);
    for (const bad of ["", "Baumbar", "a b", "a.json", "../a"]) expect(api.FILE_NAME.test(bad)).toBe(false);
  });
});
