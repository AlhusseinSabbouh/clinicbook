import { createRouter, createWebHistory } from 'vue-router'
import { loadSession, session } from './session'
import BookView from './views/BookView.vue'
import DoctorsView from './views/DoctorsView.vue'
import LoginView from './views/LoginView.vue'
import MyAppointmentsView from './views/MyAppointmentsView.vue'
import ScheduleView from './views/ScheduleView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'doctors', component: DoctorsView },
    { path: '/doctors/:id/book', name: 'book', component: BookView, props: true },
    { path: '/appointments', name: 'appointments', component: MyAppointmentsView },
    { path: '/schedule', name: 'schedule', component: ScheduleView },
    { path: '/login', name: 'login', component: LoginView, meta: { public: true } },
    { path: '/:rest(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  await loadSession()
  if (!to.meta.public && !session.user) return { name: 'login' }
})

export default router
