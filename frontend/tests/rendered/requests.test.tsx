import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { RequestPage } from '../../src/pages/request'
import { NewRequestPage } from '../../src/pages/request-new'
import { RequestsPage } from '../../src/pages/requests'
import { json, me, renderApp } from './renderApp'

function request(overrides: Record<string, unknown> = {}) {
  return {
    id: 'r-1', requesting_service: 'Service de sûreté', is_external: false, received_on: '2026-11-20',
    training_id: 't-1', training_title: 'Conduite sur la rampe', expected_participants: 12, comment: null,
    session_id: 's-1', starts_on: '2026-12-02', ends_on: '2026-12-05', state: 'planned',
    recorded_by_name: 'Sonia Saintil (S02-02)', created_at: '2026-11-24T15:00:00Z', ...overrides,
  }
}

const TRAININGS = [
  { id: 't-1', title: 'Conduite sur la rampe', description: null, subdomain_id: 's', subdomain_name: 'Conduite sur la rampe', domain_id: 'd', domain_name: 'Sûreté-Sécurité', created_at: '' },
]

afterEach(() => {
  vi.unstubAllGlobals()
})

function calls(fetchMock: ReturnType<typeof renderApp>) {
  return fetchMock.mock.calls as unknown as [string, RequestInit | undefined][]
}

describe('RequestsPage', () => {
  it('montre les demandes planifiées par défaut ; les états sont ceux de la session (US-039)', async () => {
    const fetchMock = renderApp(<RequestsPage />, {
      at: '/demandes', path: '/demandes',
      responses: { '/auth/me': () => json(me(['direction'])), '/training-requests?state=planned': () => json([request()]) },
    })
    expect(await screen.findByRole('link', { name: '20/11/2026' })).toHaveAttribute('href', '/demandes/r-1')
    expect(screen.getAllByText('Planifiée').length).toBeGreaterThan(0)
    expect([...screen.getByLabelText('État').querySelectorAll('option')].map((o) => o.textContent)).toEqual([
      'Planifiée', 'Terminée', 'Échouée', 'Toutes',
    ])
    expect(screen.queryByRole('link', { name: 'Nouvelle demande' })).not.toBeInTheDocument()
    expect(calls(fetchMock).some(([url]) => url.endsWith('/training-requests?state=planned'))).toBe(true)
  })

  it("garde l'état choisi dans l'adresse et propose « Nouvelle demande » à la secrétaire (US-037)", async () => {
    const fetchMock = renderApp(<RequestsPage />, {
      at: '/demandes?etat=toutes', path: '/demandes',
      responses: { '/auth/me': () => json(me(['secretary'])), '/training-requests': () => json([request({ state: 'failed' })]) },
    })
    expect(await screen.findByRole('link', { name: '20/11/2026' })).toHaveAttribute('href', '/demandes/r-1')
    expect(screen.getByLabelText('État')).toHaveValue('')
    expect(screen.getByRole('heading', { name: 'Demandes et planification' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Nouvelle demande' })).toHaveAttribute('href', '/demandes/nouvelle')
    const tabs = within(screen.getByRole('navigation', { name: 'Onglets' }))
    expect(tabs.getByRole('link', { name: 'Demandes' })).toHaveAttribute('aria-current', 'page')
    expect(calls(fetchMock).some(([url]) => url.endsWith('/training-requests'))).toBe(true)
    await userEvent.selectOptions(screen.getByLabelText('État'), 'Échouée')
    await waitFor(() => expect(calls(fetchMock).some(([url]) => url.endsWith('/training-requests?state=failed'))).toBe(true))
  })

  it('ouvre la demande quand on clique sa ligne (US-037)', async () => {
    renderApp(<RequestsPage />, {
      at: '/demandes', path: '/demandes',
      responses: { '/auth/me': () => json(me(['direction'])), '/training-requests?state=planned': () => json([request()]) },
    })
    const link = await screen.findByRole('link', { name: '20/11/2026' })
    await userEvent.click(link.closest('tr')!.querySelector('td:last-child')!)
    expect(await screen.findByText('Autre page')).toBeInTheDocument()
  })

  it('refuse le formateur', async () => {
    renderApp(<RequestsPage />, { at: '/demandes', path: '/demandes', responses: { '/auth/me': () => json(me(['trainer'])) } })
    expect(await screen.findByText("Vous n'avez pas accès à cette page.")).toBeInTheDocument()
  })
})

describe('NewRequestPage', () => {
  it('envoie la demande et propose « Nouvelle formation »', async () => {
    const fetchMock = renderApp(<NewRequestPage />, {
      at: '/demandes/nouvelle', path: '/demandes/nouvelle',
      responses: {
        '/auth/me': () => json(me(['secretary'])),
        '/trainings': () => json(TRAININGS),
        '/training-requests': () => json({ detail: 'Le nombre de participants prévu doit aller de 1 à 500.' }, 422),
      },
    })
    expect(await screen.findByRole('link', { name: 'Nouvelle formation' })).toHaveAttribute('href', '/formations/nouvelle')
    await userEvent.type(screen.getByLabelText('Service demandeur'), 'Service de sûreté')
    await userEvent.click(screen.getByLabelText('Entreprise externe'))
    await screen.findByRole('option', { name: 'Conduite sur la rampe' })
    await userEvent.selectOptions(screen.getByLabelText('Formation demandée'), 't-1')
    await userEvent.type(screen.getByLabelText('Nombre de participants prévu'), '700')
    // Les dates de la formation sont obligatoires (US-039) : sans elles, rien ne part.
    expect(screen.getByRole('button', { name: 'Enregistrer la demande' })).toBeDisabled()
    await userEvent.type(screen.getByLabelText('Date de début de la formation'), '2026-12-02')
    await userEvent.type(screen.getByLabelText('Date de fin de la formation'), '2026-12-05')
    await userEvent.click(screen.getByRole('button', { name: 'Enregistrer la demande' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('de 1 à 500')
    const body = JSON.parse(String(calls(fetchMock).find(([url, init]) => url.endsWith('/training-requests') && init?.method === 'POST')?.[1]?.body))
    expect(body).toMatchObject({
      requesting_service: 'Service de sûreté', is_external: true, training_id: 't-1', expected_participants: 700,
      starts_on: '2026-12-02', ends_on: '2026-12-05',
    })
    expect(body).not.toHaveProperty('desired_period')
    expect(body.received_on).toMatch(/^\d{4}-\d{2}-\d{2}$/)
  })
})

describe('RequestPage', () => {
  function page(roles: string[], overrides: Record<string, unknown> = {}, extra: Record<string, () => Response> = {}) {
    return renderApp(<RequestPage />, {
      at: '/demandes/r-1', path: '/demandes/:id',
      responses: {
        '/auth/me': () => json(me(roles)),
        '/training-requests/r-1': () => json(request(overrides)),
        '/history/training_requests/r-1': () => json([]),
        '/trainings': () => json(TRAININGS),
        ...extra,
      },
    })
  }

  it("dit, juste après l'enregistrement, ce que la recopie de l'horaire type a laissé de côté (US-036)", async () => {
    renderApp(<RequestPage />, {
      at: {
        pathname: '/demandes/r-1',
        state: {
          created: true,
          scheduleCopy: {
            copied: 3, skippedDays: [4, 5],
            warnings: [{ sessionId: 's-9', trainingTitle: 'Balisage', sessionLabel: null, day: '2026-12-02', startsAt: '08:00:00', endsAt: '12:00:00' }],
          },
        },
      },
      path: '/demandes/:id',
      responses: {
        '/auth/me': () => json(me(['secretary'])),
        '/training-requests/r-1': () => json(request()),
        '/history/training_requests/r-1': () => json([]),
        '/trainings': () => json(TRAININGS),
      },
    })
    expect(await screen.findByText(/recopié dans sa session : 3 horaires/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Voir la session' })).toHaveAttribute('href', '/sessions/s-1')
    expect(screen.getByText('La session est plus courte que l’horaire type : jours 4 et 5 non recopiés.')).toBeInTheDocument()
    expect(screen.getByText(/Balisage — mercredi 2 décembre 2026, 8 h 00 – 12 h 00/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Voir' })).toHaveAttribute('href', '/sessions/s-9')
  })

  it('ne laisse pas le chef de service modifier', async () => {
    page(['service_head'])
    await screen.findByRole('heading', { name: 'Service de sûreté' })
    expect(screen.queryByRole('button', { name: 'Modifier' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Classer sans suite' })).not.toBeInTheDocument()
  })

  it('montre les dates de la formation, qui mènent à sa session, sans « Planifier » ni « Classer sans suite »', async () => {
    page(['coordinator'])
    expect(await screen.findByRole('link', { name: 'du 2 au 5 décembre 2026' })).toHaveAttribute('href', '/sessions/s-1')
    expect(screen.queryByRole('link', { name: 'Planifier une session' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Classer sans suite' })).not.toBeInTheDocument()
    expect(screen.queryByText('Période souhaitée')).not.toBeInTheDocument()
  })

  it('laisse la secrétaire changer les dates ; la formation, portée par la session, ne change plus', async () => {
    const moved = request({ starts_on: '2026-12-09', ends_on: '2026-12-12' })
    const fetchMock = page(['secretary'], {}, { '/training-requests/r-1': () => json(moved) })
    await userEvent.click(await screen.findByRole('button', { name: 'Modifier' }))
    const form = screen.getByRole('form', { name: 'Ajuster la demande' })
    expect(within(form).getByLabelText('Formation demandée')).toBeDisabled()
    expect(within(form).getByText('Cette demande a sa session : sa formation ne change plus.')).toBeInTheDocument()
    const start = within(form).getByLabelText('Date de début de la formation')
    await userEvent.clear(start)
    await userEvent.type(start, '2026-12-09')
    const end = within(form).getByLabelText('Date de fin de la formation')
    await userEvent.clear(end)
    await userEvent.type(end, '2026-12-12')
    await userEvent.click(within(form).getByRole('button', { name: 'Enregistrer les modifications' }))
    const call = calls(fetchMock).find(([url, init]) => url.endsWith('/training-requests/r-1') && init?.method === 'PUT')
    expect(JSON.parse(String(call?.[1]?.body))).toMatchObject({ starts_on: '2026-12-09', ends_on: '2026-12-12', training_id: 't-1' })
    expect(await screen.findByRole('link', { name: 'du 9 au 12 décembre 2026' })).toBeInTheDocument()
  })

  it('montre une demande échouée', async () => {
    page(['coordinator'], { state: 'failed' })
    expect((await screen.findAllByText('Échouée')).length).toBeGreaterThan(0)
  })
})
