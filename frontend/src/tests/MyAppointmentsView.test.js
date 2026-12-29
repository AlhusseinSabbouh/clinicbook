import { beforeEach, expect, test, vi } from 'vitest'
import { api } from '../lib/api'
import MyAppointmentsView from '../views/MyAppointmentsView.vue'
import { render, settle } from './render'

vi.mock('../lib/api', () => ({ api: { get: vi.fn(), post: vi.fn() } }))

const scheduled = {
  id: 7,
  doctor: 1,
  doctor_name: 'Dr. Test',
  visit_type: 'consultation',
  visit_type_label: 'Consultation (30 min)',
  start: '2035-01-01T09:00:00Z',
  end: '2035-01-01T09:30:00Z',
  status: 'scheduled',
  status_label: 'Pending',
  reason: '',
}

beforeEach(() => vi.resetAllMocks())

test('shows an appointment and cancels it', async () => {
  api.get
    .mockResolvedValueOnce([scheduled])
    .mockResolvedValueOnce([{ ...scheduled, status: 'cancelled', status_label: 'Cancelled' }])
  const page = await render(MyAppointmentsView)
  expect(page.textContent).toContain('Dr. Test')
  expect(page.textContent).toContain('Pending')

  page.querySelector('button').click()
  await settle()

  expect(api.post).toHaveBeenCalledWith('/appointments/7/cancel/')
  expect(page.textContent).toContain('Cancelled')
  expect(page.querySelector('button')).toBeNull()
})

test('shows the reason when cancelling fails', async () => {
  api.get.mockResolvedValue([scheduled])
  api.post.mockRejectedValue(new Error('This appointment has already started.'))
  const page = await render(MyAppointmentsView)

  page.querySelector('button').click()
  await settle()

  expect(page.querySelector('[role=alert]').textContent).toBe(
    'This appointment has already started.',
  )
})
