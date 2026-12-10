<script setup>
import { ref, watch } from "vue";
import { useRouter } from "vue-router";

import { FILE_NAME } from "../lib/api.js";
import { forgetFile, openFile, saveFile } from "../lib/files.js";
import { useEditorStore } from "../stores/editor.js";

/**
 * Die Kopfzeile: Karten auf dem Server laden und speichern, daneben das
 * Ein- und Ausführen als Datei auf dem eigenen Rechner.
 */
const store = useEditorStore();
const router = useRouter();

/** Die in der Liste gewählte Datei auf dem Server. */
const chosen = ref(store.serverName);
watch(
  () => store.serverName,
  (name) => (chosen.value = name),
);

/** Fragt nach, bevor ungespeicherte Änderungen verloren gehen. */
function mayDiscard() {
  return !store.dirty || confirm("Es gibt ungespeicherte Änderungen. Verwerfen?");
}

async function loadFromServer() {
  if (!chosen.value) return store.say("Erst eine Datei in der Liste wählen.");
  if (!mayDiscard()) return;
  if (await store.loadFromServer(chosen.value)) {
    forgetFile();
    router.push("/karte/0");
  }
}

async function saveToServer() {
  let name = store.serverName;
  if (!name) {
    name = prompt("Unter welchem Namen speichern? (Kleinbuchstaben, Ziffern, _)", "");
    if (name === null) return;
    name = name.trim();
    if (!FILE_NAME.test(name)) {
      return store.say("Der Name der Datei darf nur Kleinbuchstaben, Ziffern und _ enthalten.");
    }
    if (store.files.some((file) => file.name === name) && !confirm(`„${name}“ gibt es schon. Überschreiben?`)) {
      return;
    }
  }
  if ((await store.saveToServer(name)) !== "changed") return;
  const overwrite = confirm(
    "Die Datei hat sich auf dem Server geändert, seit du sie geladen hast " +
      "(etwa durch git pull oder in einem anderen Fenster).\n\n" +
      "Trotzdem mit deinem Stand überschreiben? Was sich auf dem Server geändert hat, geht dann verloren.",
  );
  if (overwrite) {
    await store.saveToServer(name, { overwrite: true });
  } else {
    store.say(
      "Nicht gespeichert, die Datei auf dem Server hat sich geändert. „Laden“ holt ihren Stand, " +
        "deine Änderungen gehen dabei verloren; „Als Datei holen“ sichert sie vorher auf deinem Rechner.",
    );
  }
}

async function importFile() {
  if (!mayDiscard()) return;
  try {
    const file = await openFile();
    if (file && store.load(file.text, file.name)) router.push("/karte/0");
  } catch (error) {
    store.say("Nicht geöffnet: " + error.message);
  }
}

async function exportFile() {
  try {
    const saved = await saveFile(store.text, store.filename, false);
    if (saved) store.say(saved.downloaded ? "Als Datei heruntergeladen." : "Als Datei gespeichert.");
  } catch (error) {
    store.say("Nicht gespeichert: " + error.message);
  }
}

function startOver() {
  if (!confirm("Alles verwerfen und neu anfangen?")) return;
  forgetFile();
  store.reset();
  router.push("/karte/0");
}
</script>

<template>
  <header class="flex flex-wrap items-center gap-2 border-b border-neutral-300 px-3 py-2">
    <h1 class="mr-3 text-base font-bold">Karteneditor</h1>

    <label class="flex items-center gap-1 text-sm">
      Auf dem Server:
      <select v-model="chosen" class="field w-44" data-test="server-file">
        <option value="">(Datei wählen)</option>
        <option v-for="file in store.files" :key="file.name" :value="file.name" :disabled="Boolean(file.error)">
          {{ file.name }}{{ file.error ? " (nicht lesbar)" : ` (${file.maps.length})` }}
        </option>
      </select>
    </label>
    <button class="btn" data-test="server-load" @click="loadFromServer">Laden</button>
    <button class="btn" :class="{ 'btn-active': store.dirty }" data-test="server-save" @click="saveToServer">
      Speichern
    </button>
    <span class="text-sm" data-test="filename">
      {{ store.serverName ? `${store.serverName}.json` : "noch nicht auf dem Server" }}
    </span>
    <span v-if="store.dirty" class="text-sm text-amber-700" data-test="dirty">● ungespeichert</span>

    <span class="mx-1 text-neutral-300">|</span>
    <button class="btn" title="Eine Kartendatei vom eigenen Rechner einlesen" data-test="import" @click="importFile">
      Datei einlesen …
    </button>
    <button class="btn" title="Den Stand als Datei auf den eigenen Rechner holen" data-test="export" @click="exportFile">
      Als Datei holen
    </button>
    <button class="btn" data-test="new" @click="startOver">Neu</button>

    <span class="mx-1 text-neutral-300">|</span>
    <button
      class="btn disabled:opacity-40"
      title="Den letzten Schritt zurücknehmen (Strg+Z)"
      :disabled="!store.canUndo"
      data-test="undo"
      @click="store.undo()"
    >
      ↶ Rückgängig
    </button>
    <button
      class="btn disabled:opacity-40"
      title="Den zurückgenommenen Schritt wiederherstellen (Strg+Umschalt+Z oder Strg+Y)"
      :disabled="!store.canRedo"
      data-test="redo"
      @click="store.redo()"
    >
      ↷ Wiederholen
    </button>

    <span class="basis-full text-sm text-neutral-600" data-test="status">{{ store.status }}</span>
  </header>
</template>
