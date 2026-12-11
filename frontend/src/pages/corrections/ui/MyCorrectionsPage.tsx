import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  KIND_LABELS,
  MY_CORRECTIONS_KEY,
  STATUS_LABELS,
  cancelCorrection,
  fetchMyCorrections,
  subjectPath,
  type CorrectionRequest,
  type CorrectionStatus,
} from '../../../entities/correction'
import { canRequestCorrection, canSeeCatalogue, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied, ButtonLink } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'

const STATUS_COLORS: Record<CorrectionStatus, string> = {
  pending: 'bg-amber-100 text-amber-900',
  corrected: 'bg-green-100 text-green-900',
  refused: 'bg-red-100 text-red-900',
  cancelled: 'bg-gray-200 text-gray-800',
}

function errorText(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

function Item({ request, viewer }: { request: CorrectionRequest; viewer: Viewer }) {
  const queryClient = useQueryClient()
  const cancel = useMutation({
    mutationFn: () => cancelCorrection(request.id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: MY_CORRECTIONS_KEY })
      void queryClient.invalidateQueries({ queryKey: ['history', request.subjectType, request.subjectId] })
    },
  })
  // Le formateur n'ouvre pas les fiches : pas de lien pour lui (US-021).
  const path = canSeeCatalogue(viewer.roles) ? subjectPath(request.subjectType, request.subjectId) : null
  return (
    <li className="rounded-md border border-brand-100 p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <p className="font-medium text-brand-900">
          {path ? <ButtonLink to={path} variant="ghost" size="sm" className="-ml-2.5 text-base text-brand-900">{request.targetLabel}</ButtonLink> : request.targetLabel}
        </p>
        <span className={`rounded-md px-2 py-0.5 text-xs font-medium ${STATUS_COLORS[request.status]}`}>{STATUS_LABELS[request.status]}</span>
      </div>
      <p className="text-sm text-brand-700">
        {KIND_LABELS[request.kind]} · demandée le {new Intl.DateTimeFormat('fr-FR').format(new Date(request.requestedAt))}
      </p>
      <p className="mt-1 whitespace-pre-line text-sm text-brand-900">{request.text}</p>
      {request.status === 'corrected' && request.decisionNote && (
        <p className="mt-1 text-sm text-green-900">Réponse : {request.decisionNote}</p>
      )}
      {request.status === 'refused' && request.decisionReason && (
        <p className="mt-1 text-sm text-red-800">Motif du refus : {request.decisionReason}</p>
      )}
      {request.status === 'pending' && (
        <button
          type="button"
          disabled={cancel.isPending}
          onClick={() => cancel.mutate()}
          className="mt-2 rounded-md border border-brand-100 px-3 py-1 text-sm font-medium text-brand-900 hover:bg-brand-50 disabled:opacity-60"
        >
          Annuler ma demande
        </button>
      )}
      {cancel.error && <p role="alert" className="mt-1 text-sm font-medium text-red-700">{errorText(cancel.error)}</p>}
    </li>
  )
}

function MyCorrections({ viewer }: { viewer: Viewer }) {
  const requests = useQuery({ queryKey: MY_CORRECTIONS_KEY, queryFn: fetchMyCorrections })
  if (requests.isPending) return <p className="text-brand-900">Chargement de vos demandes…</p>
  if (requests.isError) return <p role="alert" className="font-medium text-red-700">{errorText(requests.error)}</p>
  if (requests.data.length === 0) {
    return <p className="text-brand-900">Aucune demande pour l'instant. Le bouton « Demander une correction » se trouve sur chaque fiche.</p>
  }
  return (
    <ul className="space-y-3" aria-label="Mes demandes de correction">
      {requests.data.map((r) => (
        <Item key={r.id} request={r} viewer={viewer} />
      ))}
    </ul>
  )
}

/** « Mes demandes de correction » (US-021) : suivre ses demandes, annuler celles en attente. */
export function MyCorrectionsPage() {
  return (
    <AppShell>
      {(viewer) =>
        canRequestCorrection(viewer.roles) ? (
          <div className="max-w-3xl">
            <h1 className="mb-6 text-lg font-semibold text-brand-900">Mes demandes de correction</h1>
            <MyCorrections viewer={viewer} />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
