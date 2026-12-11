<script setup>
import { computed } from "vue";

import { useEditorStore } from "../stores/editor.js";

/**
 * Was an der Datei noch nicht stimmt: die Hinweise der gezeigten Karte
 * (dazu die zur ganzen Datei, etwa zu Beständen und Vorlagen) oder alle.
 */
const store = useEditorStore();

const total = computed(() => store.problemEntries.length);
const hidden = computed(() => total.value - store.shownProblems.length);
</script>

<template>
  <section class="panel">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 class="panel-title">
        Hinweise
        <span v-if="store.shownProblems.length" class="ml-1 font-normal text-amber-400">
          ({{ store.shownProblems.length }})
        </span>
      </h2>
      <div class="flex items-center gap-1 text-sm">
        <button
          class="btn btn-ghost"
          :class="{ 'btn-active': store.problemScope === 'map' }"
          title="Hinweise zu dieser Karte und zur ganzen Datei"
          data-test="problems-map"
          @click="store.problemScope = 'map'"
        >
          Diese Karte
        </button>
        <button
          class="btn btn-ghost"
          :class="{ 'btn-active': store.problemScope === 'all' }"
          title="Hinweise zu allen Karten der Datei"
          data-test="problems-all"
          @click="store.problemScope = 'all'"
        >
          Alle ({{ total }})
        </button>
      </div>
    </div>
    <ul class="space-y-0.5 text-sm" data-test="problems">
      <li v-for="problem in store.shownProblems" :key="problem.text" class="text-neutral-300">
        <span class="mr-1 text-amber-400">•</span>{{ problem.text }}
      </li>
      <li v-if="!store.shownProblems.length" class="text-neutral-500">Keine.</li>
    </ul>
    <p v-if="hidden" class="mt-1 text-xs text-neutral-500" data-test="problems-hidden">
      {{ hidden }} weitere auf anderen Karten.
    </p>
  </section>
</template>
