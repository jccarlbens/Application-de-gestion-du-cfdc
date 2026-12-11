import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { SessionPage } from '../../src/pages/session'
import { json, me, renderApp } from './renderApp'

function session(overrides: Record<string, unknown> = {}) {
  return {
    id: 's-1', training_id: 't-1', training_title: 'Conduite sur la rampe', request_id: 'r-1', request_service: 'Service de sûreté',
    label: 'Groupe A', starts_on: '2026-12-02', ends_on: '2026-12-05', status: 'planned', failure_reason: null,
    planned_by_name: 'Rose Pierre (E05-55)', created_at: '2026-11-24T15:00:00Z', request_expected_participants: 40, ...overrides,
  }
}

function person(overrides: Record<string, unknown> = {}) {
  return {
    id: 'p-1', last_name: 'Joseph', first_name: 'Marie', job_title: 'Agente', organization: 'Sûreté', is_external: false,
    nif: null, cin: null, phone: null, ...overrides,
  }
}

function enrollment(overrides: Record<string, unknown> = {}) {
  return {
    id: 'e-1', session_id: 's-1', participant: person(), enrolled_by_name: 'Lucie Paul (S01-01)', enrolled_at: '2026-12-01T10:00:00Z',
    withdrawn_at: null, withdrawn_by_name: null, withdrawal_reason: null, ...overrides,
  }
}

const RETIRED = enrollment({
  id: 'e-2', participant: person({ id: 'p-2', last_name: 'Pierre', first_name: 'Jean' }),
  withdrawn_at: '2026-12-02T10:00:00Z', withdrawn_by_name: 'X', withdrawal_reason: 'Absent',
})

afterEach(() => {
  vi.unstubAllGlobals()
})

function calls(fetchMock: ReturnType<typeof renderApp>) {
  return fetchMock.mock.calls as unknown as [string, RequestInit | undefined][]
}

function page(roles: string[], extra: Record<string, (init?: RequestInit) => Response> = {}, rows: unknown[] = [enrollment(), RETIRED], overrides = {}) {
  return renderApp(<SessionPage />, {
    at: '/sessions/s-1', path: '/sessions/:id',
    responses: {
      '/auth/me': () => json(me(roles)),
      '/training-sessions/s-1': () => json(session(overrides)),
      '/training-sessions/s-1/schedule-blocks': () => json([]),
      '/training-sessions/s-1/enrollments': () => json(rows),
      '/history/training_sessions/s-1': () => json([]),
      '/trainings/t-1/modules': () => json([]),
      ...extra,
    },
  })
}

describe('les participants d’une session (US-018)', () => {
  it('montre les inscrits actifs à la secrétaire, sans leurs numéros', async () => {
    page(['secretary'])
    const list = await screen.findByRole('list', { name: 'Inscrits' })
    expect(within(list).getByText('Joseph Marie')).toBeInTheDocument()
    expect(within(list).queryByText('Pierre Jean')).not.toBeInTheDocument()
    expect(screen.getByText(/1 inscrit sur 40 prévus/)).toBeInTheDocument()
    expect(within(list).queryByText(/NIF/)).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Retirer' })).toBeInTheDocument()
  })

  it('montre les numéros au coordonnateur', async () => {
    page(['coordinator'], {}, [enrollment({ participant: person({ nif: '0012345678', cin: '1234567890', phone: '+50937001234' }) })])
    expect(await screen.findByText('NIF 001-234-567-8 · CIN 1234567890 · +509 37 00 1234')).toBeInTheDocument()
  })

  it('ne laisse ni inscrire ni retirer à la direction', async () => {
    page(['direction'])
    await screen.findByRole('list', { name: 'Inscrits' })
    expect(screen.queryByRole('button', { name: 'Retirer' })).not.toBeInTheDocument()
    expect(screen.queryByRole('group', { name: 'Inscrire un participant' })).not.toBeInTheDocument()
  })

  it('réserve une session terminée à l’administrateur', async () => {
    page(['secretary'], {}, [enrollment()], { status: 'finished' })
    expect(await screen.findByText(/seul l'administrateur informatique peut encore inscrire/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Retirer' })).not.toBeInTheDocument()
  })

  it('retrouve une personne par son CIN et l’inscrit, puis vide le formulaire', async () => {
    const fetchMock = page(['secretary'], {
      '/participants/lookup': () => json({ participant: person({ id: 'p-3', last_name: 'Charles', first_name: 'Rose', is_external: true, organization: 'Digicel' }) }),
      '/training-sessions/s-1/enrollments': (init) =>
        init?.method === 'POST' ? json(enrollment({ participant: person({ id: 'p-3', last_name: 'Charles', first_name: 'Rose' }) }), 201) : json([enrollment()]),
    })
    const cin = await screen.findByLabelText('CIN de la personne')
    await userEvent.type(cin, '12 3456 7890')
    await userEvent.click(screen.getByRole('button', { name: 'Chercher' }))
    const found = await screen.findByRole('list', { name: 'Personne trouvée' })
    expect(within(found).getByText('Externe — Digicel · Agente')).toBeInTheDocument()
    expect(within(found).queryByText(/1234567890/)).not.toBeInTheDocument()
    await userEvent.click(within(found).getByRole('button', { name: 'Inscrire' }))
    expect(await screen.findByText('Charles Rose est inscrit·e.')).toHaveAttribute('role', 'status')
    expect(screen.getByLabelText('CIN de la personne')).toHaveValue('')
    const lookup = calls(fetchMock).find(([url]) => url.endsWith('/participants/lookup'))
    expect(lookup?.[0]).not.toContain('1234')
    expect(JSON.parse(String(lookup?.[1]?.body))).toEqual({ cin: '12 3456 7890' })
    const post = calls(fetchMock).find(([url, init]) => url.endsWith('/training-sessions/s-1/enrollments') && init?.method === 'POST')
    expect(JSON.parse(String(post?.[1]?.body))).toEqual({ participant_id: 'p-3' })
  })

  it('ouvre la fiche d’une personne inconnue, avec le numéro tapé', async () => {
    const fetchMock = page(['secretary'], {
      '/participants/lookup': () => json({ participant: null }),
      '/training-sessions/s-1/enrollments': (init) =>
        init?.method === 'POST' ? json({ detail: "Ce numéro de téléphone n'est pas valide pour le pays choisi." }, 422) : json([]),
    }, [])
    await userEvent.selectOptions(await screen.findByLabelText('Numéro'), 'NIF')
    await userEvent.type(screen.getByLabelText('NIF de la personne'), '001-234-567-8')
    await userEvent.click(screen.getByRole('button', { name: 'Chercher' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Remplir sa fiche' }))
    const form = screen.getByRole('form', { name: 'Nouvelle personne' })
    expect(within(form).getByLabelText(/^NIF/)).toHaveValue('001-234-567-8')
    await userEvent.type(within(form).getByLabelText('Nom'), 'Joseph')
    await userEvent.type(within(form).getByLabelText('Prénom'), 'Marie')
    await userEvent.type(within(form).getByLabelText('Fonction'), 'Agente')
    await userEvent.click(within(form).getByLabelText('Externe'))
    await userEvent.type(within(form).getByLabelText('Entreprise'), 'Digicel')
    await userEvent.type(within(form).getByLabelText(/^Téléphone/), '12')
    await userEvent.click(within(form).getByRole('button', { name: 'Enregistrer et inscrire' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('pas valide pour le pays choisi')
    const post = calls(fetchMock).find(([url, init]) => url.endsWith('/training-sessions/s-1/enrollments') && init?.method === 'POST')
    expect(JSON.parse(String(post?.[1]?.body))).toEqual({
      participant: {
        last_name: 'Joseph', first_name: 'Marie', job_title: 'Agente', organization: 'Digicel', is_external: true,
        nif: '001-234-567-8', cin: null, phone: '12', phone_country: 'HT',
      },
    })
  })

  it('retire un absent avec un motif', async () => {
    const fetchMock = page(['secretary'], { '/enrollments/e-1/withdraw': () => json(enrollment({ withdrawn_at: '2026-12-03T10:00:00Z' })) })
    await userEvent.click(await screen.findByRole('button', { name: 'Retirer' }))
    const form = screen.getByRole('form', { name: 'Retirer Joseph Marie' })
    await userEvent.type(within(form).getByLabelText('Motif du retrait'), 'Absent')
    await userEvent.click(within(form).getByRole('button', { name: 'Retirer de la session' }))
    await vi.waitFor(() => {
      const post = calls(fetchMock).find(([url]) => url.endsWith('/enrollments/e-1/withdraw'))
      expect(JSON.parse(String(post?.[1]?.body))).toEqual({ reason: 'Absent' })
    })
  })
})
