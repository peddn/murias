import { defineStore } from "pinia";

import * as api from "../lib/api.js";
import * as karten from "../lib/karten.js";

/** Unter diesem Namen merkt sich der Browser den Stand zwischen zwei Besuchen. */
export const STORAGE_KEY = "murias-karteneditor";
/** So viele Schritte lassen sich zurücknehmen. */
export const HISTORY_LIMIT = 100;
/** Nach so vielen Millisekunden ohne Tastendruck beginnt beim Tippen ein neuer Schritt. */
export const TYPING_PAUSE = 1000;

/**
 * Der Stand des Editors: das Projekt (der Inhalt der JSON-Datei), die
 * gezeigte Karte, das gewählte Werkzeug und die Auswahl. Alles, was die
 * Karten ändert, läuft über die Aktionen hier; Textfelder schreiben direkt
 * in den Raum, den sie zeigen.
 */
export const useEditorStore = defineStore("editor", {
  state: () => ({
    project: karten.emptyProject(),
    /** Nummer der gezeigten Karte; folgt der Adresse (/karte/<nummer>). */
    current: 0,
    tool: "select",
    /** Der gewählte Raum oder Übergang: { kind: "room" | "transition", x, y }. */
    selected: null,
    filename: "karten.json",
    /** Der Name der Kartendatei auf dem Server (ohne ".json"), wenn es eine ist. */
    serverName: "",
    /** Der Text der Datei beim letzten Laden oder Speichern; daran hängt `dirty`. */
    savedText: "",
    /** Die Kartendateien auf dem Server, wie `api.listFiles` sie nennt. */
    files: [],
    /** Die letzte Meldung an den Benutzer. */
    status: "",

    // Der Verlauf für Rückgängig und Wiederholen. Jeder Eintrag ist der Text
    // der Datei zu einem früheren oder späteren Stand; `historyText` ist der
    // Stand, den der Verlauf zuletzt gesehen hat.
    past: [],
    future: [],
    historyText: "",
    /** Was die nächste Änderung für den Verlauf ist: "step", "reset" oder nichts. */
    pending: "",
    /** Bis zu diesem Zeitpunkt gehört Getipptes noch zum laufenden Schritt. */
    typingUntil: 0,
  }),

  getters: {
    map: (state) => state.project.maps[state.current] ?? state.project.maps[0],
    cells() {
      return karten.cells(this.map);
    },
    problems: (state) => karten.problems(state.project),
    /** Der Text der Datei zum jetzigen Stand. */
    text: (state) => karten.toJson(state.project),
    /** Ob es Änderungen gibt, die noch nicht gespeichert sind. */
    dirty() {
      return this.text !== this.savedText;
    },
    canUndo: (state) => state.past.length > 0,
    canRedo: (state) => state.future.length > 0,
    selectedRoom() {
      const selected = this.selected;
      if (!selected || selected.kind !== "room") return null;
      return this.map.rooms.find((room) => room.x === selected.x && room.y === selected.y) ?? null;
    },
    selectedTransition() {
      const selected = this.selected;
      if (!selected || selected.kind !== "transition") return null;
      return (
        this.map.transitions.find((entry) => entry.x === selected.x && entry.y === selected.y) ?? null
      );
    },
  },

  actions: {
    say(text) {
      this.status = text;
    },

    /**
     * Lässt den Verlauf bemerken, was sich getan hat. Läuft von selbst nach
     * jeder Änderung am Stand (`main.js` meldet sie an).
     *
     * Aktionen kündigen ihre Änderung als eigenen Schritt an (`pending` ist
     * "step"). Was ohne Ankündigung kommt, ist Getipptes in einem Feld;
     * eine Tippfolge ohne längere Pause zählt als ein Schritt. Nach dem
     * Laden einer Datei beginnt der Verlauf neu ("reset").
     */
    record() {
      const signal = this.pending;
      if (signal) this.pending = "";
      const text = this.text;
      // der erste Aufruf und jedes Laden legen den Ausgangsstand fest
      if (signal === "reset" || !this.historyText) {
        this.past = [];
        this.future = [];
        this.historyText = text;
        this.typingUntil = 0;
        return;
      }
      if (text === this.historyText) return;
      const now = Date.now();
      const typing = signal !== "step";
      if (!(typing && now < this.typingUntil)) {
        this.past.push(this.historyText);
        if (this.past.length > HISTORY_LIMIT) this.past.shift();
      }
      this.future = [];
      this.historyText = text;
      this.typingUntil = typing ? now + TYPING_PAUSE : 0;
    },

    /** Setzt den Stand auf einen Eintrag des Verlaufs. */
    travel(text) {
      this.project = karten.normalize(JSON.parse(text));
      this.historyText = text;
      this.typingUntil = 0;
      this.current = Math.min(this.current, this.project.maps.length - 1);
      this.say("");
    },

    /** Nimmt den letzten Schritt zurück. */
    undo() {
      this.record();
      if (!this.past.length) return this.say("Es gibt nichts zurückzunehmen.");
      this.future.push(this.historyText);
      this.travel(this.past.pop());
    },

    /** Stellt den zuletzt zurückgenommenen Schritt wieder her. */
    redo() {
      this.record();
      if (!this.future.length) return this.say("Es gibt nichts wiederherzustellen.");
      this.past.push(this.historyText);
      this.travel(this.future.pop());
    },

    /**
     * Übernimmt eingelesene Daten als neues Projekt.
     *
     * @returns {boolean} Ob die Daten zum Format passten.
     */
    load(text, filename) {
      let project;
      try {
        project = karten.normalize(JSON.parse(text));
      } catch (error) {
        this.say("Nicht geladen: " + error.message);
        return false;
      }
      this.project = project;
      this.current = 0;
      this.selected = null;
      this.filename = filename;
      this.serverName = "";
      this.savedText = this.text;
      this.pending = "reset";
      this.say("Geladen.");
      return true;
    },

    /** Merkt sich, dass der jetzige Stand gespeichert ist. */
    markSaved() {
      this.savedText = this.text;
    },

    /** Holt die Liste der Kartendateien vom Server. */
    async refreshFiles() {
      try {
        this.files = await api.listFiles();
      } catch (error) {
        this.files = [];
        this.say("Die Karten auf dem Server sind nicht zu erreichen: " + error.message);
      }
    },

    /**
     * Lädt eine Kartendatei vom Server.
     *
     * @returns {Promise<boolean>} Ob es geklappt hat.
     */
    async loadFromServer(name) {
      let data;
      try {
        data = await api.readFile(name);
      } catch (error) {
        this.say("Nicht geladen: " + error.message);
        return false;
      }
      if (!this.load(JSON.stringify(data), `${name}.json`)) return false;
      this.serverName = name;
      this.say(`„${name}“ vom Server geladen.`);
      return true;
    },

    /**
     * Speichert den Stand als Kartendatei auf dem Server.
     *
     * @param {string} [name] Der Name der Datei; sonst der, unter dem sie
     *   geladen oder zuletzt gespeichert wurde.
     * @returns {Promise<boolean>} Ob es geklappt hat.
     */
    async saveToServer(name = this.serverName) {
      if (!api.FILE_NAME.test(name)) {
        this.say("Der Name der Datei darf nur Kleinbuchstaben, Ziffern und _ enthalten.");
        return false;
      }
      const text = this.text;
      try {
        await api.writeFile(name, text);
      } catch (error) {
        this.say("Nicht gespeichert: " + error.message);
        return false;
      }
      this.serverName = name;
      this.filename = `${name}.json`;
      this.savedText = text;
      this.say(`Auf dem Server gespeichert: ${name}.json`);
      await this.refreshFiles();
      return true;
    },

    /** Stellt den Stand wieder her, den der Browser sich gemerkt hat. */
    restore(saved) {
      try {
        this.project = karten.normalize(saved.project);
        this.filename = saved.filename || this.filename;
        this.serverName = saved.serverName || "";
        this.savedText = saved.savedText || "";
        this.pending = "reset";
      } catch {
        // nichts Brauchbares gemerkt: leer anfangen
      }
    },

    reset() {
      this.project = karten.emptyProject();
      this.current = 0;
      this.selected = null;
      this.filename = "karten.json";
      this.serverName = "";
      this.savedText = this.text;
      this.pending = "reset";
      this.say("");
    },

    show(index) {
      const last = this.project.maps.length - 1;
      const wanted = Math.min(Math.max(Number(index) || 0, 0), last);
      if (wanted !== this.current) this.selected = null;
      this.current = wanted;
    },

    /** @returns {number} Die Nummer der neuen Karte. */
    addMap() {
      this.pending = "step";
      const number = this.project.maps.length + 1;
      this.project.maps.push(karten.emptyMap(`karte${number}`));
      return this.project.maps.length - 1;
    },

    /**
     * Löscht eine Karte; danach wird die erste gezeigt.
     *
     * @param {number} [index] Die Nummer der Karte, sonst die gezeigte.
     * @returns {boolean} Ob gelöscht wurde; die letzte Karte bleibt.
     */
    deleteMap(index = this.current) {
      this.pending = "step";
      if (this.project.maps.length === 1) {
        this.say("Die letzte Karte bleibt.");
        return false;
      }
      this.project.maps.splice(index, 1);
      this.current = 0;
      this.selected = null;
      return true;
    },

    /** Benennt die gezeigte Karte um; Übergänge, die auf sie zeigen, behalten ihr Ziel. */
    renameMap(zcoord) {
      const before = this.map.zcoord;
      this.map.zcoord = zcoord.trim();
      for (const other of this.project.maps) {
        for (const transition of other.transitions) {
          if (transition.target && transition.target.zcoord === before) {
            transition.target.zcoord = this.map.zcoord;
          }
        }
      }
    },

    /** Ein Klick auf ein Feld des feinen Gitters, je nach gewähltem Werkzeug. */
    clickCell(gx, gy) {
      this.pending = "step";
      const map = this.map;
      const onNode = gx % 2 === 0 && gy % 2 === 0;
      const x = gx / 2;
      const y = gy / 2;
      const room = onNode ? map.rooms.find((entry) => entry.x === x && entry.y === y) : null;
      const transition = onNode ? map.transitions.find((entry) => entry.x === x && entry.y === y) : null;
      const link = map.links.find((entry) => entry.gx === gx && entry.gy === gy);
      const tool = this.tool;
      this.say("");

      if (tool === "erase") {
        if (room) map.rooms.splice(map.rooms.indexOf(room), 1);
        if (transition) map.transitions.splice(map.transitions.indexOf(transition), 1);
        if (link) map.links.splice(map.links.indexOf(link), 1);
        if (room || transition) this.selected = null;
        return;
      }
      if (room || transition) {
        // was schon da ist, wird mit jedem anderen Werkzeug ausgewählt
        this.selected = { kind: room ? "room" : "transition", x, y };
        return;
      }
      if (tool === "select") {
        this.selected = null;
        return;
      }
      if (tool === "room" || tool === "transition") {
        if (!onNode) return this.say("Räume und Übergänge stehen nur auf den gepunkteten Feldern.");
        if (link) return this.say("Hier läuft ein Weg durch. Erst den Weg löschen.");
        if (tool === "room") {
          map.rooms.push({ x, y, key: "", desc: "", details: [] });
        } else {
          const used = map.transitions.map((entry) => entry.symbol);
          const symbol = karten.TRANSITIONS.find((candidate) => !used.includes(candidate));
          map.transitions.push({ x, y, symbol, target: null });
        }
        this.selected = { kind: tool, x, y };
        return;
      }
      let symbol = tool;
      if (tool === "auto") {
        if (onNode) {
          return this.say(
            "Für einen Weg, der über ein Raumfeld hinwegläuft, das Zeichen selbst wählen (- oder |).",
          );
        }
        if (gx % 2 && gy % 2) {
          const order = ["/", "\\", "x", null];
          symbol = order[(order.indexOf(link ? link.symbol : null) + 1) % order.length];
        } else {
          symbol = gx % 2 ? "-" : "|";
        }
      }
      if (link) map.links.splice(map.links.indexOf(link), 1);
      if (symbol && !(link && link.symbol === symbol)) map.links.push({ gx, gy, symbol });
    },

    /**
     * Schiebt die gezeigte Karte um ein Feld. Übergänge anderer Karten, die
     * auf ihre Räume zeigen, wandern mit.
     */
    shift(dx, dy) {
      this.pending = "step";
      const map = this.map;
      const fits = (value) => value >= 0 && value < karten.SIZE;
      const fineFits = (value) => value >= 0 && value < 2 * karten.SIZE - 1;
      const nodes = [...map.rooms, ...map.transitions];
      if (
        !nodes.every((node) => fits(node.x + dx) && fits(node.y + dy)) ||
        !map.links.every((link) => fineFits(link.gx + 2 * dx) && fineFits(link.gy + 2 * dy))
      ) {
        return this.say("Dafür ist am Rand kein Platz.");
      }
      for (const other of this.project.maps) {
        for (const transition of other.transitions) {
          if (transition.target && transition.target.zcoord === map.zcoord) {
            transition.target.x += dx;
            transition.target.y += dy;
          }
        }
      }
      for (const node of nodes) {
        node.x += dx;
        node.y += dy;
      }
      for (const link of map.links) {
        link.gx += 2 * dx;
        link.gy += 2 * dy;
      }
      if (this.selected) {
        this.selected = { ...this.selected, x: this.selected.x + dx, y: this.selected.y + dy };
      }
      this.say("");
    },

    /**
     * Legt an einem Raum eine Einzelheit an.
     *
     * @param {string} [words] Wörter dafür, mit Komma getrennt.
     * @returns {number} Die Stelle der neuen Einzelheit in der Liste.
     */
    addDetail(room, words = "") {
      this.pending = "step";
      room.details.push({ words: [], text: "" });
      const detail = room.details.at(-1);
      this.addWords(room, detail, words);
      return room.details.length - 1;
    },

    removeDetail(room, index) {
      this.pending = "step";
      room.details.splice(index, 1);
    },

    /**
     * Gibt einer Einzelheit weitere Wörter. Sie werden kleingeschrieben; ein
     * Wort, das es im Raum schon gibt, wird nicht noch einmal aufgenommen.
     *
     * @param {string} text Ein Wort oder mehrere, mit Komma getrennt.
     */
    addWords(room, detail, text) {
      this.pending = "step";
      const taken = room.details.flatMap((entry) => entry.words);
      const refused = [];
      for (const word of text.split(",").map((part) => part.trim().toLowerCase()).filter(Boolean)) {
        if (taken.includes(word)) {
          refused.push(word);
        } else {
          detail.words.push(word);
          taken.push(word);
        }
      }
      this.say(
        refused.length ? `Schon vergeben in diesem Raum: ${refused.map((word) => `„${word}“`).join(", ")}.` : "",
      );
    },

    removeWord(detail, word) {
      this.pending = "step";
      detail.words.splice(detail.words.indexOf(word), 1);
    },

    /** Setzt das Ziel eines Übergangs: Nummer der Karte und Raum, oder nichts. */
    setTarget(transition, target) {
      this.pending = "step";
      transition.target = target
        ? { zcoord: this.project.maps[target.map].zcoord, x: target.x, y: target.y }
        : null;
    },
  },
});
