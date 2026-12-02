import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MyCorrectionsPage } from '../../src/pages/corrections'
import { TrainingPage } from '../../src/pages/training'
import { json, me, renderApp } from './renderApp'

afterEach(() => {
  vi.unstubAllGlobals()
})

function calls(fetchMock: ReturnType<typeof renderApp>) {
  return fetchMock.mock.calls as unknown as [string, RequestInit | undefined][]
}

function request(overrides: Record<string, unknown> = {}) {
  return {
    id: 'c-1', target_type: 'module', target_id: 'm-1', target_label: 'Module « Vitesses » de la formation « Rampe »',
    subject_type: 'trainings', subject_id: 't-1', kind: 'modification', text: 'Le titre est « Vitesse ».', status: 'pending',
    requested_by_name: 'Lucie Paul (S01-01)', requested_at: '2026-12-02T15:00:00Z', decided_by_name: null, decided_at: null,
    decision_reason: null, ...overrides,
  }
}

const TRAINING = {
  id: 't-1', title: 'Rampe', description: null, subdomain_id: 'sd', subdomain_name: 'Conduite sur la rampe', domain_id: 'd',
  domain_name: 'Sûreté-Sécurité', created_at: '2026-11-20T10:00:00Z',
}

describe('Demander une correction (US-021)', () => {
  function trainingPage(roles: string[], mine: unknown[] = []) {
    return renderApp(<TrainingPage />, {
      at: '/formations/t-1', path: '/formations/:id',
      responses: {
        '/auth/me': () => json(me(roles)),
        '/trainings/t-1': () => json(TRAINING),
        '/trainings/t-1/modules': () => json([{ id: 'm-1', training_id: 't-1', title: 'Vitesses', description: null, trainer: null, created_at: '2026-11-20T10:00:00Z' }]),
        '/trainings/t-1/sessions': () => json([]),
        '/trainings/t-1/documents': () => json([]),
        '/history/trainings/t-1': () => json([]),
        '/trainers': () => json([]),
        '/me/correction-requests': () => json(mine),
        '/correction-requests': () => json(request(), 201),
      },
    })
  }

  it('vise la formation ou un module, et envoie la demande', async () => {
    const fetchMock = trainingPage(['secretary'])
    await userEvent.click(await screen.findByRole('button', { name: 'Demander une correction' }))
    const form = screen.getByRole('form', { name: 'Demander une correction' })
    const concerne = within(form).getByLabelText('Concerne')
    expect(within(concerne).getAllByRole('option').map((o) => o.textContent)).toEqual(['La formation « Rampe »', 'Le module « Vitesses »'])
    await userEvent.selectOptions(concerne, 'Le module « Vitesses »')
    await userEvent.click(within(form).getByLabelText('Suppression'))
    await userEvent.type(within(form).getByLabelText(/Ce qui est faux/), 'Module en double.')
    await userEvent.click(within(form).getByRole('button', { name: 'Envoyer la demande' }))
    expect(await screen.findByText(/Demande envoyée à l'administrateur informatique/)).toBeInTheDocument()
    const post = calls(fetchMock).find(([url, init]) => url.endsWith('/correction-requests') && init?.method === 'POST')
    expect(JSON.parse(String(post?.[1]?.body))).toEqual({ target_type: 'module', target_id: 'm-1', kind: 'deletion', text: 'Module en double.' })
  })

  it('rappelle une demande en attente sur la fiche', async () => {
    trainingPage(['secretary'], [request()])
    expect(await screen.findByText('Vous avez une demande de correction en attente sur cette fiche.')).toBeInTheDocument()
  })

  it("n'offre pas le bouton à la direction ni à l'administrateur", async () => {
    trainingPage(['direction'])
    await screen.findByRole('heading', { name: 'Rampe' })
    expect(screen.queryByRole('button', { name: 'Demander une correction' })).not.toBeInTheDocument()
  })
})

describe('MyCorrectionsPage (US-021)', () => {
  it('liste ses demandes et annule celle en attente', async () => {
    const fetchMock = renderApp(<MyCorrectionsPage />, {
      at: '/mes-demandes-de-correction', path: '/mes-demandes-de-correction',
      responses: {
        '/auth/me': () => json(me(['secretary'])),
        '/me/correction-requests': () => json([request(), request({ id: 'c-2', status: 'refused', decision_reason: 'Le titre est juste.' })]),
        '/correction-requests/c-1/cancel': () => json(request({ status: 'cancelled' })),
      },
    })
    const list = await screen.findByRole('list', { name: 'Mes demandes de correction' })
    expect(within(list).getAllByRole('link', { name: 'Module « Vitesses » de la formation « Rampe »' })[0]).toHaveAttribute('href', '/formations/t-1')
    expect(within(list).getByText('Motif du refus : Le titre est juste.')).toBeInTheDocument()
    expect(within(list).getAllByRole('button', { name: 'Annuler ma demande' })).toHaveLength(1)
    await userEvent.click(within(list).getByRole('button', { name: 'Annuler ma demande' }))
    await vi.waitFor(() => expect(calls(fetchMock).some(([url, init]) => url.endsWith('/correction-requests/c-1/cancel') && init?.method === 'POST')).toBe(true))
  })

  it('ne donne pas de lien au formateur, qui n’ouvre pas les fiches', async () => {
    renderApp(<MyCorrectionsPage />, {
      at: '/mes-demandes-de-correction', path: '/mes-demandes-de-correction',
      responses: { '/auth/me': () => json(me(['trainer'])), '/me/correction-requests': () => json([request()]) },
    })
    expect(await screen.findByText('Module « Vitesses » de la formation « Rampe »')).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /Vitesses/ })).not.toBeInTheDocument()
  })

  it("refuse l'administrateur et la direction", async () => {
    renderApp(<MyCorrectionsPage />, { at: '/x', path: '/x', responses: { '/auth/me': () => json(me(['direction'])) } })
    expect(await screen.findByText("Vous n'avez pas accès à cette page.")).toBeInTheDocument()
  })
})
