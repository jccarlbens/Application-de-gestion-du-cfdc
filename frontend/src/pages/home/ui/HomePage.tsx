import { useQuery } from '@tanstack/react-query'
import { ALL_ROLES, ROLE_LABELS, isAdmin, type Viewer } from '../../../entities/viewer'
import { AppShell } from '../../../widgets/app-shell'
import { fetchHealth } from '../api/health'
import { Dashboard } from './Dashboard'
import { WelcomeMessageBox } from './WelcomeMessageBox'

function StatusLine() {
  const { data, isPending, isError } = useQuery({ queryKey: ['health'], queryFn: fetchHealth })
  const [dot, text] = isPending
    ? ['bg-brand-100', 'Vérification du serveur…']
    : isError
      ? ['bg-red-500', 'Le serveur ne répond pas.']
      : data.isDatabaseReachable
        ? ['bg-emerald-500', 'Le serveur et la base de données répondent.']
        : ['bg-red-500', 'Le serveur répond, mais la base de données est injoignable.']
  return (
    <p className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1 text-brand-900 ring-1 ring-brand-100">
      <span aria-hidden="true" className={`h-2 w-2 rounded-full ${dot}`} />
      {text}
    </p>
  )
}

/** « mercredi 9 décembre 2026 », à l'heure de l'appareil. */
const longToday = () => new Intl.DateTimeFormat('fr-FR', { dateStyle: 'full' }).format(new Date())

function Greeting({ viewer }: { viewer: Viewer }) {
  return (
    <header className="mb-6 rounded-xl bg-gradient-to-r from-brand-700 to-brand-600 p-6 text-white shadow-sm">
      <p className="text-sm text-brand-100 first-letter:uppercase">{longToday()}</p>
      <h1 className="mt-1 text-2xl font-semibold">Bonjour, {viewer.fullName}</h1>
      <ul aria-label="Badge et rôles" className="mt-3 flex flex-wrap gap-2 text-xs font-medium">
        <li className="rounded-full bg-white px-3 py-1 text-brand-700">Badge {viewer.badge}</li>
        {ALL_ROLES.filter((role) => viewer.roles.includes(role)).map((role) => (
          <li key={role} className="rounded-full bg-white/15 px-3 py-1 ring-1 ring-white/30">{ROLE_LABELS[role]}</li>
        ))}
      </ul>
    </header>
  )
}

export function HomePage() {
  return (
    <AppShell>
      {(viewer) => (
        <div className="max-w-5xl">
          <Greeting viewer={viewer} />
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
