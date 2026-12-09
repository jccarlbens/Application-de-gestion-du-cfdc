// Les six rôles du personnel du CUFDC, et leur nom à l'écran (US-007, décision 5).
export type Role = 'secretary' | 'coordinator' | 'service_head' | 'trainer' | 'it_admin' | 'direction'

export const ROLE_LABELS: Record<Role, string> = {
  secretary: 'Secrétaire',
  coordinator: 'Coordonnateur',
  service_head: 'Chef de service du CUFDC',
  trainer: 'Formateur',
  it_admin: 'Administrateur informatique',
  direction: 'Direction du CUFDC',
}

const ORDER: Role[] = ['secretary', 'coordinator', 'service_head', 'trainer', 'it_admin', 'direction']

export function isRole(value: string): value is Role {
  return (ORDER as string[]).includes(value)
}

/** Les rôles en français, dans un ordre fixe, séparés par des virgules. */
export function rolesLabel(roles: readonly Role[]): string {
  return ORDER.filter((role) => roles.includes(role))
    .map((role) => ROLE_LABELS[role])
    .join(', ')
}

/** Voir la liste des comptes et en créer : administrateur et coordonnateur (PRD.md §5). */
export function canManageAccounts(roles: readonly Role[]): boolean {
  return roles.includes('it_admin') || roles.includes('coordinator')
}

/** Changer les rôles, désactiver, réactiver, débloquer : l'administrateur seul. */
export function isAdmin(roles: readonly Role[]): boolean {
  return roles.includes('it_admin')
}

/** Les rôles proposés à la création : le coordonnateur ne donne pas le rôle
 *  d'administrateur (US-002, décision 4A). */
export function grantableRoles(roles: readonly Role[]): Role[] {
  return isAdmin(roles) ? [...ORDER] : ORDER.filter((role) => role !== 'it_admin')
}

export const ALL_ROLES: readonly Role[] = ORDER

/** Voir le catalogue des formations : tous les rôles sauf formateur (PRD.md §5).
 *  Une personne à plusieurs rôles le voit dès que l'un d'eux le permet. */
export function canSeeCatalogue(roles: readonly Role[]): boolean {
  return roles.some((role) => role !== 'trainer')
}

/** Enregistrer une formation : la direction consulte seulement (PRD.md §5). */
export function canRecordTraining(roles: readonly Role[]): boolean {
  return roles.some((role) => role === 'secretary' || role === 'coordinator' || role === 'service_head' || role === 'it_admin')
}

/** « Mes modules » : le rôle formateur, même à côté d'un autre rôle (US-013). */
export function isTrainer(roles: readonly Role[]): boolean {
  return roles.includes('trainer')
}

/** Ajuster une demande de formation (US-014, exception voulue, PRD.md §2). */
export function canAdjustRequest(roles: readonly Role[]): boolean {
  return roles.some((role) => role === 'secretary' || role === 'coordinator' || role === 'it_admin')
}

/** Classer une demande de formation sans suite : coordonnateur et administrateur (US-033). */
export function canCloseRequest(roles: readonly Role[]): boolean {
  return roles.some((role) => role === 'coordinator' || role === 'it_admin')
}

/** Planifier, reporter, annuler une session : coordonnateur et administrateur (US-015). */
export function canPlanSession(roles: readonly Role[]): boolean {
  return roles.some((role) => role === 'coordinator' || role === 'it_admin')
}

/** Organiser les horaires (ajouter des créneaux) : coordonnateur, chef de service, administrateur. */
export function canArrangeHours(roles: readonly Role[]): boolean {
  return roles.some((role) => role === 'coordinator' || role === 'service_head' || role === 'it_admin')
}

/** Inscrire des participants et retirer un absent (US-018). */
export function canEnroll(roles: readonly Role[]): boolean {
  return roles.some((role) => role === 'secretary' || role === 'coordinator' || role === 'service_head' || role === 'it_admin')
}

/** Voir le NIF, le CIN et le téléphone d'un participant (PRD.md §7). */
export function seesPersonalData(roles: readonly Role[]): boolean {
  return roles.some((role) => role === 'coordinator' || role === 'it_admin')
}

/** Demander une correction (US-021) ; l'administrateur corrige directement. */
export function canRequestCorrection(roles: readonly Role[]): boolean {
  return roles.some((role) => role === 'secretary' || role === 'coordinator' || role === 'service_head' || role === 'trainer')
}

/** Lire toutes les demandes de correction (US-022) : l'administrateur décide, le coordonnateur lit. */
export function canReadAllCorrections(roles: readonly Role[]): boolean {
  return roles.some((role) => role === 'coordinator' || role === 'it_admin')
}

/** Voir la vue d'ensemble de l'unité (US-027, affinage de l'Epic 6, Q3). */
export function canSeeOverview(roles: readonly Role[]): boolean {
  return roles.some((role) => role === 'coordinator' || role === 'service_head' || role === 'it_admin' || role === 'direction')
}
