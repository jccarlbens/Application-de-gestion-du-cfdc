import { describeEntry } from '../../src/entities/history'
import { activeEnrollments, countryOptions, formatNif, formatPhone, fullName, type Enrollment } from '../../src/entities/participant'

describe('les participants (US-018)', () => {
  it('affiche le NIF avec ses tirets et le téléphone à la manière de son pays', () => {
    expect(formatNif('0012345678')).toBe('001-234-567-8')
    expect(formatPhone('+50937001234')).toBe('+509 37 00 1234')
    expect(fullName({ lastName: 'Joseph', firstName: 'Marie' })).toBe('Joseph Marie')
  })

  it('propose tous les pays, Haïti en premier, en français', () => {
    const options = countryOptions()
    expect(options[0]).toEqual({ code: 'HT', label: 'Haïti (+509)' })
    expect(options.length).toBeGreaterThan(200)
    expect(options.find((o) => o.code === 'DO')?.label).toBe('République dominicaine (+1)')
  })

  it('ne garde que les inscrits actifs', () => {
    const row = (id: string, withdrawnAt: string | null) => ({ id, withdrawnAt }) as Enrollment
    expect(activeEnrollments([row('a', null), row('b', '2026-12-03T10:00:00Z')]).map((e) => e.id)).toEqual(['a'])
  })

  it("raconte l'inscription et le retrait dans l'historique de la session", () => {
    const base = { occurredAt: '2026-12-03T10:00:00Z', actorUserId: null, actorName: 'X', actorLabel: 'X', tableName: 'enrollments' }
    const names = { 'p-1': 'Joseph Marie' }
    expect(describeEntry({ ...base, action: 'create', before: null, after: { participant_id: 'p-1' } }, names).text)
      .toBe('Participant inscrit : Joseph Marie')
    expect(describeEntry({
      ...base, action: 'update', before: { participant_id: 'p-1', withdrawn_at: null },
      after: { participant_id: 'p-1', withdrawn_at: '2026-12-03T10:00:00Z', withdrawal_reason: 'Absent' },
    }, names).text).toBe('Participant retiré : Joseph Marie — Absent')
    expect(describeEntry({ ...base, action: 'create', before: null, after: { participant_id: 'p-9' } }, names))
      .toEqual({ text: 'Participant inscrit : un participant', needsDetails: true })
  })
})
