<script setup>
import { computed } from "vue";

import { TEMPLATE_TOOL } from "../lib/tools.js";
import { useDialogStore } from "../stores/dialog.js";
import { useEditorStore } from "../stores/editor.js";
import TextFields from "./TextFields.vue";

/**
 * Die gewählte Vorlage: ihr Name, wie viele Räume sie benutzen, und
 * dieselben Felder wie ein Raum.
 */
const props = defineProps({ template: { type: Object, required: true } });

const store = useEditorStore();
const dialog = useDialogStore();
const use = computed(() => store.templateUse[props.template.name] || 0);

/** Benennt um, wenn das Feld verlassen wird; ein Name, der nicht taugt, wird zurückgesetzt. */
function rename(event) {
  if (!store.renameTemplate(props.template.name, event.target.value)) event.target.value = props.template.name;
}

async function remove() {
  const sure = await dialog.confirm({
    title: `Die Vorlage „${props.template.name}“ löschen?`,
    message: use.value
      ? `${use.value === 1 ? "Ein Raum benutzt" : `${use.value} Räume benutzen`} sie. Sie behalten nur, was sie ` +
        "selbst haben; was sie von der Vorlage übernommen haben, fehlt ihnen danach."
      : "Kein Raum benutzt sie.",
    confirm: "Löschen",
    danger: true,
  });
  if (sure) store.deleteTemplate(props.template.name);
}
</script>

<template>
  <section class="panel" data-test="template-form">
    <div class="flex items-baseline justify-between gap-2">
      <h2 class="panel-title">Vorlage</h2>
      <span class="text-xs text-neutral-500" data-test="template-use">
        {{ use === 0 ? "von keinem Raum benutzt" : use === 1 ? "von einem Raum benutzt" : `von ${use} Räumen benutzt` }}
      </span>
    </div>
    <label class="label" for="template-name">Name der Vorlage</label>
    <input
      id="template-name"
      class="field"
      type="text"
      :value="template.name"
      data-test="template-name"
      @change="rename"
      @keydown.enter="$event.target.blur()"
    />
    <div class="mt-2 flex gap-1.5">
      <button class="btn" :title="TEMPLATE_TOOL.title" data-test="template-paint" @click="store.paint(template.name)">
        Auf Räume übertragen
      </button>
      <button class="btn btn-danger ml-auto" data-test="template-delete" @click="remove">Löschen</button>
    </div>
    <p class="mt-3 text-xs text-neutral-500">
      Ein Raum mit dieser Vorlage übernimmt Name und Beschreibung, wenn er selbst keine hat, und alle Einzelheiten,
      deren Wort er nicht selbst belegt. „Auf Räume übertragen“ leert dabei die eigenen Texte der Räume.
    </p>
    <TextFields :holder="template" />
  </section>
</template>
