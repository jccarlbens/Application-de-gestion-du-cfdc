import { useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import {
  RequestStateBadge,
  STATE_LABELS,
  fetchTrainingRequests,
  formatDate,
  type RequestState,
} from '../../../entities/training-request'
import { canSeeCatalogue, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied, ClickableRow, RowLink, cardLinkClass } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'
import { PlanningTabs } from '../../../widgets/planning-tabs'

/** L'état filtré vit dans l'adresse (`?etat=…`, US-037) : « Planifiée » par
 *  défaut, `etat=toutes` pour toutes. */
function stateFrom(params: URLSearchParams): RequestState | '' {
  const value = params.get('etat')
  if (value === 'toutes') return ''
  return value && value in STATE_LABELS ? (value as RequestState) : 'planned'
}

function RequestList({ viewer }: { viewer: Viewer }) {
  const [params, setParams] = useSearchParams()
  const state = stateFrom(params)
  const setState = (next: RequestState | '') => setParams(next === 'planned' ? {} : { etat: next || 'toutes' }, { replace: true })
  const requests = useQuery({ queryKey: ['training-requests', state], queryFn: () => fetchTrainingRequests(state) })

  return (
    <>
      <PlanningTabs viewer={viewer} />
      <label className="mb-6 block max-w-xs text-sm font-medium text-brand-900">
        État
        <select
          className="mt-1 w-full rounded-md border border-brand-100 px-3 py-2"
          value={state}
          onChange={(event) => setState(event.target.value as RequestState | '')}
        >
          {(Object.keys(STATE_LABELS) as RequestState[]).map((s) => (
            <option key={s} value={s}>
              {STATE_LABELS[s]}
            </option>
          ))}
          <option value="">Toutes</option>
        </select>
      </label>
      {requests.isPending && <p className="text-brand-900">Chargement des demandes…</p>}
      {requests.isError && (
        <p role="alert" className="font-medium text-red-700">
          {requests.error instanceof ApiError ? requests.error.message : 'Le serveur ne répond pas.'}
        </p>
      )}
      {requests.data && requests.data.length === 0 && <p className="text-brand-900">Aucune demande dans cet état.</p>}
      {requests.data && requests.data.length > 0 && (
        <>
          <table className="hidden w-full border-collapse text-left text-sm md:table">
            <thead>
              <tr className="border-b border-brand-100 text-brand-900">
                <th className="py-2 pr-4 font-semibold">Reçue le</th>
                <th className="py-2 pr-4 font-semibold">Service demandeur</th>
                <th className="py-2 pr-4 font-semibold">Formation</th>
                <th className="py-2 pr-4 font-semibold">Participants</th>
                <th className="py-2 font-semibold">État</th>
              </tr>
            </thead>
            <tbody>
              {requests.data.map((r) => (
                <ClickableRow key={r.id} to={`/demandes/${r.id}`}>
                  <td className="py-2 pr-4">
                    <RowLink to={`/demandes/${r.id}`}>{formatDate(r.receivedOn)}</RowLink>
                  </td>
                  <td className="py-2 pr-4">
                    {r.requestingService}
                    {r.isExternal && <span className="ml-1 text-xs text-brand-700">(externe)</span>}
                  </td>
                  <td className="py-2 pr-4">{r.trainingTitle}</td>
                  <td className="py-2 pr-4">{r.expectedParticipants}</td>
                  <td className="py-2">
                    {r.state && <RequestStateBadge state={r.state} />}
                  </td>
                </ClickableRow>
              ))}
            </tbody>
          </table>
          <ul className="space-y-3 md:hidden" aria-label="Demandes">
            {requests.data.map((r) => (
              <li key={r.id}>
                <Link to={`/demandes/${r.id}`} className={cardLinkClass}>
                  <span className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-brand-900">{r.requestingService}</span>
                    {r.state && <RequestStateBadge state={r.state} />}
                  </span>
                  <span className="block text-sm text-brand-900">{r.trainingTitle}</span>
                  <span className="block text-sm text-brand-700">
                    Reçue le {formatDate(r.receivedOn)} · {r.expectedParticipants} participants
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  )
}

export function RequestsPage() {
  return (
    <AppShell>
      {(viewer) =>
        canSeeCatalogue(viewer.roles) ? (
          <div className="max-w-5xl">
            <RequestList viewer={viewer} />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
