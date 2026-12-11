import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MyModulesPage } from '../../src/pages/trainer-space'
import { json, me, renderApp } from './renderApp'

const MINE = [
  {
    id: 't-2', title: 'Accueil VIP', description: null, domain_name: 'Accueil', subdomain_name: 'Protocole',
    modules: [{ id: 'm-3', title: 'Salutations', description: null, documents: [] }],
  },
  {
    id: 't-1', title: 'Rampe', description: 'Pour la piste', domain_name: 'Sûreté-Sécurité', subdomain_name: 'Conduite sur la rampe',
    modules: [
      {
        id: 'm-1', title: 'Vitesses', description: 'Les limites',
        documents: [
          { id: 'd-1', file_name: 'Vitesses.pdf', size_bytes: 2.4 * 1024 * 1024, uploaded_at: '2026-11-20T10:00:00Z', is_mine: true },
          { id: 'd-2', file_name: 'Ancien.pdf', size_bytes: 1024, uploaded_at: '2026-10-01T10:00:00Z', is_mine: false },
        ],
      },
      { id: 'm-2', title: 'Balisage', description: null, documents: [] },
    ],
  },
]

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('MyModulesPage', () => {
  it('montre les prochains horaires de chaque module (US-017)', async () => {
    renderApp(<MyModulesPage />, {
      at: '/mes-modules', path: '/mes-modules',
      responses: {
        '/auth/me': () => json(me(['trainer'])),
        '/me/modules': () => json(MINE),
        '/me/schedule-blocks': () => json([
          { id: 'sl-1', module_id: 'm-1', training_title: 'Rampe', session_label: 'Groupe A', day: '2026-12-09', starts_at: '08:00:00', ends_at: '12:00:00' },
          { id: 'sl-2', module_id: 'm-1', training_title: 'Rampe', session_label: null, day: '2026-12-10', starts_at: '13:30:00', ends_at: '16:00:00' },
        ]),
      },
    })
    const blocks = await screen.findByRole('list', { name: 'Prochains horaires de « Vitesses »' })
    expect(within(blocks).getAllByRole('listitem').map((li) => li.textContent)).toEqual([
      'mercredi 9 décembre 2026, 8 h 00 – 12 h 00 · Groupe A',
      'jeudi 10 décembre 2026, 13 h 30 – 16 h 00',
    ])
    expect(screen.getAllByText('Aucun horaire dans les 30 prochains jours.')).toHaveLength(2)
  })

  it('montre les formations du formateur, leurs modules et leurs documents', async () => {
    renderApp(<MyModulesPage />, {
      at: '/mes-modules', path: '/mes-modules',
      responses: { '/auth/me': () => json(me(['trainer'])), '/me/modules': () => json(MINE) },
    })
    const titles = await screen.findAllByRole('heading', { level: 2 })
    expect(titles.map((h) => h.textContent)).toEqual(['Accueil VIP', 'Rampe'])
    expect(screen.getByText('Sûreté-Sécurité › Conduite sur la rampe')).toBeInTheDocument()
    expect(screen.getByText('Pour la piste')).toBeInTheDocument()
    const docs = screen.getByRole('list', { name: 'Documents de « Vitesses »' })
    expect(within(docs).getByRole('link', { name: 'Vitesses.pdf' })).toHaveAttribute('href', '/api/v1/documents/d-1/download')
    expect(within(docs).getByText('2,4 Mo · 20/11/2026')).toBeInTheDocument()
    expect(screen.getAllByText('Pas encore de document pour ce module.')).toHaveLength(2)
    expect(screen.queryByText(/Admin/)).not.toBeInTheDocument()
  })

  it('dépose un document dans un module, et remplace seulement les siens (US-034)', async () => {
    const fetchMock = renderApp(<MyModulesPage />, {
      at: '/mes-modules', path: '/mes-modules',
      responses: {
        '/auth/me': () => json(me(['trainer'])),
        '/me/modules': () => json(MINE),
        '/me/schedule-blocks': () => json([]),
        '/modules/m-2/documents': () => json({}, 201),
        '/documents/d-1/replace': () => json({}, 201),
      },
    })
    expect(await screen.findByLabelText('Remplacer « Vitesses.pdf »')).toBeInTheDocument()
    expect(screen.queryByLabelText('Remplacer « Ancien.pdf »')).not.toBeInTheDocument()
    const file = new File(['%PDF-1.4'], 'Balises.pdf', { type: 'application/pdf' })
    await userEvent.upload(screen.getByLabelText('Déposer un document dans « Balisage »'), file)
    await userEvent.upload(screen.getByLabelText('Remplacer « Vitesses.pdf »'), file)
    const calls = fetchMock.mock.calls as unknown as [string, RequestInit | undefined][]
    for (const path of ['/modules/m-2/documents', '/documents/d-1/replace']) {
      const call = calls.find(([url]) => String(url).endsWith(path))
      expect(call?.[1]?.method).toBe('POST')
      const body = call?.[1]?.body
      expect(body instanceof FormData && body.get('file')).toBe(file)
    }
    // La liste se relit après chaque dépôt.
    expect(calls.filter(([url]) => String(url).endsWith('/me/modules')).length).toBeGreaterThan(1)
  })

  it('refuse tout de suite un fichier de plus de 25 Mo', async () => {
    const fetchMock = renderApp(<MyModulesPage />, {
      at: '/mes-modules', path: '/mes-modules',
      responses: { '/auth/me': () => json(me(['trainer'])), '/me/modules': () => json(MINE), '/me/schedule-blocks': () => json([]) },
    })
    const big = new File(['x'], 'Gros.pdf', { type: 'application/pdf' })
    Object.defineProperty(big, 'size', { value: 26 * 1024 * 1024 })
    await userEvent.upload(await screen.findByLabelText('Déposer un document dans « Balisage »'), big)
    expect(await screen.findByRole('alert')).toHaveTextContent('Le fichier dépasse 25 Mo.')
    const calls = fetchMock.mock.calls as unknown as [string][]
    expect(calls.some(([url]) => String(url).endsWith('/modules/m-2/documents'))).toBe(false)
  })

  it('affiche le refus du serveur en français', async () => {
    renderApp(<MyModulesPage />, {
      at: '/mes-modules', path: '/mes-modules',
      responses: {
        '/auth/me': () => json(me(['trainer'])), '/me/modules': () => json(MINE), '/me/schedule-blocks': () => json([]),
        '/modules/m-2/documents': () => json({ detail: 'Le contenu du fichier ne correspond pas à son extension (.pdf) : il n’est pas accepté.' }, 422),
      },
    })
    await userEvent.upload(await screen.findByLabelText('Déposer un document dans « Balisage »'), new File(['MZ'], 'faux.pdf'))
    expect(await screen.findByRole('alert')).toHaveTextContent('ne correspond pas à son extension')
  })

  it("dit qu'aucun module n'est confié", async () => {
    renderApp(<MyModulesPage />, {
      at: '/mes-modules', path: '/mes-modules',
      responses: { '/auth/me': () => json(me(['trainer'])), '/me/modules': () => json([]) },
    })
    expect(await screen.findByText("Aucun module ne vous est confié pour l'instant.")).toBeInTheDocument()
  })

  it('est ouverte à une personne formateur et direction', async () => {
    renderApp(<MyModulesPage />, {
      at: '/mes-modules', path: '/mes-modules',
      responses: { '/auth/me': () => json(me(['direction', 'trainer'])), '/me/modules': () => json(MINE) },
    })
    expect(await screen.findByRole('heading', { name: 'Rampe' })).toBeInTheDocument()
  })

  it("n'est pas ouverte aux autres rôles", async () => {
    renderApp(<MyModulesPage />, { at: '/mes-modules', path: '/mes-modules', responses: { '/auth/me': () => json(me(['secretary'])) } })
    expect(await screen.findByText("Vous n'avez pas accès à cette page.")).toBeInTheDocument()
  })
})
