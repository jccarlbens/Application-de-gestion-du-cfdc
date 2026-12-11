import { screen, within } from '@testing-library/react'
import { ParticipantPage } from '../../src/pages/participants'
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

function participant(overrides: Record<string, unknown> = {}) {
  return {
    id: 'p-1', last_name: 'Joseph', first_name: 'Marie', job_title: 'Agente', organization: 'Sûreté', is_external: false,
    nif: null, cin: null, phone: null, created_by_name: 'Lucie Paul (B01-11)', created_at: '2026-11-30T15:00:00Z', sessions: [], ...overrides,
  }
}

afterEach(() => {
  vi.unstubAllGlobals()
})

function links(group: HTMLElement) {
  return within(group).getAllByRole('link').map((a) => [a.textContent, a.getAttribute('href'), a.hasAttribute('download')])
}

describe('Les exports (US-029)', () => {
  it('exporte la liste des sessions avec les filtres affichés', async () => {
    renderApp(<SessionsPage />, {
      at: '/sessions?vue=liste&formation=t-1&du=2026-06-01', path: '/sessions',
      responses: {
        '/auth/me': () => json(me(['secretary'])),
        '/trainings': () => json([]),
        '/domains': () => json([]),
        '/training-sessions?training_id=t-1&from=2026-06-01&status=planned&status=finished': () => json([session()]),
      },
    })
    const group = await screen.findByRole('group', { name: 'Exporter la liste des sessions' })
    const query = 'training_id=t-1&from=2026-06-01&status=planned&status=finished'
    expect(links(group)).toEqual([
      ['Excel', `/api/v1/training-sessions/export?format=xlsx&${query}`, true],
      ['PDF', `/api/v1/training-sessions/export?format=pdf&${query}`, true],
    ])
  })

  function sessionPage(overrides: Record<string, unknown> = {}) {
    return renderApp(<SessionPage />, {
      at: '/sessions/s-1', path: '/sessions/:id',
      responses: {
        '/auth/me': () => json(me(['it_admin'])),
        '/training-sessions/s-1': () => json(session(overrides)),
        '/training-sessions/s-1/schedule-blocks': () => json([]),
        '/training-sessions/s-1/enrollments': () => json([]),
        '/history/training_sessions/s-1': () => json([]),
        '/trainings/t-1/modules': () => json([]),
      },
    })
  }

  it('exporte les participants d’une session', async () => {
    sessionPage()
    const group = await screen.findByRole('group', { name: 'Exporter les participants' })
    expect(links(group)).toEqual([
      ['Excel', '/api/v1/training-sessions/s-1/enrollments/export?format=xlsx', true],
      ['PDF', '/api/v1/training-sessions/s-1/enrollments/export?format=pdf', true],
    ])
  })

  it('n’exporte pas les participants d’une session supprimée', async () => {
    sessionPage({ deleted_at: '2026-12-01T10:00:00Z' })
    await screen.findByText('du 2 au 5 décembre 2026')
    expect(screen.queryByRole('group', { name: 'Exporter les participants' })).not.toBeInTheDocument()
  })

  function participantPage(data = participant()) {
    return renderApp(<ParticipantPage />, {
      at: '/participants/p-1', path: '/participants/:id',
      responses: {
        '/auth/me': () => json(me(['coordinator'])),
        '/participants/p-1': () => json(data),
        '/history/participants/p-1': () => json([]),
      },
    })
  }

  it('exporte l’historique de formation d’un participant', async () => {
    participantPage()
    const group = await screen.findByRole('group', { name: "Exporter l'historique de formation" })
    expect(links(group)).toEqual([
      ['Excel', '/api/v1/participants/p-1/export?format=xlsx', true],
      ['PDF', '/api/v1/participants/p-1/export?format=pdf', true],
    ])
  })

  it('n’exporte pas la fiche supprimée d’un participant', async () => {
    participantPage(participant({ deleted_at: '2026-12-01T10:00:00Z' }))
    await screen.findByRole('heading', { name: 'Joseph Marie' })
    expect(screen.queryByRole('group', { name: /^Exporter/ })).not.toBeInTheDocument()
  })
})
