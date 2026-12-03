import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../../../shared/api'
import { PageShell } from '../../../shared/ui'
import { requestPasswordReset } from '../api/setPassword'

const inputClass =
  'mt-1 w-full rounded-md border border-brand-100 px-3 py-2 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100'

/** « Mot de passe oublié » (US-006) : la réponse est la même que le badge existe ou non. */
export function ForgotPasswordPage() {
  const [badge, setBadge] = useState('')
  const mutation = useMutation({ mutationFn: () => requestPasswordReset(badge) })

  function submit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate()
  }

  const error =
    mutation.error instanceof ApiError ? mutation.error.message : mutation.error ? 'Le serveur ne répond pas.' : null

  return (
    <PageShell>
      <h1 className="mb-1 text-lg font-semibold text-brand-900">Mot de passe oublié</h1>
      {mutation.isSuccess ? (
        <p role="status" className="mt-4 rounded-md bg-green-100 px-3 py-2 text-sm text-green-900">
          {mutation.data}
        </p>
      ) : (
        <>
          <p className="mb-6 text-sm text-brand-900">
            Saisissez votre numéro de badge : vous recevrez par email un lien pour choisir un nouveau mot de passe.
          </p>
          <form onSubmit={submit} noValidate className="space-y-4">
            <label className="block text-sm font-medium text-brand-900">
              Numéro de badge
              <input
                className={inputClass}
                autoComplete="username"
                placeholder="A00-00"
                value={badge}
                onChange={(e) => {
                  setBadge(e.target.value)
                  mutation.reset()
                }}
              />
            </label>
            {error && (
              <p role="alert" className="text-sm font-medium text-red-700">
                {error}
              </p>
            )}
            <button
              type="submit"
              disabled={mutation.isPending || !badge.trim()}
              className="w-full rounded-md bg-brand-700 px-4 py-2 font-medium text-white hover:bg-brand-600 disabled:opacity-60"
            >
              {mutation.isPending ? 'Envoi…' : 'Recevoir un lien'}
            </button>
          </form>
        </>
      )}
      <p className="mt-6 text-sm">
        <Link to="/connexion" className="text-brand-700 underline">
          Retour à la connexion
        </Link>
      </p>
    </PageShell>
  )
}
