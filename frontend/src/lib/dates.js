// The API sends clinic-local times such as 2035-01-01T09:30:00Z or ...+03:00.
// We show the clinic's own clock, so we read the text and never convert to the browser's zone.

export function clockTime(iso) {
  return iso.slice(11, 16)
}

export function longDate(iso) {
  const [year, month, day] = iso.slice(0, 10).split('-').map(Number)
  return new Date(Date.UTC(year, month - 1, day)).toLocaleDateString('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    timeZone: 'UTC',
  })
}

/** The next `count` days as YYYY-MM-DD, starting tomorrow. */
export function nextDays(count, from = new Date()) {
  return Array.from({ length: count }, (_, index) => {
    const day = new Date(Date.UTC(from.getFullYear(), from.getMonth(), from.getDate() + index + 1))
    return day.toISOString().slice(0, 10)
  })
}
