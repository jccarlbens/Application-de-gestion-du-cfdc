import { apiGet, apiPut } from '../../../shared/api'
import type { WelcomeMessage } from '../model/welcomeMessage'

type Dto = { id: string; text: string; updated_at: string; updated_by_name: string }

const toMessage = (d: Dto): WelcomeMessage => ({
  id: d.id, text: d.text, updatedAt: d.updated_at, updatedByName: d.updated_by_name,
})

export const WELCOME_MESSAGE_KEY = ['welcome-message'] as const

/** Le message, ou `null` s'il n'a jamais été écrit. */
export async function fetchWelcomeMessage(): Promise<WelcomeMessage | null> {
  const dto = await apiGet<Dto | null>('/welcome-message')
  return dto ? toMessage(dto) : null
}

/** Écrit, remplace ou vide (texte vide) le message : le coordonnateur seul. */
export async function saveWelcomeMessage(text: string): Promise<WelcomeMessage> {
  return toMessage(await apiPut<Dto>('/welcome-message', { text }))
}
