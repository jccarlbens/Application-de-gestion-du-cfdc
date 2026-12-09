// Icônes en trait de l'accueil (US-032), dessinées en SVG : aucune dépendance.
import type { ReactNode } from 'react'

function Icon({ children }: { children: ReactNode }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" className="h-5 w-5" aria-hidden="true">
      {children}
    </svg>
  )
}

export const CalendarIcon = () => (
  <Icon><rect x="3" y="4" width="18" height="18" rx="2" /><path d="M16 2v4M8 2v4M3 10h18" /></Icon>
)
export const InboxIcon = () => (
  <Icon><path d="M22 12h-6l-2 3h-4l-2-3H2" /><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z" /></Icon>
)
export const ActivityIcon = () => (
  <Icon><path d="M22 12h-4l-3 9L9 3l-3 9H2" /></Icon>
)
export const ChartIcon = () => (
  <Icon><path d="M3 3v18h18" /><path d="M8 17V11M13 17V7M18 17v-4" /></Icon>
)
export const MegaphoneIcon = () => (
  <Icon><path d="m3 11 18-5v12L3 14v-3z" /><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6" /></Icon>
)
export const ArrowIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4" aria-hidden="true">
    <path d="M5 12h14M13 5l7 7-7 7" />
  </svg>
)
