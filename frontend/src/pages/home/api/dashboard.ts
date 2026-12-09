import { apiGet } from '../../../shared/api'
import type { UpcomingSession } from './overview'

type UpcomingDto = {
  id: string; training_title: string; label: string | null; domain_name: string; starts_on: string; ends_on: string; enrolled: number
}
type DashboardDto = {
  today: string
  upcoming: { sessions: UpcomingDto[]; total: number; mine_only: boolean }
  activity: { requests_received: number; sessions_planned: number; participants_enrolled: number } | null
  waiting: {
    requests_to_decide: number | null
    corrections_pending: number | null
    my_corrections_pending: number | null
    my_corrections_answered: number | null
  } | null
  month: { period_from: string; period_to: string; sessions_held: number; people_trained: number; requests_received: number } | null
}

/** Le tableau de bord de l'accueil (US-032) : un bloc absent vaut `null`, le rôle n'y a pas droit. */
export type Dashboard = {
  today: string
  upcoming: { sessions: UpcomingSession[]; total: number; mineOnly: boolean }
  activity: { requestsReceived: number; sessionsPlanned: number; participantsEnrolled: number } | null
  waiting: {
    requestsToDecide: number | null
    correctionsPending: number | null
    myCorrectionsPending: number | null
    myCorrectionsAnswered: number | null
  } | null
  month: { periodFrom: string; periodTo: string; sessionsHeld: number; peopleTrained: number; requestsReceived: number } | null
}

export function toDashboard(d: DashboardDto): Dashboard {
  return {
    today: d.today,
    upcoming: {
      sessions: d.upcoming.sessions.map((x) => ({
        id: x.id, trainingTitle: x.training_title, label: x.label, domainName: x.domain_name, startsOn: x.starts_on, endsOn: x.ends_on,
        enrolled: x.enrolled,
      })),
      total: d.upcoming.total,
      mineOnly: d.upcoming.mine_only,
    },
    activity: d.activity && {
      requestsReceived: d.activity.requests_received,
      sessionsPlanned: d.activity.sessions_planned,
      participantsEnrolled: d.activity.participants_enrolled,
    },
    waiting: d.waiting && {
      requestsToDecide: d.waiting.requests_to_decide,
      correctionsPending: d.waiting.corrections_pending,
      myCorrectionsPending: d.waiting.my_corrections_pending,
      myCorrectionsAnswered: d.waiting.my_corrections_answered,
    },
    month: d.month && {
      periodFrom: d.month.period_from,
      periodTo: d.month.period_to,
      sessionsHeld: d.month.sessions_held,
      peopleTrained: d.month.people_trained,
      requestsReceived: d.month.requests_received,
    },
  }
}

export const DASHBOARD_KEY = ['dashboard'] as const

export async function fetchDashboard(): Promise<Dashboard> {
  return toDashboard(await apiGet<DashboardDto>('/dashboard'))
}
