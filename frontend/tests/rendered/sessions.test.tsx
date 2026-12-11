import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { SessionPage } from '../../src/pages/session'
import { CalendarPage } from '../../src/pages/calendar'
import { json, me, renderApp } from './renderApp'

function session(overrides: Record<string, unknown> = {}) {
  return {
    id: 's-1', training_id: 't-1', training_title: 'Conduite sur la rampe', request_id: 'r-1', request_service: 'Service de sûreté',
    label: 'Groupe A', starts_on: '2026-12-02', ends_on: '2026-12-05', status: 'planned', failure_reason: null,
    planned_by_name: 'Rose Pierre (E05-55)', created_at: '2026-11-24T15:00:00Z', ...overrides,
  }
}

afterEach(() => {
  vi.unstubAllGlobals()
})

function calls(fetchMock: ReturnType<typeof renderApp>) {
  return fetchMock.mock.calls as unknown as [string, RequestInit | undefined][]
}

const DECEMBER = '/training-sessions?from=2026-11-30&to=2027-01-03'
const DOMAINS = [{ id: 'dom-1', name: 'Sûreté-Sécurité', subdomains: [] }, { id: 'dom-2', name: 'Accueil', subdomains: [] }]

describe('CalendarPage, le calendrier (US-017, son menu depuis US-037)', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-12-03T15:00:00Z'))
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  function page(roles: string[], at = '/calendrier', sessions = [session(), session({ id: 's-2', status: 'finished', label: null, starts_on: '2026-12-01', ends_on: '2026-12-01' })]) {
    return renderApp(<CalendarPage />, {
      at, path: '/calendrier',
      responses: {
        '/auth/me': () => json(me(roles)),
        '/domains': () => json(DOMAINS),
        [`${DECEMBER}&status=planned&status=finished`]: () => json(sessions),
        [`${DECEMBER}&domain_id=dom-2&status=planned&status=finished`]: () => json([]),
        [`${DECEMBER}&status=failed`]: () => json([session({ id: 's-3', status: 'failed', training_title: 'Protocole' })]),
        '/training-sessions?from=2026-12-28&to=2027-01-31&status=planned&status=finished': () => json([]),
      },
    })
  }

  it('ouvre le mois courant, sans les échouées, et marque aujourd’hui', async () => {
    const fetchMock = page(['secretary'])
    const grid = await screen.findByRole('table', { name: 'Calendrier de décembre 2026' })
    // Une session de quatre jours paraît chaque jour, et chaque fois mène à sa fiche.
    expect(within(grid).getAllByRole('link', { name: 'Conduite sur la rampe' })).toHaveLength(5)
    expect(within(grid).getAllByRole('link', { name: 'Conduite sur la rampe' })[0]).toHaveAttribute('href', '/sessions/s-2')
    expect(grid.querySelector('[aria-current="date"]')).toHaveTextContent('3')
    const urls = calls(fetchMock).map(([url]) => url)
    expect(urls).toContain(`/api/v1${DECEMBER}&status=planned&status=finished`)
  })

  it('liste les sessions d’un jour cliqué', async () => {
    page(['coordinator'])
    await userEvent.click(await screen.findByRole('button', { name: 'vendredi 4 décembre 2026' }))
    const day = screen.getByRole('region', { name: 'vendredi 4 décembre 2026' })
    expect(within(day).getByText('Groupe A')).toBeInTheDocument()
    // Une session naît de sa demande (US-039) : plus de « Planifier une session ».
    expect(screen.queryByRole('link', { name: 'Planifier une session' })).not.toBeInTheDocument()
  })

  it('n’affiche que 3 sessions par jour, puis « +N autres »', async () => {
    const many = ['a', 'b', 'c', 'd', 'e'].map((id) => session({ id, training_title: `Formation ${id}`, starts_on: '2026-12-10', ends_on: '2026-12-10' }))
    page(['secretary'], '/calendrier', many)
    await userEvent.click(await screen.findByRole('button', { name: '+2 autres' }))
    expect(screen.getByRole('region', { name: 'jeudi 10 décembre 2026' })).toHaveTextContent('Formation e')
  })

  it('filtre par domaine et par statut', async () => {
    page(['secretary'])
    await screen.findByRole('table')
    await userEvent.selectOptions(screen.getByLabelText('Domaine'), 'Accueil')
    expect(await screen.findAllByText('Aucune session ce mois-ci.')).toHaveLength(1)
    await userEvent.selectOptions(screen.getByLabelText('Domaine'), '')
    await userEvent.selectOptions(screen.getByLabelText('Statut'), 'Échouées')
    expect(await screen.findAllByRole('link', { name: 'Protocole' })).not.toHaveLength(0)
  })

  it('suit le mois de l’adresse et passe au mois suivant', async () => {
    page(['secretary'], '/calendrier?mois=2026-12')
    await screen.findByRole('table', { name: 'Calendrier de décembre 2026' })
    await userEvent.click(screen.getByRole('button', { name: 'Mois suivant ›' }))
    expect(await screen.findByRole('table', { name: 'Calendrier de janvier 2027' })).toBeInTheDocument()
  })

  it('refuse le formateur', async () => {
    renderApp(<CalendarPage />, { at: '/calendrier', path: '/calendrier', responses: { '/auth/me': () => json(me(['trainer'])) } })
    expect(await screen.findByText("Vous n'avez pas accès à cette page.")).toBeInTheDocument()
  })
})

describe('SessionPage', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-11-30T15:00:00Z'))
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  function page(roles: string[], overrides: Record<string, unknown> = {}, more: Record<string, () => Response> = {}) {
    return renderApp(<SessionPage />, {
      at: '/sessions/s-1', path: '/sessions/:id',
      responses: {
        '/auth/me': () => json(me(roles)),
        '/training-sessions/s-1': () => json(session(overrides)),
        '/history/training_sessions/s-1': () => json([]),
        ...more,
      },
    })
  }

  it('montre la fiche sans bouton à la secrétaire', async () => {
    page(['secretary'])
    expect(await screen.findByText('du 2 au 5 décembre 2026')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'La demande de Service de sûreté' })).toHaveAttribute('href', '/demandes/r-1')
    expect(screen.queryByRole('button', { name: 'Reporter' })).not.toBeInTheDocument()
  })

  it("laisse le coordonnateur déclarer l'échec ; ses dates se changent par sa demande (US-039)", async () => {
    const fetchMock = page(['coordinator'], {}, {
      '/training-sessions/s-1/fail': () => json(session({ status: 'failed', failure_reason: 'Formateur absent' })),
    })
    await userEvent.click(await screen.findByRole('button', { name: "Déclarer l'échec" }))
    await userEvent.type(screen.getByLabelText("Motif de l'échec"), 'Formateur absent')
    await userEvent.click(within(screen.getByRole('form', { name: "Déclarer l'échec" })).getByRole('button', { name: "Déclarer l'échec" }))
    const sent = calls(fetchMock).find(([url]) => url.endsWith('/training-sessions/s-1/fail'))
    expect(JSON.parse(String(sent?.[1]?.body))).toEqual({ reason: 'Formateur absent' })
    expect(await screen.findByText('Échouée')).toBeInTheDocument()
  })

  it("ne propose plus l'échec dès le premier jour de la session (US-038)", async () => {
    page(['it_admin'], { starts_on: '2026-11-30', ends_on: '2026-12-05' })
    expect(await screen.findByText('du 30 novembre au 5 décembre 2026')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: "Déclarer l'échec" })).not.toBeInTheDocument()
  })

  it('renvoie aux dates de la demande (US-039)', async () => {
    page(['coordinator'])
    expect(await screen.findByRole('button', { name: "Déclarer l'échec" })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Reporter' })).not.toBeInTheDocument()
    expect(screen.getByText('Ses dates se changent en modifiant sa demande de formation.')).toBeInTheDocument()
  })

  it("propose à l'administrateur de remettre une session échouée en « planifiée »", async () => {
    page(['it_admin'], { status: 'failed', failure_reason: 'Formateur absent' })
    expect(await screen.findByText('Formateur absent')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Remettre en « planifiée »' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Reporter' })).not.toBeInTheDocument()
  })
})
