<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../lib/api'
import { session } from '../session'

const doctors = ref([])
const error = ref('')

onMounted(async () => {
  try {
    doctors.value = await api.get('/doctors/')
  } catch (failure) {
    error.value = failure.message
  }
})
</script>

<template>
  <h1>Doctors</h1>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <ul class="rows">
    <li v-for="doctor in doctors" :key="doctor.id">
      <div>
        <h2>{{ doctor.name }}</h2>
        <p>{{ doctor.specialty_label }} · {{ doctor.bio }}</p>
      </div>
      <RouterLink
        v-if="session.user?.is_patient"
        class="primary"
        :to="{ name: 'book', params: { id: doctor.id } }"
      >
        Book
      </RouterLink>
    </li>
  </ul>
</template>
