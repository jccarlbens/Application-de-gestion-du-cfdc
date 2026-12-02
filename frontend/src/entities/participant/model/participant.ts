import { getCountries, getCountryCallingCode, parsePhoneNumberFromString, type CountryCode } from 'libphonenumber-js'

/** Une personne qui suit des formations (US-018). Le NIF, le CIN et le
 *  téléphone sont nuls pour les rôles qui ne les voient pas (PRD.md §7). */
export type Participant = {
  id: string
  lastName: string
  firstName: string
  jobTitle: string
  organization: string
  isExternal: boolean
  nif: string | null
  cin: string | null
  phone: string | null
}

/** Un participant dans une session : inscrit, donc réputé présent. */
export type Enrollment = {
  id: string
  sessionId: string
  participant: Participant
  enrolledByName: string
  enrolledAt: string
  withdrawnAt: string | null
  withdrawnByName: string | null
  withdrawalReason: string | null
}

export type ParticipantInput = {
  lastName: string
  firstName: string
  jobTitle: string
  organization: string
  isExternal: boolean
  nif: string
  cin: string
  phone: string
  phoneCountry: string
}

export const NAME_MAX = 100
export const TEXT_MAX = 150
export const SEARCH_MIN = 2
export const DEFAULT_COUNTRY = 'HT'

export const EMPTY_PARTICIPANT: ParticipantInput = {
  lastName: '', firstName: '', jobTitle: '', organization: '', isExternal: false,
  nif: '', cin: '', phone: '', phoneCountry: DEFAULT_COUNTRY,
}

/** « Joseph Marie » : le nom d'abord, comme sur les listes du CUFDC. */
export function fullName(p: Pick<Participant, 'lastName' | 'firstName'>): string {
  return `${p.lastName} ${p.firstName}`
}

/** Le NIF gardé en chiffres, affiché 000-000-000-0. */
export function formatNif(digits: string): string {
  return /^\d{10}$/.test(digits) ? `${digits.slice(0, 3)}-${digits.slice(3, 6)}-${digits.slice(6, 9)}-${digits.slice(9)}` : digits
}

/** Un numéro international (+50937001234), affiché à la manière de son pays. */
export function formatPhone(e164: string): string {
  return parsePhoneNumberFromString(e164)?.formatInternational() ?? e164
}

export type CountryOption = { code: string; label: string }

/** Tous les pays, Haïti en premier, puis par nom français : « Haïti (+509) ». */
export function countryOptions(): CountryOption[] {
  const names = new Intl.DisplayNames(['fr'], { type: 'region' })
  const option = (code: CountryCode) => ({ code, label: `${names.of(code) ?? code} (+${getCountryCallingCode(code)})` })
  const others = getCountries()
    .filter((code) => code !== DEFAULT_COUNTRY)
    .map(option)
    .sort((a, b) => a.label.localeCompare(b.label, 'fr'))
  return [option(DEFAULT_COUNTRY), ...others]
}

/** Les inscrits actifs ; les retirés restent connus pour nommer l'historique. */
export function activeEnrollments(rows: readonly Enrollment[]): Enrollment[] {
  return rows.filter((e) => e.withdrawnAt === null)
}

/** Une ligne de la liste des participants (US-019). */
export type ParticipantRow = Participant & { sessionCount: number }

export type ParticipantPage = { items: ParticipantRow[]; hasMore: boolean }

/** Une session de la fiche d'un participant. */
export type ParticipantSession = {
  id: string
  trainingTitle: string
  label: string | null
  startsOn: string
  endsOn: string
  status: 'planned' | 'finished' | 'cancelled'
}

export type ParticipantRecord = {
  participant: Participant
  createdByName: string
  createdAt: string
  deletedAt?: string | null
  deletionReason?: string | null
  sessions: ParticipantSession[]
}

/** Le formulaire rempli avec une fiche existante : le pays et le numéro du
 *  téléphone sont retrouvés à partir du format international (US-019). */
export function toInput(p: Participant): ParticipantInput {
  const parsed = p.phone ? parsePhoneNumberFromString(p.phone) : undefined
  return {
    lastName: p.lastName, firstName: p.firstName, jobTitle: p.jobTitle, organization: p.organization,
    isExternal: p.isExternal, nif: p.nif ? formatNif(p.nif) : '', cin: p.cin ?? '',
    phone: parsed ? parsed.formatNational() : (p.phone ?? ''),
    phoneCountry: parsed?.country ?? DEFAULT_COUNTRY,
  }
}
