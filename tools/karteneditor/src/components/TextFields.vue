<script setup>
import { ref } from "vue";

import { useEditorStore } from "../stores/editor.js";
import DetailList from "./DetailList.vue";

/**
 * Name, Beschreibung und Einzelheiten: gleich für einen Raum und eine
 * Vorlage. Was ein Raum von seiner Vorlage übernimmt, steht grau im leeren
 * Feld.
 */
const props = defineProps({
  /** Der Raum oder die Vorlage. */
  holder: { type: Object, required: true },
  /** Name aus der Vorlage, wenn der Raum keinen eigenen hat. */
  inheritedKey: { type: String, default: "" },
  /** Beschreibung aus der Vorlage, wenn der Raum keine eigene hat. */
  inheritedDesc: { type: String, default: "" },
});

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

defineExpose({
  /** Legt eine Einzelheit an und klappt sie auf. */
  addDetail: (words, text) => details.value.add(words, text),
});
</script>

<template>
  <div>
    <label class="label" for="text-key">
      Name
      <span v-if="inheritedKey" class="font-normal text-neutral-500">– leer: aus der Vorlage</span>
    </label>
    <input
      id="text-key"
      v-model="props.holder.key"
      class="field"
      type="text"
      :placeholder="inheritedKey"
      data-test="room-key"
    />
    <label class="label" for="text-desc">
      Beschreibung
      <span class="font-normal text-neutral-500">
        – {{ inheritedDesc ? "leer: aus der Vorlage" : "eine Leerzeile trennt Absätze" }}
      </span>
    </label>
    <textarea
      id="text-desc"
      ref="desc"
      v-model="props.holder.desc"
      class="field"
      rows="8"
      :placeholder="inheritedDesc"
      data-test="room-desc"
    ></textarea>
    <button
      class="btn btn-ghost mt-1"
      title="Ein Wort in der Beschreibung markieren, dann hier klicken"
      data-test="detail-from-selection"
      @mousedown.prevent
      @click="detailFromSelection"
    >
      Markiertes Wort als Einzelheit
    </button>
    <DetailList ref="details" :holder="holder" :desc="holder.desc.trim() ? holder.desc : inheritedDesc" />
  </div>
</template>
