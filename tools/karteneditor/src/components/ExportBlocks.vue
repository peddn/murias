<script setup>
import { computed } from "vue";

import { copyText } from "../lib/files.js";
import { mapBlock, roomsBlock, transitionsBlock } from "../lib/karten.js";
import { useEditorStore } from "../stores/editor.js";

/** Die Blöcke für die Python-Datei der Karten, zum Kopieren. */
const store = useEditorStore();

const blocks = computed(() => [
  { id: "map", label: "Zeichnung", text: mapBlock(store.map) },
  { id: "rooms", label: "Räume", text: roomsBlock(store.map) },
  { id: "transitions", label: "Übergänge aller Karten", text: transitionsBlock(store.project) },
]);

async function copy(text) {
  await copyText(text);
  store.say("Kopiert.");
}
</script>

<template>
  <section class="panel">
    <h2 class="panel-title">Blöcke für die Python-Datei</h2>
    <div v-for="block in blocks" :key="block.id" class="mt-2">
      <div class="flex items-center justify-between text-sm">
        {{ block.label }}
        <button class="btn" :data-test="`copy-${block.id}`" @click="copy(block.text)">Kopieren</button>
      </div>
      <textarea
        class="field mt-1 font-mono text-xs whitespace-pre"
        rows="9"
        readonly
        wrap="off"
        :value="block.text"
        :data-test="`out-${block.id}`"
      ></textarea>
    </div>
  </section>
</template>
