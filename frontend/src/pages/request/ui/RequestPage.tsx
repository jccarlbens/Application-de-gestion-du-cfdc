import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { CorrectionButton, RecordDeletion } from '../../../entities/correction'
import { HistoryPanel } from '../../../entities/history'
import { fetchTrainings, trainingOptions } from '../../../entities/training'
import {
  RequestFields,
  RequestStateBadge,
  adjustTrainingRequest,
  fetchTrainingRequest,
  formatDate,
  type ScheduleCopy,
  type TrainingRequest,
  type TrainingRequestInput,
} from '../../../entities/training-request'
import { formatDayLong, formatPeriod, formatTime } from '../../../entities/training-session'
import { canAdjustRequest, canRequestCorrection, canSeeCatalogue, isAdmin, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'

const primary = 'rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:opacity-60'
const secondary = 'rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50'

function errorText(error: unknown): string | null {
  if (!error) return null
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

function dayList(days: readonly number[]): string {
  const names = days.map(String)
  return names.length === 1 ? `jour ${names[0]}` : `jours ${names.slice(0, -1).join(', ')} et ${names[names.length - 1]}`
}

/** Juste après l'enregistrement : ce que la recopie de l'horaire type a donné
 *  (US-036, décisions 2 et 4). */
function CopyNotice({ copy, sessionId }: { copy: ScheduleCopy; sessionId: string | null }) {
  if (copy.copied === 0 && copy.skippedDays.length === 0) return null
  return (
    <div role="status" className="mb-4 space-y-2 text-sm">
      {copy.copied > 0 && (
        <p className="rounded-md bg-brand-50 px-3 py-2 text-brand-900">
          L’horaire type de la formation est recopié dans sa session : {copy.copied} horaire{copy.copied > 1 ? 's' : ''}.
          {sessionId && (
            <>
              {' '}
              <Link to={`/sessions/${sessionId}`} className="underline">
                Voir la session
              </Link>
            </>
          )}
        </p>
      )}
      {copy.skippedDays.length > 0 && (
        <p className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-amber-900">
          La session est plus courte que l’horaire type : {dayList(copy.skippedDays)} non recopié{copy.skippedDays.length > 1 ? 's' : ''}.
        </p>
      )}
      {copy.warnings.length > 0 && (
        <div className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-amber-900">
          <p className="font-medium">Attention aux chevauchements : le même formateur est déjà pris.</p>
          <ul className="mt-1 list-disc pl-5">
            {copy.warnings.map((w, i) => (
              <li key={i}>
                {w.trainingTitle}
                {w.sessionLabel ? ` (${w.sessionLabel})` : ''} — {formatDayLong(w.day)}, {formatTime(w.startsAt)} – {formatTime(w.endsAt)}{' '}
                <Link to={`/sessions/${w.sessionId}`} className="underline">
                  voir
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

function useRefresh(id: string) {
  const queryClient = useQueryClient()
  return (updated: TrainingRequest) => {
    queryClient.setQueryData(['training-request', id], updated)
    void queryClient.invalidateQueries({ queryKey: ['training-requests'] })
    void queryClient.invalidateQueries({ queryKey: ['history', 'training_requests', id] })
    // Ses dates sont celles de sa session : la session et ses horaires suivent (US-039).
    if (updated.sessionId) {
      void queryClient.invalidateQueries({ queryKey: ['training-session', updated.sessionId] })
      void queryClient.invalidateQueries({ queryKey: ['schedule-blocks', updated.sessionId] })
      void queryClient.invalidateQueries({ queryKey: ['history', 'training_sessions', updated.sessionId] })
    }
    void queryClient.invalidateQueries({ queryKey: ['training-sessions'] })
  }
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
    startsOn: request.startsOn ?? '',
    endsOn: request.endsOn ?? '',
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
        isTrainingLocked={Boolean(request.sessionId)}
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
  const [mode, setMode] = useState<'view' | 'adjust'>('view')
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
  const state = location.state as { created?: boolean; scheduleCopy?: ScheduleCopy | null } | null
  const created = state?.created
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
      {created && mode === 'view' && state?.scheduleCopy && <CopyNotice copy={state.scheduleCopy} sessionId={r.sessionId} />}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-lg font-semibold text-brand-900">{r.requestingService}</h1>
        {r.state && <RequestStateBadge state={r.state} />}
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
        <Field label="Dates de la formation">
          {r.sessionId && r.startsOn && r.endsOn ? (
            <Link to={`/sessions/${r.sessionId}`} className="text-brand-700 underline">
              {formatPeriod(r.startsOn, r.endsOn)}
            </Link>
          ) : (
            '—'
          )}
        </Field>
        <Field label="Enregistrée par">{r.recordedByName}</Field>
        {r.comment && <Field label="Commentaire">{r.comment}</Field>}
      </dl>
      {mode === 'view' && canAdjustRequest(viewer.roles) && !r.deletedAt && (
        <div className="mt-4 flex flex-wrap gap-3">
          <button type="button" className={secondary} onClick={() => setMode('adjust')}>
            Modifier
          </button>
        </div>
      )}
      {mode === 'adjust' && <AdjustForm request={r} onDone={() => setMode('view')} />}
      {isAdmin(viewer.roles) && (
        <RecordDeletion type="training_request" id={r.id} deletedAt={r.deletedAt} reason={r.deletionReason} refresh={reload} />
      )}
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
