<script setup>
import { computed, ref, watch } from "vue";

import { detailHints } from "../lib/karten.js";
import { useEditorStore } from "../stores/editor.js";
import DetailItem from "./DetailItem.vue";

/**
 * Die Einzelheiten eines Raums oder einer Vorlage als Liste: je Einzelheit
 * eine Zeile mit ihren Wörtern und dem Anfang des Textes. Immer höchstens
 * eine ist zum Bearbeiten aufgeklappt.
 */
const props = defineProps({
  holder: { type: Object, required: true },
  /** Die Beschreibung, in der die Wörter vorkommen sollten. */
  desc: { type: String, default: "" },
});

const store = useEditorStore();
const open = ref(null);
const hints = computed(() => detailHints(props.holder, props.desc));

// ein anderer Raum: nichts ist aufgeklappt
watch(
  () => props.holder,
  () => (open.value = null),
);

/** Legt eine Einzelheit an und klappt sie auf. */
function add(words = "", text = "") {
  open.value = store.addDetail(props.holder, words, text);
}

function remove(index) {
  store.removeDetail(props.holder, index);
  open.value = null;
}

defineExpose({ add });
</script>

<template>
  <section data-test="details">
    <div class="mt-4 flex items-center justify-between gap-2">
      <h3 class="text-sm font-medium text-neutral-200">
        Einzelheiten <span class="text-neutral-500">({{ holder.details.length }})</span>
      </h3>
      <button class="btn" data-test="detail-add" @click="add()">+ Einzelheit</button>
    </div>
    <p class="text-xs text-neutral-500">Was man mit „schau &lt;wort&gt;“ ansieht.</p>
    <ul class="mt-1 divide-y divide-neutral-800 rounded-md border border-neutral-800">
      <DetailItem
        v-for="(detail, index) in holder.details"
        :key="index"
        :holder="holder"
        :detail="detail"
        :hint="hints[index]"
        :open="open === index"
        @toggle="open = open === index ? null : index"
        @remove="remove(index)"
      />
      <li v-if="!holder.details.length" class="px-2 py-1 text-sm text-neutral-500">Noch keine.</li>
    </ul>
  </section>
</template>
