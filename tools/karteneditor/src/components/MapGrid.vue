<script setup>
import { computed } from "vue";

import { SIZE } from "../lib/karten.js";
import { useEditorStore } from "../stores/editor.js";

const store = useEditorStore();
const FINE = 2 * SIZE - 1;

// breite Felder für Räume, schmale dazwischen für Wege
const tracks = Array.from({ length: FINE }, (_, index) => (index % 2 === 0 ? "30px" : "16px")).join(" ");
const gridStyle = {
  gridTemplateColumns: `22px ${tracks}`,
  gridTemplateRows: `${tracks} 18px`,
};

/** Die Zeilen des Gitters von Norden nach Süden, jede mit ihren Feldern. */
const rows = computed(() => {
  const taken = store.cells;
  const selected = store.selected;
  const result = [];
  for (let gy = FINE - 1; gy >= 0; gy--) {
    const row = [];
    for (let gx = 0; gx < FINE; gx++) {
      const symbol = taken.get(`${gx},${gy}`) ?? "";
      const node = gx % 2 === 0 && gy % 2 === 0;
      const kind = !node || !symbol ? "" : symbol === "#" ? "room" : /[A-Z]/.test(symbol) ? "transition" : "";
      row.push({
        gx,
        gy,
        node,
        kind,
        text: kind === "room" ? "" : symbol,
        selected: Boolean(kind && selected && selected.x === gx / 2 && selected.y === gy / 2),
        title: node ? `(${gx / 2}, ${gy / 2})` : "",
      });
    }
    result.push({ gy, row });
  }
  return result;
});

const columns = Array.from({ length: FINE }, (_, gx) => (gx % 2 === 0 ? gx / 2 : ""));
</script>

<template>
  <div class="grid select-none" :style="gridStyle" data-test="grid">
    <template v-for="{ gy, row } in rows" :key="gy">
      <div class="flex items-center justify-center text-[11px] text-neutral-500">
        {{ gy % 2 === 0 ? gy / 2 : "" }}
      </div>
      <div
        v-for="cell in row"
        :key="cell.gx"
        class="flex cursor-pointer items-center justify-center font-mono hover:bg-indigo-100"
        :class="{
          'border border-dotted border-neutral-300': cell.node && !cell.kind,
          'border-2 border-neutral-900 bg-neutral-200': cell.kind === 'room',
          'border-2 border-dashed border-neutral-900 font-bold': cell.kind === 'transition',
          'bg-amber-300!': cell.selected,
        }"
        :title="cell.title"
        :data-gx="cell.gx"
        :data-gy="cell.gy"
        :data-kind="cell.kind"
        @click="store.clickCell(cell.gx, cell.gy)"
      >
        {{ cell.text }}
      </div>
    </template>
    <div></div>
    <div
      v-for="(label, gx) in columns"
      :key="gx"
      class="flex items-center justify-center text-[11px] text-neutral-500"
    >
      {{ label }}
    </div>
  </div>
</template>
