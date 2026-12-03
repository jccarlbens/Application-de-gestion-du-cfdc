import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { fetchDomains } from '../../../entities/training'
import { localToday } from '../../../entities/training-request'
import {
  MAX_PER_DAY,
  STATUS_FILTERS,
  SessionList,
  fetchCalendarSessions,
  formatDayLong,
  isListView,
  monthBounds,
  monthGrid,
  monthLabel,
  monthOf,
  parseMonth,
  sessionsOn,
  shiftMonth,
  statusesFor,
  type StatusFilter,
  type TrainingSession,
} from '../../../entities/training-session'
import { canSeeCatalogue, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'
import { SessionSearchView } from './SessionSearchView'
import { SessionsHeader } from './SessionsHeader'

const WEEKDAYS = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim']

/** Les couleurs du badge de statut, reprises dans la case (US-017, décision 2). */
const CELL_COLORS: Record<TrainingSession['status'], string> = {
  planned: 'bg-brand-100 text-brand-900 hover:bg-brand-50',
  finished: 'bg-green-100 text-green-900 hover:bg-green-50',
  cancelled: 'bg-gray-200 text-gray-800 line-through hover:bg-gray-100',
}

function DayCell({
  day, month, today, sessions, isSelected, onSelect,
}: {
  day: string
  month: string
  today: string
  sessions: TrainingSession[]
  isSelected: boolean
  onSelect: (day: string) => void
}) {
  const isOtherMonth = monthOf(day) !== month
  const weekday = new Date(`${day}T00:00:00Z`).getUTCDay()
  const isWeekend = weekday === 0 || weekday === 6
  const shown = sessions.slice(0, MAX_PER_DAY)
  const hidden = sessions.length - shown.length
  return (
    <td
      className={`h-28 w-[14.28%] border border-brand-100 p-1 align-top ${isWeekend ? 'bg-slate-100' : 'bg-white'} ${isSelected ? 'outline outline-2 outline-brand-600' : ''}`}
      aria-current={day === today ? 'date' : undefined}
    >
      <button
        type="button"
        onClick={() => onSelect(day)}
        aria-label={formatDayLong(day)}
        className={`mb-1 rounded px-1 text-sm ${day === today ? 'bg-brand-700 font-semibold text-white' : isOtherMonth ? 'text-slate-400' : 'text-brand-900'} hover:underline`}
      >
        {Number(day.slice(8))}
      </button>
      <ul className="space-y-0.5">
        {shown.map((s) => (
          <li key={s.id}>
            <Link
              to={`/sessions/${s.id}`}
              title={s.label ? `${s.trainingTitle} — ${s.label}` : s.trainingTitle}
              aria-label={s.trainingTitle}
              className={`block truncate rounded px-1 text-xs ${CELL_COLORS[s.status]}`}
            >
              {s.trainingTitle}
              {s.label && <span className="opacity-75"> · {s.label}</span>}
            </Link>
          </li>
        ))}
      </ul>
      {hidden > 0 && (
        <button type="button" onClick={() => onSelect(day)} className="mt-0.5 text-xs font-medium text-brand-700 underline">
          +{hidden} {hidden === 1 ? 'autre' : 'autres'}
        </button>
      )}
    </td>
  )
}

/** « Sessions et calendrier » (US-017) : une grille par mois ; sur téléphone,
 *  la liste des sessions du mois. */
function Calendar({ viewer }: { viewer: Viewer }) {
  const today = localToday()
  const [params, setParams] = useSearchParams()
  const month = parseMonth(params.get('mois'), monthOf(today))
  const [domainId, setDomainId] = useState('')
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('visible')
  const [selectedDay, setSelectedDay] = useState<string | null>(null)

  const weeks = monthGrid(month)
  const from = weeks[0][0]
  const to = weeks[weeks.length - 1][6]
  const [monthStart, monthEnd] = monthBounds(month)
  const domains = useQuery({ queryKey: ['domains'], queryFn: fetchDomains })
  const sessions = useQuery({
    queryKey: ['training-sessions', 'calendar', from, to, domainId, statusFilter],
    queryFn: () => fetchCalendarSessions(from, to, domainId, statusesFor(statusFilter)),
  })

  const goTo = (target: string) => {
    setSelectedDay(null)
    setParams(target === monthOf(today) ? {} : { mois: target })
  }
  const all = sessions.data ?? []
  const ofMonth = all
    .filter((s) => s.startsOn <= monthEnd && s.endsOn >= monthStart)
    .sort((a, b) => a.startsOn.localeCompare(b.startsOn))
  const ofSelectedDay = selectedDay ? sessionsOn(selectedDay, all) : []

  return (
    <>
      <SessionsHeader viewer={viewer} view="calendar" />

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <button type="button" onClick={() => goTo(shiftMonth(month, -1))} className="rounded-md border border-brand-100 px-3 py-1.5 text-sm text-brand-900 hover:border-brand-600">
          ‹ Mois précédent
        </button>
        <h2 className="min-w-40 text-center text-base font-semibold text-brand-900 first-letter:uppercase" aria-live="polite">
          {monthLabel(month)}
        </h2>
        <button type="button" onClick={() => goTo(shiftMonth(month, 1))} className="rounded-md border border-brand-100 px-3 py-1.5 text-sm text-brand-900 hover:border-brand-600">
          Mois suivant ›
        </button>
        <button type="button" onClick={() => goTo(monthOf(today))} className="rounded-md border border-brand-100 px-3 py-1.5 text-sm text-brand-900 hover:border-brand-600">
          Aujourd'hui
        </button>
      </div>

      <div className="mb-4 flex flex-wrap gap-4">
        <label className="text-sm text-brand-900">
          Domaine{' '}
          <select value={domainId} onChange={(e) => setDomainId(e.target.value)} className="ml-1 rounded-md border border-brand-100 px-2 py-1">
            <option value="">Tous les domaines</option>
            {domains.data?.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm text-brand-900">
          Statut{' '}
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value as StatusFilter)} className="ml-1 rounded-md border border-brand-100 px-2 py-1">
            {STATUS_FILTERS.map((f) => (
              <option key={f.value} value={f.value}>
                {f.label}
              </option>
            ))}
          </select>
        </label>
      </div>

      {sessions.isPending && <p className="text-brand-900">Chargement des sessions…</p>}
      {sessions.isError && (
        <p role="alert" className="font-medium text-red-700">
          {sessions.error instanceof ApiError ? sessions.error.message : 'Le serveur ne répond pas.'}
        </p>
      )}

      {sessions.data && (
        <>
          <div className="hidden md:block">
            <table className="w-full table-fixed border-collapse" aria-label={`Calendrier de ${monthLabel(month)}`}>
              <thead>
                <tr>
                  {WEEKDAYS.map((d) => (
                    <th key={d} scope="col" className="pb-1 text-xs font-medium text-brand-700">
                      {d}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {weeks.map((week) => (
                  <tr key={week[0]}>
                    {week.map((day) => (
                      <DayCell
                        key={day}
                        day={day}
                        month={month}
                        today={today}
                        sessions={sessionsOn(day, all)}
                        isSelected={day === selectedDay}
                        onSelect={setSelectedDay}
                      />
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            {selectedDay && (
              <section aria-labelledby="jour-choisi" className="mt-6">
                <h2 id="jour-choisi" className="mb-2 text-base font-semibold text-brand-900 first-letter:uppercase">
                  {formatDayLong(selectedDay)}
                </h2>
                {ofSelectedDay.length === 0 ? (
                  <p className="text-sm text-brand-900">Aucune session ce jour-là.</p>
                ) : (
                  <SessionList sessions={ofSelectedDay} showTraining />
                )}
              </section>
            )}
          </div>

          <section aria-label={`Sessions de ${monthLabel(month)}`} className="md:hidden">
            {ofMonth.length === 0 ? (
              <p className="text-brand-900">Aucune session ce mois-ci.</p>
            ) : (
              <SessionList sessions={ofMonth} showTraining />
            )}
          </section>
        </>
      )}
    </>
  )
}

/** Le calendrier, ou la liste de recherche (US-028) si l'adresse dit `vue=liste`. */
function SessionsView({ viewer }: { viewer: Viewer }) {
  const [params] = useSearchParams()
  return isListView(params) ? <SessionSearchView viewer={viewer} /> : <Calendar viewer={viewer} />
}

export function SessionsPage() {
  return (
    <AppShell>
      {(viewer) =>
        canSeeCatalogue(viewer.roles) ? (
          <div className="max-w-5xl">
            <SessionsView viewer={viewer} />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
