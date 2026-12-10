<script setup>
import { computed } from "vue";

import { SIZE, resolveRoom } from "../lib/karten.js";
import { useEditorStore } from "../stores/editor.js";

/**
 * Das Gitter der gezeigten Karte. Große Felder sind Plätze für Räume und
 * Übergänge, schmale dazwischen für Wege. Ein Raum mit Vorlage zeigt den
 * ersten Buchstaben ihres Namens, ein Raum in einem Revier dessen Farbe.
 */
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
  const rooms = new Map(
    store.map.rooms.map((room) => [`${2 * room.x},${2 * room.y}`, resolveRoom(room, store.project.templates)]),
  );
  const territories = new Map(store.map.rooms.map((room) => [`${2 * room.x},${2 * room.y}`, room.territory]));
  const features = new Map(store.map.links.map((link) => [`${link.gx},${link.gy}`, link.feature]));
  const fixed = new Map(store.map.rooms.map((room) => [`${2 * room.x},${2 * room.y}`, room.fixed || []]));
  const names = new Map(store.prototypes.map((entry) => [entry.key, entry.name]));
  const result = [];
  for (let gy = FINE - 1; gy >= 0; gy--) {
    const row = [];
    for (let gx = 0; gx < FINE; gx++) {
      const symbol = taken.get(`${gx},${gy}`) ?? "";
      const node = gx % 2 === 0 && gy % 2 === 0;
      const kind = !node || !symbol ? "" : symbol === "#" ? "room" : /[A-Z]/.test(symbol) ? "transition" : "";
      const room = kind === "room" ? rooms.get(`${gx},${gy}`) : null;
      let title = node ? `(${gx / 2}, ${gy / 2})` : "";
      const feature = node ? "" : features.get(`${gx},${gy}`) || "";
      if (feature) title = feature === "door" ? "Tür" : "Durchgang";
      if (room) title += ` ${room.key}${room.template ? ` – Vorlage „${room.template.name}“` : ""}`;
      const territory = room ? territories.get(`${gx},${gy}`) : "";
      if (territory) title += ` – Revier „${territory}“`;
      const guards = room ? fixed.get(`${gx},${gy}`) : [];
      if (guards.length) {
        title += ` – fest: ${guards.map((entry) => names.get(entry.prototype) || entry.prototype || "?").join(", ")}`;
      }
      const color = territory ? store.territoryColors.get(territory) : null;
      row.push({
        gx,
        gy,
        node,
        kind,
        text: room ? (room.template?.name.charAt(0) ?? "") : symbol,
        selected: Boolean(
          selected &&
            ((kind && selected.kind === kind && selected.x === gx / 2 && selected.y === gy / 2) ||
              (selected.kind === "link" && selected.gx === gx && selected.gy === gy)),
        ),
        feature,
        title,
        style: color ? { background: color.fill, borderColor: color.border, color: color.text } : null,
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
      <div class="flex items-center justify-center text-[11px] text-neutral-600">
        {{ gy % 2 === 0 ? gy / 2 : "" }}
      </div>
      <div
        v-for="cell in row"
        :key="cell.gx"
        class="flex cursor-pointer items-center justify-center font-mono text-neutral-200 hover:bg-neutral-800"
        :class="{
          'border border-dotted border-neutral-800': cell.node && !cell.kind,
          'rounded-sm border border-neutral-400 bg-neutral-600 text-[11px] text-neutral-100': cell.kind === 'room',
          'rounded-sm border border-dashed border-neutral-300 font-bold': cell.kind === 'transition',
          'rounded-sm bg-neutral-700 font-bold text-amber-200': cell.feature === 'door',
          'rounded-full border border-neutral-400 bg-neutral-950 font-bold': cell.feature === 'passage',
          'border-amber-300! bg-amber-400! text-neutral-900!': cell.selected,
        }"
        :style="cell.selected ? null : cell.style"
        :title="cell.title"
        :data-gx="cell.gx"
        :data-gy="cell.gy"
        :data-kind="cell.kind"
        :data-feature="cell.feature || null"
        @click="store.clickCell(cell.gx, cell.gy)"
      >
        {{ cell.text }}
      </div>
    </template>
    <div></div>
    <div
      v-for="(label, gx) in columns"
      :key="gx"
      class="flex items-center justify-center text-[11px] text-neutral-600"
    >
      {{ label }}
    </div>
  </div>
</template>
