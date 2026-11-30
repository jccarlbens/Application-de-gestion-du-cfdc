import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { SessionPage } from '../../src/pages/session'
import { NewSessionPage } from '../../src/pages/session-new'
import { SessionsPage } from '../../src/pages/sessions'
import { json, me, renderApp } from './renderApp'

function session(overrides: Record<string, unknown> = {}) {
  return {
    id: 's-1', training_id: 't-1', training_title: 'Conduite sur la rampe', request_id: 'r-1', request_service: 'Service de sûreté',
    label: 'Groupe A', starts_on: '2026-12-02', ends_on: '2026-12-05', status: 'planned', cancel_reason: null,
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

describe('SessionsPage, le calendrier (US-017)', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-12-03T15:00:00Z'))
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  function page(roles: string[], at = '/sessions', sessions = [session(), session({ id: 's-2', status: 'finished', label: null, starts_on: '2026-12-01', ends_on: '2026-12-01' })]) {
    return renderApp(<SessionsPage />, {
      at, path: '/sessions',
      responses: {
        '/auth/me': () => json(me(roles)),
        '/domains': () => json(DOMAINS),
        [`${DECEMBER}&status=planned&status=finished`]: () => json(sessions),
        [`${DECEMBER}&domain_id=dom-2&status=planned&status=finished`]: () => json([]),
        [`${DECEMBER}&status=cancelled`]: () => json([session({ id: 's-3', status: 'cancelled', training_title: 'Protocole' })]),
        '/training-sessions?from=2026-12-28&to=2027-01-31&status=planned&status=finished': () => json([]),
      },
    })
  }

  it('ouvre le mois courant, sans les annulées, et marque aujourd’hui', async () => {
    const fetchMock = page(['secretary'])
    const grid = await screen.findByRole('table', { name: 'Calendrier de décembre 2026' })
    // Une session de quatre jours paraît chaque jour, et chaque fois mène à sa fiche.
    expect(within(grid).getAllByRole('link', { name: 'Conduite sur la rampe' })).toHaveLength(5)
    expect(within(grid).getAllByRole('link', { name: 'Conduite sur la rampe' })[0]).toHaveAttribute('href', '/sessions/s-2')
    expect(grid.querySelector('[aria-current="date"]')).toHaveTextContent('3')
    expect(screen.queryByRole('link', { name: 'Planifier une session' })).not.toBeInTheDocument()
    const urls = calls(fetchMock).map(([url]) => url)
    expect(urls).toContain(`/api/v1${DECEMBER}&status=planned&status=finished`)
  })

  it('liste les sessions d’un jour cliqué', async () => {
    page(['coordinator'])
    await userEvent.click(await screen.findByRole('button', { name: 'vendredi 4 décembre 2026' }))
    const day = screen.getByRole('region', { name: 'vendredi 4 décembre 2026' })
    expect(within(day).getByText('Groupe A')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Planifier une session' })).toBeInTheDocument()
  })

  it('n’affiche que 3 sessions par jour, puis « +N autres »', async () => {
    const many = ['a', 'b', 'c', 'd', 'e'].map((id) => session({ id, training_title: `Formation ${id}`, starts_on: '2026-12-10', ends_on: '2026-12-10' }))
    page(['secretary'], '/sessions', many)
    await userEvent.click(await screen.findByRole('button', { name: '+2 autres' }))
    expect(screen.getByRole('region', { name: 'jeudi 10 décembre 2026' })).toHaveTextContent('Formation e')
  })

  it('filtre par domaine et par statut', async () => {
    page(['secretary'])
    await screen.findByRole('table')
    await userEvent.selectOptions(screen.getByLabelText('Domaine'), 'Accueil')
    expect(await screen.findAllByText('Aucune session ce mois-ci.')).toHaveLength(1)
    await userEvent.selectOptions(screen.getByLabelText('Domaine'), '')
    await userEvent.selectOptions(screen.getByLabelText('Statut'), 'Annulées')
    expect(await screen.findAllByRole('link', { name: 'Protocole' })).not.toHaveLength(0)
  })

  it('suit le mois de l’adresse et passe au mois suivant', async () => {
    page(['secretary'], '/sessions?mois=2026-12')
    await screen.findByRole('table', { name: 'Calendrier de décembre 2026' })
    await userEvent.click(screen.getByRole('button', { name: 'Mois suivant ›' }))
    expect(await screen.findByRole('table', { name: 'Calendrier de janvier 2027' })).toBeInTheDocument()
  })

  it('refuse le formateur', async () => {
    renderApp(<SessionsPage />, { at: '/sessions', path: '/sessions', responses: { '/auth/me': () => json(me(['trainer'])) } })
    expect(await screen.findByText("Vous n'avez pas accès à cette page.")).toBeInTheDocument()
  })
})

describe('NewSessionPage', () => {
  it('planifie depuis une demande : la formation est celle de la demande', async () => {
    const fetchMock = renderApp(<NewSessionPage />, {
      at: '/sessions/nouvelle?demande=r-1', path: '/sessions/nouvelle',
      responses: {
        '/auth/me': () => json(me(['coordinator'])),
        '/training-requests/r-1': () => json({
          id: 'r-1', requesting_service: 'Service de sûreté', is_external: false, received_on: '2026-11-20', training_id: 't-1',
          training_title: 'Conduite sur la rampe', expected_participants: 40, desired_period: null, comment: null, status: 'approved',
          decided_by_name: null, decided_at: null, decision_reason: null, recorded_by_name: 'X',
        }),
        '/training-sessions': () => json({ detail: 'La date de fin ne peut pas précéder la date de début.' }, 422),
      },
    })
    expect(await screen.findByText('Service de sûreté')).toBeInTheDocument()
    expect(screen.queryByLabelText('Formation')).not.toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('Date de début'), '2026-12-05')
    await userEvent.type(screen.getByLabelText('Date de fin'), '2026-12-02')
    await userEvent.click(screen.getByRole('button', { name: 'Planifier la session' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('précéder')
    const body = JSON.parse(String(calls(fetchMock).find(([url, init]) => url.endsWith('/training-sessions') && init?.method === 'POST')?.[1]?.body))
    expect(body).toEqual({ training_id: null, request_id: 'r-1', label: null, starts_on: '2026-12-05', ends_on: '2026-12-02' })
  })
})

describe('SessionPage', () => {
  function page(roles: string[], overrides: Record<string, unknown> = {}) {
    return renderApp(<SessionPage />, {
      at: '/sessions/s-1', path: '/sessions/:id',
      responses: {
        '/auth/me': () => json(me(roles)),
        '/training-sessions/s-1': () => json(session(overrides)),
        '/history/training_sessions/s-1': () => json([]),
      },
    })
  }

  it('montre la fiche sans bouton à la secrétaire', async () => {
    page(['secretary'])
    expect(await screen.findByText('du 2 au 5 décembre 2026')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'la demande de Service de sûreté' })).toHaveAttribute('href', '/demandes/r-1')
    expect(screen.queryByRole('button', { name: 'Reporter' })).not.toBeInTheDocument()
  })

  it('laisse le coordonnateur reporter et annuler une session planifiée', async () => {
    page(['coordinator'])
    expect(await screen.findByRole('button', { name: 'Reporter' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Annuler la session' })).toBeInTheDocument()
  })

  it('ne laisse pas le coordonnateur reporter une session terminée', async () => {
    page(['coordinator'], { status: 'finished' })
    await screen.findByRole('button', { name: 'Annuler la session' })
    expect(screen.queryByRole('button', { name: 'Reporter' })).not.toBeInTheDocument()
  })

  it("propose à l'administrateur de remettre une session annulée en « planifiée »", async () => {
    page(['it_admin'], { status: 'cancelled', cancel_reason: 'Formateur absent' })
    expect(await screen.findByText('Formateur absent')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Remettre en « planifiée »' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Reporter' })).not.toBeInTheDocument()
  })
})

describe('SessionPage, administrateur', () => {
  it('lui laisse reporter une session terminée', async () => {
    renderApp(<SessionPage />, {
      at: '/sessions/s-1', path: '/sessions/:id',
      responses: {
        '/auth/me': () => json(me(['it_admin'])),
        '/training-sessions/s-1': () => json(session({ status: 'finished' })),
        '/history/training_sessions/s-1': () => json([]),
      },
    })
    expect(await screen.findByRole('button', { name: 'Reporter' })).toBeInTheDocument()
  })
})
