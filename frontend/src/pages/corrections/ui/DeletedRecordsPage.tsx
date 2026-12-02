import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { DELETED_KEY, RestoreRecordButton, fetchDeletedRecords, subjectPath } from '../../../entities/correction'
import { isAdmin } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'

function DeletedRecords() {
  const queryClient = useQueryClient()
  const records = useQuery({ queryKey: DELETED_KEY, queryFn: fetchDeletedRecords })
  if (records.isPending) return <p className="text-brand-900">Chargement…</p>
  if (records.isError) {
    return <p role="alert" className="font-medium text-red-700">{records.error instanceof ApiError ? records.error.message : 'Le serveur ne répond pas.'}</p>
  }
  if (records.data.length === 0) return <p className="text-brand-900">Aucune fiche supprimée.</p>
  return (
    <ul className="space-y-3" aria-label="Fiches supprimées">
      {records.data.map((r) => {
        const path = subjectPath(r.subjectType, r.subjectId)
        return (
          <li key={`${r.targetType}-${r.targetId}`} className="rounded-md border border-brand-100 p-3">
            <p className="font-medium text-brand-900">{path ? <Link to={path} className="underline">{r.label}</Link> : r.label}</p>
            <p className="text-sm text-brand-700">
              Supprimée par {r.deletedByName}, le {new Intl.DateTimeFormat('fr-FR').format(new Date(r.deletedAt))} : {r.deletionReason}
            </p>
            <RestoreRecordButton
              type={r.targetType}
              id={r.targetId}
              onDone={() => {
                void queryClient.invalidateQueries({ queryKey: DELETED_KEY })
                void queryClient.invalidateQueries({ queryKey: ['history', r.subjectType, r.subjectId] })
              }}
            />
          </li>
        )
      })}
    </ul>
  )
}

/** « Fiches supprimées » (US-023) : l'administrateur les retrouve et les restaure. */
export function DeletedRecordsPage() {
  return (
    <AppShell>
      {(viewer) =>
        isAdmin(viewer.roles) ? (
          <div className="max-w-3xl">
            <p className="mb-2 text-sm"><Link to="/corrections" className="text-brand-700 underline">Demandes de correction</Link></p>
            <h1 className="mb-6 text-lg font-semibold text-brand-900">Fiches supprimées</h1>
            <DeletedRecords />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
