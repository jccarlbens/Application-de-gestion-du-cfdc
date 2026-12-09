import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { formatDate } from '../../../entities/training-request'
import { DASHBOARD_KEY, fetchDashboard, type Dashboard as DashboardData } from '../api/dashboard'

const plural = (n: number, one: string, many: string) => `${n} ${n > 1 ? many : one}`
const linkClass = 'font-medium text-brand-700 underline'

function Block({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section aria-label={title} className="rounded-md border border-brand-100 bg-white p-4">
      <h2 className="mb-3 font-semibold text-brand-900">{title}</h2>
      {children}
    </section>
  )
}

/** Une ligne « nombre + libellé » menant à l'écran concerné. */
function Line({ to, children }: { to: string; children: ReactNode }) {
  return (
    <li>
      <Link to={to} className={linkClass}>{children}</Link>
    </li>
  )
}

function Upcoming({ data }: { data: DashboardData }) {
  const { sessions, total, mineOnly } = data.upcoming
  const sessionLink = (id: string) => (mineOnly ? `/mes-sessions#session-${id}` : `/sessions/${id}`)
  return (
    <Block title="Sessions à venir">
      {sessions.length === 0 ? (
        <p className="text-sm text-brand-900">Aucune session en cours ni prévue dans les 7 prochains jours.</p>
      ) : (
        <ul className="space-y-2 text-sm">
          {sessions.map((s) => (
            <li key={s.id}>
              <Link to={sessionLink(s.id)} className={linkClass}>
                {s.trainingTitle}{s.label ? ` — ${s.label}` : ''}
              </Link>
              <p className="text-brand-900">
                {s.startsOn === s.endsOn ? `Le ${formatDate(s.startsOn)}` : `Du ${formatDate(s.startsOn)} au ${formatDate(s.endsOn)}`}
                {s.startsOn <= data.today ? ' (en cours)' : ''}
              </p>
            </li>
          ))}
        </ul>
      )}
      {total > sessions.length && (
        <p className="mt-2 text-sm text-brand-900">et {plural(total - sessions.length, 'autre', 'autres')}.</p>
      )}
      <p className="mt-3 text-sm">
        {mineOnly ? (
          <Link to="/mes-sessions" className={linkClass}>Mes sessions</Link>
        ) : (
          <Link to="/sessions" className={linkClass}>Voir le calendrier</Link>
        )}
      </p>
    </Block>
  )
}

function Activity({ activity }: { activity: NonNullable<DashboardData['activity']> }) {
  return (
    <Block title="Activité récente (7 derniers jours)">
      <ul className="space-y-1 text-sm">
        <Line to="/demandes">{plural(activity.requestsReceived, 'demande de formation reçue', 'demandes de formation reçues')}</Line>
        <Line to="/sessions?vue=liste">{plural(activity.sessionsPlanned, 'session planifiée', 'sessions planifiées')}</Line>
        <Line to="/participants">{plural(activity.participantsEnrolled, 'participant inscrit', 'participants inscrits')}</Line>
      </ul>
    </Block>
  )
}

function Waiting({ waiting }: { waiting: NonNullable<DashboardData['waiting']> }) {
  return (
    <Block title="Ce qui m'attend">
      <ul className="space-y-1 text-sm">
        {waiting.requestsToDecide !== null && (
          <Line to="/demandes">{plural(waiting.requestsToDecide, 'demande de formation à valider', 'demandes de formation à valider')}</Line>
        )}
        {waiting.correctionsPending !== null && (
          <Line to="/corrections">{plural(waiting.correctionsPending, 'demande de correction en attente', 'demandes de correction en attente')}</Line>
        )}
        {waiting.myCorrectionsPending !== null && (
          <Line to="/mes-demandes-de-correction">
            Mes demandes de correction en attente : {waiting.myCorrectionsPending}
          </Line>
        )}
        {waiting.myCorrectionsAnswered !== null && (
          <Line to="/mes-demandes-de-correction">
            Mes demandes de correction répondues (7 derniers jours) : {waiting.myCorrectionsAnswered}
          </Line>
        )}
      </ul>
    </Block>
  )
}

function Month({ month }: { month: NonNullable<DashboardData['month']> }) {
  return (
    <Block title="Chiffres du mois">
      <p className="mb-2 text-sm text-brand-900">Du {formatDate(month.periodFrom)} au {formatDate(month.periodTo)}</p>
      <ul className="space-y-1 text-sm text-brand-900">
        <li>{plural(month.sessionsHeld, 'session tenue', 'sessions tenues')}</li>
        <li>{plural(month.peopleTrained, 'personne formée', 'personnes formées')}</li>
        <li>{plural(month.requestsReceived, 'demande reçue', 'demandes reçues')}</li>
      </ul>
      <p className="mt-3 text-sm">
        <Link to="/vue-ensemble" className={linkClass}>Voir la vue d'ensemble</Link>
      </p>
    </Block>
  )
}

/** Les blocs de l'accueil selon le rôle (US-032) : le serveur n'envoie que ceux auxquels il a droit. */
export function Dashboard() {
  const { data, isPending, isError } = useQuery({ queryKey: DASHBOARD_KEY, queryFn: fetchDashboard })
  if (isPending) return <p className="mb-6 text-brand-900">Chargement du tableau de bord…</p>
  if (isError) return <p className="mb-6 font-medium text-red-700">Le tableau de bord n'a pas pu être chargé.</p>
  return (
    <div className="mb-8 grid gap-4 sm:grid-cols-2">
      <Upcoming data={data} />
      {data.waiting && <Waiting waiting={data.waiting} />}
      {data.activity && <Activity activity={data.activity} />}
      {data.month && <Month month={data.month} />}
    </div>
  )
}
