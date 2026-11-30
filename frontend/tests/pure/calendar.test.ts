import { monthBounds, monthGrid, monthLabel, parseMonth, sessionsOn, shiftMonth, statusesFor } from '../../src/entities/training-session'
import type { TrainingSession } from '../../src/entities/training-session'

const session = (id: string, startsOn: string, endsOn: string) => ({ id, startsOn, endsOn }) as TrainingSession

describe('le calendrier (US-017)', () => {
  it('lit le mois de l’adresse, sinon garde le mois par défaut', () => {
    expect(parseMonth('2026-12', '2026-11')).toBe('2026-12')
    expect(parseMonth('2026-13', '2026-11')).toBe('2026-11')
    expect(parseMonth('décembre', '2026-11')).toBe('2026-11')
    expect(parseMonth(null, '2026-11')).toBe('2026-11')
  })

  it('passe d’une année à l’autre', () => {
    expect(shiftMonth('2026-12', 1)).toBe('2027-01')
    expect(shiftMonth('2027-01', -1)).toBe('2026-12')
    expect(monthLabel('2027-02')).toBe('février 2027')
  })

  it('donne le dernier jour du mois, années bissextiles comprises', () => {
    expect(monthBounds('2028-02')).toEqual(['2028-02-01', '2028-02-29'])
    expect(monthBounds('2026-02')).toEqual(['2026-02-01', '2026-02-28'])
  })

  it('range les semaines du lundi au dimanche, en complétant avec les mois voisins', () => {
    const weeks = monthGrid('2026-12')
    expect(weeks).toHaveLength(5)
    expect(weeks[0][0]).toBe('2026-11-30')
    expect(weeks[4][6]).toBe('2027-01-03')
    // Février 2027 commence un lundi et finit un dimanche : quatre semaines pile.
    expect(monthGrid('2027-02')).toHaveLength(4)
    expect(monthGrid('2027-02')[0][0]).toBe('2027-02-01')
  })

  it('montre une longue session chaque jour où elle se tient', () => {
    const list = [session('a', '2026-12-02', '2026-12-05'), session('b', '2026-12-05', '2026-12-05')]
    expect(sessionsOn('2026-12-01', list)).toEqual([])
    expect(sessionsOn('2026-12-03', list).map((s) => s.id)).toEqual(['a'])
    expect(sessionsOn('2026-12-05', list).map((s) => s.id)).toEqual(['a', 'b'])
  })

  it('masque les annulées par défaut', () => {
    expect(statusesFor('visible')).toEqual(['planned', 'finished'])
    expect(statusesFor('all')).toEqual([])
    expect(statusesFor('cancelled')).toEqual(['cancelled'])
  })
})
