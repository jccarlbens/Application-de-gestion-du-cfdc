/** L'interface n'a pas de lien souligné (US-037) : on clique des boutons, ou des
 *  éléments qui s'éclairent au survol. */
export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'danger-ghost'
export type ButtonSize = 'sm' | 'md'

const BASE =
  'inline-flex items-center justify-center gap-1.5 rounded-md font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 disabled:cursor-not-allowed disabled:opacity-60'
const VARIANTS: Record<ButtonVariant, string> = {
  primary: 'bg-brand-700 text-white shadow-sm hover:bg-brand-600',
  secondary: 'border border-brand-100 bg-white text-brand-900 shadow-sm hover:border-brand-600 hover:bg-brand-50',
  ghost: 'text-brand-700 hover:bg-brand-50 hover:text-brand-900',
  danger: 'border border-red-200 bg-white text-red-800 shadow-sm hover:border-red-400 hover:bg-red-50',
  'danger-ghost': 'text-red-800 hover:bg-red-50',
}
const SIZES: Record<ButtonSize, string> = {
  sm: 'px-2.5 py-1 text-sm',
  md: 'px-4 py-2 text-sm',
}

export function buttonClass(variant: ButtonVariant = 'secondary', size: ButtonSize = 'md', extra = ''): string {
  return `${BASE} ${VARIANTS[variant]} ${SIZES[size]} ${extra}`.trim()
}

/** Une carte (téléphone, listes) qui s'ouvre au clic et s'éclaire au survol. */
export const cardLinkClass =
  'block rounded-md border border-brand-100 bg-white p-4 transition-colors hover:border-brand-600 hover:bg-brand-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600'
