import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { Link, useNavigate, type LinkProps, type To } from 'react-router-dom'
import { buttonClass, type ButtonSize, type ButtonVariant } from './buttonClass'

type Style = { variant?: ButtonVariant; size?: ButtonSize }

export function Button({ variant, size, className = '', type = 'button', ...props }: ButtonHTMLAttributes<HTMLButtonElement> & Style) {
  return <button type={type} className={buttonClass(variant, size, className)} {...props} />
}

/** Un lien qui a l'air d'un bouton. */
export function ButtonLink({ variant, size, className = '', ...props }: LinkProps & Style) {
  return <Link className={buttonClass(variant, size, className)} {...props} />
}

/** Le retour vers la liste ou la fiche d'où l'on vient (remplace le fil d'Ariane). */
export function BackLink({ to, state, children }: { to: To; state?: unknown; children: ReactNode }) {
  return (
    <ButtonLink to={to} state={state} variant="ghost" size="sm" className="-ml-2.5 mb-3">
      <span aria-hidden="true">←</span>
      {children}
    </ButtonLink>
  )
}

/** Une ligne de tableau qui s'ouvre au clic et s'éclaire au survol. Au clavier,
 *  sa première cellule porte un `RowLink`. */
export function ClickableRow({ to, state, children }: { to: To; state?: unknown; children: ReactNode }) {
  const navigate = useNavigate()
  return (
    <tr
      onClick={(event) => {
        if ((event.target as Element).closest('a, button, input, select, label')) return
        navigate(to, { state })
      }}
      className="cursor-pointer border-b border-brand-50 transition-colors hover:bg-brand-50"
    >
      {children}
    </tr>
  )
}

/** Le lien de la première cellule d'une `ClickableRow`, pour le clavier. */
export function RowLink(props: LinkProps) {
  return <Link className="font-medium text-brand-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600" {...props} />
}
