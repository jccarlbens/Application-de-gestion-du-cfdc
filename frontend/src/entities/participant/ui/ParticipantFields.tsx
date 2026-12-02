import { useState } from 'react'
import { NAME_MAX, TEXT_MAX, countryOptions, type ParticipantInput } from '../model/participant'

const inputClass = 'mt-1 w-full rounded-md border border-brand-100 px-3 py-2'
const labelClass = 'block text-sm font-medium text-brand-900'
const primary = 'rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:opacity-60'
const secondary = 'rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50'

/** Les champs d'une fiche de participant, à placer dans un formulaire :
 *  l'inscription (US-018) et la correction par l'administrateur (US-019). */
export function ParticipantFields({
  value, onChange, pending, submitLabel, pendingLabel, onCancel,
}: {
  value: ParticipantInput
  onChange: (v: ParticipantInput) => void
  pending: boolean
  submitLabel: string
  pendingLabel: string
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
          {pending ? pendingLabel : submitLabel}
        </button>
        <button type="button" className={secondary} onClick={onCancel}>
          Annuler
        </button>
      </div>
    </div>
  )
}

