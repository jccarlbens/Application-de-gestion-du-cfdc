import { STATE_LABELS, type RequestState } from '../model/trainingRequest'

const COLORS: Record<RequestState, string> = {
  planned: 'bg-brand-100 text-brand-900',
  finished: 'bg-green-100 text-green-900',
  cancelled: 'bg-gray-200 text-gray-800',
}

export function RequestStateBadge({ state }: { state: RequestState }) {
  return <span className={`rounded-md px-2 py-0.5 text-xs font-medium ${COLORS[state]}`}>{STATE_LABELS[state]}</span>
}
