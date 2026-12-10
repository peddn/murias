<script setup>
import { ref } from "vue";

import { useEditorStore } from "../stores/editor.js";

/**
 * Eine Einzelheit: zugeklappt eine Zeile, aufgeklappt mit ihren Wörtern als
 * einzelne Marken und dem Textfeld.
 */
const props = defineProps({
  /** Der Raum oder die Vorlage, zu dem sie gehört. */
  holder: { type: Object, required: true },
  detail: { type: Object, required: true },
  /** Was an ihr auffällt, aus `detailHints`. */
  hint: { type: Object, required: true },
  open: { type: Boolean, default: false },
});
defineEmits(["toggle", "remove"]);

const store = useEditorStore();
const entry = ref("");

/** Übernimmt, was im Eingabefeld steht, als Wort oder Wörter. */
function commit() {
  if (!entry.value.trim()) return;
  store.addWords(props.holder, props.detail, entry.value);
  entry.value = "";
}

/** Ein Komma schließt ein Wort ab, wie Enter. */
function onInput() {
  if (entry.value.includes(",")) commit();
}

/** Rücktaste im leeren Feld nimmt das letzte Wort wieder weg. */
function onBackspace() {
  if (!entry.value && props.detail.words.length) {
    store.removeWord(props.detail, props.detail.words.at(-1));
  }
}
</script>

<template>
  <li data-test="detail" :data-open="open">
    <button
      class="flex w-full items-baseline gap-2 px-2 py-1.5 text-left text-sm hover:bg-neutral-800"
      data-test="detail-toggle"
      @click="$emit('toggle')"
    >
      <span class="w-3 text-neutral-500">{{ open ? "▾" : "▸" }}</span>
      <span class="shrink-0 font-medium text-neutral-100" data-test="detail-summary">
        {{ detail.words.join(", ") || "(kein Wort)" }}
      </span>
      <span class="truncate text-neutral-500">{{ detail.text }}</span>
      <span
        v-if="hint.problems.length"
        class="ml-auto shrink-0 text-red-400"
        :title="hint.problems.join(' ')"
        data-test="detail-problem"
        >●</span
      >
      <span
        v-else-if="hint.unmentioned"
        class="ml-auto shrink-0 text-amber-400"
        title="Keines der Wörter kommt in der Beschreibung vor."
        data-test="detail-unmentioned"
        >○</span
      >
    </button>

    <div v-if="open" class="space-y-2 bg-neutral-950/60 px-2 pt-1 pb-2">
      <div>
        <span class="label mt-1">Wörter</span>
        <div
          class="flex flex-wrap items-center gap-1 rounded-md border border-neutral-700 bg-neutral-950 px-1 py-1 focus-within:border-neutral-400"
        >
          <span
            v-for="word in detail.words"
            :key="word"
            class="flex items-center gap-1 rounded bg-neutral-700 px-1.5 text-sm text-neutral-100"
            data-test="word"
          >
            {{ word }}
            <button
              class="text-neutral-400 hover:text-white"
              :title="`„${word}“ entfernen`"
              data-test="word-remove"
              @click="store.removeWord(detail, word)"
            >
              ×
            </button>
          </span>
          <input
            v-model="entry"
            class="min-w-24 flex-1 bg-transparent px-1 text-sm text-neutral-100 outline-none placeholder:text-neutral-500"
            type="text"
            placeholder="Wort, dann Enter"
            data-test="word-input"
            @input="onInput"
            @keydown.enter.prevent="commit"
            @keydown.backspace="onBackspace"
            @blur="commit"
          />
        </div>
      </div>
      <label class="block">
        <span class="label mt-1">Text</span>
        <textarea v-model="detail.text" class="field" rows="3" data-test="detail-text"></textarea>
      </label>
      <ul v-if="hint.problems.length || hint.unmentioned" class="text-sm">
        <li v-for="problem in hint.problems" :key="problem" class="text-red-300">{{ problem }}</li>
        <li v-if="hint.unmentioned" class="text-amber-300">
          Keines der Wörter kommt in der Beschreibung vor; ein Spieler findet diese Einzelheit kaum.
        </li>
      </ul>
      <button class="btn btn-danger" data-test="detail-remove" @click="$emit('remove')">Einzelheit entfernen</button>
    </div>
  </li>
</template>
