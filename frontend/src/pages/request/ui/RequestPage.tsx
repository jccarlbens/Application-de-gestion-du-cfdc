import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { CorrectionButton, RecordDeletion } from '../../../entities/correction'
import { HistoryPanel } from '../../../entities/history'
import { fetchTrainings, trainingOptions } from '../../../entities/training'
import {
  RequestFields,
  RequestStateBadge,
  TEXT_MAX,
  adjustTrainingRequest,
  closeTrainingRequest,
  fetchTrainingRequest,
  formatDate,
  type TrainingRequest,
  type TrainingRequestInput,
} from '../../../entities/training-request'
import { canAdjustRequest, canCloseRequest, canRequestCorrection, canSeeCatalogue, isAdmin, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'
import { RequestSessions } from './RequestSessions'

const primary = 'rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:opacity-60'
const secondary = 'rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50'

function errorText(error: unknown): string | null {
  if (!error) return null
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

function useRefresh(id: string) {
  const queryClient = useQueryClient()
  return (updated: TrainingRequest) => {
    queryClient.setQueryData(['training-request', id], updated)
    void queryClient.invalidateQueries({ queryKey: ['training-requests'] })
    void queryClient.invalidateQueries({ queryKey: ['history', 'training_requests', id] })
  }
}

/** Classer sans suite une demande qui ne sera pas planifiée (US-033) : un motif obligatoire.
 *  Planifier une session plus tard lève le classement. */
function CloseForm({ request, onDone }: { request: TrainingRequest; onDone: () => void }) {
  const refresh = useRefresh(request.id)
  const [reason, setReason] = useState('')
  const mutation = useMutation({
    mutationFn: () => closeTrainingRequest(request.id, reason),
    onSuccess: (updated) => {
      refresh(updated)
      onDone()
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate()
  }

  const error = errorText(mutation.error)
  return (
    <form onSubmit={submit} noValidate className="mt-4 space-y-3 rounded-md border border-brand-100 p-4" aria-label="Classer sans suite">
      <label className="block text-sm font-medium text-brand-900">
        Motif du classement sans suite
        <textarea
          className="mt-1 w-full rounded-md border border-brand-100 px-3 py-2"
          rows={2}
          maxLength={TEXT_MAX}
          value={reason}
          onChange={(event) => {
            setReason(event.target.value)
            mutation.reset()
          }}
        />
      </label>
      {error && (
        <p role="alert" className="text-sm font-medium text-red-700">
          {error}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={mutation.isPending} className={primary}>
          Classer sans suite
        </button>
        <button type="button" onClick={onDone} className={secondary}>
          Annuler
        </button>
      </div>
    </form>
  )
}

function AdjustForm({ request, onDone }: { request: TrainingRequest; onDone: () => void }) {
  const refresh = useRefresh(request.id)
  const trainings = useQuery({ queryKey: ['trainings'], queryFn: fetchTrainings })
  const [value, setValue] = useState<TrainingRequestInput>({
    requestingService: request.requestingService,
    isExternal: request.isExternal,
    receivedOn: request.receivedOn,
    trainingId: request.trainingId,
    expectedParticipants: String(request.expectedParticipants),
    desiredPeriod: request.desiredPeriod ?? '',
    comment: request.comment ?? '',
  })
  const mutation = useMutation({
    mutationFn: () => adjustTrainingRequest(request.id, value),
    onSuccess: (updated) => {
      refresh(updated)
      onDone()
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate()
  }

  const error = errorText(mutation.error)
  return (
    <form onSubmit={submit} noValidate className="mt-4 space-y-4 rounded-md border border-brand-100 p-4" aria-label="Ajuster la demande">
      <RequestFields
        value={value}
        trainings={trainingOptions(trainings.data ?? [])}
        canCreateTraining={false}
        onChange={(next) => {
          setValue(next)
          mutation.reset()
        }}
      />
      {error && (
        <p role="alert" className="text-sm font-medium text-red-700">
          {error}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={mutation.isPending} className={primary}>
          Enregistrer les modifications
        </button>
        <button type="button" onClick={onDone} className={secondary}>
          Annuler
        </button>
      </div>
    </form>
  )
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-sm font-medium text-brand-900">{label}</dt>
      <dd className="text-brand-900">{children}</dd>
    </div>
  )
}

function RequestDetails({ id, viewer }: { id: string; viewer: Viewer }) {
  const location = useLocation()
  const [mode, setMode] = useState<'view' | 'close' | 'adjust'>('view')
  const request = useQuery({ queryKey: ['training-request', id], queryFn: () => fetchTrainingRequest(id) })
  const queryClient = useQueryClient()
  const reload = () => {
    void queryClient.invalidateQueries({ queryKey: ['training-request', id] })
    void queryClient.invalidateQueries({ queryKey: ['training-requests'] })
    void queryClient.invalidateQueries({ queryKey: ['history', 'training_requests', id] })
  }

  if (request.isPending) return <p className="text-brand-900">Chargement…</p>
  if (request.isError) return <p role="alert" className="font-medium text-red-700">{errorText(request.error)}</p>

  const r = request.data
  const created = (location.state as { created?: boolean } | null)?.created
  const canClose = canCloseRequest(viewer.roles) && r.state !== 'planned' && !r.closedAt && !r.deletedAt
  return (
    <>
      <p className="mb-2 text-sm">
        <Link to="/demandes" className="text-brand-700 underline">
          Demandes de formation
        </Link>
      </p>
      {created && mode === 'view' && (
        <p role="status" className="mb-4 rounded-md bg-brand-50 px-3 py-2 font-medium text-brand-900">
          Demande enregistrée.
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-lg font-semibold text-brand-900">{r.requestingService}</h1>
        <RequestStateBadge state={r.state} />
      </div>
      <dl className="mt-4 grid gap-3 sm:grid-cols-2">
        <Field label="Origine">{r.isExternal ? 'Entreprise externe' : "Service de l'AAN"}</Field>
        <Field label="Reçue le">{formatDate(r.receivedOn)}</Field>
        <Field label="Formation demandée">
          {canSeeCatalogue(viewer.roles) ? (
            <Link to={`/formations/${r.trainingId}`} className="text-brand-700 underline">
              {r.trainingTitle}
            </Link>
          ) : (
            r.trainingTitle
          )}
        </Field>
        <Field label="Nombre de participants prévu">{r.expectedParticipants}</Field>
        <Field label="Période souhaitée">{r.desiredPeriod ?? '—'}</Field>
        <Field label="Enregistrée par">{r.recordedByName}</Field>
        {r.comment && <Field label="Commentaire">{r.comment}</Field>}
        {r.closedAt && (
          <Field label="Classée sans suite">
            {r.closedByName} — {r.closeReason}
          </Field>
        )}
      </dl>
      {mode === 'view' && (canClose || canAdjustRequest(viewer.roles)) && (
        <div className="mt-4 flex flex-wrap gap-3">
          {canAdjustRequest(viewer.roles) && (
            <button type="button" className={secondary} onClick={() => setMode('adjust')}>
              Modifier
            </button>
          )}
          {canClose && (
            <button type="button" className={secondary} onClick={() => setMode('close')}>
              Classer sans suite
            </button>
          )}
        </div>
      )}
      {mode === 'close' && <CloseForm request={r} onDone={() => setMode('view')} />}
      {mode === 'adjust' && <AdjustForm request={r} onDone={() => setMode('view')} />}
      {isAdmin(viewer.roles) && (
        <RecordDeletion type="training_request" id={r.id} deletedAt={r.deletedAt} reason={r.deletionReason} refresh={reload} />
      )}
      <RequestSessions request={r} viewer={viewer} />
      {canRequestCorrection(viewer.roles) && (
        <CorrectionButton
          options={[{ type: 'training_request', id: r.id, label: `La demande du service « ${r.requestingService} »` }]}
          subject={{ type: 'training_requests', id: r.id }}
        />
      )}
      <HistoryPanel subjectType="training_requests" subjectId={r.id} emptyText="Aucune entrée au journal." />
    </>
  )
}

export function RequestPage() {
  const { id = '' } = useParams()
  return (
    <AppShell>
      {(viewer) =>
        canSeeCatalogue(viewer.roles) ? (
          <div className="max-w-3xl">
            <RequestDetails id={id} viewer={viewer} />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
