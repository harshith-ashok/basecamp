<script setup lang="ts">
defineProps<{ message: string }>()
</script>

<template>
  <div class="h-full min-h-[80px] flex items-center justify-center text-center text-text-faint text-[11px] px-2">
    {{ message }}
  </div>
</template>
