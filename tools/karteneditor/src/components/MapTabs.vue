<script setup>
import { RouterLink, useRouter } from "vue-router";

import { useEditorStore } from "../stores/editor.js";

/** Die Reiter der Karten in der Datei, jede mit ihrer eigenen Adresse. */
const store = useEditorStore();
const router = useRouter();

function add() {
  router.push(`/karte/${store.addMap()}`);
}
</script>

<template>
  <nav class="flex flex-wrap items-center gap-1 border-b border-neutral-800 pb-2" data-test="tabs">
    <RouterLink
      v-for="(map, index) in store.project.maps"
      :key="index"
      :to="`/karte/${index}`"
      class="rounded-md px-3 py-1 text-sm"
      :class="
        index === store.current
          ? 'bg-neutral-800 text-neutral-100'
          : 'text-neutral-400 hover:bg-neutral-900 hover:text-neutral-200'
      "
      data-test="tab"
    >
      {{ map.zcoord || `Karte ${index + 1}` }}
    </RouterLink>
    <button class="btn btn-ghost" data-test="add-map" @click="add">+ Karte</button>
  </nav>
</template>
