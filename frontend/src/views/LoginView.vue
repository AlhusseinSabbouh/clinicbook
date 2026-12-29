<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login, session } from '../session'

const router = useRouter()
const username = ref('')
const password = ref('')
const error = ref('')

async function submit() {
  error.value = ''
  try {
    await login(username.value, password.value)
    router.push(session.user.is_doctor ? '/schedule' : '/')
  } catch (failure) {
    error.value = failure.message
  }
}
</script>

<template>
  <form class="card narrow" @submit.prevent="submit">
    <h1>Sign in</h1>
    <label>Username <input v-model="username" autocomplete="username" required /></label>
    <label>
      Password
      <input v-model="password" type="password" autocomplete="current-password" required />
    </label>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <button class="primary">Sign in</button>
    <p class="hint">
      Demo patients: sara, yusuf, nora. Demo doctors: amal, karim, layla, omar. Password: demo12345
    </p>
  </form>
</template>
