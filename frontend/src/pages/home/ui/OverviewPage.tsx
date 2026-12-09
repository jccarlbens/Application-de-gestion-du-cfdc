import { useQuery } from '@tanstack/react-query'
import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { formatDate, localToday } from '../../../entities/training-request'
import { canSeeOverview } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied, ExportButtons } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'
import { fetchOverview, type Overview } from '../api/overview'
import {
  isIsoDate,
  kindOf,
  periodAround,
  periodFromParams,
  periodLabel,
  periodToParams,
  shiftPeriod,
  type Period,
  type PeriodKind,
} from '../model/period'

const KINDS: { kind: Exclude<PeriodKind, 'custom'>; label: string }[] = [
  { kind: 'month', label: 'Mois' },
  { kind: 'quarter', label: 'Trimestre' },
  { kind: 'year', label: 'Année' },
]

const SHIFT_LABELS: Record<Exclude<PeriodKind, 'custom'>, [string, string]> = {
  month: ['‹ Mois précédent', 'Mois suivant ›'],
  quarter: ['‹ Trimestre précédent', 'Trimestre suivant ›'],
  year: ['‹ Année précédente', 'Année suivante ›'],
}

const button = 'rounded-md border border-brand-100 px-3 py-1.5 text-sm text-brand-900 hover:border-brand-600'
const inputClass = 'mt-1 rounded-md border border-brand-100 px-3 py-1.5 text-sm'

const plural = (n: number, one: string, many: string) => `${n} ${n > 1 ? many : one}`

/** « Du … au … » : une période libre. */
function CustomPeriod({ period, onChoose }: { period: Period; onChoose: (p: Period) => void }) {
  const [from, setFrom] = useState(period.from)
  const [to, setTo] = useState(period.to)
  const [error, setError] = useState('')
  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (!isIsoDate(from) || !isIsoDate(to)) return setError('Choisissez deux dates.')
    if (from > to) return setError('Le début de la période doit précéder sa fin.')
    setError('')
    onChoose({ from, to })
  }
  return (
    <form className="flex flex-wrap items-end gap-3" aria-label="Période libre" noValidate onSubmit={submit}>
      <label className="text-sm text-brand-900">
        Du
        <input type="date" className={`${inputClass} ml-2`} value={from} onChange={(e) => setFrom(e.target.value)} />
      </label>
      <label className="text-sm text-brand-900">
        au
        <input type="date" className={`${inputClass} ml-2`} value={to} onChange={(e) => setTo(e.target.value)} />
      </label>
      <button type="submit" className={button}>Afficher</button>
      {error && <p role="alert" className="w-full text-sm text-red-700">{error}</p>}
    </form>
  )
}

function Figure({ label, value, detail }: { label: string; value: number; detail?: string }) {
  return (
    <div className="rounded-md border border-brand-100 bg-white p-4">
      <dt className="text-sm text-brand-600">{label}</dt>
      <dd className="mt-1 text-2xl font-semibold text-brand-900">{value}</dd>
      {detail && <dd className="mt-1 text-xs text-brand-600">{detail}</dd>}
    </div>
  )
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-8" aria-label={title}>
      <h2 className="mb-3 text-base font-semibold text-brand-900">{title}</h2>
      {children}
    </section>
  )
}

function Figures({ data }: { data: Overview }) {
  const split = (internal: number, external: number) => `${internal} interne${internal > 1 ? 's' : ''}, ${external} externe${external > 1 ? 's' : ''}`
  return (
    <dl className="grid grid-cols-2 gap-3 md:grid-cols-5" aria-label="Chiffres de la période">
      <Figure label="Sessions tenues" value={data.sessionsHeld} />
      <Figure label="Personnes formées" value={data.peopleTrained} detail={split(data.peopleTrainedInternal, data.peopleTrainedExternal)} />
      <Figure label="Inscriptions" value={data.enrollments} />
      <Figure label="Demandes reçues" value={data.requestsReceived} detail={split(data.requestsReceivedInternal, data.requestsReceivedExternal)} />
      <Figure label="Demandes à planifier" value={data.requestsToPlan} detail="aujourd'hui" />
    </dl>
  )
}

function ByDomain({ data }: { data: Overview }) {
  if (data.byDomain.length === 0) return <p className="text-brand-900">Aucune session tenue sur cette période.</p>
  return (
    <>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-brand-600">
            <tr>
              <th className="py-2 pr-4 font-medium">Domaine</th>
              <th className="py-2 pr-4 text-right font-medium">Sessions tenues</th>
              <th className="py-2 pr-4 text-right font-medium">Personnes formées</th>
              <th className="py-2 text-right font-medium">Inscriptions</th>
            </tr>
          </thead>
          <tbody className="text-brand-900">
            {data.byDomain.map((d) => (
              <tr key={d.domainId} className="border-t border-brand-100">
                <td className="py-2 pr-4">{d.domainName}</td>
                <td className="py-2 pr-4 text-right">{d.sessionsHeld}</td>
                <td className="py-2 pr-4 text-right">{d.peopleTrained}</td>
                <td className="py-2 text-right">{d.enrollments}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-brand-600">
        Une personne formée dans deux domaines compte dans chacun : le total des personnes formées, en haut, les compte une seule fois.
      </p>
    </>
  )
}

function RequestsToPlan({ data }: { data: Overview }) {
  if (data.requestsToPlanList.length === 0) return <p className="text-brand-900">Aucune demande à planifier.</p>
  return (
    <ul className="space-y-2">
      {data.requestsToPlanList.map((r) => (
        <li key={r.id} className="rounded-md border border-brand-100 bg-white p-3 text-sm">
          <Link to={`/demandes/${r.id}`} className="font-medium text-brand-700 underline">{r.trainingTitle}</Link>
          <p className="text-brand-900">
            {r.requestingService} ({r.isExternal ? 'externe' : 'interne'}) — reçue le {formatDate(r.receivedOn)} —{' '}
            {plural(r.expectedParticipants, 'participant prévu', 'participants prévus')}
          </p>
        </li>
      ))}
    </ul>
  )
}

function UpcomingSessions({ data }: { data: Overview }) {
  if (data.upcomingSessions.length === 0) return <p className="text-brand-900">Aucune session en cours ni prévue d'ici le {formatDate(data.upcomingUntil)}.</p>
  return (
    <ul className="space-y-2">
      {data.upcomingSessions.map((s) => (
        <li key={s.id} className="rounded-md border border-brand-100 bg-white p-3 text-sm">
          <Link to={`/sessions/${s.id}`} className="font-medium text-brand-700 underline">
            {s.trainingTitle}{s.label ? ` — ${s.label}` : ''}
          </Link>
          <p className="text-brand-900">
            {s.startsOn === s.endsOn ? `Le ${formatDate(s.startsOn)}` : `Du ${formatDate(s.startsOn)} au ${formatDate(s.endsOn)}`}
            {s.startsOn <= data.today ? ' (en cours)' : ''} — {s.domainName} — {plural(s.enrolled, 'inscrit', 'inscrits')}
          </p>
        </li>
      ))}
    </ul>
  )
}

function OverviewContent() {
  const today = localToday()
  const [params, setParams] = useSearchParams()
  const period = periodFromParams(params, today)
  const kind = kindOf(period)
  const go = (target: Period) => setParams(periodToParams(target, today))
  const overview = useQuery({
    queryKey: ['overview', period.from, period.to],
    queryFn: () => fetchOverview(period.from, period.to),
    // Une période refusée le restera : on ne réessaie que si le serveur ne répond pas.
    retry: (count, error) => count < 3 && !(error instanceof ApiError && error.status < 500),
  })

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-lg font-semibold text-brand-900">Vue d'ensemble</h1>
        <Link to="/sessions" className="text-sm font-medium text-brand-700 underline">Voir le calendrier des sessions</Link>
      </div>

      <div className="mb-6 space-y-3 rounded-md border border-brand-100 bg-white p-4">
        <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Genre de période">
          {KINDS.map((k) => (
            <button
              key={k.kind}
              type="button"
              aria-pressed={kind === k.kind}
              onClick={() => go(periodAround(k.kind, period.from))}
              className={`${button} ${kind === k.kind ? 'bg-brand-700 text-white hover:bg-brand-600' : ''}`}
            >
              {k.label}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {kind !== 'custom' && (
            <button type="button" className={button} onClick={() => go(shiftPeriod(period, -1))}>{SHIFT_LABELS[kind][0]}</button>
          )}
          <h2 className="min-w-40 text-center text-base font-semibold text-brand-900 first-letter:uppercase" aria-live="polite">
            {periodLabel(period)}
          </h2>
          {kind !== 'custom' && (
            <button type="button" className={button} onClick={() => go(shiftPeriod(period, 1))}>{SHIFT_LABELS[kind][1]}</button>
          )}
        </div>
        <CustomPeriod key={`${period.from}-${period.to}`} period={period} onChoose={go} />
      </div>

      {overview.isPending && <p className="text-brand-900">Chargement…</p>}
      {overview.isError && (
        <p role="alert" className="text-red-700">
          {overview.error instanceof ApiError ? overview.error.message : 'Le serveur ne répond pas.'}
        </p>
      )}
      {overview.data && (
        <>
          <div className="mb-4 flex justify-end">
            <ExportButtons path="/overview/export" query={`from=${period.from}&to=${period.to}`} label="le bilan de la période" />
          </div>
          <Figures data={overview.data} />
          <p className="mt-2 text-xs text-brand-600">
            Une session tenue est planifiée, non annulée, et terminée dans la période ; une personne formée compte une fois, quel que soit son nombre de sessions.
          </p>
          <Section title="Par domaine"><ByDomain data={overview.data} /></Section>
          <Section title="Demandes à planifier"><RequestsToPlan data={overview.data} /></Section>
          <Section title="Sessions en cours et à venir (30 jours)"><UpcomingSessions data={overview.data} /></Section>
        </>
      )}
    </>
  )
}

/** « Vue d'ensemble » (US-027) : l'activité de l'unité sur une période. */
export function OverviewPage() {
  return (
    <AppShell>
      {(viewer) => (canSeeOverview(viewer.roles) ? <div className="max-w-5xl"><OverviewContent /></div> : <AccessDenied />)}
    </AppShell>
  )
}
