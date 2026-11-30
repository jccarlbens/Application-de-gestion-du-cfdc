import { defineConfig } from 'steiger'
import fsd from '@feature-sliced/steiger-plugin'

export default defineConfig([
  ...fsd.configs.recommended,
  {
    // Temporaire (US-018, 2026-11-30) : l'entité `participant` ne sert encore
    // qu'à la fiche d'une session ; l'écran « Participants » (US-019) et
    // « Mes sessions » (US-020) s'en serviront. À retirer avec US-019.
    files: ['./src/entities/participant/**'],
    rules: { 'fsd/insignificant-slice': 'off' },
  },
])
