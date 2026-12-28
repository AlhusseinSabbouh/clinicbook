import { expect, test } from 'vitest'
import { clockTime, longDate, nextDays } from '../lib/dates'

test('shows the clinic clock, whatever the offset', () => {
  expect(clockTime('2035-01-01T09:30:00Z')).toBe('09:30')
  expect(clockTime('2035-01-01T09:30:00+03:00')).toBe('09:30')
})

test('writes the date in full', () => {
  expect(longDate('2035-01-01T09:30:00Z')).toBe('Monday 1 January')
})

test('lists days starting tomorrow', () => {
  expect(nextDays(2, new Date(2035, 0, 31))).toEqual(['2035-02-01', '2035-02-02'])
})
