import { useInfiniteQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchParticipants, fullName, type ParticipantRow } from '../../../entities/participant'
import { canSeeCatalogue } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'

function Row({ row }: { row: ParticipantRow }) {
  const sessions = `${row.sessionCount} session${row.sessionCount > 1 ? 's' : ''}`
  return (
    <li>
      <Link to={`/participants/${row.id}`} className="block rounded-md border border-brand-50 px-3 py-2 hover:border-brand-600">
        <span className="flex flex-wrap items-center justify-between gap-2">
          <span className="font-medium text-brand-900">{fullName(row)}</span>
          <span className="text-sm text-brand-700">{sessions}</span>
        </span>
        <span className="block text-sm text-brand-700">
          {row.isExternal ? 'Externe' : 'Interne'} — {row.organization} · {row.jobTitle}
        </span>
      </Link>
    </li>
  )
}

/** « Participants » (US-019) : par nom, 50 à la fois ; la recherche filtre par
 *  nom dès 2 lettres, ou retrouve un NIF ou un CIN tapé en entier. */
function Participants() {
  const [query, setQuery] = useState('')
  const pages = useInfiniteQuery({
    queryKey: ['participants', 'list', query.trim()],
    queryFn: ({ pageParam }) => fetchParticipants(query, pageParam),
    initialPageParam: 0,
    getNextPageParam: (last, all) => (last.hasMore ? all.reduce((n, p) => n + p.items.length, 0) : undefined),
  })
  const rows = pages.data?.pages.flatMap((p) => p.items) ?? []
  return (
    <>
      <h1 className="mb-4 text-lg font-semibold text-brand-900">Participants</h1>
      <label className="mb-4 block text-sm font-medium text-brand-900">
        Rechercher
        <input
          className="mt-1 w-full rounded-md border border-brand-100 px-3 py-2"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Nom, prénom, ou NIF / CIN en entier"
        />
      </label>
      {pages.isPending && <p className="text-brand-900">Chargement des participants…</p>}
      {pages.isError && (
        <p role="alert" className="font-medium text-red-700">
          {pages.error instanceof ApiError ? pages.error.message : 'Le serveur ne répond pas.'}
        </p>
      )}
      {pages.data && rows.length === 0 && (
        <p className="text-brand-900">{query.trim() ? 'Aucun participant ne correspond.' : "Aucun participant pour l'instant."}</p>
      )}
      {rows.length > 0 && (
        <ul className="space-y-2" aria-label="Participants">
          {rows.map((row) => (
            <Row key={row.id} row={row} />
          ))}
        </ul>
      )}
      {pages.hasNextPage && (
        <button
          type="button"
          className="mt-4 rounded-md border border-brand-100 px-4 py-2 text-sm font-medium text-brand-900 hover:bg-brand-50 disabled:opacity-60"
          disabled={pages.isFetchingNextPage}
          onClick={() => void pages.fetchNextPage()}
        >
          {pages.isFetchingNextPage ? 'Chargement…' : 'Afficher plus'}
        </button>
      )}
    </>
  )
}

export function ParticipantsPage() {
  return (
    <AppShell>
      {(viewer) =>
        canSeeCatalogue(viewer.roles) ? (
          <div className="max-w-3xl">
            <Participants />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
