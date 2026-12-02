import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import {
  ALL_CORRECTIONS_KEY,
  KIND_LABELS,
  MY_CORRECTIONS_KEY,
  PENDING_COUNT_KEY,
  STATUS_LABELS,
  TEXT_MAX,
  decideCorrection,
  fetchAllCorrections,
  subjectPath,
  type CorrectionRequest,
  type CorrectionStatus,
} from '../../../entities/correction'
import { canReadAllCorrections, isAdmin, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'

const FILTERS: { value: CorrectionStatus | ''; label: string }[] = [
  { value: 'pending', label: 'En attente' },
  { value: 'corrected', label: 'Corrigées' },
  { value: 'refused', label: 'Refusées' },
  { value: 'cancelled', label: 'Annulées' },
  { value: '', label: 'Toutes' },
]

const inputClass = 'mt-1 w-full rounded-md border border-brand-100 px-3 py-2'
const primary = 'rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:opacity-60'
const secondary = 'rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50 disabled:opacity-60'

function errorText(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

function formatDay(iso: string): string {
  return new Intl.DateTimeFormat('fr-FR').format(new Date(iso))
}

/** Valider (mot facultatif) ou refuser (motif obligatoire) : la décision est définitive (US-022). */
function DecisionForm({ request, onDone }: { request: CorrectionRequest; onDone: () => void }) {
  const queryClient = useQueryClient()
  const [mode, setMode] = useState<'corrected' | 'refused'>(request.kind === 'deletion' ? 'refused' : 'corrected')
  const [text, setText] = useState('')
  const mutation = useMutation({
    mutationFn: () => decideCorrection(request.id, mode, mode === 'refused' ? text : '', mode === 'corrected' ? text : ''),
    onSuccess: () => {
      for (const key of [ALL_CORRECTIONS_KEY, MY_CORRECTIONS_KEY, PENDING_COUNT_KEY]) void queryClient.invalidateQueries({ queryKey: key })
      void queryClient.invalidateQueries({ queryKey: ['history', request.subjectType, request.subjectId] })
      onDone()
    },
  })
  const name = `decision-${request.id}`
  return (
    <form
      className="mt-3 space-y-3 rounded-md border border-brand-100 p-3"
      aria-label={`Décider : ${request.targetLabel}`}
      noValidate
      onSubmit={(e: FormEvent) => { e.preventDefault(); mutation.mutate() }}
    >
      <fieldset>
        <legend className="text-sm font-medium text-brand-900">Décision</legend>
        <div className="mt-1 flex flex-wrap gap-4 text-sm text-brand-900">
          <label className="flex items-center gap-2">
            <input type="radio" name={name} checked={mode === 'corrected'} disabled={request.kind === 'deletion'} onChange={() => setMode('corrected')} />
            Valider : c'est corrigé
          </label>
          <label className="flex items-center gap-2">
            <input type="radio" name={name} checked={mode === 'refused'} onChange={() => setMode('refused')} />
            Refuser
          </label>
        </div>
      </fieldset>
      <label className="block text-sm font-medium text-brand-900">
        {mode === 'refused' ? 'Motif du refus' : 'Un mot pour le demandeur (facultatif)'}
        <textarea className={inputClass} rows={2} maxLength={TEXT_MAX} value={text} onChange={(e) => { setText(e.target.value); mutation.reset() }} />
      </label>
      <div className="flex flex-wrap gap-3">
        <button type="submit" className={primary} disabled={mutation.isPending}>Enregistrer la décision</button>
        <button type="button" className={secondary} onClick={onDone}>Annuler</button>
      </div>
      {mutation.error && <p role="alert" className="text-sm font-medium text-red-700">{errorText(mutation.error)}</p>}
    </form>
  )
}

function Item({ request, viewer }: { request: CorrectionRequest; viewer: Viewer }) {
  const [deciding, setDeciding] = useState(false)
  const path = subjectPath(request.subjectType, request.subjectId)
  return (
    <li className="rounded-md border border-brand-100 p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <p className="font-medium text-brand-900">
          {path ? <Link to={path} className="underline">{request.targetLabel}</Link> : request.targetLabel}
        </p>
        <span className="text-sm font-medium text-brand-700">{STATUS_LABELS[request.status]}</span>
      </div>
      <p className="text-sm text-brand-700">
        {KIND_LABELS[request.kind]} · {request.requestedByName}, le {formatDay(request.requestedAt)}
      </p>
      <p className="mt-1 whitespace-pre-line text-sm text-brand-900">{request.text}</p>
      {request.decidedByName && request.decidedAt && (
        <p className="mt-1 text-sm text-brand-700">
          Décidée par {request.decidedByName}, le {formatDay(request.decidedAt)}
          {request.decisionNote && <> — {request.decisionNote}</>}
          {request.decisionReason && <> — motif : {request.decisionReason}</>}
        </p>
      )}
      {request.status === 'pending' && isAdmin(viewer.roles) && !deciding && (
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <button type="button" className={primary} onClick={() => setDeciding(true)}>Décider</button>
          {request.kind === 'deletion' && <span className="text-sm text-brand-700">La suppression arrive bientôt : cette demande ne peut qu'être refusée pour l'instant.</span>}
        </div>
      )}
      {deciding && <DecisionForm request={request} onDone={() => setDeciding(false)} />}
    </li>
  )
}

/** « Demandes de correction » (US-022) : l'administrateur décide, le coordonnateur lit. */
function Corrections({ viewer }: { viewer: Viewer }) {
  const [status, setStatus] = useState<CorrectionStatus | ''>('pending')
  const requests = useQuery({ queryKey: [...ALL_CORRECTIONS_KEY, status], queryFn: () => fetchAllCorrections(status) })
  return (
    <>
      <label className="mb-4 block text-sm font-medium text-brand-900">
        Statut
        <select className="ml-2 rounded-md border border-brand-100 px-2 py-1" value={status} onChange={(e) => setStatus(e.target.value as CorrectionStatus | '')}>
          {FILTERS.map((f) => (
            <option key={f.value} value={f.value}>{f.label}</option>
          ))}
        </select>
      </label>
      {requests.isPending && <p className="text-brand-900">Chargement des demandes…</p>}
      {requests.isError && <p role="alert" className="font-medium text-red-700">{errorText(requests.error)}</p>}
      {requests.data && requests.data.length === 0 && <p className="text-brand-900">Aucune demande.</p>}
      {requests.data && requests.data.length > 0 && (
        <ul className="space-y-3" aria-label="Demandes de correction">
          {requests.data.map((r) => (
            <Item key={r.id} request={r} viewer={viewer} />
          ))}
        </ul>
      )}
    </>
  )
}

export function CorrectionsPage() {
  return (
    <AppShell>
      {(viewer) =>
        canReadAllCorrections(viewer.roles) ? (
          <div className="max-w-3xl">
            <h1 className="mb-6 text-lg font-semibold text-brand-900">Demandes de correction</h1>
            <Corrections viewer={viewer} />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
