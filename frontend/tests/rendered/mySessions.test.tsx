import { screen, within } from '@testing-library/react'
import { MySessionsPage } from '../../src/pages/trainer-space'
import { json, me, renderApp } from './renderApp'

function session(overrides: Record<string, unknown> = {}) {
  return {
    id: 's-1', training_id: 't-1', training_title: 'Conduite sur la rampe', request_id: null, request_service: null,
    label: 'Groupe A', starts_on: '2026-12-02', ends_on: '2026-12-05', status: 'planned', failure_reason: null,
    planned_by_name: 'Rose Pierre (E05-55)', created_at: '2026-11-24T15:00:00Z', ...overrides,
  }
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('MySessionsPage (US-020)', () => {
  it('montre ses sessions, ses horaires et les seuls noms des inscrits', async () => {
    renderApp(<MySessionsPage />, {
      at: '/mes-sessions', path: '/mes-sessions',
      responses: {
        '/auth/me': () => json(me(['trainer'])),
        '/me/sessions': () => json([
          {
            session: session(),
            blocks: [{ day: '2026-12-02', starts_at: '08:00:00', ends_at: '12:00:00', module_title: 'Vitesses' }],
            participants: [{ first_name: 'Marc', last_name: 'Alexis' }, { first_name: 'Anne', last_name: 'Bien-Aimé' }],
          },
          { session: session({ id: 's-2', label: null, status: 'finished', starts_on: '2026-11-10', ends_on: '2026-11-12' }), blocks: [], participants: [] },
        ]),
      },
    })
    const titles = await screen.findAllByRole('heading', { level: 2 })
    expect(titles.map((h) => h.textContent)).toEqual(['Conduite sur la rampe— Groupe A', 'Conduite sur la rampe'])
    expect(screen.getByRole('list', { name: 'Mes horaires, Conduite sur la rampe — Groupe A' })).toHaveTextContent(
      'mercredi 2 décembre 2026, 8 h 00 – 12 h 00 · Vitesses',
    )
    expect(screen.getByRole('heading', { name: '2 inscrits' })).toBeInTheDocument()
    const names = screen.getByRole('list', { name: 'Inscrits, Conduite sur la rampe — Groupe A' })
    expect(within(names).getAllByRole('listitem').map((li) => li.textContent)).toEqual(['Alexis Marc', 'Bien-Aimé Anne'])
    expect(screen.getByText('Terminée')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: "Aucun inscrit pour l'instant" })).toBeInTheDocument()
  })

  it('le dit quand il n’a aucune session', async () => {
    renderApp(<MySessionsPage />, {
      at: '/mes-sessions', path: '/mes-sessions',
      responses: { '/auth/me': () => json(me(['trainer'])), '/me/sessions': () => json([]) },
    })
    expect(await screen.findByText(/Aucune session à venir ni terminée depuis 30 jours/)).toBeInTheDocument()
  })

  it('refuse les autres rôles', async () => {
    renderApp(<MySessionsPage />, { at: '/mes-sessions', path: '/mes-sessions', responses: { '/auth/me': () => json(me(['coordinator'])) } })
    expect(await screen.findByText("Vous n'avez pas accès à cette page.")).toBeInTheDocument()
  })
})
