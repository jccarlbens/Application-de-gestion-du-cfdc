import {
  isIsoDate,
  kindOf,
  periodAround,
  periodFromParams,
  periodLabel,
  periodToParams,
  shiftPeriod,
} from '../../src/pages/home/model/period'

describe("Les périodes de la vue d'ensemble (US-027)", () => {
  it('trouve le mois, le trimestre et l’année d’une date', () => {
    expect(periodAround('month', '2028-02-10')).toEqual({ from: '2028-02-01', to: '2028-02-29' })
    expect(periodAround('quarter', '2026-11-30')).toEqual({ from: '2026-10-01', to: '2026-12-31' })
    expect(periodAround('quarter', '2026-03-31')).toEqual({ from: '2026-01-01', to: '2026-03-31' })
    expect(periodAround('year', '2026-07-04')).toEqual({ from: '2026-01-01', to: '2026-12-31' })
  })

  it('reconnaît le genre d’une période', () => {
    expect(kindOf({ from: '2026-12-01', to: '2026-12-31' })).toBe('month')
    expect(kindOf({ from: '2026-04-01', to: '2026-06-30' })).toBe('quarter')
    expect(kindOf({ from: '2026-01-01', to: '2026-12-31' })).toBe('year')
    expect(kindOf({ from: '2026-12-01', to: '2026-12-30' })).toBe('custom')
    expect(kindOf({ from: '2026-02-01', to: '2026-04-30' })).toBe('custom')
  })

  it('passe à la période d’avant ou d’après, en changeant d’année', () => {
    expect(shiftPeriod({ from: '2026-12-01', to: '2026-12-31' }, 1)).toEqual({ from: '2027-01-01', to: '2027-01-31' })
    expect(shiftPeriod({ from: '2026-01-01', to: '2026-01-31' }, -1)).toEqual({ from: '2025-12-01', to: '2025-12-31' })
    expect(shiftPeriod({ from: '2026-10-01', to: '2026-12-31' }, 1)).toEqual({ from: '2027-01-01', to: '2027-03-31' })
    expect(shiftPeriod({ from: '2026-01-01', to: '2026-03-31' }, -1)).toEqual({ from: '2025-10-01', to: '2025-12-31' })
    expect(shiftPeriod({ from: '2026-01-01', to: '2026-12-31' }, -1)).toEqual({ from: '2025-01-01', to: '2025-12-31' })
    const custom = { from: '2026-12-03', to: '2026-12-10' }
    expect(shiftPeriod(custom, 1)).toBe(custom)
  })

  it("lit la période de l'adresse, le mois en cours par défaut", () => {
    const today = '2026-12-03'
    const december = { from: '2026-12-01', to: '2026-12-31' }
    expect(periodFromParams(new URLSearchParams(''), today)).toEqual(december)
    expect(periodFromParams(new URLSearchParams('du=2026-01-01&au=2026-03-31'), today)).toEqual({ from: '2026-01-01', to: '2026-03-31' })
    expect(periodFromParams(new URLSearchParams('du=2026-02-30&au=2026-03-31'), today)).toEqual(december)
    expect(periodFromParams(new URLSearchParams('du=2026-01-01'), today)).toEqual(december)
    // Un début après la fin passe tel quel : le serveur le refuse, avec son message.
    expect(periodFromParams(new URLSearchParams('du=2026-05-01&au=2026-04-01'), today)).toEqual({ from: '2026-05-01', to: '2026-04-01' })
  })

  it("n'écrit rien dans l'adresse pour le mois en cours", () => {
    expect(periodToParams({ from: '2026-12-01', to: '2026-12-31' }, '2026-12-03')).toEqual({})
    expect(periodToParams({ from: '2026-11-01', to: '2026-11-30' }, '2026-12-03')).toEqual({ du: '2026-11-01', au: '2026-11-30' })
  })

  it('nomme la période', () => {
    expect(periodLabel({ from: '2026-12-01', to: '2026-12-31' })).toBe('décembre 2026')
    expect(periodLabel({ from: '2026-01-01', to: '2026-03-31' })).toBe('1er trimestre 2026')
    expect(periodLabel({ from: '2026-10-01', to: '2026-12-31' })).toBe('4e trimestre 2026')
    expect(periodLabel({ from: '2026-01-01', to: '2026-12-31' })).toBe('2026')
    expect(periodLabel({ from: '2026-12-03', to: '2026-12-10' })).toBe('du 03/12/2026 au 10/12/2026')
    expect(periodLabel({ from: '2026-12-03', to: '2026-12-03' })).toBe('le 03/12/2026')
  })

  it('refuse une date qui n’existe pas', () => {
    expect(isIsoDate('2026-02-29')).toBe(false)
    expect(isIsoDate('2028-02-29')).toBe(true)
    expect(isIsoDate('2026-13-01')).toBe(false)
    expect(isIsoDate('03/12/2026')).toBe(false)
    expect(isIsoDate(null)).toBe(false)
  })
})
