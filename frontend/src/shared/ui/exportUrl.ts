import { API_BASE_URL } from '../config'

/** L'adresse d'un export (US-029) : `path` de l'API, le format, puis la
 *  requête de la liste affichée (ses filtres). */
export function exportUrl(path: string, format: 'xlsx' | 'pdf', query = ''): string {
  return `${API_BASE_URL}${path}?format=${format}${query ? `&${query}` : ''}`
}
