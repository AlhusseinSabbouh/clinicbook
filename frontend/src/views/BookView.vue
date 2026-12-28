<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../lib/api'
import { clockTime, longDate, nextDays } from '../lib/dates'

const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()

const visitTypes = [
  { value: 'follow_up', label: 'Follow-up (15 min)' },
  { value: 'consultation', label: 'Consultation (30 min)' },
  { value: 'procedure', label: 'Procedure (60 min)' },
]
const days = nextDays(14)

const doctors = ref([])
const doctor = computed(() => doctors.value.find((item) => String(item.id) === props.id))
const day = ref(days[0])
const visitType = ref('consultation')
const reason = ref('')
const slots = ref([])
const selected = ref('')
const loading = ref(false)
const error = ref('')

async function loadSlots() {
  selected.value = ''
  slots.value = []
  error.value = ''
  loading.value = true
  try {
    const query = `date=${day.value}&visit_type=${visitType.value}`
    slots.value = (await api.get(`/doctors/${props.id}/slots/?${query}`)).slots
  } catch (failure) {
    error.value = failure.message
  } finally {
    loading.value = false
  }
}

async function book() {
  error.value = ''
  try {
    await api.post('/appointments/', {
      doctor: Number(props.id),
      visit_type: visitType.value,
      start: selected.value,
      reason: reason.value,
    })
    router.push({ name: 'appointments' })
  } catch (failure) {
    error.value = failure.message
  }
}

watch([day, visitType], loadSlots)
onMounted(async () => {
  loadSlots()
  doctors.value = await api.get('/doctors/').catch(() => [])
})
</script>

<template>
  <h1>Book with {{ doctor?.name ?? 'a doctor' }}</h1>
  <form class="card" @submit.prevent="book">
    <div class="pair">
      <label>
        Day
        <select v-model="day">
          <option v-for="item in days" :key="item" :value="item">{{ longDate(item) }}</option>
        </select>
      </label>
      <label>
        Visit type
        <select v-model="visitType">
          <option v-for="item in visitTypes" :key="item.value" :value="item.value">
            {{ item.label }}
          </option>
        </select>
      </label>
    </div>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-else-if="loading">Loading free times…</p>
    <p v-else-if="!slots.length">No free times on this day. Please choose another day.</p>
    <fieldset v-else class="slots">
      <legend>Free times</legend>
      <label v-for="slot in slots" :key="slot" :class="{ chosen: slot === selected }">
        <input v-model="selected" type="radio" name="slot" :value="slot" />
        {{ clockTime(slot) }}
      </label>
    </fieldset>

    <label>Reason (optional) <input v-model="reason" maxlength="255" /></label>
    <button class="primary" :disabled="!selected">Confirm booking</button>
  </form>
</template>
