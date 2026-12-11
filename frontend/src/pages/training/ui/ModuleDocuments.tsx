import { downloadUrl, formatDay, formatSize, isCurrent, type CourseDocument } from '../../../entities/document'
import { isAdmin, type Viewer } from '../../../entities/viewer'
import { buttonClass } from '../../../shared/ui'

function DocumentLine({ document, viewer }: { document: CourseDocument; viewer: Viewer }) {
  const admin = isAdmin(viewer.roles)
  return (
    <li className="flex flex-wrap items-baseline gap-x-3 gap-y-1 text-sm">
      {/* Seuls le formateur du module et l'administrateur ouvrent un document
          (le serveur le vérifie) ; le formateur les ouvre depuis « Mes modules ». */}
      {admin ? (
        <a href={downloadUrl(document.id)} className={buttonClass('secondary', 'sm')}>
          {document.fileName}
        </a>
      ) : (
        <span className="font-medium text-brand-900">{document.fileName}</span>
      )}
      <span className="text-brand-700">
        {formatSize(document.sizeBytes)} · {formatDay(document.uploadedAt)} · {document.uploadedByName}
      </span>
    </li>
  )
}

/** Les documents de cours d'un module (US-012). Depuis US-034, seul le
 *  formateur du module dépose et remplace, depuis « Mes modules ». */
export function ModuleDocuments({ documents, viewer }: { documents: readonly CourseDocument[]; viewer: Viewer }) {
  const current = documents.filter(isCurrent)
  const replaced = documents.filter((d) => !isCurrent(d))
  const admin = isAdmin(viewer.roles)
  if (!admin && current.length === 0) return null
  return (
    <div className="mt-3 border-t border-brand-50 pt-2">
      <p className="text-sm font-semibold text-brand-900">Documents</p>
      {current.length === 0 && <p className="text-sm text-brand-900">Aucun document pour l'instant.</p>}
      <ul className="mt-1 space-y-1">
        {current.map((document) => (
          <DocumentLine key={document.id} document={document} viewer={viewer} />
        ))}
      </ul>
      {admin && replaced.length > 0 && (
        <details className="mt-2">
          <summary className="cursor-pointer text-sm text-brand-700">Versions remplacées ({replaced.length})</summary>
          <ul className="mt-1 space-y-1">
            {replaced.map((document) => (
              <DocumentLine key={document.id} document={document} viewer={viewer} />
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}
