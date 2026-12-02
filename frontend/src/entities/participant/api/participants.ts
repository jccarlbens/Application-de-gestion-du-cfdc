import { apiGet, apiPostJson, apiPut } from '../../../shared/api'
import type { Enrollment, Participant, ParticipantInput, ParticipantPage, ParticipantRecord } from '../model/participant'

type ParticipantDto = {
  id: string
  last_name: string
  first_name: string
  job_title: string
  organization: string
  is_external: boolean
  nif: string | null
  cin: string | null
  phone: string | null
}

type EnrollmentDto = {
  id: string
  session_id: string
  participant: ParticipantDto
  enrolled_by_name: string
  enrolled_at: string
  withdrawn_at: string | null
  withdrawn_by_name: string | null
  withdrawal_reason: string | null
}

const toParticipant = (d: ParticipantDto): Participant => ({
  id: d.id, lastName: d.last_name, firstName: d.first_name, jobTitle: d.job_title, organization: d.organization,
  isExternal: d.is_external, nif: d.nif, cin: d.cin, phone: d.phone,
})

const toEnrollment = (d: EnrollmentDto): Enrollment => ({
  id: d.id, sessionId: d.session_id, participant: toParticipant(d.participant), enrolledByName: d.enrolled_by_name,
  enrolledAt: d.enrolled_at, withdrawnAt: d.withdrawn_at, withdrawnByName: d.withdrawn_by_name, withdrawalReason: d.withdrawal_reason,
})

/** Toutes les inscriptions d'une session, retirées comprises (US-018). */
export async function fetchEnrollments(sessionId: string): Promise<Enrollment[]> {
  return (await apiGet<EnrollmentDto[]>(`/training-sessions/${sessionId}/enrollments`)).map(toEnrollment)
}

/** Inscrit une personne déjà enregistrée. */
export async function enrollKnown(sessionId: string, participantId: string): Promise<Enrollment> {
  return toEnrollment(await apiPostJson<EnrollmentDto>(`/training-sessions/${sessionId}/enrollments`, { participant_id: participantId }))
}

const toDto = (input: ParticipantInput) => ({
  last_name: input.lastName, first_name: input.firstName, job_title: input.jobTitle, organization: input.organization,
  is_external: input.isExternal, nif: input.nif || null, cin: input.cin || null, phone: input.phone || null,
  phone_country: input.phoneCountry,
})

/** Enregistre une nouvelle personne et l'inscrit. */
export async function enrollNew(sessionId: string, input: ParticipantInput): Promise<Enrollment> {
  return toEnrollment(await apiPostJson<EnrollmentDto>(`/training-sessions/${sessionId}/enrollments`, { participant: toDto(input) }))
}

export async function withdrawEnrollment(enrollmentId: string, reason: string): Promise<Enrollment> {
  return toEnrollment(await apiPostJson<EnrollmentDto>(`/enrollments/${enrollmentId}/withdraw`, { reason }))
}

/** Retrouver par NIF ou CIN ; le numéro voyage dans le corps, pas dans l'adresse. */
export async function lookupParticipant(kind: 'nif' | 'cin', value: string): Promise<Participant | null> {
  const result = await apiPostJson<{ participant: ParticipantDto | null }>('/participants/lookup', { [kind]: value })
  return result.participant ? toParticipant(result.participant) : null
}

export async function searchParticipants(query: string): Promise<Participant[]> {
  return (await apiGet<ParticipantDto[]>(`/participants/search?q=${encodeURIComponent(query)}`)).map(toParticipant)
}

type RowDto = ParticipantDto & { session_count: number }

type RecordDto = ParticipantDto & {
  created_by_name: string
  created_at: string
  deleted_at?: string | null
  deletion_reason?: string | null
  sessions: { id: string; training_title: string; label: string | null; starts_on: string; ends_on: string; status: 'planned' | 'finished' | 'cancelled' }[]
}

/** 50 participants par nom, filtrés par un nom ou un numéro (US-019). */
export async function fetchParticipants(query: string, offset: number): Promise<ParticipantPage> {
  const params = new URLSearchParams({ offset: String(offset) })
  if (query.trim()) params.set('q', query.trim())
  const page = await apiGet<{ items: RowDto[]; has_more: boolean }>(`/participants?${params.toString()}`)
  return { items: page.items.map((d) => ({ ...toParticipant(d), sessionCount: d.session_count })), hasMore: page.has_more }
}

export async function fetchParticipant(id: string): Promise<ParticipantRecord> {
  const d = await apiGet<RecordDto>(`/participants/${id}`)
  return {
    participant: toParticipant(d),
    createdByName: d.created_by_name,
    createdAt: d.created_at,
    deletedAt: d.deleted_at ?? null,
    deletionReason: d.deletion_reason ?? null,
    sessions: d.sessions.map((s) => ({
      id: s.id, trainingTitle: s.training_title, label: s.label, startsOn: s.starts_on, endsOn: s.ends_on, status: s.status,
    })),
  }
}

/** La correction d'une fiche par l'administrateur (US-019). */
export async function correctParticipant(id: string, input: ParticipantInput): Promise<Participant> {
  return toParticipant(await apiPut<ParticipantDto>(`/participants/${id}`, toDto(input)))
}
