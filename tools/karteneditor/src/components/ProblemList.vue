<script setup>
import { useEditorStore } from "../stores/editor.js";

/** Was an der Datei noch nicht stimmt. */
const store = useEditorStore();
</script>

<template>
  <section class="panel">
    <h2 class="panel-title">
      Hinweise
      <span v-if="store.problems.length" class="ml-1 font-normal text-amber-400">({{ store.problems.length }})</span>
    </h2>
    <ul class="space-y-0.5 text-sm" data-test="problems">
      <li v-for="problem in store.problems" :key="problem" class="text-neutral-300">
        <span class="mr-1 text-amber-400">•</span>{{ problem }}
      </li>
      <li v-if="!store.problems.length" class="text-neutral-500">Keine.</li>
    </ul>
  </section>
</template>
