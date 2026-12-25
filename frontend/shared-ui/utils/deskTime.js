// The fork's desk-wide time format (Admin → General). deskTimePlugin.js puts this module in place of 'date-fns' in the
// app's own code, so every date-fns format() call follows the setting and no upstream file has to be edited for it.
import { format as dateFnsFormat } from 'date-fns'

export * from 'date-fns'

// '12h' or '24h'. The agent app sets it once settings load, the widget keeps the default.
let timeFormat = '12h'

export const setTimeFormat = (value) => {
  timeFormat = value === '24h' ? '24h' : '12h'
}

const LOCALIZED_TIMES = { p: 'HH:mm', pp: 'HH:mm:ss', ppp: 'HH:mm:ss z', pppp: 'HH:mm:ss zzzz' }

// to24Hour rewrites the 12-hour parts of a date-fns pattern: 'h:mm a', 'hh:mm:ss a', and the localized 'p' to 'pppp',
// also right after a date ('PPp', 'PPpp'). Quoted text is left alone.
const to24Hour = (pattern) =>
  pattern.replace(/'(?:[^']|'')*'|h{1,2}:mm(:ss)? ?a+|(P*)(p+)/g, (match, seconds, date, time) => {
    if (match.startsWith("'")) return match
    if (time) return LOCALIZED_TIMES[time] ? `${date ? `${date}, ` : ''}${LOCALIZED_TIMES[time]}` : match
    return seconds ? 'HH:mm:ss' : 'HH:mm'
  })

export const format = (date, pattern, options) =>
  dateFnsFormat(date, timeFormat === '24h' ? to24Hour(pattern) : pattern, options)
