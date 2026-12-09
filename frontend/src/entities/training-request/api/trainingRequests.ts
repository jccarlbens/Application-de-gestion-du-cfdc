import { apiGet, apiPostJson, apiPut } from '../../../shared/api'
import type { RequestState, TrainingRequest, TrainingRequestInput } from '../model/trainingRequest'

type Dto = {
  id: string
  requesting_service: string
  is_external: boolean
  received_on: string
  training_id: string
  training_title: string
  expected_participants: number
  desired_period: string | null
  comment: string | null
  state: RequestState
  closed_by_name: string | null
  closed_at: string | null
  close_reason: string | null
  recorded_by_name: string
  deleted_at?: string | null
  deletion_reason?: string | null
}

const toRequest = (d: Dto): TrainingRequest => ({
  id: d.id,
  requestingService: d.requesting_service,
  isExternal: d.is_external,
  receivedOn: d.received_on,
  trainingId: d.training_id,
  trainingTitle: d.training_title,
  expectedParticipants: d.expected_participants,
  desiredPeriod: d.desired_period,
  comment: d.comment,
  state: d.state,
  closedByName: d.closed_by_name,
  closedAt: d.closed_at,
  closeReason: d.close_reason,
  recordedByName: d.recorded_by_name,
  deletedAt: d.deleted_at ?? null,
  deletionReason: d.deletion_reason ?? null,
})

function toBody(input: TrainingRequestInput) {
  const participants = Number.parseInt(input.expectedParticipants, 10)
  return {
    requesting_service: input.requestingService,
    is_external: input.isExternal,
    received_on: input.receivedOn || null,
    training_id: input.trainingId || null,
    expected_participants: Number.isNaN(participants) ? null : participants,
    desired_period: input.desiredPeriod.trim() || null,
    comment: input.comment.trim() || null,
  }
}

export async function fetchTrainingRequests(state: RequestState | ''): Promise<TrainingRequest[]> {
  const query = state ? `?state=${state}` : ''
  return (await apiGet<Dto[]>(`/training-requests${query}`)).map(toRequest)
}

export async function fetchTrainingRequest(id: string): Promise<TrainingRequest> {
  return toRequest(await apiGet<Dto>(`/training-requests/${encodeURIComponent(id)}`))
}

export async function createTrainingRequest(input: TrainingRequestInput): Promise<TrainingRequest> {
  return toRequest(await apiPostJson<Dto>('/training-requests', toBody(input)))
}

export async function adjustTrainingRequest(id: string, input: TrainingRequestInput): Promise<TrainingRequest> {
  return toRequest(await apiPut<Dto>(`/training-requests/${id}`, toBody(input)))
}

/** Classer une demande sans suite (US-033) : le coordonnateur ou l'administrateur, avec un motif. */
export async function closeTrainingRequest(id: string, reason: string): Promise<TrainingRequest> {
  return toRequest(await apiPostJson<Dto>(`/training-requests/${id}/close`, { reason: reason.trim() }))
}
