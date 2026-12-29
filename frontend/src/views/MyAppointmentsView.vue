<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../lib/api'
import { clockTime, longDate } from '../lib/dates'

const appointments = ref([])
const loaded = ref(false)
const error = ref('')

async function load() {
  try {
    appointments.value = await api.get('/appointments/')
  } catch (failure) {
    error.value = failure.message
  }
  loaded.value = true
}

async function cancel(appointment) {
  error.value = ''
  try {
    await api.post(`/appointments/${appointment.id}/cancel/`)
    await load()
  } catch (failure) {
    error.value = failure.message
  }
}

onMounted(load)
</script>

<template>
  <h1>My appointments</h1>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-if="loaded && !appointments.length">
    You have no appointments yet. <RouterLink to="/">Choose a doctor</RouterLink>
  </p>
  <ul class="rows">
    <li v-for="item in appointments" :key="item.id">
      <div>
        <h2>{{ longDate(item.start) }}, {{ clockTime(item.start) }}–{{ clockTime(item.end) }}</h2>
        <p>{{ item.doctor_name }} · {{ item.visit_type_label }}</p>
        <p v-if="item.reason">{{ item.reason }}</p>
      </div>
      <div class="actions">
        <span class="status" :class="item.status">{{ item.status_label }}</span>
        <button v-if="item.status === 'scheduled'" @click="cancel(item)">Cancel</button>
      </div>
    </li>
  </ul>
</template>
