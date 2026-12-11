import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { fetchModules } from '../../../entities/training'
import {
  addScheduleBlock,
  fetchScheduleBlocks,
  formatDayLong,
  formatTime,
  isOnGrid,
  removeScheduleBlock,
  updateScheduleBlock,
  type Placement,
  type ScheduleBlock,
  type ScheduleWarning,
  type TrainingSession,
} from '../../../entities/training-session'
import { canArrangeHours, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { Button, ButtonLink, ConfirmDialog } from '../../../shared/ui'
import { SessionGrid } from './SessionGrid'

function errorText(error: unknown): string | null {
  if (!error) return null
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

/** Les chevauchements : un avertissement, l'horaire est enregistré (US-016, décision 4). */
function Warnings({ warnings }: { warnings: readonly ScheduleWarning[] }) {
  if (warnings.length === 0) return null
  return (
    <div role="status" className="mb-3 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
      <p className="font-medium">Horaire enregistré, mais attention aux chevauchements :</p>
      <ul className="mt-1 list-disc pl-5">
        {warnings.map((w, i) => (
          <li key={i}>
            {w.sameSession ? 'Dans cette session' : `Le même formateur est déjà pris : ${w.trainingTitle}${w.sessionLabel ? ` (${w.sessionLabel})` : ''}`}
            {' — '}
            {formatDayLong(w.day)}, {formatTime(w.startsAt)} – {formatTime(w.endsAt)}
            {!w.sameSession && (
              <>
                {' '}
                <ButtonLink to={`/sessions/${w.sessionId}`} variant="ghost" size="sm" className="!py-0">
                  Voir
                </ButtonLink>
              </>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}

/** Les anciens horaires qui ne tombent pas sur la grille (US-035, décision 3). */
function OffGrid({ blocks, canArrange, onRemove }: { blocks: readonly ScheduleBlock[]; canArrange: boolean; onRemove: (b: ScheduleBlock) => void }) {
  if (blocks.length === 0) return null
  return (
    <div className="mt-4">
      <h3 className="text-sm font-semibold text-brand-900">Hors de la grille</h3>
      <p className="text-sm text-brand-700">
        Ces anciens horaires ne tombent pas sur la grille (au quart d’heure, ou hors de 7 h – 17 h) : ils restent tels quels.
      </p>
      <ul className="mt-1 space-y-1" aria-label="Horaires hors de la grille">
        {[...blocks].sort((a, b) => (a.day + a.startsAt).localeCompare(b.day + b.startsAt)).map((block) => (
          <li key={block.id} className="text-sm text-brand-900">
            <span className="first-letter:uppercase">{formatDayLong(block.day)}</span>, {formatTime(block.startsAt)} – {formatTime(block.endsAt)}
            {' · '}
            {block.moduleTitle ? `${block.moduleTitle} · ${block.trainerName ?? 'Formateur à désigner'}` : 'Sans module'}
            {canArrange && (
              <Button variant="danger-ghost" size="sm" className="ml-2 !py-0" onClick={() => onRemove(block)}>
                Retirer
              </Button>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}

/** La section « Horaires » d'une session (US-016), en grille depuis US-035. */
export function HoursSection({ session, viewer }: { session: TrainingSession; viewer: Viewer }) {
  const queryClient = useQueryClient()
  const key = ['schedule-blocks', session.id]
  const [warnings, setWarnings] = useState<ScheduleWarning[]>([])
  const [removing, setRemoving] = useState<ScheduleBlock | null>(null)
  const blocks = useQuery({ queryKey: key, queryFn: () => fetchScheduleBlocks(session.id) })
  const modules = useQuery({ queryKey: ['modules', session.trainingId], queryFn: () => fetchModules(session.trainingId) })
  const canArrange = canArrangeHours(viewer.roles) && session.status !== 'failed' && !session.deletedAt

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: key })
    void queryClient.invalidateQueries({ queryKey: ['history', 'training_sessions', session.id] })
  }
  const done = (result: { warnings: ScheduleWarning[] }) => {
    setWarnings(result.warnings)
    refresh()
  }
  const add = useMutation({
    mutationFn: ({ placement, moduleId }: { placement: Placement; moduleId: string | null }) =>
      addScheduleBlock(session.id, { ...placement, moduleId }),
    onSuccess: done,
  })
  const update = useMutation({
    mutationFn: ({ block, placement }: { block: ScheduleBlock; placement: Placement }) =>
      updateScheduleBlock(block.id, { ...placement, moduleId: block.moduleId }),
    // L'horaire reste où on l'a posé pendant l'enregistrement ; un refus le remet en place.
    onMutate: ({ block, placement }) => {
      queryClient.setQueryData<ScheduleBlock[]>(key, (old) => old?.map((b) => (b.id === block.id ? { ...b, ...placement } : b)))
    },
    onSuccess: done,
    onError: refresh,
  })
  const remove = useMutation({
    mutationFn: (block: ScheduleBlock) => removeScheduleBlock(block.id),
    onSuccess: () => {
      setRemoving(null)
      refresh()
    },
  })
  const error = errorText(add.error ?? update.error)
  const reset = () => {
    add.reset()
    update.reset()
    setWarnings([])
  }

  return (
    <section aria-labelledby="horaires" className="mt-8">
      <h2 id="horaires" className="mb-3 font-semibold text-brand-900">Horaires</h2>
      {error && <p role="alert" className="mb-3 text-sm font-medium text-red-700">{error}</p>}
      <Warnings warnings={warnings} />
      {blocks.data && (
        <>
          {blocks.data.length === 0 && <p className="mb-3 text-brand-900">Aucun horaire pour l’instant.</p>}
          <SessionGrid
            session={session}
            blocks={blocks.data}
            modules={modules.data ?? []}
            canArrange={canArrange}
            actions={{
              add: (placement, moduleId) => { reset(); add.mutate({ placement, moduleId }) },
              update: (block, placement) => { reset(); update.mutate({ block, placement }) },
              remove: (block) => { remove.reset(); setRemoving(block) },
            }}
          />
          <OffGrid blocks={blocks.data.filter((b) => !isOnGrid(b))} canArrange={canArrange} onRemove={(block) => { remove.reset(); setRemoving(block) }} />
        </>
      )}
      <ConfirmDialog
        open={removing !== null}
        title={removing ? `Retirer l’horaire du ${formatDayLong(removing.day)}, de ${formatTime(removing.startsAt)} à ${formatTime(removing.endsAt)} ?` : ''}
        confirmLabel="Retirer"
        danger
        pending={remove.isPending}
        error={errorText(remove.error)}
        onConfirm={() => removing && remove.mutate(removing)}
        onCancel={() => setRemoving(null)}
      >
        L’horaire disparaît de la grille ; l’historique de la session le garde.
      </ConfirmDialog>
    </section>
  )
}
