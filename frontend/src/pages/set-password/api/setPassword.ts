import { apiPost, apiPostJson } from '../../../shared/api'

export function setPasswordWithLink(token: string, password: string): Promise<void> {
  return apiPost('/password/setup', { token, password })
}

/** Demande un lien de réinitialisation (US-006) : la réponse ne dit jamais si le badge existe. */
export async function requestPasswordReset(badge: string): Promise<string> {
  const answer = await apiPostJson<{ message: string }>('/password/forgot', { badge })
  return answer.message
}
