import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent, type ReactNode } from 'react'
import { ApiError } from '../../../shared/api'
import { deleteRecord, restoreRecord, type DeletableType } from '../api/deletions'
import { TEXT_MAX } from '../model/correction'

const inputClass = 'mt-1 w-full rounded-md border border-brand-100 px-3 py-2'

function errorText(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

/** Supprimer une fiche, ou la restaurer, avec un motif (US-023) : l'administrateur seul. */
function ReasonAction({
  label, confirmLabel, run, onDone, compact,
}: {
  label: string
  confirmLabel: string
  run: (reason: string) => Promise<void>
  onDone: () => void
  compact?: boolean
}) {
  const [open, setOpen] = useState(false)
  const [reason, setReason] = useState('')
  const mutation = useMutation({ mutationFn: () => run(reason), onSuccess: () => { setOpen(false); setReason(''); onDone() } })
  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className={compact ? 'text-sm font-medium text-red-800 underline' : 'rounded-md border border-red-200 px-4 py-2 text-sm font-medium text-red-800 hover:bg-red-50'}
      >
        {label}
      </button>
    )
  }
  return (
    <form
      className="mt-2 space-y-2 rounded-md border border-red-200 p-3"
      aria-label={label}
      noValidate
      onSubmit={(e: FormEvent) => { e.preventDefault(); mutation.mutate() }}
    >
      <label className="block text-sm font-medium text-brand-900">
        Motif
        <input className={inputClass} maxLength={TEXT_MAX} value={reason} onChange={(e) => { setReason(e.target.value); mutation.reset() }} />
      </label>
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={mutation.isPending} className="rounded-md bg-red-700 px-4 py-2 text-sm font-medium text-white hover:bg-red-600 disabled:opacity-60">
          {confirmLabel}
        </button>
        <button type="button" className="rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50" onClick={() => setOpen(false)}>
          Annuler
        </button>
      </div>
      {mutation.error && <p role="alert" className="text-sm font-medium text-red-700">{errorText(mutation.error)}</p>}
    </form>
  )
}

export function DeleteRecordButton({ type, id, label = 'Supprimer', onDone, compact }: {
  type: DeletableType
  id: string
  label?: string
  onDone: () => void
  compact?: boolean
}) {
  return <ReasonAction label={label} confirmLabel="Supprimer" run={(reason) => deleteRecord(type, id, reason)} onDone={onDone} compact={compact} />
}

export function RestoreRecordButton({ type, id, onDone }: { type: DeletableType; id: string; onDone: () => void }) {
  return <ReasonAction label="Restaurer" confirmLabel="Restaurer" run={(reason) => restoreRecord(type, id, reason)} onDone={onDone} />
}

/** Le bandeau d'une fiche supprimée, que seul l'administrateur ouvre (US-023). */
export function DeletedBanner({ deletedAt, reason, children }: { deletedAt: string; reason: string | null | undefined; children?: ReactNode }) {
  return (
    <div role="status" className="mb-4 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900">
      <p className="font-medium">
        Fiche supprimée le {new Intl.DateTimeFormat('fr-FR').format(new Date(deletedAt))}
        {reason ? ` : ${reason}` : ''}
      </p>
      <p>Elle n'apparaît plus dans les listes. Vous seul la voyez encore.</p>
      {children}
    </div>
  )
}

/** Sur la fiche, pour l'administrateur : « Supprimer », ou le bandeau et
 *  « Restaurer » si elle est supprimée (US-023). `refresh` : recharger la fiche
 *  et son historique. */
export function RecordDeletion({ type, id, deletedAt, reason, refresh }: {
  type: DeletableType
  id: string
  deletedAt: string | null | undefined
  reason: string | null | undefined
  refresh: () => void
}) {
  if (deletedAt) {
    return (
      <DeletedBanner deletedAt={deletedAt} reason={reason}>
        <div className="mt-2">
          <RestoreRecordButton type={type} id={id} onDone={refresh} />
        </div>
      </DeletedBanner>
    )
  }
  return (
    <div className="mt-4">
      <DeleteRecordButton type={type} id={id} label="Supprimer la fiche" onDone={refresh} />
    </div>
  )
}
