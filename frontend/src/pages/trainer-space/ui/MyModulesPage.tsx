import { useQuery, useQueryClient } from '@tanstack/react-query'
import { CorrectionButton } from '../../../entities/correction'
import { FilePicker, downloadUrl, formatDay, formatSize, replaceDocument, uploadDocument } from '../../../entities/document'
import { fetchMyModules, type MyTraining } from '../../../entities/training'
import { fetchMySlots, formatDayLong, formatTime, type TrainerSlot } from '../../../entities/training-session'
import { isTrainer } from '../../../entities/viewer'
import { ApiError } from '../../../shared/api'
import { AccessDenied } from '../../../shared/ui'
import { AppShell } from '../../../widgets/app-shell'

/** Les prochains créneaux d'un module, sur 30 jours (US-017, Q9). */
function UpcomingSlots({ title, slots }: { title: string; slots: TrainerSlot[] | undefined }) {
  if (!slots) return null
  return (
    <div className="mt-2">
      <h4 className="text-sm font-medium text-brand-900">Prochains créneaux</h4>
      {slots.length === 0 ? (
        <p className="text-sm text-brand-700">Aucun créneau dans les 30 prochains jours.</p>
      ) : (
        <ul className="space-y-0.5" aria-label={`Prochains créneaux de « ${title} »`}>
          {slots.map((slot) => (
            <li key={slot.id} className="text-sm text-brand-900 first-letter:uppercase">
              {formatDayLong(slot.day)}, {formatTime(slot.startsAt)} – {formatTime(slot.endsAt)}
              {slot.sessionLabel && <span className="text-brand-700"> · {slot.sessionLabel}</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function TrainingCard({ training, slots }: { training: MyTraining; slots: TrainerSlot[] | undefined }) {
  const queryClient = useQueryClient()
  // Après un dépôt, la liste se relit ; l'historique de la formation aussi.
  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ['my-modules'] })
    void queryClient.invalidateQueries({ queryKey: ['documents', training.id] })
  }
  return (
    <section aria-labelledby={`formation-${training.id}`} className="mb-8 rounded-md border border-brand-100 p-4">
      <h2 id={`formation-${training.id}`} className="text-base font-semibold text-brand-900">
        {training.title}
      </h2>
      <p className="text-sm text-brand-700">
        {training.domainName} › {training.subdomainName}
      </p>
      {training.description && <p className="mt-2 whitespace-pre-line text-sm text-brand-900">{training.description}</p>}
      <ol className="mt-4 space-y-3">
        {training.modules.map((module) => (
          <li key={module.id} className="border-l-2 border-brand-100 pl-3">
            <h3 className="font-medium text-brand-900">{module.title}</h3>
            {module.description && <p className="whitespace-pre-line text-sm text-brand-900">{module.description}</p>}
            {module.documents.length === 0 ? (
              <p className="mt-1 text-sm text-brand-700">Pas encore de document pour ce module.</p>
            ) : (
              <ul className="mt-1 space-y-1" aria-label={`Documents de « ${module.title} »`}>
                {module.documents.map((document) => (
                  <li key={document.id} className="flex flex-wrap gap-x-3 text-sm">
                    <a href={downloadUrl(document.id)} className="font-medium text-brand-700 underline">
                      {document.fileName}
                    </a>
                    <span className="text-brand-700">
                      {formatSize(document.sizeBytes)} · {formatDay(document.uploadedAt)}
                    </span>
                    {/* Seulement ce qu'il a déposé lui-même (US-034) ; le serveur le vérifie. */}
                    {document.isMine && (
                      <FilePicker
                        label={`Remplacer « ${document.fileName} »`}
                        send={(file) => replaceDocument(document.id, file)}
                        onSent={refresh}
                      />
                    )}
                  </li>
                ))}
              </ul>
            )}
            <p className="mt-1">
              <FilePicker
                label={`Déposer un document dans « ${module.title} »`}
                send={(file) => uploadDocument(module.id, file)}
                onSent={refresh}
              />
            </p>
            <UpcomingSlots title={module.title} slots={slots?.filter((slot) => slot.moduleId === module.id)} />
            <CorrectionButton
              compact
              options={[{ type: 'module', id: module.id, label: `Le module « ${module.title} »` }]}
              subject={{ type: 'trainings', id: training.id }}
            />
          </li>
        ))}
      </ol>
    </section>
  )
}

function MyModules() {
  const trainings = useQuery({ queryKey: ['my-modules'], queryFn: fetchMyModules })
  const slots = useQuery({ queryKey: ['my-slots'], queryFn: fetchMySlots })
  if (trainings.isPending) return <p className="text-brand-900">Chargement de vos modules…</p>
  if (trainings.isError) {
    return (
      <p role="alert" className="font-medium text-red-700">
        {trainings.error instanceof ApiError ? trainings.error.message : 'Le serveur ne répond pas.'}
      </p>
    )
  }
  if (trainings.data.length === 0) return <p className="text-brand-900">Aucun module ne vous est confié pour l'instant.</p>
  return (
    <>
      {trainings.data.map((training) => (
        <TrainingCard key={training.id} training={training} slots={slots.data} />
      ))}
    </>
  )
}

/** « Mes modules » (US-013) : les modules du formateur, leurs documents et,
 *  depuis US-017, leurs prochains créneaux ; depuis US-034, il y dépose ses
 *  documents et remplace ceux qu'il a déposés. */
export function MyModulesPage() {
  return (
    <AppShell>
      {(viewer) =>
        isTrainer(viewer.roles) ? (
          <div className="max-w-3xl">
            <h1 className="mb-6 text-lg font-semibold text-brand-900">Mes modules</h1>
            <MyModules />
          </div>
        ) : (
          <AccessDenied />
        )
      }
    </AppShell>
  )
}
