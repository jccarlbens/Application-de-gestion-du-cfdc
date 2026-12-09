import { STATE_LABELS, type RequestState } from '../model/trainingRequest'

const COLORS: Record<RequestState, string> = {
  received: 'bg-amber-100 text-amber-900',
  planned: 'bg-green-100 text-green-900',
  closed: 'bg-gray-200 text-gray-800',
}

export function RequestStateBadge({ state }: { state: RequestState }) {
  return <span className={`rounded-md px-2 py-0.5 text-xs font-medium ${COLORS[state]}`}>{STATE_LABELS[state]}</span>
}
