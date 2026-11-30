import type { SessionStatus, TrainingSession } from './trainingSession'

/** Un mois du calendrier (US-017), sous la forme « 2026-12 ». */
export type MonthKey = string

const MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']

const pad = (n: number) => String(n).padStart(2, '0')
const iso = (y: number, m: number, d: number) => `${y}-${pad(m)}-${pad(d)}`

/** Le mois d'une date AAAA-MM-JJ ; une valeur invalide donne `fallback`. */
export function parseMonth(value: string | null, fallback: MonthKey): MonthKey {
  return value && /^\d{4}-(0[1-9]|1[0-2])$/.test(value) ? value : fallback
}

export function monthOf(isoDate: string): MonthKey {
  return isoDate.slice(0, 7)
}

/** Le mois d'avant (-1) ou d'après (+1). */
export function shiftMonth(month: MonthKey, delta: number): MonthKey {
  const [y, m] = month.split('-').map(Number)
  const index = y * 12 + (m - 1) + delta
  return `${Math.floor(index / 12)}-${pad((index % 12) + 1)}`
}

export function monthLabel(month: MonthKey): string {
  const [y, m] = month.split('-').map(Number)
  return `${MONTHS[m - 1]} ${y}`
}

/** Le premier et le dernier jour du mois. */
export function monthBounds(month: MonthKey): [string, string] {
  const [y, m] = month.split('-').map(Number)
  const last = new Date(Date.UTC(y, m, 0)).getUTCDate()
  return [iso(y, m, 1), iso(y, m, last)]
}

/** Les semaines de la grille, du lundi au dimanche (US-017, décision 4) : des
 *  jours AAAA-MM-JJ, y compris ceux des mois voisins pour compléter. */
export function monthGrid(month: MonthKey): string[][] {
  const [y, m] = month.split('-').map(Number)
  const first = new Date(Date.UTC(y, m - 1, 1))
  const mondayOffset = (first.getUTCDay() + 6) % 7
  const start = new Date(first.getTime() - mondayOffset * 86_400_000)
  const [, last] = monthBounds(month)
  const weeks: string[][] = []
  let cursor = start
  while (weeks.length === 0 || weeks[weeks.length - 1][6] < last) {
    const week: string[] = []
    for (let i = 0; i < 7; i += 1) {
      week.push(cursor.toISOString().slice(0, 10))
      cursor = new Date(cursor.getTime() + 86_400_000)
    }
    weeks.push(week)
  }
  return weeks
}

/** Les sessions qui se tiennent ce jour-là (une longue session, chaque jour). */
export function sessionsOn(day: string, sessions: readonly TrainingSession[]): TrainingSession[] {
  return sessions.filter((s) => s.startsOn <= day && day <= s.endsOn)
}

/** Les statuts du filtre ; par défaut, les annulées sont masquées (US-017, décision 3). */
export type StatusFilter = 'visible' | 'all' | SessionStatus

export const STATUS_FILTERS: { value: StatusFilter; label: string }[] = [
  { value: 'visible', label: 'Planifiées et terminées' },
  { value: 'all', label: 'Toutes' },
  { value: 'planned', label: 'Planifiées' },
  { value: 'finished', label: 'Terminées' },
  { value: 'cancelled', label: 'Annulées' },
]

export function statusesFor(filter: StatusFilter): SessionStatus[] {
  if (filter === 'all') return []
  if (filter === 'visible') return ['planned', 'finished']
  return [filter]
}

/** Au plus 3 sessions par case, puis « +N autres » (US-017, décision 1A). */
export const MAX_PER_DAY = 3
