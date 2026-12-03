import { Link } from 'react-router-dom'
import { canPlanSession, type Viewer } from '../../../entities/viewer'

const tab = 'rounded-md border px-3 py-1.5 text-sm font-medium'
const active = `${tab} border-brand-700 bg-brand-700 text-white`
const idle = `${tab} border-brand-100 text-brand-900 hover:border-brand-600`

/** Le titre de « Sessions et calendrier », le choix de la vue (US-028) et
 *  « Planifier une session ». */
export function SessionsHeader({ viewer, view }: { viewer: Viewer; view: 'calendar' | 'list' }) {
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
        {canPlanSession(viewer.roles) && (
          <Link to="/sessions/nouvelle" className="rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600">
            Planifier une session
          </Link>
        )}
      </div>
    </div>
  )
}
