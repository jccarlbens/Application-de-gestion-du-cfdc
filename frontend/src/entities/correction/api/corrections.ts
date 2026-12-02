import { apiGet, apiPostAction, apiPostJson } from '../../../shared/api'
import type { CorrectionKind, CorrectionRequest, CorrectionStatus, CorrectionTarget } from '../model/correction'

type Dto = {
  id: string
  target_type: CorrectionTarget
  target_id: string
  target_label: string
  subject_type: string
  subject_id: string
  kind: CorrectionKind
  text: string
  status: CorrectionRequest['status']
  requested_by_name: string
  requested_at: string
  decided_by_name: string | null
  decided_at: string | null
  decision_reason: string | null
  decision_note: string | null
}

const toRequest = (d: Dto): CorrectionRequest => ({
  id: d.id, targetType: d.target_type, targetId: d.target_id, targetLabel: d.target_label,
  subjectType: d.subject_type, subjectId: d.subject_id, kind: d.kind, text: d.text, status: d.status,
  requestedByName: d.requested_by_name, requestedAt: d.requested_at, decidedByName: d.decided_by_name,
  decidedAt: d.decided_at, decisionReason: d.decision_reason, decisionNote: d.decision_note,
})

export const MY_CORRECTIONS_KEY = ['my-corrections'] as const

export async function createCorrection(type: CorrectionTarget, id: string, kind: CorrectionKind, text: string): Promise<CorrectionRequest> {
  return toRequest(await apiPostJson<Dto>('/correction-requests', { target_type: type, target_id: id, kind, text }))
}

export async function fetchMyCorrections(): Promise<CorrectionRequest[]> {
  return (await apiGet<Dto[]>('/me/correction-requests')).map(toRequest)
}

export async function cancelCorrection(id: string): Promise<CorrectionRequest> {
  return toRequest(await apiPostAction<Dto>(`/correction-requests/${id}/cancel`))
}

export const ALL_CORRECTIONS_KEY = ['corrections'] as const
export const PENDING_COUNT_KEY = ['corrections', 'pending-count'] as const

/** Toutes les demandes, pour l'administrateur et le coordonnateur (US-022). */
export async function fetchAllCorrections(status: CorrectionStatus | ''): Promise<CorrectionRequest[]> {
  return (await apiGet<Dto[]>(`/correction-requests${status ? `?status=${status}` : ''}`)).map(toRequest)
}

export async function fetchPendingCount(): Promise<number> {
  return (await apiGet<{ pending: number }>('/correction-requests/pending-count')).pending
}

/** Valider (« corrigée », mot facultatif) ou refuser (motif obligatoire). */
export async function decideCorrection(
  id: string, status: 'corrected' | 'refused', reason: string, note: string,
): Promise<CorrectionRequest> {
  return toRequest(await apiPostJson<Dto>(`/correction-requests/${id}/decision`, { status, reason: reason || null, note: note || null }))
}
