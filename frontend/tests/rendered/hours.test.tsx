import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { SessionPage } from '../../src/pages/session'
import { json, me, renderApp } from './renderApp'

function session(overrides: Record<string, unknown> = {}) {
  return {
    id: 's-1', training_id: 't-1', training_title: 'Conduite sur la rampe', request_id: null, request_service: null, label: null,
    starts_on: '2026-12-01', ends_on: '2026-12-08', status: 'planned', cancel_reason: null, planned_by_name: 'Rose Pierre (E05-55)',
    created_at: '2026-11-30T15:00:00Z', ...overrides,
  }
}

const SLOTS = [
  { id: 'sl-2', session_id: 's-1', day: '2026-12-02', starts_at: '13:00:00', ends_at: '15:00:00', module_id: null, module_title: null, trainer_name: null },
  { id: 'sl-1', session_id: 's-1', day: '2026-12-02', starts_at: '08:00:00', ends_at: '12:00:00', module_id: 'm-1', module_title: 'Vitesses', trainer_name: 'Paul Michel (C03-15)' },
]
const MODULES = [{ id: 'm-1', training_id: 't-1', title: 'Vitesses', description: null, trainer: null, created_at: '' }]

afterEach(() => {
  vi.unstubAllGlobals()
})

function page(roles: string[], overrides: Record<string, unknown> = {}, extra: Record<string, () => Response> = {}) {
  return renderApp(<SessionPage />, {
    at: '/sessions/s-1', path: '/sessions/:id',
    responses: {
      '/auth/me': () => json(me(roles)),
      '/training-sessions/s-1': () => json(session(overrides)),
      '/training-sessions/s-1/slots': () => json(SLOTS),
      '/trainings/t-1/modules': () => json(MODULES),
      '/history/training_sessions/s-1': () => json([]),
      ...extra,
    },
  })
}

function calls(fetchMock: ReturnType<typeof renderApp>) {
  return fetchMock.mock.calls as unknown as [string, RequestInit | undefined][]
}

describe('Les horaires sur la fiche d’une session', () => {
  it('regroupe les créneaux par jour, sans bouton pour la secrétaire', async () => {
    page(['secretary'])
    expect(await screen.findByRole('heading', { name: 'mercredi 2 décembre 2026' })).toBeInTheDocument()
    const lines = screen.getAllByText(/h 00 –/).map((n) => n.textContent)
    expect(lines).toEqual(['8 h 00 – 12 h 00', '13 h 00 – 15 h 00'])
    expect(screen.getByText(/Paul Michel \(C03-15\)/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Ajouter un créneau' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Retirer' })).not.toBeInTheDocument()
  })

  it('laisse le chef de service répéter un créneau, et montre les chevauchements', async () => {
    const fetchMock = page(['service_head'], {}, {
      '/training-sessions/s-1/slots': () =>
        json({
          slots: [],
          warnings: [{ session_id: 's-9', training_title: 'Accueil VIP', session_label: 'Groupe B', day: '2026-12-02', starts_at: '10:00:00', ends_at: '11:00:00', same_session: false }],
        }),
    })
    await userEvent.click(await screen.findByRole('button', { name: 'Ajouter un créneau' }))
    await userEvent.click(screen.getByLabelText('Répéter chaque jour'))
    await screen.findByRole('option', { name: 'Vitesses' })
    await userEvent.selectOptions(screen.getByLabelText(/Module/), 'm-1')
    await userEvent.click(screen.getByRole('button', { name: 'Enregistrer' }))
    expect(await screen.findByText(/Le même formateur est déjà pris : Accueil VIP \(Groupe B\)/)).toBeInTheDocument()
    const post = calls(fetchMock).find(([url, init]) => url.endsWith('/training-sessions/s-1/slots') && init?.method === 'POST')
    expect(JSON.parse(String(post?.[1]?.body))).toEqual({
      day: '2026-12-01', until: '2026-12-08', weekdays_only: true, starts_at: '08:00:00', ends_at: '12:00:00', module_id: 'm-1',
    })
  })

  it("donne « Modifier » et « Retirer » à l'administrateur", async () => {
    page(['it_admin'])
    expect(await screen.findAllByRole('button', { name: 'Retirer' })).toHaveLength(2)
    expect(screen.getAllByRole('button', { name: 'Modifier' }).length).toBeGreaterThanOrEqual(2)
  })

  it("n'ajoute rien à une session annulée", async () => {
    page(['it_admin'], { status: 'cancelled', cancel_reason: 'Formateur absent' })
    await screen.findByRole('heading', { name: 'mercredi 2 décembre 2026' })
    expect(screen.queryByRole('button', { name: 'Ajouter un créneau' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Retirer' })).not.toBeInTheDocument()
  })
})
