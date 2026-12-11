import { EMPTY_SEARCH, isOldCalendarLink, searchError, searchFromParams, searchQuery, searchToParams } from '../../src/entities/training-session'

describe('La recherche de sessions (US-028)', () => {
  it("lit les filtres de l'adresse et ignore les valeurs illisibles", () => {
    expect(searchFromParams(new URLSearchParams('vue=liste'))).toEqual(EMPTY_SEARCH)
    expect(searchFromParams(new URLSearchParams('vue=liste&formation=t-1&du=2026-06-01&au=2026-11-30&domaine=d-1&statut=all'))).toEqual({
      trainingId: 't-1', from: '2026-06-01', to: '2026-11-30', domainId: 'd-1', status: 'all',
    })
    expect(searchFromParams(new URLSearchParams('du=2026-02-30&au=hier&statut=perdue'))).toEqual(EMPTY_SEARCH)
  })

  it("n'écrit dans l'adresse que les filtres choisis", () => {
    expect(searchToParams(EMPTY_SEARCH)).toEqual({})
    expect(searchToParams({ ...EMPTY_SEARCH, trainingId: 't-1', from: '2026-06-01', status: 'failed' })).toEqual({
      formation: 't-1', du: '2026-06-01', statut: 'failed',
    })
  })

  it("traduit les filtres en requête de l'API", () => {
    expect(searchQuery(EMPTY_SEARCH)).toBe('status=planned&status=finished')
    expect(searchQuery({ ...EMPTY_SEARCH, status: 'all' })).toBe('')
    expect(searchQuery({ trainingId: 't-1', from: '', to: '2026-11-30', domainId: 'd-1', status: 'finished' })).toBe(
      'training_id=t-1&to=2026-11-30&domain_id=d-1&status=finished',
    )
  })

  it('reconnaît la vue « Liste » et refuse un début après la fin', () => {
    expect(isOldCalendarLink(new URLSearchParams('mois=2026-12'))).toBe(true)
    expect(isOldCalendarLink(new URLSearchParams('vue=liste&mois=2026-12'))).toBe(false)
    expect(isOldCalendarLink(new URLSearchParams('formation=t-1'))).toBe(false)
    expect(searchError({ ...EMPTY_SEARCH, from: '2026-12-01', to: '2026-11-30' })).toBe('Le début de la période doit précéder sa fin.')
    expect(searchError({ ...EMPTY_SEARCH, from: '2026-12-01' })).toBeNull()
  })
})
