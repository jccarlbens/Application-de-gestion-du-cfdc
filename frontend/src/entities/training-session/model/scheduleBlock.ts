/** Un horaire d'une session (US-016) : date et heures du calendrier de l'AAN. */
export type ScheduleBlock = {
  id: string
  sessionId: string
  day: string
  startsAt: string
  endsAt: string
  moduleId: string | null
  moduleTitle: string | null
  trainerName: string | null
}

/** Un chevauchement signalé : le même formateur ailleurs, ou la même session. */
export type ScheduleWarning = {
  sessionId: string
  trainingTitle: string
  sessionLabel: string | null
  day: string
  startsAt: string
  endsAt: string
  sameSession: boolean
}

/** « 08:00:00 » → « 8 h 00 ». */
export function formatTime(value: string): string {
  const [hours, minutes] = value.split(':')
  return `${Number(hours)} h ${minutes}`
}

const DAYS = ['dimanche', 'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi']
const MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']

/** « 2026-12-02 » → « mercredi 2 décembre 2026 », sans fuseau. */
export function formatDayLong(isoDate: string): string {
  const [year, month, day] = isoDate.split('-').map(Number)
  const weekday = new Date(Date.UTC(year, month - 1, day)).getUTCDay()
  return `${DAYS[weekday]} ${day} ${MONTHS[month - 1]} ${year}`
}

/** Les horaires regroupés par jour, dans l'ordre. */
export function blocksByDay(blocks: readonly ScheduleBlock[]): { day: string; blocks: ScheduleBlock[] }[] {
  const days = new Map<string, ScheduleBlock[]>()
  for (const block of [...blocks].sort((a, b) => (a.day + a.startsAt).localeCompare(b.day + b.startsAt))) {
    days.set(block.day, [...(days.get(block.day) ?? []), block])
  }
  return [...days].map(([day, list]) => ({ day, blocks: list }))
}

// --- La grille de la fiche de la session (US-035) ---------------------------

/** La grille va de 7 h à 17 h, en cases d'une demi-heure (US-035, décisions 2 et 3). */
export const GRID_START = 7 * 60
export const GRID_END = 17 * 60
export const STEP = 30
export const GRID_ROWS = (GRID_END - GRID_START) / STEP

/** « 08:30:00 » → 510 (minutes depuis minuit). */
export function minutesOf(value: string): number {
  const [hours, minutes] = value.split(':').map(Number)
  return hours * 60 + minutes
}

/** 510 → « 08:30:00 ». */
export function timeOf(minutes: number): string {
  return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}:00`
}

/** Un horaire tient dans la grille s'il commence et finit à l'heure ou à la
 *  demi-heure, entre 7 h et 17 h ; les anciens horaires qui en sortent sont
 *  listés à part (« Hors de la grille »). */
export function isOnGrid(block: Pick<ScheduleBlock, 'startsAt' | 'endsAt'>): boolean {
  const start = minutesOf(block.startsAt)
  const end = minutesOf(block.endsAt)
  return start % STEP === 0 && end % STEP === 0 && start >= GRID_START && end <= GRID_END && end > start
}

function toUtc(isoDate: string): Date {
  const [year, month, day] = isoDate.split('-').map(Number)
  return new Date(Date.UTC(year, month - 1, day))
}

/** « 2026-12-14 » + 2 → « 2026-12-16 », sans fuseau. */
export function addDays(isoDate: string, days: number): string {
  const date = toUtc(isoDate)
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}

/** Le lundi de la semaine d'une date. */
export function mondayOf(isoDate: string): string {
  return addDays(isoDate, -((toUtc(isoDate).getUTCDay() + 6) % 7))
}

/** Les jours affichés d'une semaine : du lundi au vendredi, ou au dimanche. */
export function weekDays(monday: string, withWeekend: boolean): string[] {
  return Array.from({ length: withWeekend ? 7 : 5 }, (_, i) => addDays(monday, i))
}

export function isWeekend(isoDate: string): boolean {
  const weekday = toUtc(isoDate).getUTCDay()
  return weekday === 0 || weekday === 6
}

/** « Semaine du 14 au 20 décembre 2026 » (ou « du 28 décembre 2026 au 3 janvier 2027 »). */
export function weekLabel(monday: string): string {
  const [year, month, day] = monday.split('-').map(Number)
  const [endYear, endMonth, endDay] = addDays(monday, 6).split('-').map(Number)
  if (year !== endYear) return `Semaine du ${day} ${MONTHS[month - 1]} ${year} au ${endDay} ${MONTHS[endMonth - 1]} ${endYear}`
  if (month !== endMonth) return `Semaine du ${day} ${MONTHS[month - 1]} au ${endDay} ${MONTHS[endMonth - 1]} ${year}`
  return `Semaine du ${day} au ${endDay} ${MONTHS[month - 1]} ${year}`
}

/** Ce que la grille sait d'un horaire : un jour (une date, ou un numéro pour
 *  l'horaire type d'une formation, US-036), des heures, un module. */
export type GridBlock = Pick<ScheduleBlock, 'id' | 'day' | 'startsAt' | 'endsAt' | 'moduleId' | 'moduleTitle' | 'trainerName'>

/** Une case : un jour, une demi-heure. */
export function cellId(day: string, start: number): string {
  return `cell:${day}:${start}`
}

export function parseCellId(id: string): { day: string; start: number } | null {
  // Un jour est une date (une session) ou un numéro (l'horaire type, US-036).
  const match = /^cell:([^:]+):(\d+)$/.exec(id)
  return match ? { day: match[1], start: Number(match[2]) } : null
}

export type Placement = { day: string; startsAt: string; endsAt: string }

/** Un nouvel horaire, déposé sur une case : une demi-heure. */
export function placeNew(day: string, start: number): Placement {
  return { day, startsAt: timeOf(start), endsAt: timeOf(Math.min(start + STEP, GRID_END)) }
}

/** Déplacer un horaire de `columns` jours visibles et de `rows` demi-heures :
 *  sa durée reste, et il ne sort pas de la grille. `null` s'il ne bouge pas, ou
 *  s'il tomberait hors des jours affichés. */
export function moveBy(block: Pick<GridBlock, 'day' | 'startsAt' | 'endsAt'>, days: readonly string[], columns: number, rows: number): Placement | null {
  const index = days.indexOf(block.day)
  const day = days[index + columns]
  if (index < 0 || day === undefined) return null
  const start = minutesOf(block.startsAt)
  const length = minutesOf(block.endsAt) - start
  const moved = Math.min(Math.max(start + rows * STEP, GRID_START), GRID_END - length)
  if (day === block.day && moved === start) return null
  return { day, startsAt: timeOf(moved), endsAt: timeOf(moved + length) }
}

/** Étirer (ou raccourcir) un horaire de `rows` demi-heures, par le bas : au
 *  moins une demi-heure, au plus jusqu'à 17 h. `null` s'il ne change pas. */
export function stretchBy(block: Pick<GridBlock, 'day' | 'startsAt' | 'endsAt'>, rows: number): Placement | null {
  const start = minutesOf(block.startsAt)
  const end = minutesOf(block.endsAt)
  const stretched = Math.min(Math.max(end + rows * STEP, start + STEP), GRID_END)
  return stretched === end ? null : { day: block.day, startsAt: block.startsAt, endsAt: timeOf(stretched) }
}

/** Les horaires d'un même jour qui se chevauchent se rangent côte à côte :
 *  la colonne de chacun, et le nombre de colonnes de son groupe. */
export function lanes(blocks: readonly Pick<GridBlock, 'id' | 'startsAt' | 'endsAt'>[]): Map<string, { lane: number; of: number }> {
  const sorted = [...blocks].sort((a, b) => a.startsAt.localeCompare(b.startsAt) || b.endsAt.localeCompare(a.endsAt))
  const result = new Map<string, { lane: number; of: number }>()
  let group: { id: string; lane: number }[] = []
  let laneEnds: number[] = []
  let groupEnd = -1
  const close = () => {
    for (const item of group) result.set(item.id, { lane: item.lane, of: laneEnds.length })
    group = []
    laneEnds = []
  }
  for (const block of sorted) {
    const start = minutesOf(block.startsAt)
    const end = minutesOf(block.endsAt)
    if (start >= groupEnd) close()
    let lane = laneEnds.findIndex((laneEnd) => laneEnd <= start)
    if (lane < 0) lane = laneEnds.push(end) - 1
    else laneEnds[lane] = end
    group.push({ id: block.id, lane })
    groupEnd = Math.max(groupEnd, end)
  }
  close()
  return result
}

/** Un prochain horaire du formateur, pour « Mes modules » (US-017). */
export type TrainerScheduleBlock = {
  id: string
  moduleId: string
  trainingTitle: string
  sessionLabel: string | null
  day: string
  startsAt: string
  endsAt: string
}
