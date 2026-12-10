<script setup>
import { computed } from "vue";

import { LINK_TOOLS, NODE_TOOLS, TEMPLATE_TOOL, TERRITORY_TOOL } from "../lib/tools.js";
import { useDialogStore } from "../stores/dialog.js";
import { useEditorStore } from "../stores/editor.js";
import BrushPicker from "./BrushPicker.vue";

/** Die Werkzeuge, in Gruppen: Räume und Übergänge, Wege, Vorlage, Revier. */
const store = useEditorStore();
const dialog = useDialogStore();

const templateOptions = computed(() =>
  store.project.templates.map((template) => ({ value: template.name, label: template.name })),
);
const territoryOptions = computed(() => store.territories.map((name) => ({ value: name, label: name })));

/** Wählt eine Vorlage zum Übertragen; ohne Wahl bleibt das Werkzeug, wie es ist. */
function chooseBrush(name) {
  if (name) store.paint(name);
  else store.brush = "";
}

/** Fragt nach dem Namen eines neuen Reviers und malt damit. */
async function newTerritory() {
  const name = await dialog.prompt({
    title: "Neues Revier",
    message:
      "Ein Revier ist eine Gruppe von Räumen, in der Gegner eines Bestands leben. Es entsteht, sobald du " +
      "es auf einen Raum malst.",
    label: "Name des Reviers (Kleinbuchstaben, Ziffern und _)",
    confirm: "Malen",
    check: (value) => store.territoryNameError(value),
  });
  if (name !== null) store.paintTerritory(name);
}
</script>

<template>
  <div class="flex flex-wrap items-center gap-x-5 gap-y-2" data-test="tools">
    <div class="flex flex-wrap items-center gap-1">
      <span class="group-label">Werkzeug</span>
      <button
        v-for="tool in NODE_TOOLS"
        :key="tool.id"
        class="btn"
        :class="{ 'btn-active': tool.id === store.tool }"
        :title="tool.title"
        :data-tool="tool.id"
        @click="store.tool = tool.id"
      >
        {{ tool.label }}
      </button>
    </div>
    <div class="flex flex-wrap items-center gap-1">
      <span class="group-label">Wege</span>
      <button
        v-for="tool in LINK_TOOLS"
        :key="tool.id"
        class="btn"
        :class="{ 'btn-active': tool.id === store.tool, 'min-w-8 px-1.5 font-mono': tool.symbol }"
        :title="tool.title"
        :data-tool="tool.id"
        @click="store.tool = tool.id"
      >
        {{ tool.label }}
      </button>
    </div>
    <BrushPicker
      label="Vorlage"
      :value="store.brush"
      :options="templateOptions"
      placeholder="(wählen)"
      :button="TEMPLATE_TOOL.label"
      :title="TEMPLATE_TOOL.title"
      :active="store.tool === TEMPLATE_TOOL.id"
      :disabled="!store.brush"
      test-id="template"
      @choose="chooseBrush"
      @activate="store.tool = TEMPLATE_TOOL.id"
    />
    <BrushPicker
      label="Revier"
      :value="store.territoryBrush"
      :options="territoryOptions"
      placeholder="(kein Revier)"
      create-label="+ Neues Revier …"
      :button="TERRITORY_TOOL.label"
      :title="TERRITORY_TOOL.title"
      :active="store.tool === TERRITORY_TOOL.id"
      test-id="territory"
      @choose="store.paintTerritory"
      @create="newTerritory"
      @activate="store.paintTerritory(store.territoryBrush)"
    />
  </div>
</template>
