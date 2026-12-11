/** L'état d'une demande est celui de sa session (US-039, décision 5). */
export type RequestState = 'planned' | 'finished' | 'failed'

export const STATE_LABELS: Record<RequestState, string> = {
  planned: 'Planifiée',
  finished: 'Terminée',
  failed: 'Échouée',
}

/** Une demande de formation (US-014) ; à ne pas confondre avec une demande de correction. */
export type TrainingRequest = {
  id: string
  requestingService: string
  isExternal: boolean
  receivedOn: string
  trainingId: string
  trainingTitle: string
  expectedParticipants: number
  comment: string | null
  /** Sa session, créée avec elle (US-039) ; absente seulement d'une fiche supprimée. */
  sessionId: string | null
  startsOn: string | null
  endsOn: string | null
  state: RequestState | null
  recordedByName: string
  /** Une fiche supprimée (US-023) : seul l'administrateur la reçoit. */
  deletedAt?: string | null
  deletionReason?: string | null
}

export type TrainingRequestInput = {
  requestingService: string
  isExternal: boolean
  receivedOn: string
  trainingId: string
  expectedParticipants: string
  startsOn: string
  endsOn: string
  comment: string
}

// Les limites vérifiées par le serveur (US-014, décision 4), rappelées à l'écran.
export const SERVICE_MAX = 150
export const TEXT_MAX = 2000

/** « Aujourd'hui » dans le calendrier de l'AAN (AAAA-MM-JJ), pas celui de l'appareil en UTC. */
export function localToday(now: Date = new Date()): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Port-au-Prince' }).format(now)
}

/** Une date du calendrier, sans fuseau : « 20/11/2026 ». */
export function formatDate(isoDate: string): string {
  const [year, month, day] = isoDate.split('-')
  return `${day}/${month}/${year}`
}

/** Ce que la recopie de l'horaire type de la formation a laissé de côté, à
 *  l'enregistrement de la demande (US-036, décisions 2 et 4) : les jours qui ne
 *  tiennent pas dans les jours ouvrables de sa session, et les chevauchements
 *  du même formateur avec une autre session. */
export type ScheduleCopy = {
  copied: number
  skippedDays: number[]
  warnings: {
    sessionId: string
    trainingTitle: string
    sessionLabel: string | null
    day: string
    startsAt: string
    endsAt: string
  }[]
}
