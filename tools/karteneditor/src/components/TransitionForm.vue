<script setup>
import { computed } from "vue";

import { TRANSITIONS } from "../lib/karten.js";
import { useEditorStore } from "../stores/editor.js";

/** Die Felder des gewählten Übergangs: sein Zeichen und sein Ziel. */
const props = defineProps({ transition: { type: Object, required: true } });

const store = useEditorStore();

/** Alle Räume der anderen Karten, als Ziele zur Auswahl. */
const targets = computed(() => {
  const found = [];
  store.project.maps.forEach((map, index) => {
    if (index === store.current) return;
    for (const room of map.rooms) {
      found.push({
        value: `${index},${room.x},${room.y}`,
        label: `${map.zcoord} (${room.x}, ${room.y}) ${room.key}`,
        zcoord: map.zcoord,
        x: room.x,
        y: room.y,
      });
    }
  });
  return found;
});

const chosen = computed({
  get() {
    const target = props.transition.target;
    if (!target) return "";
    const match = targets.value.find(
      (entry) => entry.zcoord === target.zcoord && entry.x === target.x && entry.y === target.y,
    );
    return match ? match.value : "";
  },
  set(value) {
    if (!value) return store.setTarget(props.transition, null);
    const [map, x, y] = value.split(",").map(Number);
    store.setTarget(props.transition, { map, x, y });
  },
});
</script>

<template>
  <section class="panel" data-test="transition-form">
    <h2 class="panel-title">Übergang ({{ transition.x }}, {{ transition.y }})</h2>
    <label class="label">
      Zeichen auf der Karte
      <select v-model="props.transition.symbol" class="field" data-test="transition-symbol">
        <option v-for="symbol in TRANSITIONS" :key="symbol" :value="symbol">{{ symbol }}</option>
      </select>
    </label>
    <label class="label">
      Man kommt an in
      <select v-model="chosen" class="field" data-test="transition-target">
        <option value="">(kein Ziel)</option>
        <option v-for="target in targets" :key="target.value" :value="target.value">
          {{ target.label }}
        </option>
      </select>
    </label>
  </section>
</template>
