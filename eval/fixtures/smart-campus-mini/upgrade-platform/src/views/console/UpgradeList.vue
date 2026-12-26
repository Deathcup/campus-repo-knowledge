<template>
  <section class="upgrade-list">
    <BatchFilterBar />
    <TaskTable />
  </section>
</template>
<script setup lang="ts">
import { fetchUpgradeTasks } from '../api/upgrade'
export const loadTasks = () => fetchUpgradeTasks()
</script>
