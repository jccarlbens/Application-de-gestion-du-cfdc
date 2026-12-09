import { useQuery } from '@tanstack/react-query'
import { isAdmin, rolesLabel } from '../../../entities/viewer'
import { AppShell } from '../../../widgets/app-shell'
import { fetchHealth } from '../api/health'
import { Dashboard } from './Dashboard'
import { WelcomeMessageBox } from './WelcomeMessageBox'

function StatusLine() {
  const { data, isPending, isError } = useQuery({ queryKey: ['health'], queryFn: fetchHealth })

  if (isPending) {
    return <p className="text-brand-900">Vérification du serveur…</p>
  }
  if (isError) {
    return <p className="font-medium text-red-700">Le serveur ne répond pas.</p>
  }
  return data.isDatabaseReachable ? (
    <p className="font-medium text-brand-700">Le serveur et la base de données répondent.</p>
  ) : (
    <p className="font-medium text-red-700">Le serveur répond, mais la base de données est injoignable.</p>
  )
}

export function HomePage() {
  return (
    <AppShell>
      {(viewer) => (
        <div className="max-w-3xl">
          <h1 className="text-lg font-semibold text-brand-900">
            Connecté : {viewer.fullName} ({viewer.badge})
          </h1>
          <p className="mb-6 text-sm text-brand-900">Rôles : {rolesLabel(viewer.roles)}</p>
          <WelcomeMessageBox roles={viewer.roles} />
          <Dashboard />
          {isAdmin(viewer.roles) && (
            <section aria-label="État de l'application" className="text-sm">
              <StatusLine />
            </section>
          )}
        </div>
      )}
    </AppShell>
  )
}
