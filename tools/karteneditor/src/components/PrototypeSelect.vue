<script setup>
import { computed } from "vue";

import { useEditorStore } from "../stores/editor.js";

/**
 * Die Wahl eines Prototyps: eines Gegners oder Vorkommens für Bestände und feste Gegner
 * (`kind` "mob") oder eines Dings für feste Dinge (`kind` "item"). Kennt
 * der Editor die Liste nicht, weil der Server sie nicht geliefert hat, ist
 * es ein Textfeld.
 */
const props = defineProps({
  modelValue: { type: String, default: "" },
  testId: { type: String, required: true },
  kind: { type: String, default: "mob" },
});
const emit = defineEmits(["update:modelValue"]);
const store = useEditorStore();

const list = computed(() => (props.kind === "item" ? store.items : store.prototypes));
const choose = computed(() => (props.kind === "item" ? "(Ding wählen)" : "(Gegner oder Vorkommen wählen)"));
const example = computed(() => (props.kind === "item" ? "Prototyp, etwa DOLCH" : "Prototyp, etwa RATTE"));
/** Dinge heißen oft gleich (mehrere „Schlüssel“); darum steht bei ihnen der Prototyp dabei. */
function label(entry) {
  return props.kind === "item" ? `${entry.name} (${entry.key})` : entry.name;
}
const unknown = computed(() => props.modelValue && !list.value.some((entry) => entry.key === props.modelValue));
</script>

<template>
  <select
    v-if="list.length"
    class="field"
    :value="modelValue"
    :data-test="testId"
    @change="emit('update:modelValue', $event.target.value)"
  >
    <option value="">{{ choose }}</option>
    <option v-if="unknown" :value="modelValue">{{ modelValue }} (gibt es nicht)</option>
    <option v-for="entry in list" :key="entry.key" :value="entry.key">{{ label(entry) }}</option>
  </select>
  <input
    v-else
    class="field"
    type="text"
    :placeholder="example"
    :value="modelValue"
    :data-test="testId"
    @change="emit('update:modelValue', $event.target.value.trim().toUpperCase())"
  />
</template>
