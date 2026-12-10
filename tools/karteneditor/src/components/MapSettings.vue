<script setup>
import { useRouter } from "vue-router";

import { useDialogStore } from "../stores/dialog.js";
import { useEditorStore } from "../stores/editor.js";

/** Name der gezeigten Karte, Verschieben und Löschen. */
const store = useEditorStore();
const dialog = useDialogStore();
const router = useRouter();

async function remove() {
  if (store.project.maps.length === 1) return store.deleteMap();
  const sure = await dialog.confirm({
    title: `Die Karte „${store.map.zcoord}“ löschen?`,
    message:
      "Ist sie schon im Spiel, nimm sie dort vorher heraus: evennia xyzgrid delete " +
      `${store.map.zcoord}. Sonst scheitert das XYZGrid beim nächsten Neuladen an ihr.`,
    confirm: "Löschen",
    danger: true,
  });
  if (!sure) return;
  // erst die Adresse wechseln, dann löschen: Sonst zeigt die Adresse kurz
  // auf eine Karte, die es nicht mehr gibt
  const index = store.current;
  await router.push("/karte/0");
  store.deleteMap(index);
}
</script>

<template>
  <div class="flex flex-wrap items-center gap-x-5 gap-y-2">
    <label class="flex items-center gap-2 text-sm">
      <span class="group-label">Karte</span>
      <input
        class="field w-48"
        type="text"
        title="Name der Karte im Spiel: Kleinbuchstaben, Ziffern und _"
        data-test="zcoord"
        :value="store.map.zcoord"
        @input="store.renameMap($event.target.value)"
      />
    </label>
    <div class="flex items-center gap-1">
      <span class="group-label">Verschieben</span>
      <button class="btn btn-ghost" title="nach Westen" data-test="shift-w" @click="store.shift(-1, 0)">←</button>
      <button class="btn btn-ghost" title="nach Osten" data-test="shift-e" @click="store.shift(1, 0)">→</button>
      <button class="btn btn-ghost" title="nach Norden" data-test="shift-n" @click="store.shift(0, 1)">↑</button>
      <button class="btn btn-ghost" title="nach Süden" data-test="shift-s" @click="store.shift(0, -1)">↓</button>
    </div>
    <button class="btn btn-danger ml-auto" data-test="delete-map" @click="remove">Karte löschen</button>
  </div>
</template>
