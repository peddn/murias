<script setup>
import { LINK_TOOLS, NODE_TOOLS, TEMPLATE_TOOL } from "../lib/tools.js";
import { useEditorStore } from "../stores/editor.js";

/** Die Werkzeuge, in drei Gruppen: Räume und Übergänge, Wege, Vorlagen. */
const store = useEditorStore();

/** Wählt eine Vorlage zum Übertragen; ohne Wahl bleibt das Werkzeug, wie es ist. */
function chooseBrush(name) {
  if (name) store.paint(name);
  else store.brush = "";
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
    <div class="flex items-center gap-1">
      <span class="group-label">Vorlage</span>
      <select
        class="field w-40"
        :value="store.brush"
        title="Die Vorlage, die übertragen wird"
        data-test="brush"
        @change="chooseBrush($event.target.value)"
      >
        <option value="">(wählen)</option>
        <option v-for="template in store.project.templates" :key="template.name" :value="template.name">
          {{ template.name }}
        </option>
      </select>
      <button
        class="btn"
        :class="{ 'btn-active': store.tool === TEMPLATE_TOOL.id }"
        :title="TEMPLATE_TOOL.title"
        :disabled="!store.brush"
        :data-tool="TEMPLATE_TOOL.id"
        @click="store.tool = TEMPLATE_TOOL.id"
      >
        {{ TEMPLATE_TOOL.label }}
      </button>
    </div>
  </div>
</template>
