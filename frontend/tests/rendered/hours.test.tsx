import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { SessionPage } from '../../src/pages/session'
import { json, me, renderApp } from './renderApp'

function session(overrides: Record<string, unknown> = {}) {
  return {
    id: 's-1', training_id: 't-1', training_title: 'Conduite sur la rampe', request_id: null, request_service: null, label: null,
    starts_on: '2026-12-01', ends_on: '2026-12-08', status: 'planned', failure_reason: null, planned_by_name: 'Rose Pierre (E05-55)',
    created_at: '2026-11-30T15:00:00Z', ...overrides,
  }
}

const BLOCKS = [
  { id: 'sl-2', session_id: 's-1', day: '2026-12-02', starts_at: '13:00:00', ends_at: '15:00:00', module_id: null, module_title: null, trainer_name: null },
  { id: 'sl-1', session_id: 's-1', day: '2026-12-02', starts_at: '08:00:00', ends_at: '12:00:00', module_id: 'm-1', module_title: 'Vitesses', trainer_name: 'Paul Michel (C03-15)' },
]
const MODULES = [{ id: 'm-1', training_id: 't-1', title: 'Vitesses', description: null, trainer: null, created_at: '' }]

afterEach(() => {
  vi.unstubAllGlobals()
})

function page(roles: string[], overrides: Record<string, unknown> = {}, extra: Record<string, (init?: RequestInit) => Response> = {}) {
  return renderApp(<SessionPage />, {
    at: '/sessions/s-1', path: '/sessions/:id',
    responses: {
      '/auth/me': () => json(me(roles)),
      '/training-sessions/s-1': () => json(session(overrides)),
      '/training-sessions/s-1/schedule-blocks': () => json(BLOCKS),
      '/trainings/t-1/modules': () => json(MODULES),
      '/history/training_sessions/s-1': () => json([]),
      ...extra,
    },
  })
}

function calls(fetchMock: ReturnType<typeof renderApp>) {
  return fetchMock.mock.calls as unknown as [string, RequestInit | undefined][]
}

const VITESSES = 'Vitesses, Paul Michel (C03-15), mercredi 2 décembre 2026 de 8 h 00 à 12 h 00'

function sent(fetchMock: ReturnType<typeof renderApp>, method: string, suffix: string) {
  const call = calls(fetchMock).find(([url, init]) => url.endsWith(suffix) && init?.method === method)
  return call && call[1]?.body ? JSON.parse(String(call[1].body)) : call
}

const SAVED = { blocks: [], warnings: [] }

describe('La grille des horaires sur la fiche d’une session (US-035)', () => {
  it('montre la semaine de la session, ses horaires et leur formateur, sans geste pour la secrétaire', async () => {
    page(['secretary'])
    expect(await screen.findByRole('heading', { name: 'Semaine du 30 novembre au 6 décembre 2026' })).toBeInTheDocument()
    expect(screen.getByLabelText(VITESSES)).toHaveTextContent('Vitesses')
    expect(screen.getByLabelText(VITESSES)).toHaveTextContent('Paul Michel (C03-15)')
    expect(screen.getByLabelText('Sans module, mercredi 2 décembre 2026 de 13 h 00 à 15 h 00')).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Modules à glisser' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /placer un horaire/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /^Retirer/ })).not.toBeInTheDocument()
    expect(screen.queryByText('Sam. 05/12')).not.toBeInTheDocument()
  })

  it('passe d’une semaine à l’autre et replie le week-end', async () => {
    page(['secretary'])
    const next = await screen.findByRole('button', { name: 'Semaine suivante' })
    expect(screen.getByRole('button', { name: 'Semaine précédente' })).toBeDisabled()
    expect(screen.queryByText('sam. 5/12')).not.toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Afficher le week-end' }))
    expect(screen.getByText('sam. 5/12')).toBeInTheDocument()
    await userEvent.click(next)
    expect(screen.getByRole('heading', { name: 'Semaine du 7 au 13 décembre 2026' })).toBeInTheDocument()
    expect(next).toBeDisabled()
  })

  it('montre d’office un week-end qui a un horaire', async () => {
    page(['secretary'], {}, {
      '/training-sessions/s-1/schedule-blocks': () => json([{ ...BLOCKS[0], id: 'sat', day: '2026-12-05' }]),
    })
    expect(await screen.findByText('sam. 5/12')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Afficher le week-end' })).not.toBeInTheDocument()
  })

  it('laisse le chef de service placer un module en cliquant une case, et montre les chevauchements', async () => {
    const fetchMock = page(['service_head'], {}, {
      '/training-sessions/s-1/schedule-blocks': (init) =>
        init?.method === 'POST'
          ? json({
            blocks: [],
            warnings: [{ session_id: 's-9', training_title: 'Accueil VIP', session_label: 'Groupe B', day: '2026-12-03', starts_at: '08:30:00', ends_at: '09:00:00', same_session: false }],
          })
          : json(BLOCKS),
    })
    expect(await screen.findByRole('list', { name: 'Modules à glisser' })).toHaveTextContent('Sans module')
    await userEvent.click(screen.getByRole('button', { name: 'jeudi 3 décembre 2026, 8 h 30 : placer un horaire' }))
    await userEvent.click(await screen.findByRole('radio', { name: /Vitesses/ }))
    await userEvent.click(screen.getByRole('button', { name: 'Placer' }))
    expect(await screen.findByText(/Le même formateur est déjà pris : Accueil VIP \(Groupe B\)/)).toBeInTheDocument()
    expect(sent(fetchMock, 'POST', '/training-sessions/s-1/schedule-blocks')).toEqual({
      day: '2026-12-03', starts_at: '08:30:00', ends_at: '09:00:00', module_id: 'm-1',
    })
  })

  it('n’offre aucune case hors des dates de la session', async () => {
    page(['coordinator'])
    await screen.findByRole('list', { name: 'Modules à glisser' })
    expect(screen.queryByRole('button', { name: 'lundi 30 novembre 2026, 8 h 00 : placer un horaire' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'mardi 1 décembre 2026, 7 h 00 : placer un horaire' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'mardi 1 décembre 2026, 17 h 00 : placer un horaire' })).not.toBeInTheDocument()
  })

  it('déplace un horaire au clavier, d’une demi-heure', async () => {
    const fetchMock = page(['coordinator'], {}, { '/schedule-blocks/sl-1': () => json(SAVED) })
    const block = await screen.findByLabelText(`${VITESSES} : déplacer`)
    block.focus()
    await userEvent.keyboard('[Space]')
    await userEvent.keyboard('[ArrowDown]')
    await userEvent.keyboard('[Space]')
    await vi.waitFor(() => expect(sent(fetchMock, 'PUT', '/schedule-blocks/sl-1')).toEqual({
      day: '2026-12-02', starts_at: '08:30:00', ends_at: '12:30:00', module_id: 'm-1',
    }))
  })

  it('étire un horaire par sa poignée, au clavier', async () => {
    const fetchMock = page(['coordinator'], {}, { '/schedule-blocks/sl-1': () => json(SAVED) })
    const handle = await screen.findByLabelText(`Allonger ou raccourcir l'horaire du mercredi 2 décembre 2026 de 8 h 00 à 12 h 00`)
    handle.focus()
    await userEvent.keyboard('[Space]')
    await userEvent.keyboard('[ArrowDown]')
    await userEvent.keyboard('[ArrowDown]')
    await userEvent.keyboard('[Space]')
    await vi.waitFor(() => expect(sent(fetchMock, 'PUT', '/schedule-blocks/sl-1')).toEqual({
      day: '2026-12-02', starts_at: '08:00:00', ends_at: '13:00:00', module_id: 'm-1',
    }))
  })

  it('retire un horaire après confirmation', async () => {
    const fetchMock = page(['coordinator'], {}, { '/schedule-blocks/sl-2': () => new Response(null, { status: 204 }) })
    await userEvent.click(await screen.findByRole('button', { name: "Retirer l'horaire du mercredi 2 décembre 2026 de 13 h 00 à 15 h 00" }))
    await userEvent.click(screen.getByRole('button', { name: 'Retirer' }))
    await vi.waitFor(() => expect(sent(fetchMock, 'DELETE', '/schedule-blocks/sl-2')).toBeTruthy())
  })

  it('liste à part un ancien horaire hors de la grille, qu’on peut retirer', async () => {
    page(['it_admin'], {}, {
      '/training-sessions/s-1/schedule-blocks': () => json([...BLOCKS, { ...BLOCKS[0], id: 'old', starts_at: '06:45:00', ends_at: '08:15:00' }]),
    })
    const list = await screen.findByRole('list', { name: 'Horaires hors de la grille' })
    expect(list).toHaveTextContent('mercredi 2 décembre 2026, 6 h 45 – 8 h 15 · Sans module')
    expect(within(list).getByRole('button', { name: 'Retirer' })).toBeInTheDocument()
  })

  it('ne propose aucun geste sur une session échouée', async () => {
    page(['it_admin'], { status: 'failed', failure_reason: 'Formateur absent' })
    expect(await screen.findByLabelText(VITESSES)).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Modules à glisser' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /placer un horaire/ })).not.toBeInTheDocument()
  })
})
