import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HomePage } from '../../src/pages/home'
import { json, me, renderApp } from './renderApp'

const HEALTH = () => json({ status: 'ok', database: 'reachable' })
const MESSAGE = { id: 'w-1', text: 'Bienvenue.\nRéunion lundi à 9 h.', updated_at: '2026-12-09T14:00:00Z', updated_by_name: 'Paul Pierre' }
const ENTRY = {
  occurred_at: '2026-12-09T14:00:00Z', actor_user_id: 'u-1', actor_label: 'Utilisateur connecté', actor_name: 'Paul Pierre (B02-02)',
  subject_type: 'welcome_messages', subject_id: 'w-1', table_name: 'welcome_messages', action: 'update',
  before: { text: 'Ancien' }, after: { text: '' },
}

afterEach(() => {
  vi.unstubAllGlobals()
})

function home(roles: string[], message: unknown, extra: Record<string, (init?: RequestInit) => Response> = {}) {
  return renderApp(<HomePage />, {
    responses: { '/auth/me': () => json(me(roles)), '/health': HEALTH, '/welcome-message': () => json(message), ...extra },
  })
}

describe("Le message d'accueil (US-031)", () => {
  it('tout rôle le lit, signé et daté, retours à la ligne gardés, sans pouvoir le modifier', async () => {
    home(['secretary'], MESSAGE)
    const box = await screen.findByRole('region', { name: "Message d'accueil" })
    expect(within(box).getByText(/Bienvenue\.\s+Réunion lundi/).className).toContain('whitespace-pre-line')
    expect(within(box).getByText('Mis à jour le 9 décembre 2026 par Paul Pierre')).toBeInTheDocument()
    expect(within(box).queryByRole('button')).toBeNull()
    expect(within(box).queryByText('Historique du message')).toBeNull()
  })

  it('rien ne s’affiche pour les autres rôles quand il est vide ou jamais écrit', async () => {
    home(['trainer'], { ...MESSAGE, text: '' })
    await screen.findByText('Mes modules', { selector: 'nav a' })
    expect(screen.queryByRole('region', { name: "Message d'accueil" })).toBeNull()
  })

  it('le coordonnateur écrit un message, avec le compte de caractères', async () => {
    const fetchMock = home(['coordinator'], null, {
      '/history/welcome_messages/w-1': () => json([]),
    })
    fetchMock.mockImplementation((url: string, init?: RequestInit) => {
      if (String(url).endsWith('/welcome-message') && init?.method === 'PUT') return Promise.resolve(json({ ...MESSAGE, text: JSON.parse(String(init.body)).text }))
      if (String(url).endsWith('/welcome-message')) return Promise.resolve(json(null))
      if (String(url).endsWith('/auth/me')) return Promise.resolve(json(me(['coordinator'])))
      if (String(url).endsWith('/history/welcome_messages/w-1')) return Promise.resolve(json([]))
      return Promise.resolve(json({ status: 'ok', database: 'reachable' }))
    })
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: "Écrire un message d'accueil" }))
    const field = screen.getByLabelText('Texte du message')
    expect(field).toHaveAttribute('maxLength', '1000')
    await user.type(field, 'Bonjour')
    expect(screen.getByText(/7 \/ 1000 caractères/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Enregistrer' }))
    expect(await screen.findByText('Bonjour')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Modifier le message' })).toBeInTheDocument()
    const put = fetchMock.mock.calls.find(([url, init]) => String(url).endsWith('/welcome-message') && init?.method === 'PUT')
    expect(JSON.parse(String(put?.[1]?.body))).toEqual({ text: 'Bonjour' })
  })

  it("le refus du serveur s'affiche", async () => {
    home(['coordinator'], MESSAGE)
    const user = userEvent.setup()
    vi.mocked(fetch).mockImplementation((url: string | URL | Request, init?: RequestInit) => {
      if (String(url).endsWith('/welcome-message') && init?.method === 'PUT')
        return Promise.resolve(json({ detail: 'Le message d’accueil ne doit pas dépasser 1000 caractères.' }, 422))
      if (String(url).endsWith('/auth/me')) return Promise.resolve(json(me(['coordinator'])))
      return Promise.resolve(json(MESSAGE))
    })
    await user.click(await screen.findByRole('button', { name: 'Modifier le message' }))
    await user.click(screen.getByRole('button', { name: 'Enregistrer' }))
    expect(await screen.findByText('Le message d’accueil ne doit pas dépasser 1000 caractères.')).toBeInTheDocument()
  })

  it("l'administrateur voit l'historique mais ne modifie pas", async () => {
    home(['it_admin'], MESSAGE, { '/history/welcome_messages/w-1': () => json([ENTRY]) })
    const box = await screen.findByRole('region', { name: "Message d'accueil" })
    expect(within(box).queryByRole('button')).toBeNull()
    await userEvent.setup().click(within(box).getByText('Historique du message'))
    expect(await within(box).findByText("Message d'accueil vidé")).toBeInTheDocument()
  })
})
