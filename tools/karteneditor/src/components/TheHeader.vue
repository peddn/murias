<script setup>
import { computed, ref, watch } from "vue";

import { useFileActions } from "../composables/fileActions.js";
import { useEditorStore } from "../stores/editor.js";

/**
 * Die Kopfzeile: links die Datei auf dem Server (laden, speichern, ins
 * Spiel bringen), dann Rückgängig und Wiederholen, rechts das Ein- und
 * Ausführen als Datei auf dem eigenen Rechner.
 */
const store = useEditorStore();
const actions = useFileActions();

/** Die in der Liste gewählte Datei auf dem Server. */
const chosen = ref(store.serverName);
watch(
  () => store.serverName,
  (name) => (chosen.value = name),
);

/** Warum der Knopf „Ins Spiel bringen“ gerade nicht geht, oder was er tut. */
const publishTitle = computed(() => {
  if (!store.mayPublish) return "Nur mit der Berechtigung Developer: Der Server lädt dabei neu.";
  if (!store.serverName) return "Erst auf dem Server speichern.";
  if (!store.publishable) {
    return `Zu ${store.serverName}.json gibt es kein Kartenmodul world/nereid/${store.serverName}.py.`;
  }
  return "Speichert, falls nötig, führt evennia xyzgrid add und spawn aus und lädt den Server neu.";
});
</script>

<template>
  <header class="flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-neutral-800 bg-neutral-900 px-4 py-2">
    <h1 class="text-sm font-semibold tracking-wide text-neutral-100">Karteneditor</h1>

    <div class="flex items-center gap-1.5">
      <select v-model="chosen" class="field w-48" title="Kartendatei auf dem Server" data-test="server-file">
        <option value="">(Datei wählen)</option>
        <option v-for="file in store.files" :key="file.name" :value="file.name" :disabled="Boolean(file.error)">
          {{ file.name }}{{ file.error ? " (nicht lesbar)" : ` (${file.maps.length})` }}
        </option>
      </select>
      <button class="btn" :disabled="store.publishing" data-test="server-load" @click="actions.loadFromServer(chosen)">
        Laden
      </button>
    </div>

    <div class="flex items-center gap-1.5">
      <button
        class="btn"
        :class="{ 'btn-primary': store.dirty }"
        :disabled="store.publishing"
        data-test="server-save"
        @click="actions.save()"
      >
        Speichern
      </button>
      <button
        class="btn"
        :title="publishTitle"
        :disabled="!store.mayPublish || !store.publishable || store.publishing"
        data-test="publish"
        @click="actions.bringIntoGame()"
      >
        {{ store.publishing ? "Wird ins Spiel gebracht …" : "Ins Spiel bringen" }}
      </button>
    </div>

    <div class="flex items-center gap-1">
      <button
        class="btn btn-ghost"
        title="Den letzten Schritt zurücknehmen (Strg+Z)"
        :disabled="!store.canUndo"
        data-test="undo"
        @click="store.undo()"
      >
        ↶ Rückgängig
      </button>
      <button
        class="btn btn-ghost"
        title="Den zurückgenommenen Schritt wiederherstellen (Strg+Umschalt+Z oder Strg+Y)"
        :disabled="!store.canRedo"
        data-test="redo"
        @click="store.redo()"
      >
        ↷ Wiederholen
      </button>
    </div>

    <div class="ml-auto flex items-center gap-1">
      <button
        class="btn btn-ghost"
        title="Eine Kartendatei vom eigenen Rechner einlesen"
        data-test="import"
        @click="actions.importFile()"
      >
        Datei einlesen …
      </button>
      <button
        class="btn btn-ghost"
        title="Den Stand als Datei auf den eigenen Rechner holen"
        data-test="export"
        @click="actions.exportFile()"
      >
        Als Datei holen
      </button>
      <button class="btn btn-ghost" title="Mit einer leeren Karte beginnen" data-test="new" @click="actions.startOver()">
        Neu
      </button>
    </div>
  </header>
</template>
