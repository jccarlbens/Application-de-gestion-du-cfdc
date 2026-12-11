import { Navigate, useSearchParams } from 'react-router-dom'
import { isOldCalendarLink } from '../../../entities/training-session'
import { canSeeCatalogue } from '../../../entities/viewer'
import { AccessDenied } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'
import { PlanningTabs } from '../../../widgets/planning-tabs'
import { SessionSearchView } from './SessionSearchView'

/** L'onglet « Sessions » de « Demandes et planification » (US-037). Un ancien
 *  lien du calendrier (`/sessions?mois=…`) mène au calendrier. */
export function SessionsPage() {
  const [params] = useSearchParams()
  if (isOldCalendarLink(params)) return <Navigate to={`/calendrier?mois=${params.get('mois')}`} replace />
  return (
    <AppShell>
      {(viewer) =>
        canSeeCatalogue(viewer.roles) ? (
          <div className="max-w-5xl">
            <PlanningTabs viewer={viewer} />
            <SessionSearchView />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
