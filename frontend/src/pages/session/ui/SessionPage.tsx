import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent, type ReactNode } from 'react'
import { useLocation, useParams } from 'react-router-dom'
import { CorrectionButton, RecordDeletion, type CorrectionOption } from '../../../entities/correction'
import { HistoryPanel } from '../../../entities/history'
import { activeEnrollments, fetchEnrollments, fullName } from '../../../entities/participant'
import { fetchModules } from '../../../entities/training'
import { localToday } from '../../../entities/training-request'
import {
  SessionStatusBadge,
  failTrainingSession,
  fetchScheduleBlocks,
  fetchTrainingSession,
  formatDayLong,
  formatPeriod,
  formatTime,
  restoreTrainingSession,
  type TrainingSession,
} from '../../../entities/training-session'
import { canPlanSession, canRequestCorrection, canSeeCatalogue, isAdmin, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied, BackLink, ButtonLink } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'
import { HoursSection } from './HoursSection'
import { ParticipantsSection } from './ParticipantsSection'

const inputClass = 'mt-1 w-full rounded-md border border-brand-100 px-3 py-2'
const primary = 'rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:opacity-60'
const secondary = 'rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50'

function errorText(error: unknown): string | null {
  if (!error) return null
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

function useApply(id: string) {
  const queryClient = useQueryClient()
  return (updated: TrainingSession) => {
    queryClient.setQueryData(['training-session', id], updated)
    void queryClient.invalidateQueries({ queryKey: ['training-sessions'] })
    void queryClient.invalidateQueries({ queryKey: ['history', 'training_sessions', id] })
    void queryClient.invalidateQueries({ queryKey: ['schedule-blocks', id] })
  }
}

function FailForm({ session, onDone }: { session: TrainingSession; onDone: () => void }) {
  const apply = useApply(session.id)
  const [reason, setReason] = useState('')
  const mutation = useMutation({
    mutationFn: () => failTrainingSession(session.id, reason),
    onSuccess: (updated) => {
      apply(updated)
      onDone()
    },
  })
  const error = errorText(mutation.error)
  return (
    <form onSubmit={(e: FormEvent) => { e.preventDefault(); mutation.mutate() }} noValidate className="mt-4 space-y-3 rounded-md border border-brand-100 p-4" aria-label="Déclarer l'échec">
      <label className="block text-sm font-medium text-brand-900">
        Motif de l'échec
        <textarea className={inputClass} rows={2} maxLength={2000} value={reason} onChange={(e) => { setReason(e.target.value); mutation.reset() }} />
      </label>
      {error && <p role="alert" className="text-sm font-medium text-red-700">{error}</p>}
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={mutation.isPending} className={primary}>Déclarer l'échec</button>
        <button type="button" onClick={onDone} className={secondary}>Revenir</button>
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

/** « Demander une correction » : la session, un de ses horaires ou un inscrit (US-021). */
function SessionCorrection({ session }: { session: TrainingSession }) {
  const blocks = useQuery({ queryKey: ['schedule-blocks', session.id], queryFn: () => fetchScheduleBlocks(session.id) })
  const enrollments = useQuery({ queryKey: ['enrollments', session.id], queryFn: () => fetchEnrollments(session.id) })
  const options: CorrectionOption[] = [
    { type: 'training_session', id: session.id, label: 'La session' },
    ...(blocks.data ?? []).map((block) => ({
      type: 'schedule_block' as const, id: block.id,
      label: `L'horaire du ${formatDayLong(block.day)}, ${formatTime(block.startsAt)} – ${formatTime(block.endsAt)}`,
    })),
    ...activeEnrollments(enrollments.data ?? []).map((e) => ({
      type: 'enrollment' as const, id: e.id, label: `L'inscription de ${fullName(e.participant)}`,
    })),
  ]
  return <CorrectionButton options={options} subject={{ type: 'training_sessions', id: session.id }} />
}

function SessionDetails({ id, viewer }: { id: string; viewer: Viewer }) {
  const location = useLocation()
  const apply = useApply(id)
  const [mode, setMode] = useState<'view' | 'fail'>('view')
  const session = useQuery({ queryKey: ['training-session', id], queryFn: () => fetchTrainingSession(id) })
  const modules = useQuery({
    queryKey: ['modules', session.data?.trainingId],
    queryFn: () => fetchModules(session.data?.trainingId ?? ''),
    enabled: Boolean(session.data),
  })
  // Le même cache que la section « Participants » (US-018).
  const enrollments = useQuery({ queryKey: ['enrollments', id], queryFn: () => fetchEnrollments(id) })
  // Les titres des modules et les noms des participants, retirés compris,
  // pour nommer un horaire ou une inscription dans l'historique.
  const names = {
    ...Object.fromEntries((modules.data ?? []).map((m) => [m.id, m.title])),
    ...Object.fromEntries((enrollments.data ?? []).map((e) => [e.participant.id, fullName(e.participant)])),
  }
  const restore = useMutation({ mutationFn: () => restoreTrainingSession(id), onSuccess: apply })
  const queryClient = useQueryClient()
  const reload = () => {
    void queryClient.invalidateQueries({ queryKey: ['training-session', id] })
    void queryClient.invalidateQueries({ queryKey: ['training-sessions'] })
    void queryClient.invalidateQueries({ queryKey: ['history', 'training_sessions', id] })
  }

  if (session.isPending) return <p className="text-brand-900">Chargement…</p>
  if (session.isError) return <p role="alert" className="font-medium text-red-700">{errorText(session.error)}</p>

  const s = session.data
  const admin = isAdmin(viewer.roles)
  const planner = canPlanSession(viewer.roles)
  const state = location.state as { back?: string } | null
  // Venue de la liste (US-028) ou du calendrier (US-037) : le retour y ramène,
  // filtres ou mois compris.
  const back = state?.back && /^\/(sessions|calendrier)(\?|$)/.test(state.back) ? state.back : '/sessions'
  return (
    <>
      <BackLink to={back}>{back.startsWith('/calendrier') ? 'Calendrier' : 'Sessions'}</BackLink>
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-lg font-semibold text-brand-900">
          {s.trainingTitle}
          {s.label && <span className="ml-2 font-normal text-brand-700">— {s.label}</span>}
        </h1>
        <SessionStatusBadge status={s.status} />
      </div>
      <dl className="mt-4 grid gap-3 sm:grid-cols-2">
        <Field label="Dates">{formatPeriod(s.startsOn, s.endsOn)}</Field>
        <Field label="Formation">
          <ButtonLink to={`/formations/${s.trainingId}`} size="sm" className="mt-0.5">{s.trainingTitle}</ButtonLink>
        </Field>
        <Field label="En réponse à">
          {s.requestId ? (
            <ButtonLink to={`/demandes/${s.requestId}`} size="sm" className="mt-0.5">La demande de {s.requestService}</ButtonLink>
          ) : (
            'aucune demande'
          )}
        </Field>
        <Field label="Planifiée par">{s.plannedByName}</Field>
        {s.status === 'failed' && <Field label="Motif de l'échec">{s.failureReason}</Field>}
      </dl>
      {s.requestId && s.status !== 'failed' && (
        <p className="mt-3 text-sm text-brand-900">Ses dates se changent en modifiant sa demande de formation.</p>
      )}
      {mode === 'view' && planner && (
        <div className="mt-4 flex flex-wrap gap-3">
          {/* Jusqu'à la veille de son premier jour (US-038) ; le serveur décide. */}
          {s.status === 'planned' && s.startsOn > localToday() && (
            <button type="button" className={secondary} onClick={() => setMode('fail')}>Déclarer l'échec</button>
          )}
          {s.status === 'failed' && admin && (
            <button type="button" className={secondary} disabled={restore.isPending} onClick={() => restore.mutate()}>
              Remettre en « planifiée »
            </button>
          )}
        </div>
      )}
      {restore.error && <p role="alert" className="mt-2 text-sm font-medium text-red-700">{errorText(restore.error)}</p>}
      {mode === 'fail' && <FailForm session={s} onDone={() => setMode('view')} />}
      {admin && <RecordDeletion type="training_session" id={s.id} deletedAt={s.deletedAt} reason={s.deletionReason} refresh={reload} />}
      <HoursSection session={s} viewer={viewer} />
      <ParticipantsSection session={s} viewer={viewer} />
      {canRequestCorrection(viewer.roles) && <SessionCorrection session={s} />}
      <HistoryPanel subjectType="training_sessions" subjectId={s.id} emptyText="Aucune entrée au journal." names={names} />
    </>
  )
}

export function SessionPage() {
  const { id = '' } = useParams()
  return (
    <AppShell>
      {(viewer) =>
        canSeeCatalogue(viewer.roles) ? (
          <div className="max-w-3xl">
            <SessionDetails id={id} viewer={viewer} />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
