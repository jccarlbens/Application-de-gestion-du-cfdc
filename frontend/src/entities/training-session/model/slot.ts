/** Un créneau d'une session (US-016) : date et heures du calendrier de l'AAN. */
export type SessionSlot = {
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
export type SlotWarning = {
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

/** Les créneaux regroupés par jour, dans l'ordre. */
export function slotsByDay(slots: readonly SessionSlot[]): { day: string; slots: SessionSlot[] }[] {
  const days = new Map<string, SessionSlot[]>()
  for (const slot of [...slots].sort((a, b) => (a.day + a.startsAt).localeCompare(b.day + b.startsAt))) {
    days.set(slot.day, [...(days.get(slot.day) ?? []), slot])
  }
  return [...days].map(([day, list]) => ({ day, slots: list }))
}

/** Les heures proposées : au quart d'heure, de 6 h à 22 h (US-016, décision 5). */
export const QUARTER_HOURS: string[] = Array.from({ length: 16 * 4 + 1 }, (_, i) => {
  const minutes = 6 * 60 + i * 15
  return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`
})

/** Un prochain créneau du formateur, pour « Mes modules » (US-017). */
export type TrainerSlot = {
  id: string
  moduleId: string
  trainingTitle: string
  sessionLabel: string | null
  day: string
  startsAt: string
  endsAt: string
}
