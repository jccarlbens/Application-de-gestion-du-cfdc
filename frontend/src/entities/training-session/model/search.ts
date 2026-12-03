import { STATUS_FILTERS, statusesFor, type StatusFilter } from './calendar'

/** La recherche de sessions (US-028) : tous les filtres, lus et écrits dans
 *  l'adresse (`/sessions?vue=liste&formation=…&du=…&au=…&domaine=…&statut=…`). */
export type SessionSearch = {
  trainingId: string
  from: string
  to: string
  domainId: string
  status: StatusFilter
}

export const EMPTY_SEARCH: SessionSearch = { trainingId: '', from: '', to: '', domainId: '', status: 'visible' }

const ISO = /^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/

function isDate(value: string | null): value is string {
  if (!value || !ISO.test(value)) return false
  const [y, m, d] = value.split('-').map(Number)
  return d <= new Date(Date.UTC(y, m, 0)).getUTCDate()
}

function isStatus(value: string | null): value is StatusFilter {
  return STATUS_FILTERS.some((f) => f.value === value)
}

/** La vue de « Sessions et calendrier » : la liste si `vue=liste`. */
export function isListView(params: URLSearchParams): boolean {
  return params.get('vue') === 'liste'
}

/** Les filtres de l'adresse ; une valeur illisible est ignorée. */
export function searchFromParams(params: URLSearchParams): SessionSearch {
  const from = params.get('du')
  const to = params.get('au')
  const status = params.get('statut')
  return {
    trainingId: params.get('formation') ?? '',
    from: isDate(from) ? from : '',
    to: isDate(to) ? to : '',
    domainId: params.get('domaine') ?? '',
    status: isStatus(status) ? status : 'visible',
  }
}

/** Les paramètres de l'adresse : seulement les filtres choisis. */
export function searchToParams(search: SessionSearch): Record<string, string> {
  const params: Record<string, string> = { vue: 'liste' }
  if (search.trainingId) params.formation = search.trainingId
  if (search.from) params.du = search.from
  if (search.to) params.au = search.to
  if (search.domainId) params.domaine = search.domainId
  if (search.status !== 'visible') params.statut = search.status
  return params
}

/** La requête de l'API pour ces filtres. */
export function searchQuery(search: SessionSearch): string {
  const query = new URLSearchParams()
  if (search.trainingId) query.set('training_id', search.trainingId)
  if (search.from) query.set('from', search.from)
  if (search.to) query.set('to', search.to)
  if (search.domainId) query.set('domain_id', search.domainId)
  for (const status of statusesFor(search.status)) query.append('status', status)
  return query.toString()
}

/** Un début après la fin : refusé à l'écran avant d'interroger le serveur. */
export function searchError(search: SessionSearch): string | null {
  return search.from && search.to && search.from > search.to ? 'Le début de la période doit précéder sa fin.' : null
}
