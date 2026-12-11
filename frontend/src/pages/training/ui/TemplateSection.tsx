import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  TEMPLATE_DAYS,
  TEMPLATE_PAGE,
  addTemplateBlock,
  fetchModules,
  fetchScheduleTemplate,
  removeTemplateBlock,
  updateTemplateBlock,
  type TemplateBlock,
} from '../../../entities/training'
import { formatTime, isOnGrid, type Placement } from '../../../entities/training-session'
import { canRecordTraining, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { ConfirmDialog } from '../../../shared/ui'
import { ScheduleGrid } from '../../../widgets/schedule-grid'

const secondary = 'rounded-md border border-brand-100 px-3 py-1.5 text-sm font-medium text-brand-900 hover:bg-brand-50 disabled:opacity-50'
const LAST_PAGE = Math.ceil(TEMPLATE_DAYS / TEMPLATE_PAGE) - 1

/** Un horaire type, tel que la grille le place : son jour en clé de colonne. */
type GridTemplateBlock = TemplateBlock & { day: string }

function errorText(error: unknown): string | null {
  if (!error) return null
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

function inputOf(placement: Placement, moduleId: string | null) {
  return { dayNumber: Number(placement.day), startsAt: placement.startsAt, endsAt: placement.endsAt, moduleId }
}

/** La section « Horaire type » de la fiche d'une formation (US-036) : la même
 *  grille que celle d'une session, en jours numérotés, cinq à la fois. */
export function TemplateSection({ trainingId, deleted, viewer }: { trainingId: string; deleted: boolean; viewer: Viewer }) {
  const queryClient = useQueryClient()
  const key = ['schedule-template', trainingId]
  const [page, setPage] = useState(0)
  const [removing, setRemoving] = useState<GridTemplateBlock | null>(null)
  const template = useQuery({ queryKey: key, queryFn: () => fetchScheduleTemplate(trainingId) })
  const modules = useQuery({ queryKey: ['modules', trainingId], queryFn: () => fetchModules(trainingId) })
  const canArrange = canRecordTraining(viewer.roles) && !deleted

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: key })
    void queryClient.invalidateQueries({ queryKey: ['history', 'trainings', trainingId] })
  }
  const add = useMutation({
    mutationFn: ({ placement, moduleId }: { placement: Placement; moduleId: string | null }) =>
      addTemplateBlock(trainingId, inputOf(placement, moduleId)),
    onSuccess: refresh,
  })
  const update = useMutation({
    mutationFn: ({ block, placement }: { block: GridTemplateBlock; placement: Placement }) =>
      updateTemplateBlock(block.id, inputOf(placement, block.moduleId)),
    // L'horaire reste où on l'a posé pendant l'enregistrement ; un refus le remet en place.
    onMutate: ({ block, placement }) => {
      queryClient.setQueryData<TemplateBlock[]>(key, (old) =>
        old?.map((b) => (b.id === block.id ? { ...b, ...inputOf(placement, b.moduleId) } : b)),
      )
    },
    onSuccess: refresh,
    onError: refresh,
  })
  const remove = useMutation({
    mutationFn: (block: GridTemplateBlock) => removeTemplateBlock(block.id),
    onSuccess: () => {
      setRemoving(null)
      refresh()
    },
  })
  const error = errorText(add.error ?? update.error)
  const reset = () => {
    add.reset()
    update.reset()
  }

  const first = page * TEMPLATE_PAGE + 1
  const columns = Array.from({ length: TEMPLATE_PAGE }, (_, i) => first + i).map((n) => ({
    key: String(n), label: `Jour ${n}`, longLabel: `jour ${n}`, open: true,
  }))
  const blocks: GridTemplateBlock[] = (template.data ?? []).map((b) => ({ ...b, day: String(b.dayNumber) }))
  const lastUsed = Math.max(0, ...blocks.map((b) => b.dayNumber))

  return (
    <section aria-labelledby="horaire-type" className="mt-8">
      <h2 id="horaire-type" className="mb-1 font-semibold text-brand-900">Horaire type</h2>
      <p className="mb-3 text-sm text-brand-700">
        Il est recopié dans la session de chaque nouvelle demande de cette formation : le jour 1 tombe sur son premier jour du lundi au
        vendredi, le jour 2 sur le suivant, et ainsi de suite. Les sessions déjà créées ne changent pas.
      </p>
      {error && <p role="alert" className="mb-3 text-sm font-medium text-red-700">{error}</p>}
      {template.isError && <p role="alert" className="mb-3 text-sm font-medium text-red-700">{errorText(template.error)}</p>}
      {template.data && (
        <>
          {blocks.length === 0 && <p className="mb-3 text-brand-900">Aucun horaire type pour l’instant.</p>}
          {lastUsed > 0 && <p className="mb-3 text-sm text-brand-700">Il s’étend sur {lastUsed} jour{lastUsed > 1 ? 's' : ''} ouvrable{lastUsed > 1 ? 's' : ''}.</p>}
          <ScheduleGrid
            label={`Horaire type, jours ${first} à ${first + TEMPLATE_PAGE - 1}`}
            heading={`Jours ${first} à ${first + TEMPLATE_PAGE - 1}`}
            columns={columns}
            blocks={blocks.filter(isOnGrid)}
            modules={modules.data ?? []}
            canArrange={canArrange}
            actions={{
              add: (placement, moduleId) => { reset(); add.mutate({ placement, moduleId }) },
              update: (block, placement) => { reset(); update.mutate({ block, placement }) },
              remove: (block) => { remove.reset(); setRemoving(block) },
            }}
            toolbar={
              <>
                <button type="button" className={secondary} disabled={page === 0} onClick={() => setPage(page - 1)}>
                  Jours précédents
                </button>
                <button type="button" className={secondary} disabled={page === LAST_PAGE} onClick={() => setPage(page + 1)}>
                  Jours suivants
                </button>
              </>
            }
          />
        </>
      )}
      <ConfirmDialog
        open={removing !== null}
        title={removing ? `Retirer l’horaire du jour ${removing.dayNumber}, de ${formatTime(removing.startsAt)} à ${formatTime(removing.endsAt)} ?` : ''}
        confirmLabel="Retirer"
        danger
        pending={remove.isPending}
        error={errorText(remove.error)}
        onConfirm={() => removing && remove.mutate(removing)}
        onCancel={() => setRemoving(null)}
      >
        L’horaire disparaît de l’horaire type ; les sessions déjà créées ne changent pas, et l’historique de la formation le garde.
      </ConfirmDialog>
    </section>
  )
}
