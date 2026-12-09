import { apiGet } from '../../../shared/api'

type DomainDto = { domain_id: string; domain_name: string; sessions_held: number; people_trained: number; enrollments: number }
type RequestToPlanDto = {
  id: string; requesting_service: string; is_external: boolean; received_on: string; training_title: string; expected_participants: number
}
type UpcomingDto = {
  id: string; training_title: string; label: string | null; domain_name: string; starts_on: string; ends_on: string; enrolled: number
}
type OverviewDto = {
  period_from: string
  period_to: string
  today: string
  sessions_held: number
  people_trained: number
  people_trained_internal: number
  people_trained_external: number
  enrollments: number
  requests_received: number
  requests_received_internal: number
  requests_received_external: number
  requests_to_plan: number
  by_domain: DomainDto[]
  requests_to_plan_list: RequestToPlanDto[]
  upcoming_sessions: UpcomingDto[]
  upcoming_until: string
}

export type DomainFigures = { domainId: string; domainName: string; sessionsHeld: number; peopleTrained: number; enrollments: number }
export type RequestToPlan = {
  id: string; requestingService: string; isExternal: boolean; receivedOn: string; trainingTitle: string; expectedParticipants: number
}
export type UpcomingSession = {
  id: string; trainingTitle: string; label: string | null; domainName: string; startsOn: string; endsOn: string; enrolled: number
}
export type Overview = {
  periodFrom: string
  periodTo: string
  today: string
  sessionsHeld: number
  peopleTrained: number
  peopleTrainedInternal: number
  peopleTrainedExternal: number
  enrollments: number
  requestsReceived: number
  requestsReceivedInternal: number
  requestsReceivedExternal: number
  requestsToPlan: number
  byDomain: DomainFigures[]
  requestsToPlanList: RequestToPlan[]
  upcomingSessions: UpcomingSession[]
  upcomingUntil: string
}

export function toOverview(d: OverviewDto): Overview {
  return {
    periodFrom: d.period_from,
    periodTo: d.period_to,
    today: d.today,
    sessionsHeld: d.sessions_held,
    peopleTrained: d.people_trained,
    peopleTrainedInternal: d.people_trained_internal,
    peopleTrainedExternal: d.people_trained_external,
    enrollments: d.enrollments,
    requestsReceived: d.requests_received,
    requestsReceivedInternal: d.requests_received_internal,
    requestsReceivedExternal: d.requests_received_external,
    requestsToPlan: d.requests_to_plan,
    byDomain: d.by_domain.map((x) => ({
      domainId: x.domain_id, domainName: x.domain_name, sessionsHeld: x.sessions_held, peopleTrained: x.people_trained, enrollments: x.enrollments,
    })),
    requestsToPlanList: d.requests_to_plan_list.map((x) => ({
      id: x.id, requestingService: x.requesting_service, isExternal: x.is_external, receivedOn: x.received_on,
      trainingTitle: x.training_title, expectedParticipants: x.expected_participants,
    })),
    upcomingSessions: d.upcoming_sessions.map((x) => ({
      id: x.id, trainingTitle: x.training_title, label: x.label, domainName: x.domain_name, startsOn: x.starts_on, endsOn: x.ends_on,
      enrolled: x.enrolled,
    })),
    upcomingUntil: d.upcoming_until,
  }
}

export async function fetchOverview(from: string, to: string): Promise<Overview> {
  return toOverview(await apiGet<OverviewDto>(`/overview?from=${from}&to=${to}`))
}
