import { useQuery } from '@tanstack/react-query'
import { CorrectionButton, type CorrectionOption } from '../../../entities/correction'
import {
  SessionStatusBadge,
  fetchMySessions,
  formatDayLong,
  formatPeriod,
  formatTime,
  type MySession,
} from '../../../entities/training-session'
import { isTrainer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'

function SessionCard({ item }: { item: MySession }) {
  const { session: s, blocks, participants } = item
  const count = participants.length
  // Ce que le formateur peut viser : sa session, ses horaires, ses inscrits (US-021, décision 3).
  const options: CorrectionOption[] = [
    { type: 'training_session', id: s.id, label: 'La session' },
    ...blocks.map((block) => ({
      type: 'schedule_block' as const, id: block.id,
      label: `Mon horaire du ${formatDayLong(block.day)}, ${formatTime(block.startsAt)} – ${formatTime(block.endsAt)}`,
    })),
    ...participants.map((p) => ({ type: 'enrollment' as const, id: p.enrollmentId, label: `L'inscription de ${p.lastName} ${p.firstName}` })),
  ]
  return (
    <section aria-labelledby={`session-${s.id}`} className="mb-6 rounded-md border border-brand-100 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id={`session-${s.id}`} className="text-base font-semibold text-brand-900">
          {s.trainingTitle}
          {s.label && <span className="ml-2 font-normal text-brand-700">— {s.label}</span>}
        </h2>
        <SessionStatusBadge status={s.status} />
      </div>
      <p className="text-sm text-brand-700">{formatPeriod(s.startsOn, s.endsOn)}</p>
      <h3 className="mt-3 text-sm font-medium text-brand-900">Mes horaires</h3>
      <ul className="space-y-0.5" aria-label={`Mes horaires, ${s.trainingTitle}${s.label ? ` — ${s.label}` : ''}`}>
        {blocks.map((block) => (
          <li key={`${block.day}-${block.startsAt}`} className="text-sm text-brand-900 first-letter:uppercase">
            {formatDayLong(block.day)}, {formatTime(block.startsAt)} – {formatTime(block.endsAt)} · {block.moduleTitle}
          </li>
        ))}
      </ul>
      <h3 className="mt-3 text-sm font-medium text-brand-900">
        {count === 0 ? 'Aucun inscrit pour l\'instant' : `${count} inscrit${count > 1 ? 's' : ''}`}
      </h3>
      {count > 0 && (
        <ul className="mt-1 grid gap-x-4 sm:grid-cols-2" aria-label={`Inscrits, ${s.trainingTitle}${s.label ? ` — ${s.label}` : ''}`}>
          {participants.map((p, i) => (
            <li key={i} className="text-sm text-brand-900">
              {p.lastName} {p.firstName}
            </li>
          ))}
        </ul>
      )}
      <CorrectionButton compact options={options} subject={{ type: 'training_sessions', id: s.id }} />
    </section>
  )
}

function MySessions() {
  const items = useQuery({ queryKey: ['my-sessions'], queryFn: fetchMySessions })
  if (items.isPending) return <p className="text-brand-900">Chargement de vos sessions…</p>
  if (items.isError) {
    return (
      <p role="alert" className="font-medium text-red-700">
        {items.error instanceof ApiError ? items.error.message : 'Le serveur ne répond pas.'}
      </p>
    )
  }
  if (items.data.length === 0) {
    return <p className="text-brand-900">Aucune session à venir ni terminée depuis 30 jours où vous avez un horaire.</p>
  }
  return (
    <>
      {items.data.map((item) => (
        <SessionCard key={item.session.id} item={item} />
      ))}
    </>
  )
}

/** « Mes sessions » (US-020) : les sessions où le formateur a un horaire, à
 *  venir d'abord, puis terminées depuis 30 jours ; des inscrits, les noms seuls. */
export function MySessionsPage() {
  return (
    <AppShell>
      {(viewer) =>
        isTrainer(viewer.roles) ? (
          <div className="max-w-3xl">
            <h1 className="mb-6 text-lg font-semibold text-brand-900">Mes sessions</h1>
            <MySessions />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
