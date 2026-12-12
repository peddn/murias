<script setup>
import { computed, ref } from "vue";

import { formatDelay } from "../lib/format.js";
import { useEditorStore } from "../stores/editor.js";
import PrototypeSelect from "./PrototypeSelect.vue";

/**
 * Die Bestände der Datei: je Bestand eine Zeile (Revier, Gegner oder Vorkommen,
 * Sollzahl, Wartezeit), zum Bearbeiten aufzuklappen.
 */
const store = useEditorStore();
const open = ref(null);

const names = computed(() => new Map(store.prototypes.map((entry) => [entry.key, entry.name])));

function add() {
  open.value = store.addStock(store.territoryBrush || store.territories[0] || "");
}

function remove(index) {
  store.removeStock(index);
  open.value = null;
}

/** Eine Zahl aus einem Eingabefeld; leer bleibt leer, damit die Hinweise es melden. */
function number(event) {
  const text = event.target.value.trim();
  return text === "" ? "" : Number(text);
}
</script>

<template>
  <section class="panel" data-test="stocks">
    <div class="flex items-center justify-between gap-2">
      <h2 class="panel-title">
        Bestände <span class="font-normal text-neutral-500">({{ store.project.stocks.length }})</span>
      </h2>
      <button class="btn" data-test="stock-add" @click="add">+ Bestand</button>
    </div>
    <p class="text-xs text-neutral-500">
      Wie viele Gegner oder Vorkommen einer Art in einem Revier sein sollen, und wann ein getöteter oder
      abgebauter ersetzt ist.
    </p>
    <ul class="mt-2 divide-y divide-neutral-800 rounded-md border border-neutral-800">
      <li v-for="(stock, index) in store.project.stocks" :key="index" data-test="stock">
        <button
          class="flex w-full items-center gap-2 px-2 py-1.5 text-left text-sm hover:bg-neutral-800"
          data-test="stock-toggle"
          @click="open = open === index ? null : index"
        >
          <span class="w-3 text-neutral-500">{{ open === index ? "▾" : "▸" }}</span>
          <span
            class="inline-block h-3 w-3 shrink-0 rounded-sm border"
            :style="{
              background: store.territoryColors.get(stock.territory)?.fill,
              borderColor: store.territoryColors.get(stock.territory)?.border ?? '#525252',
            }"
          ></span>
          <span class="truncate text-neutral-200">
            {{ stock.territory || "(kein Revier)" }} ·
            {{ names.get(stock.prototype) || stock.prototype || "(keine Art)" }} ·
            {{ stock.count }}
          </span>
          <span class="ml-auto shrink-0 text-neutral-500">{{ formatDelay(stock.delay) }}</span>
        </button>
        <div v-if="open === index" class="space-y-1 bg-neutral-950/60 px-2 pt-1 pb-2">
          <label class="label mt-1" :for="`stock-territory-${index}`">Revier</label>
          <select :id="`stock-territory-${index}`" v-model="stock.territory" class="field" data-test="stock-territory">
            <option value="">(wählen)</option>
            <option v-for="name in store.territories" :key="name" :value="name">{{ name }}</option>
          </select>
          <label class="label">Gegner oder Vorkommen</label>
          <PrototypeSelect v-model="stock.prototype" test-id="stock-prototype" />
          <div class="grid grid-cols-2 gap-2">
            <label class="block">
              <span class="label">Sollzahl</span>
              <input
                class="field"
                type="number"
                min="0"
                :value="stock.count"
                data-test="stock-count"
                @input="stock.count = number($event)"
              />
            </label>
            <label class="block">
              <span class="label">Wartezeit (Sekunden)</span>
              <input
                class="field"
                type="number"
                min="0"
                :value="stock.delay"
                data-test="stock-delay"
                @input="stock.delay = number($event)"
              />
            </label>
          </div>
          <p class="text-xs text-neutral-500">
            Ein getöteter Gegner oder abgebautes Vorkommen ist {{ formatDelay(stock.delay) || "…" }} später ersetzt, in einem Raum des
            Reviers, in dem gerade kein Spieler steht.
          </p>
          <button class="btn btn-danger mt-1" data-test="stock-remove" @click="remove(index)">Bestand entfernen</button>
        </div>
      </li>
      <li v-if="!store.project.stocks.length" class="px-2 py-1 text-sm text-neutral-500">
        Noch keine. Erst ein Revier auf Räume malen, dann hier einen Bestand dafür anlegen.
      </li>
    </ul>
  </section>
</template>
