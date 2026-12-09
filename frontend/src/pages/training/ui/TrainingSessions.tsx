import { useQuery } from '@tanstack/react-query'
import { SessionList, fetchTrainingSessions } from '../../../entities/training-session'

/** Les sessions d'une formation, sur sa fiche (US-015) ; chacune naît d'une demande (US-039). */
export function TrainingSessions({ trainingId }: { trainingId: string }) {
  const sessions = useQuery({ queryKey: ['training-sessions', 'training', trainingId], queryFn: () => fetchTrainingSessions({ trainingId }) })
  return (
    <section aria-labelledby="sessions" className="mt-8">
      <h2 id="sessions" className="mb-3 font-semibold text-brand-900">Sessions</h2>
      {sessions.data && sessions.data.length === 0 && <p className="text-brand-900">Aucune session pour l'instant.</p>}
      {sessions.data && sessions.data.length > 0 && <SessionList sessions={sessions.data} />}
    </section>
  )
}
