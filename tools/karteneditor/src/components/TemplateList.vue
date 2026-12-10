<script setup>
import { TEMPLATE_TOOL } from "../lib/tools.js";
import { useDialogStore } from "../stores/dialog.js";
import { useEditorStore } from "../stores/editor.js";

/** Die Vorlagen der Datei: wählen zum Bearbeiten, übertragen, neu anlegen. */
const store = useEditorStore();
const dialog = useDialogStore();

async function add() {
  const name = await dialog.prompt({
    title: "Neue Vorlage",
    message: "Eine Vorlage hat dieselben Felder wie ein Raum und gilt für alle Karten dieser Datei.",
    label: "Name der Vorlage",
    confirm: "Anlegen",
    check: (value) => store.templateNameError(value),
  });
  if (name !== null) store.addTemplate(name);
}
</script>

<template>
  <section class="panel" data-test="templates">
    <div class="flex items-center justify-between gap-2">
      <h2 class="panel-title">
        Vorlagen <span class="font-normal text-neutral-500">({{ store.project.templates.length }})</span>
      </h2>
      <button class="btn" data-test="template-add" @click="add">+ Vorlage</button>
    </div>
    <ul class="mt-2 divide-y divide-neutral-800 rounded-md border border-neutral-800">
      <li
        v-for="template in store.project.templates"
        :key="template.name"
        class="flex items-center gap-2 px-2 py-1"
        :class="{ 'bg-neutral-800': store.selected?.kind === 'template' && store.selected.name === template.name }"
        data-test="template"
      >
        <button
          class="min-w-0 flex-1 truncate text-left text-sm text-neutral-200 hover:text-white"
          title="Bearbeiten"
          data-test="template-select"
          @click="store.selectTemplate(template.name)"
        >
          {{ template.name }}
          <span class="text-neutral-500">· {{ store.templateUse[template.name] || 0 }}</span>
        </button>
        <button
          class="btn btn-ghost py-0"
          :class="{ 'btn-active': store.tool === TEMPLATE_TOOL.id && store.brush === template.name }"
          :title="TEMPLATE_TOOL.title"
          data-test="template-brush"
          @click="store.paint(template.name)"
        >
          Übertragen
        </button>
      </li>
      <li v-if="!store.project.templates.length" class="px-2 py-1 text-sm text-neutral-500">
        Noch keine. Einen fertigen Raum mit „Als Vorlage übernehmen“ zur Vorlage machen, oder hier neu anlegen.
      </li>
    </ul>
  </section>
</template>
