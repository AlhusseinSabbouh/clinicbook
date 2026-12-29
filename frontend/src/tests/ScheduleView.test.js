import { beforeEach, expect, test, vi } from 'vitest'
import { api } from '../lib/api'
import ScheduleView from '../views/ScheduleView.vue'
import { render } from './render'

vi.mock('../lib/api', () => ({ api: { get: vi.fn(), post: vi.fn() } }))

const pending = {
  id: 7,
  patient_name: 'Sara Test',
  visit_type: 'consultation',
  visit_type_label: 'Consultation (30 min)',
  start: '2035-01-01T09:00:00Z',
  end: '2035-01-01T09:30:00Z',
  status: 'scheduled',
  status_label: 'Pending',
  reason: 'Cough',
}

beforeEach(() => vi.resetAllMocks())

test('shows the doctor who comes, when and why', async () => {
  api.get.mockResolvedValue([pending])
  const page = await render(ScheduleView)

  expect(api.get).toHaveBeenCalledWith('/schedule/')
  for (const text of ['Sara Test', '09:00–09:30', 'Cough', 'Pending']) {
    expect(page.textContent).toContain(text)
  }
})

test('says so when there are no appointments', async () => {
  api.get.mockResolvedValue([])
  const page = await render(ScheduleView)

  expect(page.textContent).toContain('You have no appointments yet.')
})

test('shows why loading failed', async () => {
  api.get.mockRejectedValue(new Error('Only doctors can do this.'))
  const page = await render(ScheduleView)

  expect(page.querySelector('[role=alert]').textContent).toBe('Only doctors can do this.')
})
