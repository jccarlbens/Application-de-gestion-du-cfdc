import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { OverviewPage } from '../../src/pages/home'
import { json, me, renderApp } from './renderApp'

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-12-03T15:00:00Z'))
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

function overview(overrides: Record<string, unknown> = {}) {
  return {
    period_from: '2026-12-01', period_to: '2026-12-31', today: '2026-12-03',
    sessions_held: 3, people_trained: 7, people_trained_internal: 5, people_trained_external: 2, enrollments: 9,
    requests_received: 4, requests_received_internal: 3, requests_received_external: 1, requests_to_plan: 1,
    by_domain: [
      { domain_id: 'd-1', domain_name: 'Sûreté-Sécurité', sessions_held: 2, people_trained: 6, enrollments: 7 },
      { domain_id: 'd-2', domain_name: 'Accueil', sessions_held: 1, people_trained: 2, enrollments: 2 },
    ],
    requests_to_plan_list: [
      { id: 'r-1', requesting_service: 'Service des opérations', is_external: false, received_on: '2026-11-20', training_title: 'Rampe', expected_participants: 12 },
    ],
    upcoming_sessions: [
      { id: 's-1', training_title: 'Accueil des passagers', label: 'Groupe B', domain_name: 'Accueil', starts_on: '2026-12-01', ends_on: '2026-12-05', enrolled: 1 },
    ],
    upcoming_until: '2027-01-02',
    ...overrides,
  }
}

function page(roles: string[], at = '/vue-ensemble', responses: Record<string, () => Response> = {}) {
  return renderApp(<OverviewPage />, {
    at, path: '/vue-ensemble',
    responses: { '/auth/me': () => json(me(roles)), '/overview?from=2026-12-01&to=2026-12-31': () => json(overview()), ...responses },
  })
}

describe("La vue d'ensemble (US-027)", () => {
  it('montre le mois en cours : compteurs, domaines, demandes à planifier, sessions à venir', async () => {
    page(['direction'])
    expect(await screen.findByRole('heading', { name: 'décembre 2026' })).toBeInTheDocument()
    const figures = await screen.findByLabelText('Chiffres de la période')
    expect(within(figures).getByText('Personnes formées').parentElement).toHaveTextContent('75 internes, 2 externes')
    expect(within(figures).getByText('Demandes reçues').parentElement).toHaveTextContent('43 internes, 1 externe')
    const domains = screen.getByRole('region', { name: 'Par domaine' })
    expect(within(domains).getByRole('row', { name: /Sûreté-Sécurité/ })).toHaveTextContent('Sûreté-Sécurité267')
    expect(within(domains).getByText(/compte dans chacun/)).toBeInTheDocument()
    const pending = screen.getByRole('region', { name: 'Demandes à planifier' })
    expect(within(pending).getByRole('link', { name: 'Rampe' })).toHaveAttribute('href', '/demandes/r-1')
    expect(pending).toHaveTextContent('Service des opérations (interne) — reçue le 20/11/2026 — 12 participants prévus')
    const upcoming = screen.getByRole('region', { name: /Sessions en cours et à venir/ })
    expect(within(upcoming).getByRole('link', { name: 'Accueil des passagers — Groupe B' })).toHaveAttribute('href', '/sessions/s-1')
    expect(upcoming).toHaveTextContent('Du 01/12/2026 au 05/12/2026 (en cours) — Accueil — 1 inscrit')
    expect(screen.getByRole('link', { name: 'Voir le calendrier des sessions' })).toHaveAttribute('href', '/sessions')
  })

  it('exporte le bilan de la période affichée (US-030)', async () => {
    page(['direction'], '/vue-ensemble', {
      '/overview?from=2026-10-01&to=2026-12-31': () => json(overview({ period_from: '2026-10-01' })),
    })
    const group = await screen.findByRole('group', { name: 'Exporter le bilan de la période' })
    expect(within(group).getByRole('link', { name: 'PDF' })).toHaveAttribute('href', '/api/v1/overview/export?format=pdf&from=2026-12-01&to=2026-12-31')
    await userEvent.click(screen.getByRole('button', { name: 'Trimestre' }))
    await vi.waitFor(() =>
      expect(within(screen.getByRole('group', { name: 'Exporter le bilan de la période' })).getByRole('link', { name: 'Excel' }))
        .toHaveAttribute('href', '/api/v1/overview/export?format=xlsx&from=2026-10-01&to=2026-12-31'),
    )
  })

  it('n’offre pas l’export quand le serveur refuse la période', async () => {
    page(['direction'], '/vue-ensemble', { '/overview?from=2026-12-01&to=2026-12-31': () => json({ detail: 'Refusée.' }, 400) })
    await screen.findByRole('alert')
    expect(screen.queryByRole('group', { name: 'Exporter le bilan de la période' })).not.toBeInTheDocument()
  })

  it("passe au trimestre, puis au trimestre précédent, et l'écrit dans l'adresse", async () => {
    const fetchMock = page(['coordinator'], '/vue-ensemble', {
      '/overview?from=2026-10-01&to=2026-12-31': () => json(overview({ period_from: '2026-10-01' })),
      '/overview?from=2026-07-01&to=2026-09-30': () => json(overview({ period_from: '2026-07-01', period_to: '2026-09-30', by_domain: [] })),
    })
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    await user.click(await screen.findByRole('button', { name: 'Trimestre' }))
    expect(await screen.findByRole('heading', { name: '4e trimestre 2026' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Trimestre' })).toHaveAttribute('aria-pressed', 'true')
    await user.click(screen.getByRole('button', { name: '‹ Trimestre précédent' }))
    expect(await screen.findByRole('heading', { name: '3e trimestre 2026' })).toBeInTheDocument()
    expect(await screen.findByText('Aucune session tenue sur cette période.')).toBeInTheDocument()
    const urls = (fetchMock.mock.calls as unknown as [string][]).map(([url]) => url)
    expect(urls.some((u) => u.endsWith('/overview?from=2026-07-01&to=2026-09-30'))).toBe(true)
  })

  it("lit une période libre dans l'adresse", async () => {
    page(['it_admin'], '/vue-ensemble?du=2026-11-15&au=2026-12-15', {
      '/overview?from=2026-11-15&to=2026-12-15': () => json(overview({ period_from: '2026-11-15', period_to: '2026-12-15' })),
    })
    expect(await screen.findByRole('heading', { name: 'du 15/11/2026 au 15/12/2026' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /précédent/ })).not.toBeInTheDocument()
    expect(screen.getByLabelText('Du')).toHaveValue('2026-11-15')
  })

  it('refuse à l’écran une période dont le début est après la fin', async () => {
    page(['service_head'])
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    const from = await screen.findByLabelText('Du')
    await user.clear(from)
    await user.type(from, '2027-01-10')
    await user.click(screen.getByRole('button', { name: 'Afficher' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Le début de la période doit précéder sa fin.')
  })

  it('affiche le message du serveur quand il refuse la période', async () => {
    page(['direction'], '/vue-ensemble?du=2026-05-01&au=2026-04-01', {
      '/overview?from=2026-05-01&to=2026-04-01': () => json({ detail: 'Le début de la période doit précéder sa fin.' }, 400),
    })
    expect(await screen.findByRole('alert')).toHaveTextContent('Le début de la période doit précéder sa fin.')
  })

  it.each([['secretary'], ['trainer']])('refuse le rôle %s', async (role) => {
    const fetchMock = page([role])
    expect(await screen.findByRole('heading', { name: 'Accès refusé' })).toBeInTheDocument()
    const urls = (fetchMock.mock.calls as unknown as [string][]).map(([url]) => url)
    expect(urls.some((u) => u.includes('/overview'))).toBe(false)
  })
})
