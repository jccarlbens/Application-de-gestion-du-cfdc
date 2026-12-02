import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { CorrectionsPage, DeletedRecordsPage, MyCorrectionsPage } from '../../src/pages/corrections'
import { HomePage } from '../../src/pages/home'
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
    decision_reason: null, decision_note: null, ...overrides,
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

describe('CorrectionsPage (US-022)', () => {
  function page(roles: string[], extra: Record<string, (init?: RequestInit) => Response> = {}) {
    return renderApp(<CorrectionsPage />, {
      at: '/corrections', path: '/corrections',
      responses: {
        '/auth/me': () => json(me(roles)),
        '/correction-requests?status=pending': () => json([request(), request({ id: 'c-3', kind: 'deletion', target_label: 'Formation « Rampe »' })]),
        '/correction-requests': () => json([request({ status: 'corrected', decision_note: 'Titre corrigé.', decided_by_name: 'Alain Admin (A09-09)', decided_at: '2026-12-02T16:00:00Z' })]),
        ...extra,
      },
    })
  }

  it("valide une demande avec un mot, l'administrateur seul", async () => {
    const fetchMock = page(['it_admin'], { '/correction-requests/c-1/decision': () => json(request({ status: 'corrected' })) })
    const list = await screen.findByRole('list', { name: 'Demandes de correction' })
    expect(within(list).getAllByRole('button', { name: 'Décider' })).toHaveLength(2)
    await userEvent.click(within(list).getAllByRole('button', { name: 'Décider' })[0])
    const form = screen.getByRole('form', { name: /Décider : Module « Vitesses »/ })
    await userEvent.type(within(form).getByLabelText(/Un mot pour le demandeur/), 'Titre corrigé.')
    await userEvent.click(within(form).getByRole('button', { name: 'Enregistrer la décision' }))
    await vi.waitFor(() => {
      const post = calls(fetchMock).find(([url]) => url.endsWith('/correction-requests/c-1/decision'))
      expect(JSON.parse(String(post?.[1]?.body))).toEqual({ status: 'corrected', reason: null, note: 'Titre corrigé.' })
    })
  })

  it('supprime la fiche et valide la demande d’un coup (US-023)', async () => {
    const fetchMock = page(['it_admin'], { '/correction-requests/c-3/delete-and-validate': () => json(request({ id: 'c-3', status: 'corrected' })) })
    const list = await screen.findByRole('list', { name: 'Demandes de correction' })
    await userEvent.click(within(list).getAllByRole('button', { name: 'Décider' })[1])
    const form = screen.getByRole('form', { name: /Décider : Formation « Rampe »/ })
    expect(within(form).getByLabelText('Supprimer la fiche et valider')).toBeChecked()
    expect(within(form).getByLabelText('Motif de la suppression')).toHaveValue('Le titre est « Vitesse ».')
    await userEvent.click(within(form).getByRole('button', { name: 'Enregistrer la décision' }))
    await vi.waitFor(() => {
      const post = calls(fetchMock).find(([url]) => url.endsWith('/correction-requests/c-3/delete-and-validate'))
      expect(JSON.parse(String(post?.[1]?.body))).toEqual({ reason: 'Le titre est « Vitesse ».', note: null })
    })
  })

  it('laisse le coordonnateur lire, sans décider ; filtre « Toutes »', async () => {
    page(['coordinator'])
    await screen.findByRole('list', { name: 'Demandes de correction' })
    expect(screen.queryByRole('button', { name: 'Décider' })).not.toBeInTheDocument()
    await userEvent.selectOptions(screen.getByLabelText('Statut'), 'Toutes')
    expect(await screen.findByText(/Décidée par Alain Admin \(A09-09\), le 02\/12\/2026 — Titre corrigé\./)).toBeInTheDocument()
  })

  it('refuse la secrétaire', async () => {
    page(['secretary'])
    expect(await screen.findByText("Vous n'avez pas accès à cette page.")).toBeInTheDocument()
  })
})

describe("Le compteur de l'accueil (US-022)", () => {
  it("montre à l'administrateur les demandes en attente", async () => {
    renderApp(<HomePage />, {
      responses: {
        '/auth/me': () => json(me(['it_admin'])),
        '/health': () => json({ status: 'ok', database: 'reachable' }),
        '/correction-requests/pending-count': () => json({ pending: 3 }),
      },
    })
    expect(await screen.findByRole('link', { name: '3 demandes de correction en attente' })).toHaveAttribute('href', '/corrections')
  })

  it("ne montre rien quand il n'y en a aucune", async () => {
    renderApp(<HomePage />, {
      responses: {
        '/auth/me': () => json(me(['it_admin'])),
        '/health': () => json({ status: 'ok', database: 'reachable' }),
        '/correction-requests/pending-count': () => json({ pending: 0 }),
      },
    })
    await screen.findByText('Le serveur et la base de données répondent.')
    expect(screen.queryByText(/en attente/)).not.toBeInTheDocument()
  })
})

describe('Fiches supprimées (US-023)', () => {
  it('les liste et en restaure une, avec un motif', async () => {
    const fetchMock = renderApp(<DeletedRecordsPage />, {
      at: '/fiches-supprimees', path: '/fiches-supprimees',
      responses: {
        '/auth/me': () => json(me(['it_admin'])),
        '/deleted-records': () => json([{
          target_type: 'participant', target_id: 'p-1', label: 'Participant Doublon Jean', subject_type: 'participants', subject_id: 'p-1',
          deleted_at: '2026-12-02T16:00:00Z', deleted_by_name: 'Alain Admin (A09-09)', deletion_reason: 'Inscrit deux fois.',
        }]),
        '/deleted-records/participant/p-1/restore': () => new Response(null, { status: 204 }),
      },
    })
    const list = await screen.findByRole('list', { name: 'Fiches supprimées' })
    expect(within(list).getByRole('link', { name: 'Participant Doublon Jean' })).toHaveAttribute('href', '/participants/p-1')
    expect(within(list).getByText('Supprimée par Alain Admin (A09-09), le 02/12/2026 : Inscrit deux fois.')).toBeInTheDocument()
    await userEvent.click(within(list).getByRole('button', { name: 'Restaurer' }))
    const form = screen.getByRole('form', { name: 'Restaurer' })
    await userEvent.type(within(form).getByLabelText('Motif'), 'Supprimé par erreur.')
    await userEvent.click(within(form).getByRole('button', { name: 'Restaurer' }))
    await vi.waitFor(() => {
      const post = calls(fetchMock).find(([url]) => url.endsWith('/deleted-records/participant/p-1/restore'))
      expect(JSON.parse(String(post?.[1]?.body))).toEqual({ reason: 'Supprimé par erreur.' })
    })
  })

  it("montre le bandeau d'une formation supprimée à l'administrateur", async () => {
    renderApp(<TrainingPage />, {
      at: '/formations/t-1', path: '/formations/:id',
      responses: {
        '/auth/me': () => json(me(['it_admin'])),
        '/trainings/t-1': () => json({ ...TRAINING, deleted_at: '2026-12-02T16:00:00Z', deletion_reason: 'Formation en double.' }),
        '/trainings/t-1/modules': () => json([]),
        '/trainings/t-1/sessions': () => json([]),
        '/trainings/t-1/documents': () => json([]),
        '/history/trainings/t-1': () => json([]),
        '/trainers': () => json([]),
      },
    })
    expect(await screen.findByText('Fiche supprimée le 02/12/2026 : Formation en double.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Restaurer' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Supprimer la fiche' })).not.toBeInTheDocument()
  })
})
