<script setup>
import { computed } from "vue";

import { TERRITORY_TOOL } from "../lib/tools.js";
import { useDialogStore } from "../stores/dialog.js";
import { useEditorStore } from "../stores/editor.js";
import ColorLegend from "./ColorLegend.vue";

/**
 * Die Legende der Reviere unter dem Gitter: wählen zum Malen, umbenennen,
 * löschen.
 */
const store = useEditorStore();
const dialog = useDialogStore();

const entries = computed(() =>
  store.territories.map((name) => ({
    name,
    color: store.territoryColors.get(name),
    count: store.territoryUse[name] || 0,
  })),
);

/** Ein Satz, wer das Revier benutzt: „3 Räume und 1 Bestand“. */
function usage(name) {
  const rooms = store.territoryUse[name] || 0;
  const stocks = store.territoryStocks(name);
  const parts = [];
  if (rooms) parts.push(rooms === 1 ? "ein Raum" : `${rooms} Räume`);
  if (stocks) parts.push(stocks === 1 ? "ein Bestand" : `${stocks} Bestände`);
  return parts.join(" und ") || "nichts";
}

async function edit(name) {
  const choice = await dialog.choose({
    title: `Revier „${name}“`,
    message: `Dazu gehören ${usage(name)}.`,
    choices: [
      { value: "rename", label: "Umbenennen" },
      { value: "delete", label: "Löschen", kind: "danger" },
    ],
  });
  if (choice === "rename") {
    const wanted = await dialog.prompt({
      title: `Revier „${name}“ umbenennen`,
      message: "Räume und Bestände ziehen mit.",
      label: "Neuer Name (Kleinbuchstaben, Ziffern und _)",
      value: name,
      confirm: "Umbenennen",
      check: (value) => store.territoryNameError(value, name),
    });
    if (wanted !== null && wanted !== name) store.renameTerritory(name, wanted);
  } else if (choice === "delete") {
    const rooms = store.territoryUse[name] || 0;
    const stocks = store.territoryStocks(name);
    const lines = [];
    if (rooms) lines.push(rooms === 1 ? "Ein Raum gehört danach zu keinem Revier." : `${rooms} Räume gehören danach zu keinem Revier.`);
    if (stocks) lines.push(stocks === 1 ? "Ein Bestand wird gestrichen." : `${stocks} Bestände werden gestrichen.`);
    lines.push("Im Spiel bleiben Gegner, die dort schon leben, stehen; sie wachsen nur nicht mehr nach.");
    const sure = await dialog.confirm({
      title: `Revier „${name}“ löschen?`,
      message: lines.join("\n\n"),
      confirm: "Löschen",
      danger: true,
    });
    if (sure) store.deleteTerritory(name);
  }
}
</script>

<template>
  <ColorLegend
    title="Reviere"
    :entries="entries"
    :active="store.tool === TERRITORY_TOOL.id ? store.territoryBrush : ''"
    test-id="territory-legend"
    @pick="store.paintTerritory"
    @edit="edit"
  />
</template>
