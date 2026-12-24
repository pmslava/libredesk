import { describe, test, expect, afterEach } from 'vitest'
import { format, isValid } from 'date-fns'
import { setTimeFormat } from './deskTime'
import { formatMessageTimestamp, formatFullTimestamp } from './datetime'

const afternoon = new Date(2025, 0, 5, 14, 7, 9)
const morning = new Date(2025, 0, 5, 9, 7, 9)

afterEach(() => setTimeFormat('12h'))

test('12-hour is the default and the fallback', () => {
  expect(format(afternoon, 'PPpp')).toBe('Jan 5, 2025, 2:07:09 PM')
  expect(formatMessageTimestamp(afternoon)).toBe('5 Jan, 02:07 PM')
  setTimeFormat('24h')
  setTimeFormat('bogus')
  expect(format(afternoon, 'p')).toBe('2:07 PM')
})

describe('24-hour', () => {
  // Every pattern with a time that upstream uses, plus quoted text and patterns without a time.
  test.each([
    ['PPpp', 'Jan 5, 2025, 14:07:09'],
    ['PPp', 'Jan 5, 2025, 14:07'],
    ['PPP p', 'January 5th, 2025 14:07'],
    ['p', '14:07'],
    ['pp', '14:07:09'],
    ['h:mm a', '14:07'],
    ['d MMM yyyy, h:mm a', '5 Jan 2025, 14:07'],
    ['d MMM yyyy, h:mm:ss a', '5 Jan 2025, 14:07:09'],
    ["d MMM 'at p' HH:mm", '5 Jan at p 14:07'],
    ['PP', 'Jan 5, 2025'],
    ['yyyy-MM-dd', '2025-01-05']
  ])('%s', (pattern, want) => {
    setTimeFormat('24h')
    expect(format(afternoon, pattern)).toBe(want)
  })

  test.each([
    ['ppp', 'HH:mm:ss z'],
    ['pppp', 'HH:mm:ss zzzz'],
    ['PPPppp', 'PPP, HH:mm:ss z']
  ])('%s keeps its time zone', (pattern, same) => {
    setTimeFormat('24h')
    expect(format(afternoon, pattern)).toBe(format(afternoon, same))
    expect(format(afternoon, pattern)).toMatch(/14:07:09 \S+$/)
  })

  test("upstream's own helpers follow it", () => {
    setTimeFormat('24h')
    expect(formatMessageTimestamp(morning)).toBe('5 Jan, 09:07')
    expect(formatFullTimestamp(afternoon)).toBe('5 Jan 2025, 14:07')
  })
})

test('the rest of date-fns is passed through', () => {
  expect(isValid(afternoon)).toBe(true)
})
