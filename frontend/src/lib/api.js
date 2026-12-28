const TOKEN_KEY = 'clinicbook-token'

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

export function setToken(token) {
  if (token) sessionStorage.setItem(TOKEN_KEY, token)
  else sessionStorage.removeItem(TOKEN_KEY)
}

function messageFrom(status, body) {
  if (status >= 500 || !body) return `Something went wrong (error ${status}). Please try again.`
  if (body.detail) return body.detail
  return Object.values(body).flat().join(' ')
}

async function request(method, path, data) {
  const headers = { 'Content-Type': 'application/json' }
  const token = sessionStorage.getItem(TOKEN_KEY)
  if (token) headers.Authorization = `Token ${token}`

  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: data ? JSON.stringify(data) : undefined,
  })
  const body = await response.json().catch(() => null)
  if (!response.ok) throw new ApiError(response.status, messageFrom(response.status, body))
  return body
}

export const api = {
  get: (path) => request('GET', path),
  post: (path, data) => request('POST', path, data),
}
