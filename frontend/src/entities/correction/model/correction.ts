/** Ce que vise une demande de correction (US-021). */
export type CorrectionTarget =
  | 'training' | 'module' | 'training_request' | 'training_session' | 'schedule_block' | 'participant' | 'enrollment'

export type CorrectionKind = 'modification' | 'deletion'
export type CorrectionStatus = 'pending' | 'corrected' | 'refused' | 'cancelled'

export type CorrectionRequest = {
  id: string
  targetType: CorrectionTarget
  targetId: string
  /** Le libellé de ce qui était visé, au moment de la demande. */
  targetLabel: string
  /** La fiche sous laquelle la demande se range (historique, lien). */
  subjectType: string
  subjectId: string
  kind: CorrectionKind
  text: string
  status: CorrectionStatus
  requestedByName: string
  requestedAt: string
  decidedByName: string | null
  decidedAt: string | null
  decisionReason: string | null
  /** Le mot facultatif de l'administrateur en validant (US-022). */
  decisionNote: string | null
}

/** Un choix de « Concerne » : la fiche, ou ce qu'elle contient (décision 1). */
export type CorrectionOption = { type: CorrectionTarget; id: string; label: string }

export const TEXT_MAX = 2000

export const KIND_LABELS: Record<CorrectionKind, string> = { modification: 'Modification', deletion: 'Suppression' }

export const STATUS_LABELS: Record<CorrectionStatus, string> = {
  pending: 'En attente', corrected: 'Corrigée', refused: 'Refusée', cancelled: 'Annulée',
}

/** L'adresse de la fiche sous laquelle se range une demande, s'il y en a une. */
export function subjectPath(subjectType: string, subjectId: string): string | null {
  const paths: Record<string, string> = {
    trainings: '/formations', training_requests: '/demandes', training_sessions: '/sessions', participants: '/participants',
  }
  return paths[subjectType] ? `${paths[subjectType]}/${subjectId}` : null
}
