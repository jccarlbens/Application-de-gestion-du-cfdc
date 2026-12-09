import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { formatDate } from '../../../entities/training-request'
import { DASHBOARD_KEY, fetchDashboard, type Dashboard as DashboardData } from '../api/dashboard'
import { ActivityIcon, ArrowIcon, CalendarIcon, ChartIcon, InboxIcon } from './icons'

const word = (n: number, one: string, many: string) => (n > 1 ? many : one)
const MONTHS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']

/** Les teintes de chaque bloc : pastille de l'icône et tuiles. */
const TONES = {
  blue: { icon: 'bg-brand-50 text-brand-700', tile: 'bg-brand-50 hover:bg-brand-100', number: 'text-brand-700' },
  amber: { icon: 'bg-amber-50 text-amber-600', tile: 'bg-amber-50 hover:bg-amber-100', number: 'text-amber-700' },
  emerald: { icon: 'bg-emerald-50 text-emerald-600', tile: 'bg-emerald-50 hover:bg-emerald-100', number: 'text-emerald-700' },
  violet: { icon: 'bg-violet-50 text-violet-600', tile: 'bg-violet-50', number: 'text-violet-700' },
} as const
type Tone = keyof typeof TONES

function Block({ title, icon, tone, className = '', footer, children }: {
  title: string; icon: ReactNode; tone: Tone; className?: string; footer?: ReactNode; children: ReactNode
}) {
  return (
    <section aria-label={title} className={`flex flex-col rounded-xl bg-white p-5 shadow-sm ring-1 ring-brand-100 ${className}`}>
      <div className="mb-4 flex items-center gap-3">
        <span className={`rounded-lg p-2 ${TONES[tone].icon}`}>{icon}</span>
        <h2 className="font-semibold text-brand-900">{title}</h2>
      </div>
      <div className="flex-1">{children}</div>
      {footer && <div className="mt-4 border-t border-brand-50 pt-3 text-sm">{footer}</div>}
    </section>
  )
}

function FooterLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className="inline-flex items-center gap-1 font-medium text-brand-700 hover:text-brand-600 hover:underline">
      {children}
      <ArrowIcon />
    </Link>
  )
}

/** Une tuile « grand chiffre + libellé » ; un lien quand `to` est donné. */
function Tile({ value, label, tone, to }: { value: number; label: string; tone: Tone; to?: string }) {
  const body = (
    <>
      <span className={`block text-3xl font-bold leading-none ${TONES[tone].number}`}>{value}</span>{' '}
      <span className="mt-2 block text-xs font-medium text-brand-900">{label}</span>
    </>
  )
  const classes = `block h-full rounded-lg p-3 transition-colors ${TONES[tone].tile}`
  return (
    <li>
      {to ? <Link to={to} className={classes}>{body}</Link> : <div className={classes}>{body}</div>}
    </li>
  )
}

function DateBadge({ iso }: { iso: string }) {
  const [, month, day] = iso.split('-')
  return (
    <span aria-hidden="true" className="flex h-12 w-12 shrink-0 flex-col items-center justify-center rounded-lg bg-brand-700 text-white">
      <span className="text-lg font-bold leading-none">{day}</span>
      <span className="text-[10px] font-medium uppercase">{MONTHS[Number(month) - 1]}</span>
    </span>
  )
}

function Upcoming({ data, className }: { data: DashboardData; className: string }) {
  const { sessions, total, mineOnly } = data.upcoming
  const sessionLink = (id: string) => (mineOnly ? `/mes-sessions#session-${id}` : `/sessions/${id}`)
  const others = total - sessions.length
  return (
    <Block
      title="Sessions à venir"
      icon={<CalendarIcon />}
      tone="blue"
      className={className}
      footer={mineOnly ? <FooterLink to="/mes-sessions">Mes sessions</FooterLink> : <FooterLink to="/sessions">Voir le calendrier</FooterLink>}
    >
      {sessions.length === 0 ? (
        <p className="text-sm text-brand-900">Aucune session en cours ni prévue dans les 7 prochains jours.</p>
      ) : (
        <ul className="space-y-1">
          {sessions.map((s) => (
            <li key={s.id} className="flex items-center gap-3 rounded-lg p-2 hover:bg-brand-50">
              <DateBadge iso={s.startsOn} />
              <div className="min-w-0 text-sm">
                <Link to={sessionLink(s.id)} className="font-medium text-brand-900 hover:text-brand-700 hover:underline">
                  {s.trainingTitle}{s.label ? ` — ${s.label}` : ''}
                </Link>
                <p className="text-brand-900/70">
                  {s.startsOn === s.endsOn ? `Le ${formatDate(s.startsOn)}` : `Du ${formatDate(s.startsOn)} au ${formatDate(s.endsOn)}`}
                  {s.startsOn <= data.today && (
                    <span className="ml-2 inline-block whitespace-nowrap rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-800">en cours</span>
                  )}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
      {others > 0 && <p className="mt-2 pl-2 text-sm text-brand-900/70">et {others} {word(others, 'autre', 'autres')}.</p>}
    </Block>
  )
}

function Waiting({ waiting }: { waiting: NonNullable<DashboardData['waiting']> }) {
  const { requestsToDecide: toDecide, correctionsPending: pending, myCorrectionsPending: mine, myCorrectionsAnswered: answered } = waiting
  return (
    <Block title="Ce qui m'attend" icon={<InboxIcon />} tone="amber">
      <ul className="grid grid-cols-2 gap-3">
        {toDecide !== null && (
          <Tile tone="amber" to="/demandes" value={toDecide} label={word(toDecide, 'demande de formation à valider', 'demandes de formation à valider')} />
        )}
        {pending !== null && (
          <Tile tone="amber" to="/corrections" value={pending} label={word(pending, 'demande de correction en attente', 'demandes de correction en attente')} />
        )}
        {mine !== null && <Tile tone="amber" to="/mes-demandes-de-correction" value={mine} label="mes demandes de correction en attente" />}
        {answered !== null && (
          <Tile tone="amber" to="/mes-demandes-de-correction" value={answered} label="mes demandes de correction répondues (7 jours)" />
        )}
      </ul>
    </Block>
  )
}

function Activity({ activity }: { activity: NonNullable<DashboardData['activity']> }) {
  const { requestsReceived: r, sessionsPlanned: s, participantsEnrolled: p } = activity
  return (
    <Block title="Activité récente (7 derniers jours)" icon={<ActivityIcon />} tone="emerald">
      <ul className="grid grid-cols-3 gap-3">
        <Tile tone="emerald" to="/demandes" value={r} label={word(r, 'demande de formation reçue', 'demandes de formation reçues')} />
        <Tile tone="emerald" to="/sessions?vue=liste" value={s} label={word(s, 'session planifiée', 'sessions planifiées')} />
        <Tile tone="emerald" to="/participants" value={p} label={word(p, 'participant inscrit', 'participants inscrits')} />
      </ul>
    </Block>
  )
}

function Month({ month, className }: { month: NonNullable<DashboardData['month']>; className: string }) {
  const { sessionsHeld: s, peopleTrained: p, requestsReceived: r } = month
  return (
    <Block
      title="Chiffres du mois"
      icon={<ChartIcon />}
      tone="violet"
      className={className}
      footer={<FooterLink to="/vue-ensemble">Voir la vue d'ensemble</FooterLink>}
    >
      <p className="-mt-2 mb-3 text-xs text-brand-900/70">Du {formatDate(month.periodFrom)} au {formatDate(month.periodTo)}</p>
      <ul className="grid grid-cols-3 gap-3">
        <Tile tone="violet" value={s} label={word(s, 'session tenue', 'sessions tenues')} />
        <Tile tone="violet" value={p} label={word(p, 'personne formée', 'personnes formées')} />
        <Tile tone="violet" value={r} label={word(r, 'demande reçue', 'demandes reçues')} />
      </ul>
    </Block>
  )
}

/** Les blocs de l'accueil selon le rôle (US-032) : le serveur n'envoie que ceux auxquels il a droit. */
export function Dashboard() {
  const { data, isPending, isError } = useQuery({ queryKey: DASHBOARD_KEY, queryFn: fetchDashboard })
  if (isPending) return <p className="mb-6 text-brand-900">Chargement du tableau de bord…</p>
  if (isError) return <p className="mb-6 font-medium text-red-700">Le tableau de bord n'a pas pu être chargé.</p>
  // Sur grand écran, les sessions tiennent la colonne de gauche sur deux rangées
  // quand deux blocs au moins remplissent la droite ; un troisième (le mois)
  // prend alors toute la largeur, pour ne laisser aucune case vide.
  const others = [data.waiting, data.activity, data.month].filter(Boolean).length
  const tall = others >= 2 ? 'lg:row-span-2' : ''
  const wide = others === 3 ? 'lg:col-span-2' : ''
  return (
    <div className="mb-8 grid gap-5 lg:grid-cols-2">
      <Upcoming data={data} className={tall} />
      {data.waiting && <Waiting waiting={data.waiting} />}
      {data.activity && <Activity activity={data.activity} />}
      {data.month && <Month month={data.month} className={wide} />}
    </div>
  )
}
