/** L'état d'une demande se déduit de ses sessions (US-033) : il n'y a plus de décision. */
export type RequestState = 'received' | 'planned' | 'closed'

export const STATE_LABELS: Record<RequestState, string> = {
  received: 'Reçue',
  planned: 'Planifiée',
  closed: 'Sans suite',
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
  desiredPeriod: string | null
  comment: string | null
  state: RequestState
  closedByName: string | null
  closedAt: string | null
  closeReason: string | null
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
  desiredPeriod: string
  comment: string
}

// Les limites vérifiées par le serveur (US-014, décision 4), rappelées à l'écran.
export const SERVICE_MAX = 150
export const PERIOD_MAX = 100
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
