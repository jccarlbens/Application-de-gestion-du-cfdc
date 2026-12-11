import { useMutation } from '@tanstack/react-query'
import { useId, useState, type ChangeEvent } from 'react'
import { ApiError } from '../../../shared/api'
import { ACCEPTED_EXTENSIONS, MAX_BYTES, type CourseDocument } from '../model/document'
import { buttonClass } from '../../../shared/ui'

function errorText(error: unknown): string | null {
  if (!error) return null
  return error instanceof ApiError ? error.message : 'Le serveur ne répond pas.'
}

/** Choisir un fichier l'envoie aussitôt. La taille est vérifiée ici pour un
 *  message immédiat ; le serveur vérifie tout de nouveau, contenu compris. */
export function FilePicker({
  label,
  send,
  onSent,
}: {
  label: string
  send: (file: File) => Promise<CourseDocument>
  onSent: () => void
}) {
  const id = useId()
  const [tooBig, setTooBig] = useState(false)
  const mutation = useMutation({ mutationFn: send, onSuccess: onSent })

  function pick(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    mutation.reset()
    setTooBig(false)
    if (!file) return
    if (file.size > MAX_BYTES) {
      setTooBig(true)
      return
    }
    mutation.mutate(file)
  }

  const error = tooBig ? 'Le fichier dépasse 25 Mo.' : errorText(mutation.error)
  return (
    <span className="inline-block">
      <label htmlFor={id} className={buttonClass('secondary', 'sm', 'cursor-pointer')}>
        {mutation.isPending ? 'Envoi…' : label}
      </label>
      <input id={id} type="file" accept={ACCEPTED_EXTENSIONS} className="sr-only" onChange={pick} disabled={mutation.isPending} />
      {error && (
        <span role="alert" className="ml-2 text-sm font-medium text-red-700">
          {error}
        </span>
      )}
    </span>
  )
}
