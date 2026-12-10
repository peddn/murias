<script setup>
import { ref } from "vue";

import { useEditorStore } from "../stores/editor.js";

/**
 * Eine Einzelheit: zugeklappt eine Zeile, aufgeklappt mit ihren Wörtern als
 * einzelne Marken und dem Textfeld.
 */
const props = defineProps({
  room: { type: Object, required: true },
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
  store.addWords(props.room, props.detail, entry.value);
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
      class="flex w-full items-baseline gap-2 px-2 py-1 text-left text-sm hover:bg-neutral-100"
      data-test="detail-toggle"
      @click="$emit('toggle')"
    >
      <span class="w-3 text-neutral-500">{{ open ? "▾" : "▸" }}</span>
      <span class="shrink-0 font-medium" data-test="detail-summary">
        {{ detail.words.join(", ") || "(kein Wort)" }}
      </span>
      <span class="truncate text-neutral-600">{{ detail.text }}</span>
      <span
        v-if="hint.problems.length"
        class="ml-auto shrink-0 text-red-700"
        :title="hint.problems.join(' ')"
        data-test="detail-problem"
        >●</span
      >
      <span
        v-else-if="hint.unmentioned"
        class="ml-auto shrink-0 text-amber-600"
        title="Keines der Wörter kommt in der Beschreibung des Raums vor."
        data-test="detail-unmentioned"
        >○</span
      >
    </button>

    <div v-if="open" class="space-y-2 bg-neutral-50 px-2 pt-1 pb-2">
      <div>
        <span class="text-sm">Wörter</span>
        <div
          class="flex flex-wrap items-center gap-1 rounded border border-neutral-400 bg-white px-1 py-1"
        >
          <span
            v-for="word in detail.words"
            :key="word"
            class="flex items-center gap-1 rounded bg-neutral-200 px-1.5 text-sm"
            data-test="word"
          >
            {{ word }}
            <button
              class="text-neutral-600 hover:text-black"
              :title="`„${word}“ entfernen`"
              data-test="word-remove"
              @click="store.removeWord(detail, word)"
            >
              ×
            </button>
          </span>
          <input
            v-model="entry"
            class="min-w-24 flex-1 px-1 text-sm outline-none"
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
      <label class="block text-sm">
        Text
        <textarea v-model="detail.text" class="field" rows="3" data-test="detail-text"></textarea>
      </label>
      <ul v-if="hint.problems.length || hint.unmentioned" class="text-sm">
        <li v-for="problem in hint.problems" :key="problem" class="text-red-700">{{ problem }}</li>
        <li v-if="hint.unmentioned" class="text-amber-700">
          Keines der Wörter kommt in der Beschreibung des Raums vor; ein Spieler findet diese
          Einzelheit kaum.
        </li>
      </ul>
      <button class="btn" data-test="detail-remove" @click="$emit('remove')">Einzelheit entfernen</button>
    </div>
  </li>
</template>
