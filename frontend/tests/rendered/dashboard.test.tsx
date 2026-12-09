import { screen, within } from '@testing-library/react'
import { HomePage } from '../../src/pages/home'
import { json, me, renderApp } from './renderApp'

const SESSION = {
  id: 's-1', training_title: 'Sûreté aéroportuaire', label: 'Groupe A', domain_name: 'Sûreté', starts_on: '2026-12-08', ends_on: '2026-12-10', enrolled: 12,
}
const LATER = { ...SESSION, id: 's-2', label: null, starts_on: '2026-12-14', ends_on: '2026-12-14' }

const FULL = {
  today: '2026-12-09',
  upcoming: { sessions: [SESSION, LATER], total: 7, mine_only: false },
  activity: { requests_received: 3, sessions_planned: 1, participants_enrolled: 14 },
  waiting: { requests_to_decide: 2, corrections_pending: null, my_corrections_pending: 1, my_corrections_answered: 0 },
  month: { period_from: '2026-12-01', period_to: '2026-12-31', sessions_held: 4, people_trained: 37, requests_received: 6 },
}

function show(roles: string[], dashboard: unknown) {
  renderApp(<HomePage />, {
    responses: {
      '/auth/me': () => json(me(roles)),
      '/welcome-message': () => json(null),
      '/health': () => json({ status: 'ok', database: 'reachable' }),
      '/dashboard': () => json(dashboard),
    },
  })
}

const links = (region: HTMLElement) => within(region).getAllByRole('link').map((l) => [l.textContent, l.getAttribute('href')])

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('Tableau de bord de l’accueil (US-032)', () => {
  it('montre au coordonnateur les quatre blocs, avec leurs liens', async () => {
    show(['coordinator'], FULL)

    const upcoming = await screen.findByRole('region', { name: 'Sessions à venir' })
    expect(links(upcoming)).toEqual([
      ['Sûreté aéroportuaire — Groupe A', '/sessions/s-1'],
      ['Sûreté aéroportuaire', '/sessions/s-2'],
      ['Voir le calendrier', '/sessions'],
    ])
    expect(within(upcoming).getByText('Du 08/12/2026 au 10/12/2026 (en cours)')).toBeInTheDocument()
    expect(within(upcoming).getByText('Le 14/12/2026')).toBeInTheDocument()
    expect(within(upcoming).getByText('et 5 autres.')).toBeInTheDocument()

    expect(links(screen.getByRole('region', { name: 'Activité récente (7 derniers jours)' }))).toEqual([
      ['3 demandes de formation reçues', '/demandes'],
      ['1 session planifiée', '/sessions?vue=liste'],
      ['14 participants inscrits', '/participants'],
    ])
    expect(links(screen.getByRole('region', { name: "Ce qui m'attend" }))).toEqual([
      ['2 demandes de formation à valider', '/demandes'],
      ['Mes demandes de correction en attente : 1', '/mes-demandes-de-correction'],
      ['Mes demandes de correction répondues (7 derniers jours) : 0', '/mes-demandes-de-correction'],
    ])
    const month = screen.getByRole('region', { name: 'Chiffres du mois' })
    expect(within(month).getByText('Du 01/12/2026 au 31/12/2026')).toBeInTheDocument()
    expect(within(month).getByText('4 sessions tenues')).toBeInTheDocument()
    expect(within(month).getByText('37 personnes formées')).toBeInTheDocument()
    expect(within(month).getByText('6 demandes reçues')).toBeInTheDocument()
    expect(links(month)).toEqual([["Voir la vue d'ensemble", '/vue-ensemble']])
  })

  it("montre à l'administrateur les corrections en attente, et l'état du serveur", async () => {
    show(['it_admin'], {
      ...FULL,
      waiting: { requests_to_decide: 0, corrections_pending: 3, my_corrections_pending: null, my_corrections_answered: null },
    })
    const waiting = await screen.findByRole('region', { name: "Ce qui m'attend" })
    expect(links(waiting)).toEqual([
      ['0 demande de formation à valider', '/demandes'],
      ['3 demandes de correction en attente', '/corrections'],
    ])
    expect(screen.getByRole('region', { name: "État de l'application" })).toBeInTheDocument()
  })

  it('ne montre au formateur que ses sessions et ses demandes de correction', async () => {
    show(['trainer'], {
      today: '2026-12-09',
      upcoming: { sessions: [SESSION], total: 1, mine_only: true },
      activity: null,
      waiting: { requests_to_decide: null, corrections_pending: null, my_corrections_pending: 0, my_corrections_answered: 2 },
      month: null,
    })
    const upcoming = await screen.findByRole('region', { name: 'Sessions à venir' })
    expect(links(upcoming)).toEqual([
      ['Sûreté aéroportuaire — Groupe A', '/mes-sessions#session-s-1'],
      ['Mes sessions', '/mes-sessions'],
    ])
    expect(screen.getByRole('region', { name: "Ce qui m'attend" })).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Activité récente (7 derniers jours)' })).not.toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Chiffres du mois' })).not.toBeInTheDocument()
    expect(screen.queryByRole('region', { name: "État de l'application" })).not.toBeInTheDocument()
  })

  it("ne montre pas « Ce qui m'attend » à la direction, et dit quand aucune session n'approche", async () => {
    show(['direction'], { ...FULL, upcoming: { sessions: [], total: 0, mine_only: false }, waiting: null })
    const upcoming = await screen.findByRole('region', { name: 'Sessions à venir' })
    expect(within(upcoming).getByText('Aucune session en cours ni prévue dans les 7 prochains jours.')).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: "Ce qui m'attend" })).not.toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Chiffres du mois' })).toBeInTheDocument()
  })

  it('signale un tableau de bord qui ne se charge pas', async () => {
    renderApp(<HomePage />, {
      responses: {
        '/auth/me': () => json(me(['secretary'])),
        '/welcome-message': () => json(null),
        '/dashboard': () => json({ detail: 'Erreur' }, 500),
      },
    })
    expect(await screen.findByText("Le tableau de bord n'a pas pu être chargé.")).toBeInTheDocument()
  })
})
