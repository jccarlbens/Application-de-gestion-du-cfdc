import { Link } from 'react-router-dom'

const tab = 'rounded-md border px-3 py-1.5 text-sm font-medium'
const active = `${tab} border-brand-700 bg-brand-700 text-white`
const idle = `${tab} border-brand-100 text-brand-900 hover:border-brand-600`

/** Le titre de « Sessions et calendrier » et le choix de la vue (US-028). Une
 *  session naît de sa demande de formation (US-039). */
export function SessionsHeader({ view }: { view: 'calendar' | 'list' }) {
  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-lg font-semibold text-brand-900">Sessions et calendrier</h1>
      <div className="flex flex-wrap items-center gap-2">
        <nav aria-label="Vue" className="flex gap-1">
          <Link to="/sessions" className={view === 'calendar' ? active : idle} aria-current={view === 'calendar' ? 'page' : undefined}>
            Calendrier
          </Link>
          <Link to="/sessions?vue=liste" className={view === 'list' ? active : idle} aria-current={view === 'list' ? 'page' : undefined}>
            Liste
          </Link>
        </nav>
      </div>
    </div>
  )
}
