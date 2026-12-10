<script setup>
import { useRouter } from "vue-router";

import { forgetFile, openFile, saveFile } from "../lib/files.js";
import { toJson } from "../lib/karten.js";
import { useEditorStore } from "../stores/editor.js";

const store = useEditorStore();
const router = useRouter();

async function open() {
  try {
    const file = await openFile();
    if (file && store.load(file.text, file.name)) router.push("/karte/0");
  } catch (error) {
    store.say("Nicht geöffnet: " + error.message);
  }
}

async function save(askForPlace) {
  try {
    const saved = await saveFile(toJson(store.project), store.filename, askForPlace);
    if (!saved) return;
    store.filename = saved.name;
    store.say(
      saved.downloaded
        ? "Als Download gespeichert. Die Datei an ihren Platz im Repository legen."
        : "Gespeichert.",
    );
  } catch (error) {
    store.say("Nicht gespeichert: " + error.message);
  }
}

function startOver() {
  if (!confirm("Alles verwerfen und neu anfangen?")) return;
  forgetFile();
  store.reset();
  router.push("/karte/0");
}
</script>

<template>
  <header class="flex flex-wrap items-center gap-2 border-b border-neutral-300 px-3 py-2">
    <h1 class="mr-3 text-base font-bold">Karteneditor</h1>
    <button class="btn" data-test="open" @click="open">Datei öffnen …</button>
    <button class="btn" data-test="save" @click="save(false)">Speichern</button>
    <button class="btn" data-test="save-as" @click="save(true)">Speichern unter …</button>
    <button class="btn" data-test="new" @click="startOver">Neu</button>
    <span class="text-sm" data-test="filename">{{ store.filename }}</span>
    <span class="text-sm text-neutral-600" data-test="status">{{ store.status }}</span>
  </header>
</template>
