<script setup>
import { useRouter } from "vue-router";

import { useEditorStore } from "../stores/editor.js";

const store = useEditorStore();
const router = useRouter();

async function remove() {
  if (store.project.maps.length === 1) return store.deleteMap();
  if (!confirm(`Die Karte „${store.map.zcoord}“ löschen?`)) return;
  // erst die Adresse wechseln, dann löschen: Sonst zeigt die Adresse kurz
  // auf eine Karte, die es nicht mehr gibt
  const index = store.current;
  await router.push("/karte/0");
  store.deleteMap(index);
}
</script>

<template>
  <div class="flex flex-wrap items-end gap-3">
    <label class="text-sm">
      Name der Karte
      <input
        class="field w-44"
        type="text"
        data-test="zcoord"
        :value="store.map.zcoord"
        @input="store.renameMap($event.target.value)"
      />
    </label>
    <label class="text-sm">
      Vorsilbe der Blöcke
      <input v-model.trim="store.map.variable" class="field w-32" type="text" data-test="variable" />
    </label>
    <button class="btn" data-test="delete-map" @click="remove">Karte löschen</button>
    <div class="flex items-center gap-1 text-sm">
      Karte verschieben:
      <button class="btn" title="nach Westen" data-test="shift-w" @click="store.shift(-1, 0)">←</button>
      <button class="btn" title="nach Osten" data-test="shift-e" @click="store.shift(1, 0)">→</button>
      <button class="btn" title="nach Norden" data-test="shift-n" @click="store.shift(0, 1)">↑</button>
      <button class="btn" title="nach Süden" data-test="shift-s" @click="store.shift(0, -1)">↓</button>
    </div>
  </div>
</template>
