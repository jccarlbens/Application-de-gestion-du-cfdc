import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef, useState, type FormEvent } from 'react'
import {
  EMPTY_PARTICIPANT,
  NAME_MAX,
  SEARCH_MIN,
  TEXT_MAX,
  activeEnrollments,
  countryOptions,
  enrollKnown,
  enrollNew,
  fetchEnrollments,
  formatNif,
  formatPhone,
  fullName,
  lookupParticipant,
  searchParticipants,
  withdrawEnrollment,
  type Enrollment,
  type Participant,
  type ParticipantInput,
} from '../../../entities/participant'
import type { TrainingSession } from '../../../entities/training-session'
import { canEnroll, isAdmin, seesPersonalData, type Viewer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'

const inputClass = 'mt-1 w-full rounded-md border border-brand-100 px-3 py-2'
const labelClass = 'block text-sm font-medium text-brand-900'
const primary = 'rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:opacity-60'
const secondary = 'rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50'

function errorText(error: unknown): string | null {
  if (!error) return null
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

function enrollmentsKey(sessionId: string) {
  return ['enrollments', sessionId] as const
}

function useRefresh(sessionId: string) {
  const queryClient = useQueryClient()
  return () => {
    void queryClient.invalidateQueries({ queryKey: enrollmentsKey(sessionId) })
    void queryClient.invalidateQueries({ queryKey: ['history', 'training_sessions', sessionId] })
  }
}

/** « Interne — Sûreté » ou « Externe — Digicel », puis la fonction. */
function describe(p: Participant): string {
  return `${p.isExternal ? 'Externe' : 'Interne'} — ${p.organization} · ${p.jobTitle}`
}

/** Une personne trouvée, à confirmer : jamais ses numéros (US-018, Q1). */
function Candidate({ person, pending, onEnroll }: { person: Participant; pending: boolean; onEnroll: () => void }) {
  return (
    <li className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-brand-100 px-3 py-2">
      <span>
        <span className="font-medium text-brand-900">{fullName(person)}</span>
        <span className="block text-sm text-brand-700">{describe(person)}</span>
      </span>
      <button type="button" className={primary} disabled={pending} onClick={onEnroll}>
        Inscrire
      </button>
    </li>
  )
}

function ParticipantForm({
  value, onChange, pending, onCancel,
}: {
  value: ParticipantInput
  onChange: (v: ParticipantInput) => void
  pending: boolean
  onCancel: () => void
}) {
  const [countries] = useState(countryOptions)
  const set = <K extends keyof ParticipantInput>(key: K, v: ParticipantInput[K]) => onChange({ ...value, [key]: v })
  return (
    <div className="space-y-3">
      <div className="grid gap-4 sm:grid-cols-2">
        <label className={labelClass}>
          Nom
          <input className={inputClass} maxLength={NAME_MAX} value={value.lastName} onChange={(e) => set('lastName', e.target.value)} />
        </label>
        <label className={labelClass}>
          Prénom
          <input className={inputClass} maxLength={NAME_MAX} value={value.firstName} onChange={(e) => set('firstName', e.target.value)} />
        </label>
        <label className={labelClass}>
          Fonction
          <input className={inputClass} maxLength={TEXT_MAX} value={value.jobTitle} onChange={(e) => set('jobTitle', e.target.value)} />
        </label>
        <fieldset>
          <legend className="text-sm font-medium text-brand-900">Participant</legend>
          <div className="mt-2 flex gap-4 text-sm text-brand-900">
            <label className="flex items-center gap-2">
              <input type="radio" name="is-external" checked={!value.isExternal} onChange={() => set('isExternal', false)} />
              Interne à l'AAN
            </label>
            <label className="flex items-center gap-2">
              <input type="radio" name="is-external" checked={value.isExternal} onChange={() => set('isExternal', true)} />
              Externe
            </label>
          </div>
        </fieldset>
        <label className={`${labelClass} sm:col-span-2`}>
          {value.isExternal ? 'Entreprise' : 'Service'}
          <input className={inputClass} maxLength={TEXT_MAX} value={value.organization} onChange={(e) => set('organization', e.target.value)} />
        </label>
        <label className={labelClass}>
          NIF <span className="font-normal">(000-000-000-0)</span>
          <input className={inputClass} inputMode="numeric" autoComplete="off" value={value.nif} onChange={(e) => set('nif', e.target.value)} />
        </label>
        <label className={labelClass}>
          CIN <span className="font-normal">(10 chiffres)</span>
          <input className={inputClass} inputMode="numeric" autoComplete="off" value={value.cin} onChange={(e) => set('cin', e.target.value)} />
        </label>
      </div>
      <p className="text-sm text-brand-700">Le NIF ou le CIN : au moins l'un des deux.</p>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className={labelClass}>
          Pays du téléphone
          <select className={inputClass} value={value.phoneCountry} onChange={(e) => set('phoneCountry', e.target.value)}>
            {countries.map((c) => (
              <option key={c.code} value={c.code}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        <label className={labelClass}>
          Téléphone <span className="font-normal">(facultatif)</span>
          <input className={inputClass} type="tel" autoComplete="off" value={value.phone} onChange={(e) => set('phone', e.target.value)} />
        </label>
      </div>
      <div className="flex flex-wrap gap-3">
        <button type="submit" className={primary} disabled={pending}>
          {pending ? 'Inscription…' : 'Enregistrer et inscrire'}
        </button>
        <button type="button" className={secondary} onClick={onCancel}>
          Annuler
        </button>
      </div>
    </div>
  )
}

/** Inscrire : retrouver la personne (numéro ou nom), sinon remplir sa fiche.
 *  Le formulaire se vide après chaque inscription, pour enchaîner une liste. */
function EnrollForm({ session, enrolled }: { session: TrainingSession; enrolled: ReadonlySet<string> }) {
  const refresh = useRefresh(session.id)
  const [kind, setKind] = useState<'nif' | 'cin'>('cin')
  const [number, setNumber] = useState('')
  const [query, setQuery] = useState('')
  const [found, setFound] = useState<Participant | null | undefined>(undefined)
  const [draft, setDraft] = useState<ParticipantInput | null>(null)
  const [done, setDone] = useState<string | null>(null)
  const firstField = useRef<HTMLInputElement>(null)

  const search = useQuery({
    queryKey: ['participants', 'search', query.trim()],
    queryFn: () => searchParticipants(query.trim()),
    enabled: query.trim().length >= SEARCH_MIN,
  })
  const lookup = useMutation({ mutationFn: () => lookupParticipant(kind, number), onSuccess: setFound })
  const reset = (message: string) => {
    setNumber('')
    setQuery('')
    setFound(undefined)
    setDraft(null)
    setDone(message)
    lookup.reset()
    refresh()
    firstField.current?.focus()
  }
  const known = useMutation({
    mutationFn: (person: Participant) => enrollKnown(session.id, person.id),
    onSuccess: (e) => reset(`${fullName(e.participant)} est inscrit·e.`),
  })
  const created = useMutation({
    mutationFn: (input: ParticipantInput) => enrollNew(session.id, input),
    onSuccess: (e) => reset(`${fullName(e.participant)} est enregistré·e et inscrit·e.`),
  })
  const clear = () => {
    setDone(null)
    known.reset()
    created.reset()
  }
  const startNew = () => {
    clear()
    setDraft({ ...EMPTY_PARTICIPANT, [kind]: number })
  }
  const candidates = (search.data ?? []).filter((p) => !enrolled.has(p.id))
  const error = errorText(lookup.error) ?? errorText(known.error) ?? errorText(created.error)

  return (
    <div className="mt-4 rounded-md border border-brand-100 p-4" aria-label="Inscrire un participant" role="group">
      <h3 className="font-medium text-brand-900">Inscrire un participant</h3>
      {done && <p role="status" className="mt-2 rounded-md bg-brand-50 px-3 py-2 text-sm font-medium text-brand-900">{done}</p>}
      {draft === null ? (
        <>
          <form
            className="mt-3 flex flex-wrap items-end gap-3"
            onSubmit={(e: FormEvent) => { e.preventDefault(); clear(); lookup.mutate() }}
            noValidate
          >
            <label className={labelClass}>
              Numéro
              <select className={inputClass} value={kind} onChange={(e) => { setKind(e.target.value as 'nif' | 'cin'); setFound(undefined) }}>
                <option value="cin">CIN</option>
                <option value="nif">NIF</option>
              </select>
            </label>
            <label className={`${labelClass} min-w-48 flex-1`}>
              {kind === 'nif' ? 'NIF de la personne' : 'CIN de la personne'}
              <input
                ref={firstField}
                className={inputClass}
                inputMode="numeric"
                autoComplete="off"
                value={number}
                onChange={(e) => { setNumber(e.target.value); setFound(undefined); lookup.reset() }}
              />
            </label>
            <button type="submit" className={secondary} disabled={lookup.isPending || !number.trim()}>
              Chercher
            </button>
          </form>
          {found && (
            <ul className="mt-3" aria-label="Personne trouvée">
              {enrolled.has(found.id) ? (
                <li className="text-sm text-brand-900">{fullName(found)} est déjà inscrit·e à cette session.</li>
              ) : (
                <Candidate person={found} pending={known.isPending} onEnroll={() => known.mutate(found)} />
              )}
            </ul>
          )}
          {found === null && (
            <p className="mt-3 text-sm text-brand-900">
              Personne n'a ce numéro.{' '}
              <button type="button" className="font-medium text-brand-700 underline" onClick={startNew}>
                Remplir sa fiche
              </button>
            </p>
          )}
          <label className={`${labelClass} mt-4`}>
            Ou chercher par nom
            <input className={inputClass} value={query} onChange={(e) => { setQuery(e.target.value); clear() }} placeholder="Au moins 2 lettres" />
          </label>
          {query.trim().length >= SEARCH_MIN && search.data && (
            candidates.length === 0 ? (
              <p className="mt-2 text-sm text-brand-900">Aucune personne à inscrire sous ce nom.</p>
            ) : (
              <ul className="mt-2 space-y-2" aria-label="Personnes trouvées">
                {candidates.map((p) => (
                  <Candidate key={p.id} person={p} pending={known.isPending} onEnroll={() => known.mutate(p)} />
                ))}
              </ul>
            )
          )}
          <p className="mt-4 text-sm">
            <button type="button" className="font-medium text-brand-700 underline" onClick={startNew}>
              Nouvelle personne
            </button>
          </p>
        </>
      ) : (
        <form className="mt-3" onSubmit={(e: FormEvent) => { e.preventDefault(); clear(); created.mutate(draft) }} noValidate aria-label="Nouvelle personne">
          <ParticipantForm value={draft} onChange={(v) => { setDraft(v); created.reset() }} pending={created.isPending} onCancel={() => setDraft(null)} />
        </form>
      )}
      {error && <p role="alert" className="mt-3 text-sm font-medium text-red-700">{error}</p>}
    </div>
  )
}

function WithdrawForm({ enrollment, onDone }: { enrollment: Enrollment; onDone: () => void }) {
  const refresh = useRefresh(enrollment.sessionId)
  const [reason, setReason] = useState('')
  const mutation = useMutation({
    mutationFn: () => withdrawEnrollment(enrollment.id, reason),
    onSuccess: () => { refresh(); onDone() },
  })
  return (
    <form
      className="mt-2 space-y-2"
      onSubmit={(e: FormEvent) => { e.preventDefault(); mutation.mutate() }}
      noValidate
      aria-label={`Retirer ${fullName(enrollment.participant)}`}
    >
      <label className={labelClass}>
        Motif du retrait
        <input className={inputClass} value={reason} onChange={(e) => { setReason(e.target.value); mutation.reset() }} placeholder="Par exemple : absent" />
      </label>
      <div className="flex flex-wrap gap-3">
        <button type="submit" className={primary} disabled={mutation.isPending}>Retirer de la session</button>
        <button type="button" className={secondary} onClick={onDone}>Annuler</button>
      </div>
      {mutation.error && <p role="alert" className="text-sm font-medium text-red-700">{errorText(mutation.error)}</p>}
    </form>
  )
}

/** Les participants d'une session (US-018) : inscrits, donc réputés présents ;
 *  un absent est retiré avec un motif et disparaît de la liste. */
export function ParticipantsSection({ session, viewer }: { session: TrainingSession; viewer: Viewer }) {
  const rows = useQuery({ queryKey: enrollmentsKey(session.id), queryFn: () => fetchEnrollments(session.id) })
  const [withdrawing, setWithdrawing] = useState<string | null>(null)
  const admin = isAdmin(viewer.roles)
  const canAct = canEnroll(viewer.roles) && (session.status === 'planned' || (session.status === 'finished' && admin))
  const personal = seesPersonalData(viewer.roles)
  const active = activeEnrollments(rows.data ?? [])
  const count = active.length
  const expected = session.requestExpectedParticipants
  const countText = `${count} inscrit${count > 1 ? 's' : ''}${expected !== null ? ` sur ${expected} prévus` : ''}`

  return (
    <section aria-labelledby="participants" className="mt-8">
      <h2 id="participants" className="text-base font-semibold text-brand-900">Participants</h2>
      {rows.isPending && <p className="mt-2 text-brand-900">Chargement des participants…</p>}
      {rows.isError && <p role="alert" className="mt-2 font-medium text-red-700">{errorText(rows.error)}</p>}
      {rows.data && (
        <>
          <p className="mt-1 text-sm text-brand-700">{countText}. Une personne inscrite est réputée présente.</p>
          {session.status === 'finished' && !admin && canEnroll(viewer.roles) && (
            <p className="mt-1 text-sm text-brand-700">Session terminée : seul l'administrateur informatique peut encore inscrire ou retirer.</p>
          )}
          {active.length > 0 && (
            <ul className="mt-3 space-y-2" aria-label="Inscrits">
              {active.map((e) => (
                <li key={e.id} className="rounded-md border border-brand-50 px-3 py-2">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <p className="font-medium text-brand-900">{fullName(e.participant)}</p>
                      <p className="text-sm text-brand-700">{describe(e.participant)}</p>
                      {personal && (
                        <p className="text-sm text-brand-900">
                          {[
                            e.participant.nif && `NIF ${formatNif(e.participant.nif)}`,
                            e.participant.cin && `CIN ${e.participant.cin}`,
                            e.participant.phone && formatPhone(e.participant.phone),
                          ].filter(Boolean).join(' · ')}
                        </p>
                      )}
                      <p className="text-xs text-brand-700">Inscrit·e par {e.enrolledByName}</p>
                    </div>
                    {canAct && withdrawing !== e.id && (
                      <button type="button" className={secondary} onClick={() => setWithdrawing(e.id)}>
                        Retirer
                      </button>
                    )}
                  </div>
                  {withdrawing === e.id && <WithdrawForm enrollment={e} onDone={() => setWithdrawing(null)} />}
                </li>
              ))}
            </ul>
          )}
          {canAct && <EnrollForm session={session} enrolled={new Set(active.map((e) => e.participant.id))} />}
        </>
      )}
    </section>
  )
}
