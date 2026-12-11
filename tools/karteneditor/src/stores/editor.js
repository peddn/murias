import { defineStore } from "pinia";

import * as api from "../lib/api.js";
import * as karten from "../lib/karten.js";
import { colorsFor } from "../lib/palette.js";

/** Der Name eines Reviers: wie der Name einer Karte. */
const TERRITORY_NAME = /^[a-z0-9_]+$/;

/**
 * Unter diesem Namen merkt sich der Browser, welche Datei zuletzt offen war;
 * beim nächsten Besuch wird sie frisch vom Server geladen. Den Stand selbst
 * merkt er sich nicht: Die Datei auf dem Server ist die Quelle.
 */
export const STORAGE_KEY = "murias-karteneditor-datei";
/**
 * Hier merkte sich der Browser bis zum 10.12.2026 den ganzen Stand. Gelesen
 * wird daraus nur noch der Name der Datei; der Eintrag selbst bleibt
 * unangetastet, falls darin noch etwas Ungespeichertes steht.
 */
export const OLD_STORAGE_KEY = "murias-karteneditor";
/** So viele Schritte lassen sich zurücknehmen. */
export const HISTORY_LIMIT = 100;
/** Nach so vielen Millisekunden ohne Tastendruck beginnt beim Tippen ein neuer Schritt. */
export const TYPING_PAUSE = 1000;
/** So oft (in Millisekunden) fragt der Editor, ob der Server neu geladen hat. */
export const POLL_INTERVAL = 1000;
/** So lange (in Millisekunden) wartet er darauf höchstens. */
export const RELOAD_TIMEOUT = 120000;

/** Wartet eine Weile. */
function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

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
    /** Die Vorlage, die das Werkzeug „Vorlage“ auf Räume überträgt (ihr Name). */
    brush: "",
    /** Das Revier, das das Werkzeug „Revier“ auf Räume malt; leer nimmt es weg. */
    territoryBrush: "",
    /** Die Gegnerarten auf dem Server, wie `api.listPrototypes` sie nennt. */
    prototypes: [],
    /** Die Dinge auf dem Server, für feste Dinge. */
    items: [],
    /** Die Raumklassen auf dem Server, für das Verhalten eines Raums. */
    roomClasses: [],
    /** Module mit Raumklassen, die sich auf dem Server nicht laden lassen. */
    roomErrors: [],
    /** Welche Hinweise zu sehen sind: "map" die der gezeigten Karte und der ganzen Datei, "all" alle. */
    problemScope: "map",
    /**
     * Was gewählt ist: ein Raum oder Übergang der gezeigten Karte
     * (`{ kind: "room" | "transition", x, y }`) oder eine Vorlage
     * (`{ kind: "template", name }`).
     */
    selected: null,
    filename: "karten.json",
    /** Der Name der Kartendatei auf dem Server (ohne ".json"), wenn es eine ist. */
    serverName: "",
    /**
     * Das Kennzeichen der Fassung, die zuletzt vom Server geladen oder dort
     * gespeichert wurde. Gespeichert wird nur, wenn die Datei auf dem Server
     * noch diese Fassung hat.
     */
    serverVersion: "",
    /** Der Text der Datei beim letzten Laden oder Speichern; daran hängt `dirty`. */
    savedText: "",
    /** Die Kartendateien auf dem Server, wie `api.listFiles` sie nennt. */
    files: [],
    /** Ob das Konto Dateien ins Spiel bringen darf (Berechtigung Developer). */
    mayPublish: false,
    /** Die Kennung des laufenden Servers; nach einem Neuladen eine andere. */
    serverInstance: "",
    /** Ob gerade eine Datei ins Spiel gebracht wird. */
    publishing: false,
    /** Die Ausgabe der Befehle beim letzten Versuch, eine Datei ins Spiel zu bringen. */
    output: "",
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
    /** Alle Hinweise, je mit der Nummer ihrer Karte (`null`: die ganze Datei). */
    problemEntries: (state) =>
      karten.problemEntries(
        state.project,
        state.prototypes.length ? state.prototypes.map((entry) => entry.key) : null,
        state.items.length ? state.items.map((entry) => entry.key) : null,
        // ohne Antwort des Servers wird nicht geprüft; mit Antwort auch dann, wenn es keine Klasse gibt
        state.prototypes.length ? state.roomClasses.map((entry) => entry.key) : null,
      ),
    /** Alle Hinweise als Sätze. */
    problems() {
      return this.problemEntries.map((entry) => entry.text);
    },
    /** Die Hinweise, die gerade zu sehen sind (`problemScope`). */
    shownProblems() {
      if (this.problemScope === "all") return this.problemEntries;
      const index = this.project.maps.indexOf(this.map);
      return this.problemEntries.filter((entry) => entry.map === null || entry.map === index);
    },
    /** Die Reviere der Datei, sortiert. */
    territories: (state) => karten.territories(state.project),
    /** Je Revier seine Farbe im Gitter. */
    territoryColors() {
      return colorsFor(this.territories);
    },
    /** Wie viele Räume zu jedem Revier gehören, über alle Karten: { name: zahl }. */
    territoryUse() {
      const use = {};
      for (const map of this.project.maps) {
        for (const room of map.rooms) {
          if (room.territory) use[room.territory] = (use[room.territory] || 0) + 1;
        }
      }
      return use;
    },
    /** Der Text der Datei zum jetzigen Stand. */
    text: (state) => karten.toJson(state.project),
    /** Ob es Änderungen gibt, die noch nicht gespeichert sind. */
    dirty() {
      return this.text !== this.savedText;
    },
    /** Ob die offene Datei ein Kartenmodul hat und sich so ins Spiel bringen lässt. */
    publishable: (state) =>
      Boolean(state.serverName && state.files.find((file) => file.name === state.serverName)?.module),
    canUndo: (state) => state.past.length > 0,
    canRedo: (state) => state.future.length > 0,
    selectedRoom() {
      const selected = this.selected;
      if (!selected || selected.kind !== "room") return null;
      return this.map.rooms.find((room) => room.x === selected.x && room.y === selected.y) ?? null;
    },
    /** Der gewählte Weg, wenn einer gewählt ist. */
    selectedLink() {
      const selected = this.selected;
      if (!selected || selected.kind !== "link") return null;
      return this.map.links.find((entry) => entry.gx === selected.gx && entry.gy === selected.gy) ?? null;
    },
    selectedTemplate() {
      const selected = this.selected;
      if (!selected || selected.kind !== "template") return null;
      return this.project.templates.find((entry) => entry.name === selected.name) ?? null;
    },
    /** Wie viele Räume jede Vorlage benutzen, über alle Karten: { name: zahl }. */
    templateUse() {
      const use = {};
      for (const map of this.project.maps) {
        for (const room of map.rooms) {
          if (room.template) use[room.template] = (use[room.template] || 0) + 1;
        }
      }
      return use;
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
      // eine Vorlage im Werkzeug, die es in diesem Stand nicht gibt, gilt nicht mehr
      if (!this.project.templates.some((entry) => entry.name === this.brush)) this.brush = "";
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
      this.brush = "";
      this.filename = filename;
      this.serverName = "";
      this.serverVersion = "";
      this.savedText = this.text;
      this.pending = "reset";
      this.say("Geladen.");
      return true;
    },

    /** Merkt sich, dass der jetzige Stand gespeichert ist. */
    markSaved() {
      this.savedText = this.text;
    },

    /**
     * Der Anfang: holt die Liste der Kartendateien und lädt die zuletzt
     * offene Datei frisch vom Server.
     *
     * @param {string} [name] Die Datei, die zuletzt offen war.
     */
    async start(name) {
      await Promise.all([this.refreshFiles(), this.refreshPrototypes()]);
      if (name && (await this.loadFromServer(name))) return;
      this.markSaved();
    },

    /**
     * Holt Gegnerarten und Dinge vom Server. Geht das nicht, bleiben die
     * Listen leer; dann wird nicht geprüft, ob es sie gibt.
     */
    async refreshPrototypes() {
      try {
        ({
          prototypes: this.prototypes,
          items: this.items,
          rooms: this.roomClasses,
          roomErrors: this.roomErrors,
        } = await api.listPrototypes());
      } catch {
        this.prototypes = [];
        this.items = [];
        this.roomClasses = [];
        this.roomErrors = [];
      }
    },

    /** Holt die Liste der Kartendateien vom Server. */
    async refreshFiles() {
      try {
        const list = await api.listFiles();
        this.files = list.files;
        this.mayPublish = Boolean(list.developer);
        this.serverInstance = list.instance || "";
      } catch (error) {
        this.files = [];
        this.mayPublish = false;
        this.say("Die Karten auf dem Server sind nicht zu erreichen: " + error.message);
      }
    },

    /**
     * Bringt die offene Datei ins Spiel, so wie sie auf dem Server liegt:
     * Der Server führt `evennia xyzgrid add` und `spawn` aus und lädt sich
     * neu. Danach wartet der Editor, bis der neue Server antwortet.
     *
     * Ungespeichertes nimmt das nicht mit; die Oberfläche speichert vorher.
     *
     * @returns {Promise<string>} "done" oder "failed".
     */
    async bringIntoGame() {
      const name = this.serverName;
      if (!name) {
        this.say("Erst auf dem Server speichern; ins Spiel kommt die Datei, wie sie dort liegt.");
        return "failed";
      }
      this.publishing = true;
      this.output = "";
      this.say(`„${name}“ wird ins Spiel gebracht …`);
      try {
        let answer;
        try {
          answer = await api.bringIntoGame(name);
        } catch (error) {
          this.output = error.output || "";
          this.say("Nicht ins Spiel gebracht: " + error.message);
          return "failed";
        }
        this.output = answer.output;
        this.say("Der Server lädt neu …");
        for (let waited = 0; waited < RELOAD_TIMEOUT; waited += POLL_INTERVAL) {
          await wait(POLL_INTERVAL);
          let list;
          try {
            list = await api.listFiles();
          } catch {
            // während des Neuladens antwortet niemand
            continue;
          }
          if (list.instance === answer.instance) continue;
          this.files = list.files;
          this.mayPublish = Boolean(list.developer);
          this.serverInstance = list.instance;
          // der neu geladene Server kennt vielleicht andere Gegner, Dinge und Raumklassen
          await this.refreshPrototypes();
          this.say(`„${name}“ ist im Spiel.`);
          return "done";
        }
        this.say(
          `Der Server hat nach ${RELOAD_TIMEOUT / 1000} Sekunden nicht neu geladen. ` +
            "Auf der VM nachsehen: evennia status.",
        );
        return "failed";
      } finally {
        this.publishing = false;
      }
    },

    /**
     * Lädt eine Kartendatei vom Server.
     *
     * @returns {Promise<boolean>} Ob es geklappt hat.
     */
    async loadFromServer(name) {
      let answer;
      try {
        answer = await api.readFile(name);
      } catch (error) {
        this.say("Nicht geladen: " + error.message);
        return false;
      }
      if (!this.load(JSON.stringify(answer.data), `${name}.json`)) return false;
      this.serverName = name;
      this.serverVersion = answer.version || "";
      this.say(`„${name}“ vom Server geladen.`);
      return true;
    },

    /**
     * Speichert den Stand als Kartendatei auf dem Server.
     *
     * Unter dem Namen, unter dem sie geladen wurde, speichert der Server nur,
     * wenn die Datei dort sich seitdem nicht geändert hat (etwa durch
     * `git pull` oder aus einem anderen Fenster). Sonst bleibt alles, wie es
     * ist, und das Ergebnis ist "changed"; mit `overwrite` wird dann doch
     * überschrieben.
     *
     * @param {string} [name] Der Name der Datei; sonst der, unter dem sie
     *   geladen oder zuletzt gespeichert wurde.
     * @param {object} [options]
     * @param {boolean} [options.overwrite] Auch speichern, wenn die Datei
     *   sich auf dem Server geändert hat.
     * @returns {Promise<string>} "saved", "changed" oder "failed".
     */
    async saveToServer(name = this.serverName, { overwrite = false } = {}) {
      if (!api.FILE_NAME.test(name)) {
        this.say("Der Name der Datei darf nur Kleinbuchstaben, Ziffern und _ enthalten.");
        return "failed";
      }
      const text = this.text;
      const version = !overwrite && name === this.serverName ? this.serverVersion : "";
      let answer;
      try {
        answer = await api.writeFile(name, text, version);
      } catch (error) {
        this.say("Nicht gespeichert: " + error.message);
        return error.status === api.CHANGED ? "changed" : "failed";
      }
      this.serverName = name;
      this.serverVersion = answer.version || "";
      this.filename = `${name}.json`;
      this.savedText = text;
      this.say(`Auf dem Server gespeichert: ${name}.json`);
      await this.refreshFiles();
      return "saved";
    },

    reset() {
      this.project = karten.emptyProject();
      this.current = 0;
      this.selected = null;
      this.brush = "";
      this.filename = "karten.json";
      this.serverName = "";
      this.serverVersion = "";
      this.savedText = this.text;
      this.pending = "reset";
      this.say("");
    },

    show(index) {
      const last = this.project.maps.length - 1;
      const wanted = Math.min(Math.max(Number(index) || 0, 0), last);
      // eine Vorlage gilt für alle Karten und bleibt gewählt
      if (wanted !== this.current && this.selected?.kind !== "template") this.selected = null;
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

    /**
     * Setzt, nach wie vielen Sekunden die Reviere der gezeigten Karte
     * zurückgesetzt werden.
     *
     * @param {number|null} seconds Die Zeit; 0 heißt nie, `null` nimmt die
     *   Angabe weg, dann gilt die Vorgabe des Spiels.
     */
    setReset(seconds) {
      if (seconds === null) delete this.map.reset;
      else this.map.reset = seconds;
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

      if (tool === "territory") {
        if (!room) return this.say(transition ? "Nur Räume haben ein Revier." : "");
        this.setTerritory(room, this.territoryBrush || null);
        return;
      }
      if (tool === "template") {
        if (!room) return this.say(transition ? "Nur Räume haben Vorlagen." : "");
        if (!this.project.templates.some((entry) => entry.name === this.brush)) {
          return this.say("Erst eine Vorlage wählen, die übertragen werden soll.");
        }
        // wie „Format übertragen“: der Raum übernimmt alles von der Vorlage;
        // Rückgängig holt seine eigenen Texte zurück
        Object.assign(room, { key: "", desc: "", details: [], template: this.brush });
        return;
      }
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
        this.selected = link ? { kind: "link", gx, gy } : null;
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
     * Legt an einem Raum oder einer Vorlage eine Einzelheit an.
     *
     * @param {string} [words] Wörter dafür, mit Komma getrennt.
     * @param {string} [text] Ihr Text.
     * @returns {number} Die Stelle der neuen Einzelheit in der Liste.
     */
    addDetail(room, words = "", text = "") {
      this.pending = "step";
      room.details.push({ words: [], text });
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

    /**
     * Warum ein Name für eine Vorlage nicht taugt.
     *
     * @param {string} name Der gewünschte Name.
     * @param {string} [except] Der bisherige Name, wenn umbenannt wird.
     * @returns {string} Die Begründung, oder "" wenn er taugt.
     */
    templateNameError(name, except = null) {
      const wanted = name.trim();
      if (!wanted) return "Eine Vorlage braucht einen Namen.";
      if (wanted !== except && this.project.templates.some((entry) => entry.name === wanted)) {
        return `Eine Vorlage „${wanted}“ gibt es schon.`;
      }
      return "";
    },

    /** Prüft einen Namen, sagt warum er nicht taugt, und liefert ihn bereinigt oder null. */
    takeTemplateName(name, except = null) {
      const error = this.templateNameError(name, except);
      if (error) {
        this.say(error);
        return null;
      }
      return name.trim();
    },

    /** Legt eine leere Vorlage an und wählt sie. @returns {boolean} Ob es geklappt hat. */
    addTemplate(name) {
      const wanted = this.takeTemplateName(name);
      if (wanted === null) return false;
      this.pending = "step";
      this.project.templates.push({ name: wanted, key: "", desc: "", details: [] });
      this.selected = { kind: "template", name: wanted };
      return true;
    },

    /**
     * Macht aus einem Raum eine Vorlage: Name, Beschreibung und Einzelheiten
     * wandern in die Vorlage, der Raum übernimmt sie von dort.
     *
     * @returns {boolean} Ob es geklappt hat.
     */
    templateFromRoom(room, name) {
      const wanted = this.takeTemplateName(name);
      if (wanted === null) return false;
      this.pending = "step";
      this.project.templates.push({
        name: wanted,
        key: room.key,
        desc: room.desc,
        details: room.details.map((detail) => ({ words: [...detail.words], text: detail.text })),
      });
      Object.assign(room, { key: "", desc: "", details: [], template: wanted });
      return true;
    },

    /** Wählt eine Vorlage zum Übertragen und schaltet das Werkzeug dafür ein. */
    paint(name) {
      this.brush = name;
      this.tool = "template";
      this.say(`Räume anklicken, die die Vorlage „${name}“ bekommen sollen; ihre eigenen Texte werden geleert.`);
    },

    /** Wählt eine Vorlage zum Bearbeiten. */
    selectTemplate(name) {
      this.selected = { kind: "template", name };
    },

    /** Benennt eine Vorlage um; Räume, Auswahl und Werkzeug ziehen mit. */
    renameTemplate(before, name) {
      const wanted = this.takeTemplateName(name, before);
      if (wanted === null) return false;
      this.pending = "step";
      const template = this.project.templates.find((entry) => entry.name === before);
      template.name = wanted;
      for (const map of this.project.maps) {
        for (const room of map.rooms) if (room.template === before) room.template = wanted;
      }
      if (this.brush === before) this.brush = wanted;
      if (this.selected?.kind === "template" && this.selected.name === before) this.selectTemplate(wanted);
      return true;
    },

    /** Löscht eine Vorlage; ihre Räume behalten nur, was sie selbst haben. */
    deleteTemplate(name) {
      this.pending = "step";
      this.project.templates = this.project.templates.filter((entry) => entry.name !== name);
      for (const map of this.project.maps) {
        for (const room of map.rooms) if (room.template === name) delete room.template;
      }
      if (this.brush === name) this.brush = "";
      if (this.selected?.kind === "template" && this.selected.name === name) this.selected = null;
    },

    /** Gibt einem Raum eine Vorlage, oder mit `null` keine mehr. */
    assignTemplate(room, name) {
      this.pending = "step";
      if (name) room.template = name;
      else delete room.template;
    },

    /** Wählt ein Revier zum Malen und schaltet das Werkzeug dafür ein; leer nimmt Reviere weg. */
    paintTerritory(name) {
      this.territoryBrush = name;
      this.tool = "territory";
      this.say(
        name
          ? `Räume anklicken, die zum Revier „${name}“ gehören sollen.`
          : "Räume anklicken, die zu keinem Revier mehr gehören sollen.",
      );
    },

    /** Gibt einem Raum ein Revier, oder mit `null` keines. */
    setTerritory(room, name) {
      this.pending = "step";
      if (name) room.territory = name;
      else delete room.territory;
    },

    /**
     * Warum ein Name für ein Revier nicht taugt.
     *
     * @param {string} name Der gewünschte Name.
     * @param {string} [except] Der bisherige Name, wenn umbenannt wird.
     * @returns {string} Die Begründung, oder "" wenn er taugt.
     */
    territoryNameError(name, except = null) {
      const wanted = name.trim();
      if (!TERRITORY_NAME.test(wanted)) return "Ein Revier heißt nur mit Kleinbuchstaben, Ziffern und _.";
      if (wanted !== except && this.territories.includes(wanted)) return `Ein Revier „${wanted}“ gibt es schon.`;
      return "";
    },

    /** Benennt ein Revier um, in allen Räumen und Beständen. @returns {boolean} */
    renameTerritory(before, name) {
      const error = this.territoryNameError(name, before);
      if (error) {
        this.say(error);
        return false;
      }
      const wanted = name.trim();
      this.pending = "step";
      for (const map of this.project.maps) {
        for (const room of map.rooms) if (room.territory === before) room.territory = wanted;
      }
      for (const stock of this.project.stocks) if (stock.territory === before) stock.territory = wanted;
      if (this.territoryBrush === before) this.territoryBrush = wanted;
      return true;
    },

    /** Wie viele Bestände in einem Revier leben. */
    territoryStocks(name) {
      return this.project.stocks.filter((stock) => stock.territory === name).length;
    },

    /**
     * Löscht ein Revier: Alle Räume auf allen Karten verlieren es, seine
     * Bestände werden gestrichen.
     */
    deleteTerritory(name) {
      this.pending = "step";
      for (const map of this.project.maps) {
        for (const room of map.rooms) if (room.territory === name) delete room.territory;
      }
      this.project.stocks = this.project.stocks.filter((stock) => stock.territory !== name);
      if (this.territoryBrush === name) this.territoryBrush = "";
    },

    /**
     * Legt einen Bestand an.
     *
     * @param {string} [territory] Sein Revier.
     * @returns {number} Seine Stelle in der Liste.
     */
    addStock(territory = "") {
      this.pending = "step";
      this.project.stocks.push({ territory, prototype: "", count: 1, delay: 300 });
      return this.project.stocks.length - 1;
    },

    removeStock(index) {
      this.pending = "step";
      this.project.stocks.splice(index, 1);
    },

    /** Gibt einem Raum einen festen Gegner. @returns {number} Seine Stelle in der Liste. */
    addFixed(room) {
      this.pending = "step";
      if (!room.fixed) room.fixed = [];
      room.fixed.push({ prototype: "", delay: 600 });
      return room.fixed.length - 1;
    },

    removeFixed(room, index) {
      this.pending = "step";
      room.fixed.splice(index, 1);
      if (!room.fixed.length) delete room.fixed;
    },

    /**
     * Gibt einem Raum ein eigenes Verhalten, oder mit `null` keins.
     *
     * @param {object} room Der Raum.
     * @param {string|null} path Der Python-Pfad der Raumklasse.
     */
    setBehavior(room, path) {
      this.pending = "step";
      if (path) room.typeclass = path;
      else delete room.typeclass;
    },

    /** Gibt einem Raum ein festes Ding (noch ohne Prototyp); liefert seine Nummer. */
    addItem(room) {
      this.pending = "step";
      if (!room.items) room.items = [];
      room.items.push({ prototype: "" });
      return room.items.length - 1;
    },

    /** Nimmt einem Raum ein festes Ding. */
    removeItem(room, index) {
      this.pending = "step";
      room.items.splice(index, 1);
      if (!room.items.length) delete room.items;
    },

    /**
     * Gibt einem Weg einen Zusatz ("door", "passage"), oder mit `null`
     * keinen. Die Angaben eines früheren Zusatzes fallen weg.
     */
    setFeature(link, feature) {
      this.pending = "step";
      for (const field of Object.keys(link)) {
        if (!["gx", "gy", "symbol"].includes(field)) delete link[field];
      }
      if (feature) link.feature = feature;
      if (feature === "passage") link.commands = [];
    },

    /**
     * Setzt eine Ja-Nein-Angabe eines Wegs: `closed` (Vorgabe ja), `locked`
     * und `mobs` (Vorgabe nein). Die Vorgabe steht nicht in der Datei.
     */
    setLinkFlag(link, field, value) {
      this.pending = "step";
      const fallback = field === "closed";
      if (value === fallback) delete link[field];
      else link[field] = value;
    },

    /** Setzt die Eingaben eines Durchgangs aus einem Text, eine je Zeile. */
    setCommands(link, text) {
      link.commands = text
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean);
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
