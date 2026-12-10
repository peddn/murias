<script setup>
import { TOOLS } from "../lib/tools.js";
import { useEditorStore } from "../stores/editor.js";

const store = useEditorStore();
</script>

<template>
  <div class="flex flex-wrap gap-1" data-test="tools">
    <button
      v-for="tool in TOOLS"
      :key="tool.id"
      class="btn"
      :class="{ 'btn-active': tool.id === store.tool, 'min-w-8 font-mono': tool.symbol }"
      :title="tool.title"
      :data-tool="tool.id"
      @click="store.tool = tool.id"
    >
      {{ tool.label }}
    </button>
  </div>
</template>
