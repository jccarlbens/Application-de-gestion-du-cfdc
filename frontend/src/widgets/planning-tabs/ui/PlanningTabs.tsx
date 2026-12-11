import { NavLink } from 'react-router-dom'
import { canRecordTraining, type Viewer } from '../../../entities/viewer'
import { ButtonLink } from '../../../shared/ui'

const tab = 'rounded-md px-4 py-1.5 text-sm font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600'

/** L'en-tête de « Demandes et planification » (US-037) : son titre, les onglets
 *  Demandes et Sessions en contrôle segmenté, et « Nouvelle demande » pour ceux
 *  qui l'enregistrent. Une session naît de sa demande (US-039). */
export function PlanningTabs({ viewer }: { viewer: Viewer }) {
  const className = ({ isActive }: { isActive: boolean }) =>
    `${tab} ${isActive ? 'bg-white text-brand-900 shadow-sm' : 'text-brand-700 hover:bg-white/60 hover:text-brand-900'}`
  return (
    <div className="mb-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-lg font-semibold text-brand-900">Demandes et planification</h1>
        {canRecordTraining(viewer.roles) && (
          <ButtonLink to="/demandes/nouvelle" variant="primary">
            Nouvelle demande
          </ButtonLink>
        )}
      </div>
      <nav aria-label="Onglets" className="inline-flex gap-1 rounded-lg bg-brand-50 p-1">
        <NavLink to="/demandes" end className={className}>
          Demandes
        </NavLink>
        <NavLink to="/sessions" end className={className}>
          Sessions
        </NavLink>
      </nav>
    </div>
  )
}
