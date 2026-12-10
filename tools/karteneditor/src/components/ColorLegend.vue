<script setup>
/**
 * Die Legende zu gemalten Werten: je Wert seine Farbe, sein Name und wie
 * viele Felder ihn tragen. Ein Klick wählt ihn zum Malen.
 */
defineProps({
  title: { type: String, required: true },
  /** `[{ name, color: { fill, border, text }, count }]`. */
  entries: { type: Array, required: true },
  /** Der Wert, der gerade gemalt wird. */
  active: { type: String, default: "" },
  testId: { type: String, required: true },
});
defineEmits(["pick"]);
</script>

<template>
  <div v-if="entries.length" class="mt-3 flex flex-wrap items-center gap-1.5 text-sm" :data-test="testId">
    <span class="group-label">{{ title }}</span>
    <button
      v-for="entry in entries"
      :key="entry.name"
      class="flex items-center gap-1.5 rounded-md border px-2 py-0.5"
      :class="entry.name === active ? 'border-neutral-300' : 'border-transparent hover:border-neutral-700'"
      :title="`${entry.name}: zum Malen wählen`"
      :data-test="`${testId}-entry`"
      @click="$emit('pick', entry.name)"
    >
      <span
        class="inline-block h-3 w-3 rounded-sm border"
        :style="{ background: entry.color.fill, borderColor: entry.color.border }"
      ></span>
      <span class="text-neutral-200">{{ entry.name }}</span>
      <span class="text-neutral-500">{{ entry.count }}</span>
    </button>
  </div>
</template>
