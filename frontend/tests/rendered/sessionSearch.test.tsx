import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { SessionPage } from '../../src/pages/session'
import { SessionsPage } from '../../src/pages/sessions'
import { json, me, renderApp } from './renderApp'

function session(overrides: Record<string, unknown> = {}) {
  return {
    id: 's-1', training_id: 't-1', training_title: 'Conduite sur la rampe', request_id: null, request_service: null,
    label: 'Groupe A', starts_on: '2026-12-02', ends_on: '2026-12-05', status: 'planned', failure_reason: null,
    planned_by_name: 'Rose Pierre (B05-55)', created_at: '2026-11-24T15:00:00Z', enrolled: 3, ...overrides,
  }
}

const TRAININGS = [
  { id: 't-2', title: 'Accueil des passagers', description: null, subdomain_id: 's', subdomain_name: 'Accueil', domain_id: 'd-2', domain_name: 'Accueil', created_at: '' },
  { id: 't-1', title: 'Conduite sur la rampe', description: null, subdomain_id: 's', subdomain_name: 'Rampe', domain_id: 'd-1', domain_name: 'Sûreté-Sécurité', created_at: '' },
]
const DOMAINS = [{ id: 'd-1', name: 'Sûreté-Sécurité', subdomains: [] }, { id: 'd-2', name: 'Accueil', subdomains: [] }]

afterEach(() => {
  vi.unstubAllGlobals()
})

function urls(fetchMock: ReturnType<typeof renderApp>) {
  return (fetchMock.mock.calls as unknown as [string][]).map(([url]) => url)
}

function page(roles: string[], at = '/sessions', responses: Record<string, () => Response> = {}) {
  return renderApp(<SessionsPage />, {
    at, path: '/sessions',
    responses: {
      '/auth/me': () => json(me(roles)),
      '/trainings': () => json(TRAININGS),
      '/domains': () => json(DOMAINS),
      '/training-sessions?status=planned&status=finished': () => json([
        session(),
        session({ id: 's-2', label: null, starts_on: '2026-06-01', ends_on: '2026-06-01', status: 'finished', enrolled: 1 }),
      ]),
      ...responses,
    },
  })
}

describe('L’onglet « Sessions » de « Demandes et planification » (US-028, US-037)', () => {
  it('liste toutes les dates par défaut, avec les inscrits, chaque ligne vers sa session', async () => {
    page(['secretary'])
    const found = await screen.findByRole('region', { name: 'Sessions trouvées' })
    expect(within(found).getByText('2 sessions')).toBeInTheDocument()
    const rows = within(within(found).getByRole('table')).getAllByRole('row')
    expect(rows[1]).toHaveTextContent('Conduite sur la rampeGroupe Adu 2 au 5 décembre 2026Planifiée3')
    expect(rows[2]).toHaveTextContent('le 1 juin 2026Terminée1')
    expect(within(rows[1]).getByRole('link', { name: 'Conduite sur la rampe' })).toHaveAttribute('href', '/sessions/s-1')
    expect(screen.getByRole('link', { name: 'Sessions' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByRole('link', { name: 'Demandes' })).toHaveAttribute('href', '/demandes')
    expect(screen.getByRole('link', { name: 'Nouvelle demande' })).toHaveAttribute('href', '/demandes/nouvelle')
    expect(screen.getByRole('link', { name: 'Demandes et planification' })).toHaveAttribute('aria-current', 'page')
    // Les formations par ordre alphabétique.
    const options = within(screen.getByLabelText('Formation')).getAllByRole('option').map((o) => o.textContent)
    expect(options).toEqual(['Toutes les formations', 'Accueil des passagers', 'Conduite sur la rampe'])
  })

  it("filtre par formation et par période, et l'écrit dans l'adresse", async () => {
    const fetchMock = page(['secretary'], '/sessions', {
      '/training-sessions?training_id=t-1&status=planned&status=finished': () => json([session()]),
      '/training-sessions?training_id=t-1&from=2026-06-01&status=planned&status=finished': () => json([session()]),
    })
    await screen.findByText('2 sessions')
    await userEvent.selectOptions(screen.getByLabelText('Formation'), 'Conduite sur la rampe')
    expect(await screen.findByText('1 session')).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('Du'), '2026-06-01')
    await vi.waitFor(() => expect(urls(fetchMock)).toContain('/api/v1/training-sessions?training_id=t-1&from=2026-06-01&status=planned&status=finished'))
    expect(urls(fetchMock)).toContain('/api/v1/training-sessions?training_id=t-1&from=2026-06-01&status=planned&status=finished')
    expect(screen.getByRole('link', { name: 'Effacer les filtres' })).toHaveAttribute('href', '/sessions')
  })

  it('ouvre une session en cliquant n’importe où sur sa ligne', async () => {
    page(['secretary'])
    const found = await screen.findByRole('region', { name: 'Sessions trouvées' })
    const rows = within(within(found).getByRole('table')).getAllByRole('row')
    await userEvent.click(within(rows[1]).getByText('Planifiée'))
    expect(await screen.findByText('Autre page')).toBeInTheDocument()
  })

  it('mène un ancien lien du calendrier (`/sessions?mois=…`) au calendrier (US-037)', async () => {
    page(['secretary'], '/sessions?mois=2026-12')
    expect(await screen.findByText('Autre page')).toBeInTheDocument()
  })

  it("reprend les filtres de l'adresse", async () => {
    page(['coordinator'], '/sessions?vue=liste&formation=t-1&du=2026-06-01&au=2026-11-30&statut=all', {
      '/training-sessions?training_id=t-1&from=2026-06-01&to=2026-11-30': () => json([session({ status: 'failed', enrolled: 0 })]),
    })
    expect(await screen.findByText('1 session')).toBeInTheDocument()
    expect(screen.getByLabelText('Du')).toHaveValue('2026-06-01')
    expect(screen.getByLabelText('Statut')).toHaveValue('all')
    expect(within(screen.getByRole('table')).getByText('Échouée')).toBeInTheDocument()
  })

  it('refuse un début après la fin sans interroger le serveur', async () => {
    const fetchMock = page(['secretary'], '/sessions?vue=liste&du=2026-12-01&au=2026-11-01')
    expect(await screen.findByRole('alert')).toHaveTextContent('Le début de la période doit précéder sa fin.')
    expect(urls(fetchMock).some((u) => u.includes('/training-sessions'))).toBe(false)
  })

  it('dit quand rien ne correspond', async () => {
    page(['secretary'], '/sessions?vue=liste&domaine=d-2', {
      '/training-sessions?domain_id=d-2&status=planned&status=finished': () => json([]),
    })
    expect(await screen.findByText('Aucune session ne correspond.')).toBeInTheDocument()
  })

  it('refuse le formateur', async () => {
    page(['trainer'])
    expect(await screen.findByRole('heading', { name: 'Accès refusé' })).toBeInTheDocument()
  })
})

describe('Le retour depuis une session (US-028)', () => {
  function sessionPage(state?: unknown) {
    return renderApp(<SessionPage />, {
      at: { pathname: '/sessions/s-1', state }, path: '/sessions/:id',
      responses: {
        '/auth/me': () => json(me(['secretary'])),
        '/training-sessions/s-1': () => json(session()),
        '/history/training_sessions/s-1': () => json([]),
      },
    })
  }

  it('ramène à la recherche, filtres compris', async () => {
    sessionPage({ back: '/sessions?vue=liste&formation=t-1' })
    expect(await screen.findByRole('link', { name: 'Sessions' })).toHaveAttribute('href', '/sessions?vue=liste&formation=t-1')
  })

  it('ramène au calendrier, mois compris, quand on en vient (US-037)', async () => {
    sessionPage({ back: '/calendrier?mois=2026-12' })
    // « Calendrier » est aussi une entrée du menu : le retour est le second lien.
    await screen.findByRole('heading', { name: /Conduite sur la rampe/ })
    const links = screen.getAllByRole('link', { name: 'Calendrier' })
    expect(links.map((l) => l.getAttribute('href'))).toEqual(['/calendrier', '/calendrier?mois=2026-12'])
  })

  it('ramène à la liste sinon', async () => {
    sessionPage({ back: 'https://ailleurs.example' })
    expect(await screen.findByRole('link', { name: 'Sessions' })).toHaveAttribute('href', '/sessions')
  })
})
