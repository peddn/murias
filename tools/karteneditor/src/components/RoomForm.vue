<script setup>
import { ref } from "vue";

import { useEditorStore } from "../stores/editor.js";
import DetailList from "./DetailList.vue";

/** Die Felder des gewählten Raums: Name, Beschreibung, Einzelheiten. */
const props = defineProps({ room: { type: Object, required: true } });

const store = useEditorStore();
const desc = ref(null);
const details = ref(null);

/** Macht aus dem in der Beschreibung markierten Wort eine Einzelheit. */
function detailFromSelection() {
  const area = desc.value;
  const word = area.value.slice(area.selectionStart, area.selectionEnd).trim();
  if (!word) return store.say("Erst in der Beschreibung ein Wort markieren.");
  if (word.includes("\n")) return store.say("Die Markierung geht über mehrere Zeilen.");
  details.value.add(word);
}
</script>

<template>
  <section class="panel" data-test="room-form">
    <h2 class="panel-title">Raum ({{ room.x }}, {{ room.y }})</h2>
    <label class="label">
      Name
      <input v-model="props.room.key" class="field" type="text" data-test="room-key" />
    </label>
    <label class="label">
      Beschreibung
      <span class="font-normal text-neutral-500">(eine Leerzeile trennt Absätze)</span>
      <textarea
        ref="desc"
        v-model="props.room.desc"
        class="field"
        rows="8"
        data-test="room-desc"
      ></textarea>
    </label>
    <button
      class="btn mt-1"
      title="Ein Wort in der Beschreibung markieren, dann hier klicken"
      data-test="detail-from-selection"
      @mousedown.prevent
      @click="detailFromSelection"
    >
      Markiertes Wort als Einzelheit
    </button>
    <DetailList ref="details" :room="room" />
  </section>
</template>
