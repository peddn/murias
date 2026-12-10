<script setup>
import { computed, ref, watch } from "vue";

import { detailHints } from "../lib/karten.js";
import { useEditorStore } from "../stores/editor.js";
import DetailItem from "./DetailItem.vue";

/**
 * Die Einzelheiten eines Raums als Liste: je Einzelheit eine Zeile mit ihren
 * Wörtern und dem Anfang des Textes. Immer höchstens eine ist zum
 * Bearbeiten aufgeklappt.
 */
const props = defineProps({ room: { type: Object, required: true } });

const store = useEditorStore();
const open = ref(null);
const hints = computed(() => detailHints(props.room));

// ein anderer Raum: nichts ist aufgeklappt
watch(
  () => props.room,
  () => (open.value = null),
);

function add(words = "") {
  open.value = store.addDetail(props.room, words);
}

function remove(index) {
  store.removeDetail(props.room, index);
  open.value = null;
}

defineExpose({ add });
</script>

<template>
  <section data-test="details">
    <div class="mt-3 flex items-center justify-between gap-2">
      <h3 class="text-sm font-medium">Einzelheiten ({{ room.details.length }})</h3>
      <button class="btn shrink-0 whitespace-nowrap" data-test="detail-add" @click="add()">
        + Einzelheit
      </button>
    </div>
    <p class="text-sm text-neutral-500">Was man mit „schau &lt;wort&gt;“ ansieht.</p>
    <ul class="mt-1 divide-y divide-neutral-200 rounded border border-neutral-300">
      <DetailItem
        v-for="(detail, index) in room.details"
        :key="index"
        :room="room"
        :detail="detail"
        :hint="hints[index]"
        :open="open === index"
        @toggle="open = open === index ? null : index"
        @remove="remove(index)"
      />
      <li v-if="!room.details.length" class="px-2 py-1 text-sm text-neutral-500">Noch keine.</li>
    </ul>
  </section>
</template>
