/** Un horaire de l'horaire type d'une formation (US-036 ; GLOSSARY.md :
 *  Horaire type) : un jour numéroté, pas une date. */
export type TemplateBlock = {
  id: string
  trainingId: string
  dayNumber: number
  startsAt: string
  endsAt: string
  moduleId: string | null
  moduleTitle: string | null
  trainerName: string | null
}

/** L'horaire type va du jour 1 au jour 30, affiché cinq jours à la fois. */
export const TEMPLATE_DAYS = 30
export const TEMPLATE_PAGE = 5
