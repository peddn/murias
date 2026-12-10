<script setup>
import { useEditorStore } from "../stores/editor.js";

/**
 * Die Zeile unter der Kopfzeile: welche Datei offen ist, ob etwas
 * ungespeichert ist, die letzte Meldung und die Ausgabe der Befehle beim
 * Ins-Spiel-Bringen.
 */
const store = useEditorStore();
</script>

<template>
  <div class="border-b border-neutral-800 bg-neutral-950 px-4 py-1.5 text-sm">
    <div class="flex flex-wrap items-baseline gap-x-3">
      <span class="text-neutral-400" data-test="filename">
        {{ store.serverName ? `${store.serverName}.json` : "noch nicht auf dem Server" }}
      </span>
      <span v-if="store.dirty" class="text-amber-400" data-test="dirty">● ungespeichert</span>
      <span class="text-neutral-300" data-test="status">{{ store.status }}</span>
    </div>
    <details v-if="store.output" class="mt-1" data-test="output">
      <summary class="cursor-pointer text-neutral-400 hover:text-neutral-200">Ausgabe der Befehle</summary>
      <pre
        class="mt-1 max-h-64 overflow-auto rounded-md border border-neutral-800 bg-neutral-900 p-2 text-xs whitespace-pre-wrap text-neutral-300"
        >{{ store.output }}</pre
      >
    </details>
  </div>
</template>
