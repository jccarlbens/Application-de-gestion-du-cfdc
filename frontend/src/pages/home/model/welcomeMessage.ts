/** Le message d'accueil (US-031) : un seul, écrit par le coordonnateur. */
export type WelcomeMessage = {
  id: string
  text: string
  updatedAt: string
  updatedByName: string
}

/** La longueur maximale du message (US-031, décision 1). */
export const WELCOME_MESSAGE_MAX = 1000
