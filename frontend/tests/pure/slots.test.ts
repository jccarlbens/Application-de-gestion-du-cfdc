import { describeEntry, type HistoryEntry } from '../../src/entities/history'
import { QUARTER_HOURS, formatDayLong, formatTime, slotsByDay, type SessionSlot } from '../../src/entities/training-session'

describe('les heures et les jours des créneaux', () => {
  it('écrit une heure et un jour en clair, sans fuseau', () => {
    expect(formatTime('08:00:00')).toBe('8 h 00')
    expect(formatTime('13:45')).toBe('13 h 45')
    expect(formatDayLong('2026-12-02')).toBe('mercredi 2 décembre 2026')
  })

  it('propose les quarts d’heure de 6 h à 22 h', () => {
    expect(QUARTER_HOURS[0]).toBe('06:00')
    expect(QUARTER_HOURS[1]).toBe('06:15')
    expect(QUARTER_HOURS.at(-1)).toBe('22:00')
    expect(QUARTER_HOURS).toHaveLength(65)
  })

  it('regroupe par jour, dans l’ordre', () => {
    const slot = (id: string, day: string, startsAt: string): SessionSlot => ({
      id, sessionId: 's', day, startsAt, endsAt: '12:00:00', moduleId: null, moduleTitle: null, trainerName: null,
    })
    const groups = slotsByDay([slot('c', '2026-12-03', '08:00:00'), slot('b', '2026-12-02', '13:00:00'), slot('a', '2026-12-02', '08:00:00')])
    expect(groups.map((g) => [g.day, g.slots.map((s) => s.id)])).toEqual([['2026-12-02', ['a', 'b']], ['2026-12-03', ['c']]])
  })
})

function entry(partial: Partial<HistoryEntry>): HistoryEntry {
  return {
    occurredAt: '2026-11-30T15:00:00Z', actorUserId: 'u', actorLabel: 'Utilisateur connecté', actorName: 'Hélène Hyppolite (H07-07)',
    tableName: 'session_slots', action: 'create', before: null, after: null, ...partial,
  }
}

describe('describeEntry pour les créneaux', () => {
  const slot = { day: '2026-12-02', starts_at: '08:00:00', ends_at: '12:00:00', module_id: 'm-1' }
  it.each([
    [entry({ after: slot }), 'Créneau ajouté : 02/12/2026, 8 h 00 – 12 h 00 (Vitesses)', false],
    [entry({ action: 'delete', before: slot }), 'Créneau retiré : 02/12/2026, 8 h 00 – 12 h 00 (Vitesses)', false],
    [entry({ action: 'update', before: slot, after: { ...slot, day: '2026-12-09' } }), 'Créneau décalé au 09/12/2026, 8 h 00 – 12 h 00 (Vitesses)', false],
    [entry({ action: 'update', before: slot, after: { ...slot, starts_at: '09:00:00' } }), 'Créneau modifié : 02/12/2026, 9 h 00 – 12 h 00 (Vitesses)', true],
  ])('%#', (input, text, needsDetails) => {
    expect(describeEntry(input, { 'm-1': 'Vitesses' })).toEqual({ text, needsDetails })
  })
})
