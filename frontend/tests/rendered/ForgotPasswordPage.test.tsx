import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { LoginPage } from '../../src/pages/login'
import { ForgotPasswordPage } from '../../src/pages/set-password'

const MESSAGE =
  "Si ce numéro de badge correspond à un compte actif, un lien pour choisir un nouveau mot de passe vient d'être envoyé à son adresse email. Il est valable 1 heure."

function renderAt(url: string) {
  const fetchMock = vi.fn(() => Promise.resolve(new Response(JSON.stringify({ message: MESSAGE }), { status: 202 })))
  vi.stubGlobal('fetch', fetchMock)
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[url]}>
        <Routes>
          <Route path="/connexion" element={<LoginPage />} />
          <Route path="/mot-de-passe-oublie" element={<ForgotPasswordPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return fetchMock
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('ForgotPasswordPage (US-006)', () => {
  it('se rejoint depuis la page de connexion', async () => {
    renderAt('/connexion')
    await userEvent.setup().click(screen.getByRole('link', { name: 'Mot de passe oublié ?' }))
    expect(screen.getByRole('heading', { name: 'Mot de passe oublié' })).toBeInTheDocument()
  })

  it('envoie le badge et affiche la réponse du serveur, toujours la même', async () => {
    const fetchMock = renderAt('/mot-de-passe-oublie')
    const user = userEvent.setup()
    expect(screen.getByRole('button', { name: 'Recevoir un lien' })).toBeDisabled()
    await user.type(screen.getByLabelText('Numéro de badge'), 'b07-42')
    await user.click(screen.getByRole('button', { name: 'Recevoir un lien' }))

    expect(await screen.findByRole('status')).toHaveTextContent(MESSAGE)
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('/api/v1/password/forgot')
    expect(JSON.parse(init.body as string)).toEqual({ badge: 'b07-42' })
    expect(screen.queryByLabelText('Numéro de badge')).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Retour à la connexion' })).toBeInTheDocument()
  })
})
