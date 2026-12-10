<script setup>
import { useEditorStore } from "../stores/editor.js";

const store = useEditorStore();
</script>

<template>
  <section>
    <h2 class="mt-4 mb-1 text-sm font-bold">Hinweise</h2>
    <ul class="list-disc pl-5 text-sm" data-test="problems">
      <li v-for="problem in store.problems" :key="problem">{{ problem }}</li>
      <li v-if="!store.problems.length">Keine.</li>
    </ul>
  </section>
</template>
