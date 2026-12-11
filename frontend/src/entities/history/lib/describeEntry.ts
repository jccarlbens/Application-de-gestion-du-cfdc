import { ROLE_LABELS, isRole } from '../../viewer/@x/history'
import type { HistoryEntry } from '../model/history'

export type EntryDescription = {
  /** Ce qui s'est passé, en une phrase. */
  text: string
  /** Vrai quand la phrase ne dit pas tout : « Détails » montre l'avant et l'après. */
  needsDetails: boolean
}

// Les noms des champs, pour « Informations modifiées : … ».
const FIELD_LABELS: Record<string, string> = {
  badge: 'numéro de badge',
  first_name: 'prénom',
  last_name: 'nom',
  email: 'email',
  phone: 'téléphone',
  two_factor_channel: 'canal de double authentification',
}

// Champs techniques qu'on ne raconte pas : ils changent avec d'autres
// (un déblocage remet le compteur d'échecs à zéro, l'intitulé change sa clé).
const SILENT_FIELDS = new Set(['failures_counted_since', 'created_at', 'id', 'title_key'])

function roleLabel(value: unknown): string {
  return typeof value === 'string' && isRole(value) ? ROLE_LABELS[value] : String(value)
}

function changedKeys(entry: HistoryEntry): string[] {
  const before = entry.before ?? {}
  const after = entry.after ?? {}
  return Object.keys(after).filter(
    (key) => !SILENT_FIELDS.has(key) && JSON.stringify(before[key]) !== JSON.stringify(after[key]),
  )
}

function describeAccount(entry: HistoryEntry): EntryDescription | null {
  if (entry.action === 'create') return { text: `Compte créé (${String(entry.after?.badge ?? '')})`, needsDetails: false }
  if (entry.action !== 'update') return null
  const parts: string[] = []
  const others: string[] = []
  for (const key of changedKeys(entry)) {
    const value = entry.after?.[key]
    if (key === 'is_active') parts.push(value ? 'Compte réactivé' : 'Compte désactivé')
    else if (key === 'is_blocked') parts.push(value ? 'Compte bloqué' : 'Compte débloqué')
    else if (key === 'password_hash') parts.push('Mot de passe modifié')
    else others.push(FIELD_LABELS[key] ?? key)
  }
  if (others.length) parts.push(`Informations modifiées : ${others.join(', ')}`)
  return parts.length ? { text: parts.join(' ; '), needsDetails: others.length > 0 } : null
}

function describeTraining(entry: HistoryEntry): EntryDescription | null {
  if (entry.action === 'create') {
    return { text: `Formation créée : « ${String(entry.after?.title ?? '')} »`, needsDetails: false }
  }
  if (entry.action !== 'update') return null
  const parts: string[] = []
  for (const key of changedKeys(entry)) {
    if (key === 'title') parts.push(`Intitulé modifié : « ${String(entry.after?.title ?? '')} »`)
    else if (key === 'description') parts.push('Description modifiée')
    else if (key === 'subdomain_id') parts.push('Sous-domaine modifié')
    else parts.push(`Champ modifié : ${key}`)
  }
  // L'ancien texte et l'ancien sous-domaine ne tiennent pas dans la phrase.
  return parts.length ? { text: parts.join(' ; '), needsDetails: parts.some((p) => !p.startsWith('Intitulé')) } : null
}

/** Un module s'inscrit dans l'historique de sa formation (US-011, décision 5A).
 *  `names` donne le nom des formateurs connus de l'écran ; sinon « Détails ». */
function describeModule(entry: HistoryEntry, names: Readonly<Record<string, string>>): EntryDescription | null {
  const title = `« ${String(entry.after?.title ?? entry.before?.title ?? '')} »`
  const trainerId = entry.after?.trainer_id
  const trainer = typeof trainerId === 'string' ? names[trainerId] : undefined
  if (entry.action === 'create') {
    const who = trainerId ? ` — formateur : ${trainer ?? 'voir les détails'}` : ' — formateur à désigner'
    return { text: `Module ajouté : ${title}${who}`, needsDetails: Boolean(trainerId && !trainer) }
  }
  if (entry.action !== 'update') return null
  const parts: string[] = []
  let unknown = false
  for (const key of changedKeys(entry)) {
    if (key === 'title') parts.push(`Module renommé : « ${String(entry.before?.title ?? '')} » devient ${title}`)
    else if (key === 'description') parts.push(`Description du module ${title} modifiée`)
    else if (key === 'trainer_id') {
      if (!trainerId) parts.push(`Module ${title} : formateur à désigner`)
      else {
        const verb = entry.before?.trainer_id ? 'Formateur changé' : 'Formateur désigné'
        // Un nom inconnu de l'écran (la direction ne lit pas la liste des formateurs) : « Détails ».
        parts.push(trainer ? `${verb} pour ${title} : ${trainer}` : `${verb} pour ${title}`)
        unknown = unknown || !trainer
      }
    } else {
      parts.push(`Champ du module modifié : ${key}`)
      unknown = true
    }
  }
  return parts.length ? { text: parts.join(' ; '), needsDetails: unknown || changedKeys(entry).includes('description') } : null
}

/** Un document de cours s'inscrit dans l'historique de sa formation (US-012,
 *  décision 5A). `names` donne le titre des modules connus de l'écran. */
function describeDocument(entry: HistoryEntry, names: Readonly<Record<string, string>>): EntryDescription | null {
  const values = entry.after ?? entry.before ?? {}
  const file = `« ${String(values.file_name ?? '')} »`
  const moduleTitle = typeof values.module_id === 'string' ? names[values.module_id] : undefined
  const where = moduleTitle ? ` (module « ${moduleTitle} »)` : ''
  if (entry.action === 'create') return { text: `Document déposé : ${file}${where}`, needsDetails: false }
  if (entry.action === 'update' && changedKeys(entry).includes('replaced_by_id')) {
    return { text: `Document remplacé par une nouvelle version : ${file}${where}`, needsDetails: false }
  }
  return null
}

const REQUEST_FIELDS: Record<string, string> = {
  requesting_service: 'service demandeur',
  is_external: 'interne ou externe',
  received_on: 'date de réception',
  training_id: 'formation',
  expected_participants: 'nombre de participants prévu',
  desired_period: 'période souhaitée',
  comment: 'commentaire',
}
// Les champs de l'ancienne décision (avant US-033) et ceux du classement sans suite (US-033,
// retiré par US-039) : le journal d'avant les garde.
const DECISION_FIELDS = new Set(['status', 'decided_by', 'decided_at', 'decision_reason'])
const CLOSE_FIELDS = new Set(['closed_by', 'closed_at', 'close_reason'])

/** La conversion d'US-033 : l'ancienne décision disparaît ; un refus devient un classement sans suite. */
function describeConversion(entry: HistoryEntry): EntryDescription {
  if (entry.after?.closed_at) {
    return { text: `Refus converti en classement sans suite : ${String(entry.after.close_reason ?? '')}`, needsDetails: false }
  }
  return { text: 'Validation retirée : une demande reçue se planifie désormais directement', needsDetails: false }
}

/** Une demande de formation (US-014) : enregistrée, ajustée, classée sans suite (US-033),
 *  et, dans le journal d'avant US-033, validée ou refusée. */
function describeRequest(entry: HistoryEntry): EntryDescription | null {
  if (entry.action === 'create') {
    return { text: `Demande enregistrée : ${String(entry.after?.requesting_service ?? '')}`, needsDetails: false }
  }
  if (entry.action !== 'update') return null
  if (entry.before && 'status' in entry.before && entry.after && !('status' in entry.after)) return describeConversion(entry)
  const keys = changedKeys(entry)
  const parts: string[] = []
  if (keys.includes('status')) {
    const reason = entry.after?.decision_reason ? ` : ${String(entry.after.decision_reason)}` : ''
    const corrected = entry.before?.status && entry.before.status !== 'pending' ? ' (décision corrigée)' : ''
    parts.push(entry.after?.status === 'approved' ? `Demande validée${corrected}` : `Demande refusée${corrected}${reason}`)
  } else if (keys.includes('decision_reason')) {
    parts.push('Motif de la décision modifié')
  }
  if (keys.includes('closed_at')) {
    parts.push(
      entry.after?.closed_at
        ? `Demande classée sans suite : ${String(entry.after.close_reason ?? '')}`
        : 'Classement sans suite levé (session planifiée)',
    )
  }
  const adjusted = keys.filter((k) => !DECISION_FIELDS.has(k) && !CLOSE_FIELDS.has(k)).map((k) => REQUEST_FIELDS[k] ?? k)
  if (adjusted.length) parts.push(`Demande ajustée : ${adjusted.join(', ')}`)
  return parts.length ? { text: parts.join(' ; '), needsDetails: adjusted.length > 0 } : null
}

function periodOf(values: Record<string, unknown> | null): string {
  if (!values?.starts_on || !values?.ends_on) return ''
  const day = (iso: unknown) => String(iso).split('-').reverse().join('/')
  return values.starts_on === values.ends_on ? `le ${day(values.starts_on)}` : `du ${day(values.starts_on)} au ${day(values.ends_on)}`
}

/** Une session de formation (US-015) : planifiée (avec sa demande depuis US-039), ses dates
 *  changées, échouée, remise en planifiée. Avant US-038, une session échouée
 *  s'appelait « annulée » : les anciennes entrées gardent `cancelled` et
 *  `cancel_reason`, et se lisent de la même façon. */
function describeSession(entry: HistoryEntry): EntryDescription | null {
  if (entry.action === 'create') return { text: `Session planifiée ${periodOf(entry.after)}`.trim(), needsDetails: false }
  if (entry.action !== 'update') return null
  const keys = changedKeys(entry)
  const parts: string[] = []
  if (keys.includes('status')) {
    parts.push(
      entry.after?.status === 'failed' || entry.after?.status === 'cancelled'
        ? `Session échouée : ${String(entry.after?.failure_reason ?? entry.after?.cancel_reason ?? '')}`
        : 'Session remise en « planifiée » (échec corrigé)',
    )
  }
  // Avant US-039, un report ; depuis, les dates suivent celles de sa demande.
  if (keys.includes('starts_on') || keys.includes('ends_on')) parts.push(`Dates de la session changées : ${periodOf(entry.after)}`)
  if (keys.includes('label')) parts.push('Libellé modifié')
  return parts.length ? { text: parts.join(' ; '), needsDetails: false } : null
}

function blockText(values: Record<string, unknown> | null, names: Readonly<Record<string, string>>): string {
  if (!values) return ''
  const day = String(values.day ?? '').split('-').reverse().join('/')
  const hour = (v: unknown) => {
    const [h, m] = String(v ?? '').split(':')
    return `${Number(h)} h ${m}`
  }
  const module = typeof values.module_id === 'string' && names[values.module_id] ? ` (${names[values.module_id]})` : ''
  return `${day}, ${hour(values.starts_at)} – ${hour(values.ends_at)}${module}`
}

/** Un horaire s'inscrit dans l'historique de sa session (US-016). */
function describeBlock(entry: HistoryEntry, names: Readonly<Record<string, string>>): EntryDescription | null {
  if (entry.action === 'create') return { text: `Horaire ajouté : ${blockText(entry.after, names)}`, needsDetails: false }
  if (entry.action === 'delete') return { text: `Horaire retiré : ${blockText(entry.before, names)}`, needsDetails: false }
  const keys = changedKeys(entry)
  if (keys.length === 1 && keys[0] === 'day') {
    return { text: `Horaire décalé au ${blockText(entry.after, names)}`, needsDetails: false }
  }
  return { text: `Horaire modifié : ${blockText(entry.after, names)}`, needsDetails: true }
}

/** Un horaire de l'horaire type s'inscrit dans l'historique de sa formation (US-036). */
function describeTemplateBlock(entry: HistoryEntry, names: Readonly<Record<string, string>>): EntryDescription | null {
  const text = (values: Record<string, unknown> | null) => {
    const { day_number: day, ...rest } = values ?? {}
    return `jour ${String(day ?? '')}${blockText({ ...rest, day: '' }, names)}`
  }
  if (entry.action === 'create') return { text: `Horaire type ajouté : ${text(entry.after)}`, needsDetails: false }
  if (entry.action === 'delete') return { text: `Horaire type retiré : ${text(entry.before)}`, needsDetails: false }
  return { text: `Horaire type modifié : ${text(entry.after)}`, needsDetails: true }
}

/** Une inscription s'inscrit dans l'historique de sa session (US-018). `names`
 *  donne le nom des participants, retirés compris. */
function describeEnrollment(entry: HistoryEntry, names: Readonly<Record<string, string>>): EntryDescription | null {
  const id = String(entry.after?.participant_id ?? entry.before?.participant_id ?? '')
  const name = names[id]
  if (entry.action === 'create') return { text: `Participant inscrit : ${name ?? 'un participant'}`, needsDetails: !name }
  if (entry.action === 'update' && entry.after?.withdrawn_at && !entry.before?.withdrawn_at) {
    return { text: `Participant retiré : ${name ?? 'un participant'} — ${String(entry.after.withdrawal_reason ?? '')}`, needsDetails: !name }
  }
  return null
}

const PARTICIPANT_FIELDS: Record<string, string> = {
  last_name: 'nom', first_name: 'prénom', job_title: 'fonction', organization: 'service ou entreprise',
  is_external: 'interne ou externe', nif: 'NIF', cin: 'CIN', phone: 'téléphone',
}

/** La fiche d'un participant (US-019) : enregistrée, puis corrigée par
 *  l'administrateur. Les numéros arrivent masqués pour les autres rôles. */
function describeParticipant(entry: HistoryEntry): EntryDescription | null {
  const name = `${String(entry.after?.last_name ?? '')} ${String(entry.after?.first_name ?? '')}`.trim()
  if (entry.action === 'create') return { text: `Participant enregistré : ${name}`, needsDetails: false }
  if (entry.action !== 'update') return null
  const fields = changedKeys(entry).filter((key) => key !== 'search_key').map((key) => PARTICIPANT_FIELDS[key] ?? key)
  return fields.length ? { text: `Fiche corrigée : ${fields.join(', ')}`, needsDetails: true } : null
}

const CORRECTION_STATUS: Record<string, string> = {
  cancelled: 'annulée', corrected: 'validée (corrigée)', refused: 'refusée',
}

/** Une demande de correction (US-021), sous la fiche visée : le fait, sans
 *  le texte, qui n'arrive en clair qu'au coordonnateur et à l'administrateur. */
function describeCorrection(entry: HistoryEntry): EntryDescription | null {
  const kind = entry.after?.kind === 'deletion' ? 'Suppression' : 'Correction'
  const label = String(entry.after?.target_label ?? '')
  if (entry.action === 'create') return { text: `${kind} demandée : ${label}`, needsDetails: false }
  const status = String(entry.after?.status ?? '')
  if (entry.action === 'update' && CORRECTION_STATUS[status]) {
    return { text: `Demande de ${kind.toLowerCase()} ${CORRECTION_STATUS[status]} : ${label}`, needsDetails: false }
  }
  return null
}

const RECORD_NAMES: Record<string, string> = {
  trainings: 'Formation', modules: 'Module', training_requests: 'Demande de formation',
  training_sessions: 'Session', participants: 'Fiche du participant',
}

/** Le message d'accueil (US-031). */
function describeWelcomeMessage(entry: HistoryEntry): EntryDescription | null {
  if (entry.action === 'create') return { text: "Message d'accueil écrit", needsDetails: true }
  if (entry.action !== 'update' || !changedKeys(entry).includes('text')) return null
  return entry.after?.text
    ? { text: "Message d'accueil modifié", needsDetails: true }
    : { text: "Message d'accueil vidé", needsDetails: true }
}

/** Supprimer ou restaurer une fiche (US-023), quelle que soit la table. */
function describeDeletion(entry: HistoryEntry): EntryDescription | null {
  const kind = RECORD_NAMES[entry.tableName]
  if (!kind || entry.action !== 'update' || !changedKeys(entry).includes('deleted_at')) return null
  const module = entry.tableName === 'modules' ? ` « ${String(entry.after?.title ?? '')} »` : ''
  const reason = String(entry.after?.deletion_reason ?? '')
  if (entry.after?.deleted_at) return { text: `${kind}${module} supprimé${kind.startsWith('Module') ? '' : 'e'} : ${reason}`, needsDetails: false }
  return { text: `${kind}${module} restauré${kind.startsWith('Module') ? '' : 'e'} — ${reason.replace(/^Restaurée : /, '')}`, needsDetails: false }
}

function describeNamed(entry: HistoryEntry, kind: 'Domaine' | 'Sous-domaine'): EntryDescription | null {
  const name = String(entry.after?.name ?? '')
  if (entry.action === 'create') return { text: `${kind} créé : « ${name} »`, needsDetails: false }
  if (entry.action === 'update' && changedKeys(entry).includes('name')) {
    return { text: `${kind} renommé : « ${String(entry.before?.name ?? '')} » devient « ${name} »`, needsDetails: false }
  }
  return null
}

/** Une entrée du journal, en phrase lisible (US-009 ; étendu aux formations
 *  par US-010, aux modules par US-011). `names` : identifiant → nom affiché. */
export function describeEntry(entry: HistoryEntry, names: Readonly<Record<string, string>> = {}): EntryDescription {
  let description: EntryDescription | null = describeDeletion(entry)
  if (description) return description
  if (entry.tableName === 'user_roles') {
    if (entry.action === 'create') description = { text: `Rôle ajouté : ${roleLabel(entry.after?.role)}`, needsDetails: false }
    if (entry.action === 'delete') description = { text: `Rôle retiré : ${roleLabel(entry.before?.role)}`, needsDetails: false }
  } else if (entry.tableName === 'users') description = describeAccount(entry)
  else if (entry.tableName === 'trainings') description = describeTraining(entry)
  else if (entry.tableName === 'modules') description = describeModule(entry, names)
  else if (entry.tableName === 'course_documents') description = describeDocument(entry, names)
  else if (entry.tableName === 'training_requests') description = describeRequest(entry)
  else if (entry.tableName === 'training_sessions') description = describeSession(entry)
  else if (entry.tableName === 'schedule_blocks' || entry.tableName === 'session_slots') description = describeBlock(entry, names)
  else if (entry.tableName === 'schedule_template_blocks') description = describeTemplateBlock(entry, names)
  else if (entry.tableName === 'enrollments') description = describeEnrollment(entry, names)
  else if (entry.tableName === 'participants') description = describeParticipant(entry)
  else if (entry.tableName === 'correction_requests') description = describeCorrection(entry)
  else if (entry.tableName === 'domains') description = describeNamed(entry, 'Domaine')
  else if (entry.tableName === 'subdomains') description = describeNamed(entry, 'Sous-domaine')
  else if (entry.tableName === 'welcome_messages') description = describeWelcomeMessage(entry)
  if (description) return description

  const verbs = { create: 'Création', update: 'Modification', delete: 'Suppression' }
  return { text: `${verbs[entry.action]} (${entry.tableName})`, needsDetails: true }
}

/** L'heure d'une entrée, à l'heure de l'appareil : « 17/11/2026 15:21 ». */
export function formatWhen(iso: string): string {
  return new Intl.DateTimeFormat('fr-FR', { dateStyle: 'short', timeStyle: 'short' }).format(new Date(iso))
}
