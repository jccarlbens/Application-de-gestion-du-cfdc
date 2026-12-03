import { useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { fetchDomains, fetchTrainings } from '../../../entities/training'
import {
  STATUS_FILTERS,
  SessionStatusBadge,
  formatPeriod,
  searchError,
  searchFromParams,
  searchQuery,
  searchToParams,
  searchTrainingSessions,
  type SessionSearch,
  type StatusFilter,
} from '../../../entities/training-session'
import type { Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { ExportButtons } from '../../../shared/ui'
import { SessionsHeader } from './SessionsHeader'

const field = 'mt-1 block w-full rounded-md border border-brand-100 px-2 py-1.5 text-sm'

const inscrits = (n: number) => `${n} inscrit${n > 1 ? 's' : ''}`

/** La vue « Liste » de « Sessions et calendrier » (US-028) : les sessions d'une
 *  formation, d'une période libre, d'un domaine, d'un statut. Les filtres
 *  vivent dans l'adresse, pour que le retour depuis une session les retrouve. */
export function SessionSearchView({ viewer }: { viewer: Viewer }) {
  const [params, setParams] = useSearchParams()
  const search = searchFromParams(params)
  const error = searchError(search)
  const query = searchQuery(search)
  const back = { back: `/sessions?${params.toString()}` }
  const set = (change: Partial<SessionSearch>) => setParams(searchToParams({ ...search, ...change }), { replace: true })

  const trainings = useQuery({ queryKey: ['trainings'], queryFn: fetchTrainings })
  const domains = useQuery({ queryKey: ['domains'], queryFn: fetchDomains })
  const sessions = useQuery({
    queryKey: ['training-sessions', 'search', query],
    queryFn: () => searchTrainingSessions(query),
    enabled: !error,
    retry: (count, e) => count < 3 && !(e instanceof ApiError && e.status < 500),
  })
  const sortedTrainings = [...(trainings.data ?? [])].sort((a, b) => a.title.localeCompare(b.title, 'fr'))
  const filtered = search.trainingId || search.from || search.to || search.domainId || search.status !== 'visible'

  return (
    <>
      <SessionsHeader viewer={viewer} view="list" />

      <form className="mb-4 grid grid-cols-1 gap-3 rounded-md border border-brand-100 bg-white p-4 sm:grid-cols-2 lg:grid-cols-4" aria-label="Rechercher des sessions" onSubmit={(e) => e.preventDefault()}>
        <label className="text-sm text-brand-900 lg:col-span-2">
          Formation
          <select className={field} value={search.trainingId} onChange={(e) => set({ trainingId: e.target.value })}>
            <option value="">Toutes les formations</option>
            {sortedTrainings.map((t) => (
              <option key={t.id} value={t.id}>{t.title}</option>
            ))}
          </select>
        </label>
        <label className="text-sm text-brand-900">
          Du
          <input type="date" className={field} value={search.from} onChange={(e) => set({ from: e.target.value })} />
        </label>
        <label className="text-sm text-brand-900">
          Au
          <input type="date" className={field} value={search.to} onChange={(e) => set({ to: e.target.value })} />
        </label>
        <label className="text-sm text-brand-900">
          Domaine
          <select className={field} value={search.domainId} onChange={(e) => set({ domainId: e.target.value })}>
            <option value="">Tous les domaines</option>
            {domains.data?.map((d) => (
              <option key={d.id} value={d.id}>{d.name}</option>
            ))}
          </select>
        </label>
        <label className="text-sm text-brand-900">
          Statut
          <select className={field} value={search.status} onChange={(e) => set({ status: e.target.value as StatusFilter })}>
            {STATUS_FILTERS.map((f) => (
              <option key={f.value} value={f.value}>{f.label}</option>
            ))}
          </select>
        </label>
        {filtered && (
          <div className="flex items-end">
            <Link to="/sessions?vue=liste" className="text-sm font-medium text-brand-700 underline">Effacer les filtres</Link>
          </div>
        )}
      </form>

      {error && <p role="alert" className="font-medium text-red-700">{error}</p>}
      {!error && sessions.isPending && <p className="text-brand-900">Chargement des sessions…</p>}
      {!error && sessions.isError && (
        <p role="alert" className="font-medium text-red-700">
          {sessions.error instanceof ApiError ? sessions.error.message : 'Le serveur ne répond pas.'}
        </p>
      )}
      {!error && sessions.data && (
        <section aria-label="Sessions trouvées">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm text-brand-700" aria-live="polite">
              {sessions.data.length === 0 ? 'Aucune session ne correspond.' : `${sessions.data.length} session${sessions.data.length > 1 ? 's' : ''}`}
            </p>
            <ExportButtons path="/training-sessions/export" query={query} label="la liste des sessions" />
          </div>
          {sessions.data.length > 0 && (
            <>
              <table className="hidden w-full text-left text-sm md:table">
                <thead className="text-brand-600">
                  <tr>
                    <th className="py-2 pr-4 font-medium">Formation</th>
                    <th className="py-2 pr-4 font-medium">Dates</th>
                    <th className="py-2 pr-4 font-medium">Statut</th>
                    <th className="py-2 text-right font-medium">Inscrits</th>
                  </tr>
                </thead>
                <tbody className="text-brand-900">
                  {sessions.data.map((s) => (
                    <tr key={s.id} className="border-t border-brand-100">
                      <td className="py-2 pr-4">
                        <Link to={`/sessions/${s.id}`} state={back} className="font-medium text-brand-700 underline">{s.trainingTitle}</Link>
                        {s.label && <span className="ml-2 text-brand-700">{s.label}</span>}
                      </td>
                      <td className="py-2 pr-4 first-letter:uppercase">{formatPeriod(s.startsOn, s.endsOn)}</td>
                      <td className="py-2 pr-4"><SessionStatusBadge status={s.status} /></td>
                      <td className="py-2 text-right">{s.enrolled}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <ul className="space-y-2 md:hidden">
                {sessions.data.map((s) => (
                  <li key={s.id}>
                    <Link to={`/sessions/${s.id}`} state={back} className="block rounded-md border border-brand-50 bg-white px-3 py-2 hover:border-brand-600">
                      <span className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-medium text-brand-900">
                          {s.trainingTitle}
                          {s.label && <span className="ml-2 text-sm font-normal text-brand-700">{s.label}</span>}
                        </span>
                        <SessionStatusBadge status={s.status} />
                      </span>
                      <span className="block text-sm text-brand-700 first-letter:uppercase">
                        {formatPeriod(s.startsOn, s.endsOn)} — {inscrits(s.enrolled)}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}
    </>
  )
}
