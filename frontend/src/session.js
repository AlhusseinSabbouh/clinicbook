import { reactive } from 'vue'
import { api, setToken } from './lib/api'

export const session = reactive({ user: null, loaded: false })

export async function loadSession() {
  if (session.loaded) return
  try {
    session.user = await api.get('/me/')
  } catch {
    setToken(null)
  }
  session.loaded = true
}

export async function login(username, password) {
  const { token } = await api.post('/login/', { username, password })
  setToken(token)
  session.user = await api.get('/me/')
}

export function logout() {
  setToken(null)
  session.user = null
}
