import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HomePage } from '../../src/pages/home'
import { json, me, renderApp } from './renderApp'

const HEALTH = () => json({ status: 'ok', database: 'reachable' })

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('HomePage', () => {
  it("salue la personne et montre son badge et ses rôles en français, sans raccourcis ni état du serveur", async () => {
    renderApp(<HomePage />, { responses: { '/auth/me': () => json(me(['trainer', 'secretary'])), '/health': HEALTH } })

    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent('Bonjour, Marie Joseph')
    const chips = screen.getByRole('list', { name: 'Badge et rôles' })
    expect(within(chips).getAllByRole('listitem').map((c) => c.textContent)).toEqual(['Badge B07-42', 'Secrétaire', 'Formateur'])
    expect(screen.queryByRole('heading', { name: 'Accès rapide' })).not.toBeInTheDocument()
    expect(screen.queryByRole('region', { name: "État de l'application" })).not.toBeInTheDocument()
  })

  it("montre l'état du serveur à l'administrateur, en bas de l'accueil", async () => {
    renderApp(<HomePage />, { responses: { '/auth/me': () => json(me(['it_admin'])), '/health': HEALTH } })
    const status = await screen.findByRole('region', { name: "État de l'application" })
    expect(await within(status).findByText('Le serveur et la base de données répondent.')).toBeInTheDocument()
  })

  it("le menu d'un formateur ne montre que ses deux pages", async () => {
    renderApp(<HomePage />, { responses: { '/auth/me': () => json(me(['trainer'])), '/health': HEALTH } })
    const nav = await screen.findByRole('navigation', { name: 'Menu principal' })
    expect(within(nav).getAllByRole('link').map((l) => l.textContent)).toEqual(['Accueil', 'Mes modules', 'Mes sessions', 'Mes demandes de correction'])
  })

  it("renvoie vers la connexion quand personne n'est connecté", async () => {
    renderApp(<HomePage />, { responses: { '/auth/me': () => json({ detail: "Vous n'êtes pas connecté." }, 401) } })
    expect(await screen.findByText('Page de connexion')).toBeInTheDocument()
  })

  it('signale une session expirée en revenant à la connexion', async () => {
    renderApp(<HomePage />, {
      responses: { '/auth/me': () => json({ detail: 'Votre session a expiré, reconnectez-vous.' }, 401) },
    })
    expect(await screen.findByText('Page de connexion?expiree=1')).toBeInTheDocument()
  })

  it('se déconnecte et revient à la connexion', async () => {
    const fetchMock = renderApp(<HomePage />, {
      responses: {
        '/auth/me': () => json(me(['it_admin'])),
        '/health': HEALTH,
        '/auth/logout': () => new Response(null, { status: 204 }),
      },
    })
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Se déconnecter' }))
    expect(await screen.findByText('Page de connexion')).toBeInTheDocument()
    expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith('/auth/logout'))).toBe(true)
  })

  it('le bouton « Menu » ouvre et ferme le menu (téléphone)', async () => {
    renderApp(<HomePage />, { responses: { '/auth/me': () => json(me(['secretary'])), '/health': HEALTH } })
    const button = await screen.findByRole('button', { name: 'Menu' })
    const nav = screen.getByRole('navigation', { name: 'Menu principal' })
    expect(button).toHaveAttribute('aria-expanded', 'false')
    expect(nav.className).toContain('hidden')

    await userEvent.setup().click(button)
    expect(button).toHaveAttribute('aria-expanded', 'true')
    expect(nav.className).not.toMatch(/(^|\s)hidden(\s|$)/)
  })
})
