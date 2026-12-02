import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ParticipantPage, ParticipantsPage } from '../../src/pages/participants'
import { json, me, renderApp } from './renderApp'

function row(i: number, overrides: Record<string, unknown> = {}) {
  return {
    id: `p-${i}`, last_name: `Nom${String(i).padStart(3, '0')}`, first_name: 'Anne', job_title: 'Agente', organization: 'Sûreté',
    is_external: false, nif: null, cin: null, phone: null, session_count: i % 3, ...overrides,
  }
}

afterEach(() => {
  vi.unstubAllGlobals()
})

function calls(fetchMock: ReturnType<typeof renderApp>) {
  return fetchMock.mock.calls as unknown as [string, RequestInit | undefined][]
}

describe('ParticipantsPage (US-019)', () => {
  it('liste 50 participants, puis « Afficher plus »', async () => {
    const fetchMock = renderApp(<ParticipantsPage />, {
      at: '/participants', path: '/participants',
      responses: {
        '/auth/me': () => json(me(['direction'])),
        '/participants?offset=0': () => json({ items: Array.from({ length: 50 }, (_, i) => row(i)), has_more: true }),
        '/participants?offset=50': () => json({ items: [row(50)], has_more: false }),
      },
    })
    const list = await screen.findByRole('list', { name: 'Participants' })
    expect(within(list).getAllByRole('link')).toHaveLength(50)
    expect(within(list).getByRole('link', { name: /Nom001 Anne/ })).toHaveAttribute('href', '/participants/p-1')
    expect(within(list).getAllByText('1 session').length).toBeGreaterThan(0)
    await userEvent.click(screen.getByRole('button', { name: 'Afficher plus' }))
    expect(await within(list).findByText('Nom050 Anne')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Afficher plus' })).not.toBeInTheDocument()
    expect(calls(fetchMock).some(([url]) => url.endsWith('/participants?offset=50'))).toBe(true)
  })

  it('cherche par nom ou par numéro', async () => {
    const fetchMock = renderApp(<ParticipantsPage />, {
      at: '/participants', path: '/participants',
      responses: {
        '/auth/me': () => json(me(['secretary'])),
        '/participants?offset=0': () => json({ items: [row(1)], has_more: false }),
        '/participants?offset=0&q=001-234-567-8': () => json({ items: [], has_more: false }),
      },
    })
    await screen.findByRole('list', { name: 'Participants' })
    await userEvent.type(screen.getByLabelText('Rechercher'), '001-234-567-8')
    expect(await screen.findByText('Aucun participant ne correspond.')).toBeInTheDocument()
    expect(calls(fetchMock).some(([url]) => url.endsWith('q=001-234-567-8'))).toBe(true)
  })

  it('refuse le formateur', async () => {
    renderApp(<ParticipantsPage />, { at: '/participants', path: '/participants', responses: { '/auth/me': () => json(me(['trainer'])) } })
    expect(await screen.findByText("Vous n'avez pas accès à cette page.")).toBeInTheDocument()
  })
})

describe('ParticipantPage (US-019)', () => {
  const record = (overrides: Record<string, unknown> = {}) => ({
    ...row(1), created_by_name: 'Lucie Paul (S01-01)', created_at: '2026-11-30T15:00:00Z',
    sessions: [{ id: 's-1', training_title: 'Conduite sur la rampe', label: 'Groupe A', starts_on: '2026-12-02', ends_on: '2026-12-05', status: 'planned' }],
    ...overrides,
  })

  function page(roles: string[], data = record(), extra: Record<string, (init?: RequestInit) => Response> = {}) {
    return renderApp(<ParticipantPage />, {
      at: '/participants/p-1', path: '/participants/:id',
      responses: {
        '/auth/me': () => json(me(roles)),
        '/participants/p-1': () => json(data),
        '/history/participants/p-1': () => json([]),
        ...extra,
      },
    })
  }

  it('montre la fiche et ses sessions, sans numéros, à la secrétaire', async () => {
    page(['secretary'])
    expect(await screen.findByRole('heading', { name: 'Nom001 Anne' })).toBeInTheDocument()
    expect(screen.getByText('Lucie Paul (S01-01), le 30/11/2026')).toBeInTheDocument()
    const sessions = screen.getByRole('list', { name: 'Sessions suivies' })
    expect(within(sessions).getByRole('link')).toHaveAttribute('href', '/sessions/s-1')
    expect(screen.queryByText('NIF')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Corriger la fiche' })).not.toBeInTheDocument()
  })

  it('montre les numéros au coordonnateur', async () => {
    page(['coordinator'], record({ nif: '0012345678', cin: '1234567890', phone: '+50937001234' }))
    expect(await screen.findByText('001-234-567-8')).toBeInTheDocument()
    expect(screen.getByText('+509 37 00 1234')).toBeInTheDocument()
  })

  it("laisse l'administrateur corriger la fiche", async () => {
    const fetchMock = page(['it_admin'], record({ nif: '0012345678', phone: '+50937001234' }), {
      '/participants/p-1': (init) => (init?.method === 'PUT' ? json(row(1)) : json(record({ nif: '0012345678', phone: '+50937001234' }))),
    })
    await userEvent.click(await screen.findByRole('button', { name: 'Corriger la fiche' }))
    const form = screen.getByRole('form', { name: 'Corriger la fiche' })
    expect(within(form).getByLabelText(/^NIF/)).toHaveValue('001-234-567-8')
    expect(within(form).getByLabelText('Pays du téléphone')).toHaveValue('HT')
    await userEvent.clear(within(form).getByLabelText('Fonction'))
    await userEvent.type(within(form).getByLabelText('Fonction'), 'Cheffe')
    await userEvent.click(within(form).getByRole('button', { name: 'Enregistrer la correction' }))
    await vi.waitFor(() => {
      const put = calls(fetchMock).find(([url, init]) => url.endsWith('/participants/p-1') && init?.method === 'PUT')
      expect(JSON.parse(String(put?.[1]?.body))).toMatchObject({ job_title: 'Cheffe', nif: '001-234-567-8', phone_country: 'HT' })
    })
  })
})
