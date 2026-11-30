import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { fetchModules, type Module } from '../../../entities/training'
import {
  QUARTER_HOURS,
  addSessionSlots,
  fetchSessionSlots,
  formatDayLong,
  formatTime,
  removeSessionSlot,
  slotsByDay,
  updateSessionSlot,
  type SessionSlot,
  type SlotWarning,
  type TrainingSession,
} from '../../../entities/training-session'
import { canArrangeHours, isAdmin, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { ConfirmDialog } from '../../../shared/ui'

const inputClass = 'mt-1 w-full rounded-md border border-brand-100 px-3 py-2'
const primary = 'rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:opacity-60'
const secondary = 'rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50'

function errorText(error: unknown): string | null {
  if (!error) return null
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

function useRefresh(sessionId: string) {
  const queryClient = useQueryClient()
  return () => {
    void queryClient.invalidateQueries({ queryKey: ['session-slots', sessionId] })
    void queryClient.invalidateQueries({ queryKey: ['history', 'training_sessions', sessionId] })
  }
}

function HourSelect({ label, value, onChange }: { label: string; value: string; onChange: (v: string) => void }) {
  return (
    <label className="block text-sm font-medium text-brand-900">
      {label}
      <select className={inputClass} value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">—</option>
        {QUARTER_HOURS.map((h) => (
          <option key={h} value={`${h}:00`}>
            {formatTime(h)}
          </option>
        ))}
      </select>
    </label>
  )
}

function ModuleSelect({ value, modules, onChange }: { value: string; modules: readonly Module[]; onChange: (v: string) => void }) {
  return (
    <label className="block text-sm font-medium text-brand-900">
      Module <span className="font-normal">(facultatif)</span>
      <select className={inputClass} value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Sans module</option>
        {modules.map((m) => (
          <option key={m.id} value={m.id}>
            {m.title}
          </option>
        ))}
      </select>
    </label>
  )
}

/** Les chevauchements : un avertissement, le créneau est enregistré (US-016, décision 4). */
function Warnings({ warnings }: { warnings: readonly SlotWarning[] }) {
  if (warnings.length === 0) return null
  return (
    <div role="status" className="mt-3 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
      <p className="font-medium">Créneau enregistré, mais attention aux chevauchements :</p>
      <ul className="mt-1 list-disc pl-5">
        {warnings.map((w, i) => (
          <li key={i}>
            {w.sameSession ? 'Dans cette session' : `Le même formateur est déjà pris : ${w.trainingTitle}${w.sessionLabel ? ` (${w.sessionLabel})` : ''}`}
            {' — '}
            {formatDayLong(w.day)}, {formatTime(w.startsAt)} – {formatTime(w.endsAt)}
            {!w.sameSession && (
              <>
                {' '}
                <Link to={`/sessions/${w.sessionId}`} className="underline">
                  voir
                </Link>
              </>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}

function AddSlotForm({ session, modules, onDone }: { session: TrainingSession; modules: readonly Module[]; onDone: (w: SlotWarning[]) => void }) {
  const refresh = useRefresh(session.id)
  const [day, setDay] = useState(session.startsOn)
  const [repeat, setRepeat] = useState(false)
  const [until, setUntil] = useState(session.endsOn)
  const [weekdaysOnly, setWeekdaysOnly] = useState(true)
  const [startsAt, setStartsAt] = useState('08:00:00')
  const [endsAt, setEndsAt] = useState('12:00:00')
  const [moduleId, setModuleId] = useState('')
  const mutation = useMutation({
    mutationFn: () => addSessionSlots(session.id, { day, until: repeat ? until : '', weekdaysOnly: repeat && weekdaysOnly, startsAt, endsAt, moduleId }),
    onSuccess: (result) => {
      refresh()
      onDone(result.warnings)
    },
  })
  const error = errorText(mutation.error)
  return (
    <form onSubmit={(e: FormEvent) => { e.preventDefault(); mutation.mutate() }} noValidate className="mt-4 space-y-3 rounded-md border border-brand-100 p-4" aria-label="Ajouter un créneau">
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm font-medium text-brand-900">
          {repeat ? 'Du' : 'Date'}
          <input type="date" className={inputClass} min={session.startsOn} max={session.endsOn} value={day} onChange={(e) => { setDay(e.target.value); mutation.reset() }} />
        </label>
        {repeat && (
          <label className="block text-sm font-medium text-brand-900">
            Au
            <input type="date" className={inputClass} min={day} max={session.endsOn} value={until} onChange={(e) => { setUntil(e.target.value); mutation.reset() }} />
          </label>
        )}
      </div>
      <div className="flex flex-wrap gap-4 text-sm text-brand-900">
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={repeat} onChange={(e) => setRepeat(e.target.checked)} />
          Répéter chaque jour
        </label>
        {repeat && (
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={weekdaysOnly} onChange={(e) => setWeekdaysOnly(e.target.checked)} />
            Jours ouvrables seulement
          </label>
        )}
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <HourSelect label="De" value={startsAt} onChange={(v) => { setStartsAt(v); mutation.reset() }} />
        <HourSelect label="À" value={endsAt} onChange={(v) => { setEndsAt(v); mutation.reset() }} />
      </div>
      <ModuleSelect value={moduleId} modules={modules} onChange={setModuleId} />
      {error && <p role="alert" className="text-sm font-medium text-red-700">{error}</p>}
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={mutation.isPending} className={primary}>Enregistrer</button>
        <button type="button" onClick={() => onDone([])} className={secondary}>Annuler</button>
      </div>
    </form>
  )
}

function EditSlotForm({ slot, modules, onDone }: { slot: SessionSlot; modules: readonly Module[]; onDone: (w: SlotWarning[]) => void }) {
  const refresh = useRefresh(slot.sessionId)
  const [day, setDay] = useState(slot.day)
  const [startsAt, setStartsAt] = useState(slot.startsAt)
  const [endsAt, setEndsAt] = useState(slot.endsAt)
  const [moduleId, setModuleId] = useState(slot.moduleId ?? '')
  const mutation = useMutation({
    mutationFn: () => updateSessionSlot(slot.id, { day, startsAt, endsAt, moduleId }),
    onSuccess: (result) => {
      refresh()
      onDone(result.warnings)
    },
  })
  const error = errorText(mutation.error)
  return (
    <form onSubmit={(e: FormEvent) => { e.preventDefault(); mutation.mutate() }} noValidate className="mt-2 space-y-3 rounded-md border border-brand-100 p-3" aria-label="Modifier le créneau">
      <label className="block text-sm font-medium text-brand-900">
        Date
        <input type="date" className={inputClass} value={day} onChange={(e) => setDay(e.target.value)} />
      </label>
      <div className="grid gap-4 sm:grid-cols-2">
        <HourSelect label="De" value={startsAt} onChange={setStartsAt} />
        <HourSelect label="À" value={endsAt} onChange={setEndsAt} />
      </div>
      <ModuleSelect value={moduleId} modules={modules} onChange={setModuleId} />
      {error && <p role="alert" className="text-sm font-medium text-red-700">{error}</p>}
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={mutation.isPending} className={primary}>Enregistrer</button>
        <button type="button" onClick={() => onDone([])} className={secondary}>Annuler</button>
      </div>
    </form>
  )
}

function SlotLine({ slot, admin, modules, onWarnings }: { slot: SessionSlot; admin: boolean; modules: readonly Module[]; onWarnings: (w: SlotWarning[]) => void }) {
  const refresh = useRefresh(slot.sessionId)
  const [editing, setEditing] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const remove = useMutation({ mutationFn: () => removeSessionSlot(slot.id), onSuccess: refresh })
  return (
    <li className="text-sm">
      <span className="font-medium text-brand-900">
        {formatTime(slot.startsAt)} – {formatTime(slot.endsAt)}
      </span>
      {slot.moduleTitle && <span className="text-brand-900"> · {slot.moduleTitle}</span>}
      <span className="text-brand-700"> · {slot.moduleTitle ? (slot.trainerName ?? 'Formateur à désigner') : 'Sans module'}</span>
      {admin && !editing && (
        <>
          <button type="button" className="ml-3 text-brand-700 underline" onClick={() => setEditing(true)}>Modifier</button>
          <button type="button" className="ml-3 text-brand-700 underline" onClick={() => setConfirming(true)}>Retirer</button>
        </>
      )}
      {editing && <EditSlotForm slot={slot} modules={modules} onDone={(w) => { setEditing(false); onWarnings(w) }} />}
      <ConfirmDialog
        open={confirming}
        title={`Retirer le créneau de ${formatTime(slot.startsAt)} à ${formatTime(slot.endsAt)} ?`}
        confirmLabel="Retirer"
        danger
        pending={remove.isPending}
        error={errorText(remove.error)}
        onConfirm={() => remove.mutate(undefined, { onSuccess: () => setConfirming(false) })}
        onCancel={() => setConfirming(false)}
      >
        Le créneau disparaît des horaires ; l'historique de la session le garde.
      </ConfirmDialog>
    </li>
  )
}

/** La section « Horaires » d'une session (US-016). */
export function HoursSection({ session, viewer }: { session: TrainingSession; viewer: Viewer }) {
  const [adding, setAdding] = useState(false)
  const [warnings, setWarnings] = useState<SlotWarning[]>([])
  const slots = useQuery({ queryKey: ['session-slots', session.id], queryFn: () => fetchSessionSlots(session.id) })
  const modules = useQuery({ queryKey: ['modules', session.trainingId], queryFn: () => fetchModules(session.trainingId) })
  const canAdd = canArrangeHours(viewer.roles) && session.status !== 'cancelled'
  const admin = isAdmin(viewer.roles) && session.status !== 'cancelled'
  return (
    <section aria-labelledby="horaires" className="mt-8">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <h2 id="horaires" className="font-semibold text-brand-900">Horaires</h2>
        {canAdd && !adding && (
          <button type="button" className={secondary} onClick={() => { setAdding(true); setWarnings([]) }}>Ajouter un créneau</button>
        )}
      </div>
      <Warnings warnings={warnings} />
      {adding && <AddSlotForm session={session} modules={modules.data ?? []} onDone={(w) => { setAdding(false); setWarnings(w) }} />}
      {slots.data && slots.data.length === 0 && !adding && <p className="text-brand-900">Aucun créneau pour l'instant.</p>}
      {slots.data && slots.data.length > 0 && (
        <ol className="mt-3 space-y-3">
          {slotsByDay(slots.data).map((group) => (
            <li key={group.day}>
              <h3 className="text-sm font-semibold text-brand-700 first-letter:uppercase">{formatDayLong(group.day)}</h3>
              <ul className="mt-1 space-y-1 border-l-2 border-brand-50 pl-3">
                {group.slots.map((slot) => (
                  <SlotLine key={slot.id} slot={slot} admin={admin} modules={modules.data ?? []} onWarnings={setWarnings} />
                ))}
              </ul>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
