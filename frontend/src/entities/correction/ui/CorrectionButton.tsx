import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { ApiError } from '../../../shared/api'
import { MY_CORRECTIONS_KEY, createCorrection, fetchMyCorrections } from '../api/corrections'
import { TEXT_MAX, type CorrectionKind, type CorrectionOption } from '../model/correction'

const inputClass = 'mt-1 w-full rounded-md border border-brand-100 px-3 py-2'
const labelClass = 'block text-sm font-medium text-brand-900'

/** « Demander une correction » (US-021) : sur une fiche, ou sous un module ou
 *  une session du formateur. `options` : ce que la demande peut viser, la
 *  fiche d'abord ; `subject` : la fiche sous laquelle elle se range, pour le
 *  rappel « demande en attente » (décision 6). */
export function CorrectionButton({
  options, subject, compact = false,
}: {
  options: readonly CorrectionOption[]
  subject: { type: string; id: string }
  compact?: boolean
}) {
  const queryClient = useQueryClient()
  const mine = useQuery({ queryKey: MY_CORRECTIONS_KEY, queryFn: fetchMyCorrections })
  const [open, setOpen] = useState(false)
  const [target, setTarget] = useState(0)
  const [kind, setKind] = useState<CorrectionKind>('modification')
  const [text, setText] = useState('')
  const [sent, setSent] = useState(false)
  const mutation = useMutation({
    mutationFn: () => createCorrection(options[target].type, options[target].id, kind, text),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: MY_CORRECTIONS_KEY })
      void queryClient.invalidateQueries({ queryKey: ['history', subject.type, subject.id] })
      setOpen(false)
      setText('')
      setSent(true)
    },
  })
  const pending = (mine.data ?? []).filter((r) => r.status === 'pending' && r.subjectType === subject.type && r.subjectId === subject.id)
  const name = `correction-kind-${subject.id}`

  return (
    <div className={compact ? 'mt-2' : 'mt-4'}>
      {pending.length > 0 && (
        <p className="mb-2 rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900">
          Vous avez {pending.length > 1 ? `${pending.length} demandes` : 'une demande'} de correction en attente sur cette fiche.
        </p>
      )}
      {sent && !open && (
        <p role="status" className="mb-2 text-sm font-medium text-brand-900">
          Demande envoyée à l'administrateur informatique. Suivez-la dans « Mes demandes de correction ».
        </p>
      )}
      {!open ? (
        <button
          type="button"
          className={compact ? 'text-sm font-medium text-brand-700 underline' : 'rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50'}
          onClick={() => { setOpen(true); setSent(false) }}
        >
          Demander une correction
        </button>
      ) : (
        <form
          className="space-y-3 rounded-md border border-brand-100 p-4"
          aria-label="Demander une correction"
          noValidate
          onSubmit={(e: FormEvent) => { e.preventDefault(); mutation.mutate() }}
        >
          {options.length > 1 ? (
            <label className={labelClass}>
              Concerne
              <select className={inputClass} value={target} onChange={(e) => setTarget(Number(e.target.value))}>
                {options.map((o, i) => (
                  <option key={`${o.type}-${o.id}`} value={i}>
                    {o.label}
                  </option>
                ))}
              </select>
            </label>
          ) : (
            <p className="text-sm text-brand-900">Concerne : {options[0]?.label}</p>
          )}
          <fieldset>
            <legend className="text-sm font-medium text-brand-900">Demande</legend>
            <div className="mt-1 flex gap-4 text-sm text-brand-900">
              <label className="flex items-center gap-2">
                <input type="radio" name={name} checked={kind === 'modification'} onChange={() => setKind('modification')} />
                Modification
              </label>
              <label className="flex items-center gap-2">
                <input type="radio" name={name} checked={kind === 'deletion'} onChange={() => setKind('deletion')} />
                Suppression
              </label>
            </div>
          </fieldset>
          <label className={labelClass}>
            Ce qui est faux, et ce qu'il faut à la place
            <textarea className={inputClass} rows={3} maxLength={TEXT_MAX} value={text} onChange={(e) => { setText(e.target.value); mutation.reset() }} />
          </label>
          <div className="flex flex-wrap gap-3">
            <button type="submit" disabled={mutation.isPending} className="rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:opacity-60">
              Envoyer la demande
            </button>
            <button type="button" className="rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50" onClick={() => setOpen(false)}>
              Annuler
            </button>
          </div>
          {mutation.error && (
            <p role="alert" className="text-sm font-medium text-red-700">
              {mutation.error instanceof ApiError ? mutation.error.message : 'Le serveur ne répond pas.'}
            </p>
          )}
        </form>
      )}
    </div>
  )
}
