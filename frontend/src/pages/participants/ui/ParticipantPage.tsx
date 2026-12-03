import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import { CorrectionButton, RecordDeletion } from '../../../entities/correction'
import { HistoryPanel } from '../../../entities/history'
import {
  ParticipantFields,
  correctParticipant,
  fetchParticipant,
  formatNif,
  formatPhone,
  fullName,
  toInput,
  type ParticipantInput,
  type ParticipantRecord,
} from '../../../entities/participant'
import { SessionStatusBadge, formatPeriod } from '../../../entities/training-session'
import { canRequestCorrection, canSeeCatalogue, isAdmin, seesPersonalData, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { ExportButtons, AccessDenied } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'

function errorText(error: unknown): string | null {
  if (!error) return null
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-sm font-medium text-brand-900">{label}</dt>
      <dd className="text-brand-900">{children}</dd>
    </div>
  )
}

/** La correction par l'administrateur, avec les règles de l'inscription (US-019, décision 4). */
function CorrectForm({ id, record, onDone }: { id: string; record: ParticipantRecord; onDone: () => void }) {
  const queryClient = useQueryClient()
  const [draft, setDraft] = useState<ParticipantInput>(() => toInput(record.participant))
  const mutation = useMutation({
    mutationFn: () => correctParticipant(id, draft),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['participant', id] })
      void queryClient.invalidateQueries({ queryKey: ['participants'] })
      void queryClient.invalidateQueries({ queryKey: ['history', 'participants', id] })
      onDone()
    },
  })
  return (
    <form
      className="mt-4 rounded-md border border-brand-100 p-4"
      aria-label="Corriger la fiche"
      noValidate
      onSubmit={(e: FormEvent) => { e.preventDefault(); mutation.mutate() }}
    >
      <ParticipantFields
        value={draft}
        onChange={(v) => { setDraft(v); mutation.reset() }}
        pending={mutation.isPending}
        submitLabel="Enregistrer la correction"
        pendingLabel="Enregistrement…"
        onCancel={onDone}
      />
      {mutation.error && <p role="alert" className="mt-3 text-sm font-medium text-red-700">{errorText(mutation.error)}</p>}
    </form>
  )
}

function Details({ id, viewer }: { id: string; viewer: Viewer }) {
  const record = useQuery({ queryKey: ['participant', id], queryFn: () => fetchParticipant(id) })
  const [editing, setEditing] = useState(false)
  const queryClient = useQueryClient()
  const reload = () => {
    void queryClient.invalidateQueries({ queryKey: ['participant', id] })
    void queryClient.invalidateQueries({ queryKey: ['participants'] })
    void queryClient.invalidateQueries({ queryKey: ['history', 'participants', id] })
  }
  if (record.isPending) return <p className="text-brand-900">Chargement…</p>
  if (record.isError) return <p role="alert" className="font-medium text-red-700">{errorText(record.error)}</p>

  const { participant: p, sessions } = record.data
  const personal = seesPersonalData(viewer.roles)
  return (
    <>
      <p className="mb-2 text-sm">
        <Link to="/participants" className="text-brand-700 underline">Participants</Link>
      </p>
      <h1 className="text-lg font-semibold text-brand-900">{fullName(p)}</h1>
      <dl className="mt-4 grid gap-3 sm:grid-cols-2">
        <Field label="Fonction">{p.jobTitle}</Field>
        <Field label={p.isExternal ? 'Entreprise (externe)' : "Service (interne à l'AAN)"}>{p.organization}</Field>
        {personal && <Field label="NIF">{p.nif ? formatNif(p.nif) : '—'}</Field>}
        {personal && <Field label="CIN">{p.cin ?? '—'}</Field>}
        {personal && <Field label="Téléphone">{p.phone ? formatPhone(p.phone) : '—'}</Field>}
        <Field label="Enregistré par">
          {record.data.createdByName}, le {new Intl.DateTimeFormat('fr-FR').format(new Date(record.data.createdAt))}
        </Field>
      </dl>
      {isAdmin(viewer.roles) && !editing && (
        <button
          type="button"
          className="mt-4 rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600"
          onClick={() => setEditing(true)}
        >
          Corriger la fiche
        </button>
      )}
      {editing && <CorrectForm id={id} record={record.data} onDone={() => setEditing(false)} />}
      {isAdmin(viewer.roles) && !editing && (
        <RecordDeletion type="participant" id={id} deletedAt={record.data.deletedAt} reason={record.data.deletionReason} refresh={reload} />
      )}

      <section aria-labelledby="sessions" className="mt-8">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <h2 id="sessions" className="text-base font-semibold text-brand-900">Sessions</h2>
          {!record.data.deletedAt && <ExportButtons path={`/participants/${id}/export`} label="l'historique de formation" />}
        </div>
        {sessions.length === 0 ? (
          <p className="text-brand-900">Inscrit·e à aucune session.</p>
        ) : (
          <ul className="space-y-2" aria-label="Sessions suivies">
            {sessions.map((s) => (
              <li key={s.id}>
                <Link to={`/sessions/${s.id}`} className="block rounded-md border border-brand-50 px-3 py-2 hover:border-brand-600">
                  <span className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-medium text-brand-900">
                      {s.trainingTitle}
                      {s.label && <span className="ml-2 text-sm font-normal text-brand-700">{s.label}</span>}
                    </span>
                    <SessionStatusBadge status={s.status} />
                  </span>
                  <span className="block text-sm text-brand-700">{formatPeriod(s.startsOn, s.endsOn)}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
      {canRequestCorrection(viewer.roles) && (
        <CorrectionButton options={[{ type: 'participant', id, label: `La fiche de ${fullName(p)}` }]} subject={{ type: 'participants', id }} />
      )}
      <HistoryPanel subjectType="participants" subjectId={id} emptyText="Aucune entrée au journal." />
    </>
  )
}

/** La fiche d'un participant (US-019). */
export function ParticipantPage() {
  const { id = '' } = useParams()
  return (
    <AppShell>
      {(viewer) =>
        canSeeCatalogue(viewer.roles) ? (
          <div className="max-w-3xl">
            <Details id={id} viewer={viewer} />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
