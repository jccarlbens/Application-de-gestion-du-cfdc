/** Les périodes de la vue d'ensemble (US-027, décision 2) : des bornes
 *  AAAA-MM-JJ comprises, du calendrier de l'AAN, sans fuseau. */

export type PeriodKind = 'month' | 'quarter' | 'year' | 'custom'
export type Period = { from: string; to: string }

const MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
const ISO = /^(\d{4})-(\d{2})-(\d{2})$/

const pad = (n: number) => String(n).padStart(2, '0')
const iso = (y: number, m: number, d: number) => `${y}-${pad(m)}-${pad(d)}`
const lastDay = (y: number, m: number) => new Date(Date.UTC(y, m, 0)).getUTCDate()
const parts = (date: string) => date.split('-').map(Number) as [number, number, number]

/** Une date AAAA-MM-JJ qui existe au calendrier. */
export function isIsoDate(value: string | null): value is string {
  const match = value ? ISO.exec(value) : null
  if (!match) return false
  const [y, m, d] = [Number(match[1]), Number(match[2]), Number(match[3])]
  return m >= 1 && m <= 12 && d >= 1 && d <= lastDay(y, m)
}

/** Les `months` mois qui commencent au mois `m` de l'année `y` (m peut déborder). */
function span(y: number, m: number, months: number): Period {
  const start = y * 12 + (m - 1)
  const end = start + months - 1
  const [ey, em] = [Math.floor(end / 12), (end % 12) + 1]
  return { from: iso(Math.floor(start / 12), (start % 12) + 1, 1), to: iso(ey, em, lastDay(ey, em)) }
}

/** Le mois, le trimestre ou l'année qui contient `date`. */
export function periodAround(kind: Exclude<PeriodKind, 'custom'>, date: string): Period {
  const [y, m] = parts(date)
  if (kind === 'month') return span(y, m, 1)
  if (kind === 'quarter') return span(y, m - ((m - 1) % 3), 3)
  return span(y, 1, 12)
}

/** Reconnaît un mois, un trimestre ou une année entiers ; sinon « custom ». */
export function kindOf(period: Period): PeriodKind {
  for (const kind of ['month', 'quarter', 'year'] as const) {
    const around = periodAround(kind, period.from)
    if (around.from === period.from && around.to === period.to) return kind
  }
  return 'custom'
}

/** Le mois, le trimestre ou l'année d'avant (-1) ou d'après (+1). */
export function shiftPeriod(period: Period, delta: number): Period {
  const kind = kindOf(period)
  if (kind === 'custom') return period
  const [y, m] = parts(period.from)
  const months = kind === 'month' ? 1 : kind === 'quarter' ? 3 : 12
  return span(y, m + delta * months, months)
}

/** La période de l'adresse (`?du=…&au=…`) ; le mois en cours si elle manque ou ne se lit pas. */
export function periodFromParams(params: URLSearchParams, today: string): Period {
  const from = params.get('du')
  const to = params.get('au')
  return isIsoDate(from) && isIsoDate(to) ? { from, to } : periodAround('month', today)
}

/** Les paramètres de l'adresse ; aucun pour le mois en cours. */
export function periodToParams(period: Period, today: string): Record<string, string> {
  const current = periodAround('month', today)
  return period.from === current.from && period.to === current.to ? {} : { du: period.from, au: period.to }
}

const frenchDate = (date: string) => {
  const [y, m, d] = parts(date)
  return `${pad(d)}/${pad(m)}/${y}`
}

export function periodLabel(period: Period): string {
  const [y, m] = parts(period.from)
  switch (kindOf(period)) {
    case 'month':
      return `${MONTHS[m - 1]} ${y}`
    case 'quarter': {
      const n = (m + 2) / 3
      return `${n === 1 ? '1er' : `${n}e`} trimestre ${y}`
    }
    case 'year':
      return String(y)
    default:
      return period.from === period.to ? `le ${frenchDate(period.from)}` : `du ${frenchDate(period.from)} au ${frenchDate(period.to)}`
  }
}
