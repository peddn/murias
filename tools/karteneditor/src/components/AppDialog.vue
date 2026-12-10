<script setup>
import { nextTick, ref, watch } from "vue";

import { useDialogStore } from "../stores/dialog.js";

/**
 * Das Fenster für Rückfragen (`stores/dialog.js`). Escape oder ein Klick
 * neben das Fenster brechen ab; Enter im Eingabefeld bestätigt.
 */
const dialog = useDialogStore();
const box = ref(null);
const input = ref(null);

const STYLES = { primary: "btn btn-primary", danger: "btn btn-danger", plain: "btn" };

// Der Fokus geht ins Eingabefeld, sonst auf die vorgeschlagene Antwort. Wo
// etwas gelöscht oder überschrieben würde, ist das „Abbrechen“.
watch(
  () => dialog.current,
  async (question) => {
    if (!question) return;
    await nextTick();
    if (input.value) return input.value.select();
    box.value?.querySelector("[data-default]")?.focus();
  },
);

function isDefault(choice) {
  const primary = dialog.current.choices.find((entry) => entry.kind === "primary");
  return primary ? choice === primary : choice === dialog.current.choices[0];
}
</script>

<template>
  <div
    v-if="dialog.current"
    class="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
    data-test="dialog"
    @mousedown.self="dialog.cancel()"
    @keydown.esc.prevent="dialog.cancel()"
  >
    <div
      ref="box"
      role="dialog"
      aria-modal="true"
      aria-labelledby="dialog-title"
      class="w-full max-w-md rounded-lg border border-neutral-700 bg-neutral-900 p-5 shadow-2xl"
    >
      <h2 id="dialog-title" class="text-base font-semibold text-neutral-100" data-test="dialog-title">
        {{ dialog.current.title }}
      </h2>
      <p
        v-if="dialog.current.message"
        class="mt-2 text-sm whitespace-pre-line text-neutral-300"
        data-test="dialog-message"
      >
        {{ dialog.current.message }}
      </p>
      <form v-if="dialog.current.input" class="mt-3" @submit.prevent="dialog.answer(true)">
        <label class="label" for="dialog-input">{{ dialog.current.input.label }}</label>
        <input
          id="dialog-input"
          ref="input"
          v-model="dialog.current.input.value"
          class="field"
          type="text"
          autocomplete="off"
          data-test="dialog-input"
        />
        <p v-if="dialog.current.input.error" class="mt-1 text-sm text-red-300" data-test="dialog-error">
          {{ dialog.current.input.error }}
        </p>
      </form>
      <div class="mt-5 flex flex-wrap justify-end gap-2">
        <button
          v-for="choice in dialog.current.choices"
          :key="choice.label"
          :class="STYLES[choice.kind]"
          :data-default="isDefault(choice) || null"
          :data-test="`dialog-${choice.label}`"
          @click="dialog.answer(choice.value)"
        >
          {{ choice.label }}
        </button>
      </div>
    </div>
  </div>
</template>
