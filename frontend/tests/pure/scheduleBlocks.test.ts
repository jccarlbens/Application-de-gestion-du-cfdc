import { describeEntry, type HistoryEntry } from '../../src/entities/history'
import {
  GRID_ROWS,
  blocksByDay,
  cellId,
  formatDayLong,
  formatTime,
  isOnGrid,
  isWeekend,
  lanes,
  mondayOf,
  moveBy,
  parseCellId,
  placeNew,
  stretchBy,
  weekDays,
  weekLabel,
  type ScheduleBlock,
} from '../../src/entities/training-session'

describe('les heures et les jours des horaires', () => {
  it('écrit une heure et un jour en clair, sans fuseau', () => {
    expect(formatTime('08:00:00')).toBe('8 h 00')
    expect(formatTime('13:45')).toBe('13 h 45')
    expect(formatDayLong('2026-12-02')).toBe('mercredi 2 décembre 2026')
  })

  it('regroupe par jour, dans l’ordre', () => {
    const block = (id: string, day: string, startsAt: string): ScheduleBlock => ({
      id, sessionId: 's', day, startsAt, endsAt: '12:00:00', moduleId: null, moduleTitle: null, trainerName: null,
    })
    const groups = blocksByDay([block('c', '2026-12-03', '08:00:00'), block('b', '2026-12-02', '13:00:00'), block('a', '2026-12-02', '08:00:00')])
    expect(groups.map((g) => [g.day, g.blocks.map((s) => s.id)])).toEqual([['2026-12-02', ['a', 'b']], ['2026-12-03', ['c']]])
  })
})

function entry(partial: Partial<HistoryEntry>): HistoryEntry {
  return {
    occurredAt: '2026-11-30T15:00:00Z', actorUserId: 'u', actorLabel: 'Utilisateur connecté', actorName: 'Hélène Hyppolite (H07-07)',
    tableName: 'schedule_blocks', action: 'create', before: null, after: null, ...partial,
  }
}

describe('describeEntry pour les horaires', () => {
  const block = { day: '2026-12-02', starts_at: '08:00:00', ends_at: '12:00:00', module_id: 'm-1' }
  it.each([
    [entry({ after: block }), 'Horaire ajouté : 02/12/2026, 8 h 00 – 12 h 00 (Vitesses)', false],
    [entry({ action: 'delete', before: block }), 'Horaire retiré : 02/12/2026, 8 h 00 – 12 h 00 (Vitesses)', false],
    [entry({ action: 'update', before: block, after: { ...block, day: '2026-12-09' } }), 'Horaire décalé au 09/12/2026, 8 h 00 – 12 h 00 (Vitesses)', false],
    [entry({ action: 'update', before: block, after: { ...block, starts_at: '09:00:00' } }), 'Horaire modifié : 02/12/2026, 9 h 00 – 12 h 00 (Vitesses)', true],
    // Avant US-035, la table s'appelait `session_slots` : l'historique la lit encore.
    [entry({ tableName: 'session_slots', after: block }), 'Horaire ajouté : 02/12/2026, 8 h 00 – 12 h 00 (Vitesses)', false],
  ])('%#', (input, text, needsDetails) => {
    expect(describeEntry(input, { 'm-1': 'Vitesses' })).toEqual({ text, needsDetails })
  })
})

const block = (id: string, day: string, startsAt: string, endsAt: string): ScheduleBlock => ({
  id, sessionId: 's', day, startsAt, endsAt, moduleId: null, moduleTitle: null, trainerName: null,
})

describe('la grille de l’horaire (US-035)', () => {
  it('va de 7 h à 17 h en demi-heures, et reconnaît un horaire qui n’y tombe pas', () => {
    expect(GRID_ROWS).toBe(20)
    expect(isOnGrid(block('a', '2026-12-14', '07:00:00', '17:00:00'))).toBe(true)
    expect(isOnGrid(block('a', '2026-12-14', '08:30:00', '09:00:00'))).toBe(true)
    expect(isOnGrid(block('a', '2026-12-14', '08:15:00', '09:00:00'))).toBe(false)
    expect(isOnGrid(block('a', '2026-12-14', '06:30:00', '09:00:00'))).toBe(false)
    expect(isOnGrid(block('a', '2026-12-14', '16:00:00', '17:30:00'))).toBe(false)
  })

  it('compte les semaines du lundi, et replie le week-end', () => {
    expect(mondayOf('2026-12-16')).toBe('2026-12-14')
    expect(mondayOf('2026-12-14')).toBe('2026-12-14')
    expect(mondayOf('2026-12-20')).toBe('2026-12-14')
    expect(weekDays('2026-12-14', false)).toEqual(['2026-12-14', '2026-12-15', '2026-12-16', '2026-12-17', '2026-12-18'])
    expect(weekDays('2026-12-28', true).at(-1)).toBe('2027-01-03')
    expect([isWeekend('2026-12-19'), isWeekend('2026-12-20'), isWeekend('2026-12-18')]).toEqual([true, true, false])
    expect(weekLabel('2026-12-14')).toBe('Semaine du 14 au 20 décembre 2026')
    expect(weekLabel('2026-11-30')).toBe('Semaine du 30 novembre au 6 décembre 2026')
    expect(weekLabel('2026-12-28')).toBe('Semaine du 28 décembre 2026 au 3 janvier 2027')
  })

  it('pose un module sur une case : une demi-heure', () => {
    expect(parseCellId(cellId('2026-12-14', 8 * 60 + 30))).toEqual({ day: '2026-12-14', start: 510 })
    expect(parseCellId('module:m-1')).toBeNull()
    // Un jour numéroté de l'horaire type (US-036).
    expect(parseCellId(cellId('12', 7 * 60))).toEqual({ day: '12', start: 420 })
    expect(placeNew('2026-12-14', 510)).toEqual({ day: '2026-12-14', startsAt: '08:30:00', endsAt: '09:00:00' })
  })

  it('déplace un horaire sans changer sa durée, sans sortir de la grille', () => {
    const days = weekDays('2026-12-14', false)
    const morning = block('a', '2026-12-14', '08:00:00', '10:00:00')
    expect(moveBy(morning, days, 1, 1)).toEqual({ day: '2026-12-15', startsAt: '08:30:00', endsAt: '10:30:00' })
    expect(moveBy(morning, days, 0, -9)).toEqual({ day: '2026-12-14', startsAt: '07:00:00', endsAt: '09:00:00' })
    expect(moveBy(morning, days, 0, 30)).toEqual({ day: '2026-12-14', startsAt: '15:00:00', endsAt: '17:00:00' })
    expect(moveBy(morning, days, 0, 0)).toBeNull()
    expect(moveBy(morning, days, -1, 0)).toBeNull() // hors des jours affichés
  })

  it('étire un horaire par le bas : au moins une demi-heure, au plus jusqu’à 17 h', () => {
    const morning = block('a', '2026-12-14', '08:00:00', '10:00:00')
    expect(stretchBy(morning, 2)?.endsAt).toBe('11:00:00')
    expect(stretchBy(morning, -10)?.endsAt).toBe('08:30:00')
    expect(stretchBy(morning, 40)?.endsAt).toBe('17:00:00')
    expect(stretchBy(morning, 0)).toBeNull()
  })

  it('range côte à côte les horaires qui se chevauchent', () => {
    const placed = lanes([
      block('a', 'd', '08:00:00', '10:00:00'),
      block('b', 'd', '09:00:00', '11:00:00'),
      block('c', 'd', '10:00:00', '12:00:00'),
      block('e', 'd', '13:00:00', '14:00:00'),
    ])
    expect(placed.get('a')).toEqual({ lane: 0, of: 2 })
    expect(placed.get('b')).toEqual({ lane: 1, of: 2 })
    expect(placed.get('c')).toEqual({ lane: 0, of: 2 })
    expect(placed.get('e')).toEqual({ lane: 0, of: 1 })
  })
})
