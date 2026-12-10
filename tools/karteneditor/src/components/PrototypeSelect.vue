<script setup>
import { computed } from "vue";

import { useEditorStore } from "../stores/editor.js";

/**
 * Die Wahl einer Gegnerart (des Prototyps) für Bestände und feste Gegner.
 * Kennt der Editor die Arten nicht, weil der Server sie nicht geliefert
 * hat, ist es ein Textfeld.
 */
const props = defineProps({ modelValue: { type: String, default: "" }, testId: { type: String, required: true } });
const emit = defineEmits(["update:modelValue"]);
const store = useEditorStore();

const unknown = computed(
  () => props.modelValue && !store.prototypes.some((entry) => entry.key === props.modelValue),
);
</script>

<template>
  <select
    v-if="store.prototypes.length"
    class="field"
    :value="modelValue"
    :data-test="testId"
    @change="emit('update:modelValue', $event.target.value)"
  >
    <option value="">(Gegnerart wählen)</option>
    <option v-if="unknown" :value="modelValue">{{ modelValue }} (gibt es nicht)</option>
    <option v-for="entry in store.prototypes" :key="entry.key" :value="entry.key">{{ entry.name }}</option>
  </select>
  <input
    v-else
    class="field"
    type="text"
    placeholder="Prototyp, etwa RATTE"
    :value="modelValue"
    :data-test="testId"
    @change="emit('update:modelValue', $event.target.value.trim().toUpperCase())"
  />
</template>
