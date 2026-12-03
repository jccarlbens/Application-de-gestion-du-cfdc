import { exportUrl } from './exportUrl'

const button = 'rounded-md border border-brand-100 px-3 py-1.5 text-sm font-medium text-brand-900 hover:border-brand-600'

/** « Excel » et « PDF » : deux liens de téléchargement. Le serveur applique les
 *  droits et retire les données personnelles comme à l'écran. */
export function ExportButtons({ path, query = '', label }: { path: string; query?: string; label: string }) {
  return (
    <div className="flex items-center gap-2" role="group" aria-label={`Exporter ${label}`}>
      <span className="text-sm text-brand-700">Exporter :</span>
      <a href={exportUrl(path, 'xlsx', query)} download className={button}>Excel</a>
      <a href={exportUrl(path, 'pdf', query)} download className={button}>PDF</a>
    </div>
  )
}
