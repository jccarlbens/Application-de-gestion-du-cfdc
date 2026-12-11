import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { HistoryPanel } from '../../../entities/history'
import { type Role } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { WELCOME_MESSAGE_KEY, fetchWelcomeMessage, saveWelcomeMessage } from '../api/welcomeMessage'
import { WELCOME_MESSAGE_MAX, type WelcomeMessage } from '../model/welcomeMessage'
import { MegaphoneIcon } from './icons'
import { buttonClass } from '../../../shared/ui'

const primary = 'rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:opacity-60'
const secondary = 'rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50'

/** « 9 décembre 2026 », à l'heure de l'appareil. */
function formatDay(iso: string): string {
  return new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long' }).format(new Date(iso))
}

function Editor({ message, onDone }: { message: WelcomeMessage | null; onDone: () => void }) {
  const queryClient = useQueryClient()
  const [text, setText] = useState(message?.text ?? '')
  const mutation = useMutation({
    mutationFn: () => saveWelcomeMessage(text),
    onSuccess: (saved) => {
      queryClient.setQueryData(WELCOME_MESSAGE_KEY, saved)
      void queryClient.invalidateQueries({ queryKey: ['history', 'welcome_messages', saved.id] })
      onDone()
    },
  })
  const error = mutation.error instanceof ApiError ? mutation.error.message : mutation.error ? 'Le serveur ne répond pas.' : null

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault()
        mutation.mutate()
      }}
    >
      <label className="block text-sm font-medium text-brand-900">
        Texte du message
        <textarea
          className="mt-1 w-full rounded-md border border-brand-100 px-3 py-2 font-normal"
          rows={5}
          maxLength={WELCOME_MESSAGE_MAX}
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
      </label>
      <p className="mt-1 text-xs text-brand-900">
        {text.length} / {WELCOME_MESSAGE_MAX} caractères. Laissez vide pour ne rien afficher.
      </p>
      {error && <p className="mt-2 text-sm text-red-700">{error}</p>}
      <div className="mt-3 flex gap-2">
        <button type="submit" className={primary} disabled={mutation.isPending}>
          Enregistrer
        </button>
        <button type="button" className={secondary} onClick={onDone}>
          Annuler
        </button>
      </div>
    </form>
  )
}

/** Le message d'accueil (US-031) : visible de tous, écrit par le coordonnateur
 *  seul ; son historique, pour le coordonnateur et l'administrateur. */
export function WelcomeMessageBox({ roles }: { roles: readonly Role[] }) {
  const canWrite = roles.includes('coordinator')
  const seesHistory = canWrite || roles.includes('it_admin')
  const [editing, setEditing] = useState(false)
  const query = useQuery({ queryKey: WELCOME_MESSAGE_KEY, queryFn: fetchWelcomeMessage })
  const message = query.data ?? null
  const hasText = Boolean(message?.text)

  if (!hasText && !canWrite && !(seesHistory && message)) return null

  return (
    <section aria-label="Message d'accueil" className="mb-6 flex gap-4 rounded-xl border-l-4 border-brand-600 bg-white p-5 shadow-sm ring-1 ring-brand-100">
      <span className="h-fit rounded-lg bg-brand-50 p-2 text-brand-700"><MegaphoneIcon /></span>
      <div className="min-w-0 flex-1">
        {editing ? (
          <Editor message={message} onDone={() => setEditing(false)} />
        ) : (
          <>
            {hasText && message && (
              <>
                <p className="whitespace-pre-line text-brand-900">{message.text}</p>
                <p className="mt-2 text-xs text-brand-700">
                  Mis à jour le {formatDay(message.updatedAt)} par {message.updatedByName}
                </p>
              </>
            )}
            {!hasText && <p className="text-sm text-brand-900">Aucun message d'accueil n'est affiché.</p>}
            {canWrite && (
              <button type="button" className={`${secondary} mt-3`} onClick={() => setEditing(true)}>
                {hasText ? 'Modifier le message' : "Écrire un message d'accueil"}
              </button>
            )}
          </>
        )}
        {seesHistory && message && (
          <details className="mt-3">
            <summary className={buttonClass('ghost', 'sm', 'cursor-pointer list-none')}>Historique du message</summary>
            <HistoryPanel subjectType="welcome_messages" subjectId={message.id} emptyText="Aucune entrée au journal." headingLevel={3} />
          </details>
        )}
      </div>
    </section>
  )
}
