<script setup>
import { useRouter } from 'vue-router'
import { logout, session } from './session'

const router = useRouter()

function signOut() {
  logout()
  router.push({ name: 'login' })
}
</script>

<template>
  <header class="topbar">
    <RouterLink to="/" class="brand">ClinicBook</RouterLink>
    <nav v-if="session.user">
      <RouterLink to="/">Doctors</RouterLink>
      <RouterLink v-if="session.user.is_patient" to="/appointments">My appointments</RouterLink>
      <RouterLink v-if="session.user.is_doctor" to="/schedule">My schedule</RouterLink>
    </nav>
    <div v-if="session.user" class="who">
      <span>{{ session.user.name }}</span>
      <button class="link" @click="signOut">Sign out</button>
    </div>
  </header>
  <main><RouterView /></main>
</template>
