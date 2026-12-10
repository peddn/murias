<script setup>
import { RouterView } from "vue-router";

import TheHeader from "./components/TheHeader.vue";
</script>

<template>
  <div class="min-h-screen bg-white text-neutral-900">
    <TheHeader />
    <RouterView />
  </div>
</template>
