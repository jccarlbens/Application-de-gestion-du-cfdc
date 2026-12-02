import { subjectPath } from '../../src/entities/correction'
import { describeEntry } from '../../src/entities/history'

describe('les demandes de correction (US-021)', () => {
  it('mène à la fiche sous laquelle la demande se range', () => {
    expect(subjectPath('trainings', 't-1')).toBe('/formations/t-1')
    expect(subjectPath('training_sessions', 's-1')).toBe('/sessions/s-1')
    expect(subjectPath('users', 'u-1')).toBeNull()
  })

  it("dit le fait dans l'historique, sans le texte", () => {
    const base = { occurredAt: '2026-12-03T10:00:00Z', actorUserId: null, actorName: 'X', actorLabel: 'X', tableName: 'correction_requests' }
    const after = { kind: 'modification', target_label: 'Module « Vitesses » de la formation « Rampe »', text: '[masqué]', status: 'pending' }
    expect(describeEntry({ ...base, action: 'create', before: null, after }).text)
      .toBe('Correction demandée : Module « Vitesses » de la formation « Rampe »')
    expect(describeEntry({ ...base, action: 'update', before: after, after: { ...after, kind: 'deletion', status: 'cancelled' } }).text)
      .toBe('Demande de suppression annulée : Module « Vitesses » de la formation « Rampe »')
  })
})
