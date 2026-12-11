import type { Role } from '../../../entities/viewer'

export type MenuItem = {
  key: string
  label: string
  path: string
  roles: readonly Role[]
  /** D'autres débuts d'adresse qui allument cette entrée (ses fiches, ses onglets). */
  also?: readonly string[]
}

const EVERYONE_BUT_TRAINER: Role[] = ['secretary', 'coordinator', 'service_head', 'it_admin', 'direction']

// Le tableau des menus validé le 2026-11-17 (US-007), tiré de PRD.md §5. Le
// serveur décide des droits ; ce tableau ne fait que choisir quoi montrer.
export const MENU: readonly MenuItem[] = [
  { key: 'formations', label: 'Formations', path: '/formations', roles: EVERYONE_BUT_TRAINER },
  { key: 'mes-modules', label: 'Mes modules', path: '/mes-modules', roles: ['trainer'] },
  { key: 'mes-sessions', label: 'Mes sessions', path: '/mes-sessions', roles: ['trainer'] },
  // Les demandes et la liste des sessions en deux onglets ; le calendrier à part (US-037).
  { key: 'demandes', label: 'Demandes et planification', path: '/demandes', roles: EVERYONE_BUT_TRAINER, also: ['/sessions'] },
  { key: 'calendrier', label: 'Calendrier', path: '/calendrier', roles: EVERYONE_BUT_TRAINER },
  { key: 'participants', label: 'Participants', path: '/participants', roles: EVERYONE_BUT_TRAINER },
  { key: 'mes-corrections', label: 'Mes demandes de correction', path: '/mes-demandes-de-correction', roles: ['secretary', 'coordinator', 'service_head', 'trainer'] },
  { key: 'corrections', label: 'Demandes de correction', path: '/corrections', roles: ['coordinator', 'it_admin'] },
  { key: 'comptes', label: 'Comptes', path: '/comptes', roles: ['coordinator', 'it_admin'] },
  { key: 'vue-ensemble', label: "Vue d'ensemble", path: '/vue-ensemble', roles: ['coordinator', 'service_head', 'it_admin', 'direction'] },
]

/** Les menus d'une personne : l'union des menus de ses rôles, dans l'ordre du tableau. */
export function menuFor(roles: readonly Role[]): MenuItem[] {
  return MENU.filter((item) => item.roles.some((role) => roles.includes(role)))
}

/** L'entrée allumée pour une adresse : son chemin ou l'un de ses débuts d'adresse. */
export function isMenuItemActive(item: MenuItem, pathname: string): boolean {
  return [item.path, ...(item.also ?? [])].some((p) => pathname === p || pathname.startsWith(`${p}/`))
}

export function findMenuItem(key: string): MenuItem | undefined {
  return MENU.find((item) => item.key === key)
}
