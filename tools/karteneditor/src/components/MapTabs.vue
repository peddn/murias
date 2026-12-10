<script setup>
import { RouterLink, useRouter } from "vue-router";

import { useEditorStore } from "../stores/editor.js";

const store = useEditorStore();
const router = useRouter();

function add() {
  router.push(`/karte/${store.addMap()}`);
}
</script>

<template>
  <nav class="flex flex-wrap items-center gap-1" data-test="tabs">
    <RouterLink
      v-for="(map, index) in store.project.maps"
      :key="index"
      :to="`/karte/${index}`"
      class="btn"
      :class="{ 'btn-active': index === store.current }"
      data-test="tab"
    >
      {{ map.zcoord || `Karte ${index + 1}` }}
    </RouterLink>
    <button class="btn" data-test="add-map" @click="add">+ Karte</button>
  </nav>
</template>
