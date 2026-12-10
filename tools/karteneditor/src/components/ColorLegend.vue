<script setup>
/**
 * Die Legende zu gemalten Werten: je Wert seine Farbe, sein Name und wie
 * viele Felder ihn tragen. Ein Klick wählt ihn zum Malen; der Knopf „…“
 * daneben meldet „edit“, etwa zum Umbenennen oder Löschen.
 */
defineProps({
  title: { type: String, required: true },
  /** `[{ name, color: { fill, border, text }, count }]`. */
  entries: { type: Array, required: true },
  /** Der Wert, der gerade gemalt wird. */
  active: { type: String, default: "" },
  testId: { type: String, required: true },
});
defineEmits(["pick", "edit"]);
</script>

<template>
  <div v-if="entries.length" class="mt-3 flex flex-wrap items-center gap-1.5 text-sm" :data-test="testId">
    <span class="group-label">{{ title }}</span>
    <span
      v-for="entry in entries"
      :key="entry.name"
      class="flex items-center rounded-md border"
      :class="entry.name === active ? 'border-neutral-300' : 'border-transparent hover:border-neutral-700'"
      :data-test="`${testId}-entry`"
    >
      <button
        class="flex items-center gap-1.5 py-0.5 pr-1 pl-2"
        :title="`${entry.name}: zum Malen wählen`"
        :data-test="`${testId}-pick`"
        @click="$emit('pick', entry.name)"
      >
        <span
          class="inline-block h-3 w-3 rounded-sm border"
          :style="{ background: entry.color.fill, borderColor: entry.color.border }"
        ></span>
        <span class="text-neutral-200">{{ entry.name }}</span>
        <span class="text-neutral-500">{{ entry.count }}</span>
      </button>
      <button
        class="rounded-r-md px-1.5 py-0.5 text-neutral-500 hover:bg-neutral-800 hover:text-neutral-200"
        :title="`${entry.name}: umbenennen oder löschen`"
        :data-test="`${testId}-edit`"
        @click="$emit('edit', entry.name)"
      >
        …
      </button>
    </span>
  </div>
</template>
