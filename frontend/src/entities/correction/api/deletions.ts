import { apiGet, apiPost, apiPostJson } from '../../../shared/api'
import type { CorrectionRequest } from '../model/correction'

/** Les cinq fiches qui se suppriment (US-023). */
export type DeletableType = 'training' | 'module' | 'training_request' | 'training_session' | 'participant'

export type DeletedRecord = {
  targetType: DeletableType
  targetId: string
  label: string
  subjectType: string
  subjectId: string
  deletedAt: string
  deletedByName: string
  deletionReason: string
}

type DeletedDto = {
  target_type: DeletableType
  target_id: string
  label: string
  subject_type: string
  subject_id: string
  deleted_at: string
  deleted_by_name: string
  deletion_reason: string
}

export const DELETED_KEY = ['deleted-records'] as const

export async function fetchDeletedRecords(): Promise<DeletedRecord[]> {
  return (await apiGet<DeletedDto[]>('/deleted-records')).map((d) => ({
    targetType: d.target_type, targetId: d.target_id, label: d.label, subjectType: d.subject_type, subjectId: d.subject_id,
    deletedAt: d.deleted_at, deletedByName: d.deleted_by_name, deletionReason: d.deletion_reason,
  }))
}

export async function deleteRecord(type: DeletableType, id: string, reason: string): Promise<void> {
  await apiPost('/deleted-records', { target_type: type, target_id: id, reason })
}

export async function restoreRecord(type: DeletableType, id: string, reason: string): Promise<void> {
  await apiPost(`/deleted-records/${type}/${id}/restore`, { reason })
}

/** Supprimer la fiche visée et valider la demande, d'un coup (US-023). */
export async function deleteAndValidate(requestId: string, reason: string, note: string): Promise<CorrectionRequest['id']> {
  const result = await apiPostJson<{ id: string }>(`/correction-requests/${requestId}/delete-and-validate`, { reason, note: note || null })
  return result.id
}
