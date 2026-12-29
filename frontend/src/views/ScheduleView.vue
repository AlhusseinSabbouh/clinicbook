<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../lib/api'
import { clockTime, longDate } from '../lib/dates'

const appointments = ref([])
const loaded = ref(false)
const error = ref('')

async function load() {
  try {
    appointments.value = await api.get('/schedule/')
  } catch (failure) {
    error.value = failure.message
  }
  loaded.value = true
}

onMounted(load)
</script>

<template>
  <h1>My schedule</h1>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-else-if="loaded && !appointments.length">You have no appointments yet.</p>
  <ul class="rows">
    <li v-for="item in appointments" :key="item.id">
      <div>
        <h2>{{ longDate(item.start) }}, {{ clockTime(item.start) }}–{{ clockTime(item.end) }}</h2>
        <p>{{ item.patient_name }} · {{ item.visit_type_label }}</p>
        <p v-if="item.reason">{{ item.reason }}</p>
      </div>
      <div class="actions">
        <span class="status" :class="item.status">{{ item.status_label }}</span>
      </div>
    </li>
  </ul>
</template>
