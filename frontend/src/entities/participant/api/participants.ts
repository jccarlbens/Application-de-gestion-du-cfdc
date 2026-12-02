import { apiGet, apiPostJson } from '../../../shared/api'
import type { Enrollment, Participant, ParticipantInput } from '../model/participant'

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

/** Enregistre une nouvelle personne et l'inscrit. */
export async function enrollNew(sessionId: string, input: ParticipantInput): Promise<Enrollment> {
  const participant = {
    last_name: input.lastName, first_name: input.firstName, job_title: input.jobTitle, organization: input.organization,
    is_external: input.isExternal, nif: input.nif || null, cin: input.cin || null, phone: input.phone || null,
    phone_country: input.phoneCountry,
  }
  return toEnrollment(await apiPostJson<EnrollmentDto>(`/training-sessions/${sessionId}/enrollments`, { participant }))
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
