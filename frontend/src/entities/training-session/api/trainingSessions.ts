import { apiGet, apiPostAction, apiPostJson, apiPut } from '../../../shared/api'
import type { SessionStatus, TrainingSession } from '../model/trainingSession'

type Dto = {
  id: string
  training_id: string
  training_title: string
  request_id: string | null
  request_service: string | null
  label: string | null
  starts_on: string
  ends_on: string
  status: SessionStatus
  cancel_reason: string | null
  planned_by_name: string
  domain_id?: string | null
  domain_name?: string | null
  request_expected_participants?: number | null
  enrolled?: number
  deleted_at?: string | null
  deletion_reason?: string | null
}

const toSession = (d: Dto): TrainingSession => ({
  id: d.id,
  trainingId: d.training_id,
  trainingTitle: d.training_title,
  requestId: d.request_id,
  requestService: d.request_service,
  label: d.label,
  startsOn: d.starts_on,
  endsOn: d.ends_on,
  status: d.status,
  cancelReason: d.cancel_reason,
  plannedByName: d.planned_by_name,
  domainId: d.domain_id ?? null,
  domainName: d.domain_name ?? null,
  requestExpectedParticipants: d.request_expected_participants ?? null,
  enrolled: d.enrolled ?? 0,
  deletedAt: d.deleted_at ?? null,
  deletionReason: d.deletion_reason ?? null,
})

export type SessionScope = { trainingId?: string; requestId?: string }

export async function fetchTrainingSessions(scope: SessionScope = {}): Promise<TrainingSession[]> {
  const path = scope.trainingId
    ? `/trainings/${scope.trainingId}/sessions`
    : scope.requestId
      ? `/training-requests/${scope.requestId}/sessions`
      : '/training-sessions'
  return (await apiGet<Dto[]>(path)).map(toSession)
}

export async function fetchTrainingSession(id: string): Promise<TrainingSession> {
  return toSession(await apiGet<Dto>(`/training-sessions/${encodeURIComponent(id)}`))
}

export type SessionPlan = { trainingId: string; requestId: string; label: string; startsOn: string; endsOn: string }

export async function planTrainingSession(plan: SessionPlan): Promise<TrainingSession> {
  return toSession(
    await apiPostJson<Dto>('/training-sessions', {
      training_id: plan.requestId ? null : plan.trainingId || null,
      request_id: plan.requestId || null,
      label: plan.label.trim() || null,
      starts_on: plan.startsOn || null,
      ends_on: plan.endsOn || null,
    }),
  )
}

export async function rescheduleTrainingSession(id: string, startsOn: string, endsOn: string): Promise<TrainingSession> {
  return toSession(await apiPut<Dto>(`/training-sessions/${id}/dates`, { starts_on: startsOn || null, ends_on: endsOn || null }))
}

export async function cancelTrainingSession(id: string, reason: string): Promise<TrainingSession> {
  return toSession(await apiPostJson<Dto>(`/training-sessions/${id}/cancel`, { reason: reason.trim() || null }))
}

export async function restoreTrainingSession(id: string): Promise<TrainingSession> {
  return toSession(await apiPostAction<Dto>(`/training-sessions/${id}/restore`))
}

/** Les sessions d'une période, pour le calendrier (US-017). */
export async function fetchCalendarSessions(from: string, to: string, domainId: string, statuses: SessionStatus[]): Promise<TrainingSession[]> {
  const query = new URLSearchParams({ from, to })
  if (domainId) query.set('domain_id', domainId)
  for (const status of statuses) query.append('status', status)
  return (await apiGet<Dto[]>(`/training-sessions?${query.toString()}`)).map(toSession)
}

/** La recherche de sessions (US-028), avec la requête de `searchQuery`. */
export async function searchTrainingSessions(query: string): Promise<TrainingSession[]> {
  return (await apiGet<Dto[]>(`/training-sessions${query ? `?${query}` : ''}`)).map(toSession)
}

/** Une session du formateur connecté, ses créneaux à lui et les seuls noms
 *  des inscrits (US-020). */
export type MySession = {
  session: TrainingSession
  slots: { id: string; day: string; startsAt: string; endsAt: string; moduleTitle: string }[]
  participants: { firstName: string; lastName: string; enrollmentId: string }[]
}

type MySessionDto = {
  session: Dto
  slots: { id: string; day: string; starts_at: string; ends_at: string; module_title: string }[]
  participants: { first_name: string; last_name: string; enrollment_id: string }[]
}

export async function fetchMySessions(): Promise<MySession[]> {
  return (await apiGet<MySessionDto[]>('/me/sessions')).map((d) => ({
    session: toSession(d.session),
    slots: d.slots.map((s) => ({ id: s.id, day: s.day, startsAt: s.starts_at, endsAt: s.ends_at, moduleTitle: s.module_title })),
    participants: d.participants.map((n) => ({ firstName: n.first_name, lastName: n.last_name, enrollmentId: n.enrollment_id })),
  }))
}
