import { createBrowserRouter } from 'react-router-dom'
import { AccountPage } from '../pages/account'
import { NewAccountPage } from '../pages/account-new'
import { AccountsPage } from '../pages/accounts'
import { DocumentsPage } from '../pages/documents'
import { DomainsPage } from '../pages/domains'
import { CorrectionsPage, DeletedRecordsPage, MyCorrectionsPage } from '../pages/corrections'
import { HomePage, OverviewPage, SectionPage } from '../pages/home'
import { LoginPage } from '../pages/login'
import { RequestPage } from '../pages/request'
import { ParticipantPage, ParticipantsPage } from '../pages/participants'
import { NewRequestPage } from '../pages/request-new'
import { RequestsPage } from '../pages/requests'
import { SessionPage } from '../pages/session'
import { NewSessionPage } from '../pages/session-new'
import { SessionsPage } from '../pages/sessions'
import { ForgotPasswordPage, SetPasswordPage } from '../pages/set-password'
import { MyModulesPage, MySessionsPage } from '../pages/trainer-space'
import { TrainingPage } from '../pages/training'
import { NewTrainingPage } from '../pages/training-new'
import { TrainingsPage } from '../pages/trainings'
import { MENU } from '../widgets/app-shell'

// Les menus dont l'écran existe déjà ; les autres mènent à « Bientôt disponible ».
const BUILT = new Set(['comptes', 'formations', 'documents', 'mes-modules', 'demandes', 'sessions', 'participants', 'mes-sessions', 'mes-corrections', 'corrections', 'vue-ensemble'])

export const router = createBrowserRouter([
  // Pages réservées aux personnes connectées : sans session, retour à /connexion.
  { path: '/', element: <HomePage /> },
  { path: '/comptes', element: <AccountsPage /> },
  { path: '/comptes/nouveau', element: <NewAccountPage /> },
  { path: '/comptes/:badge', element: <AccountPage /> },
  { path: '/formations', element: <TrainingsPage /> },
  { path: '/formations/nouvelle', element: <NewTrainingPage /> },
  { path: '/formations/domaines', element: <DomainsPage /> },
  { path: '/formations/:id', element: <TrainingPage /> },
  { path: '/documents', element: <DocumentsPage /> },
  { path: '/mes-modules', element: <MyModulesPage /> },
  { path: '/mes-sessions', element: <MySessionsPage /> },
  { path: '/demandes', element: <RequestsPage /> },
  { path: '/demandes/nouvelle', element: <NewRequestPage /> },
  { path: '/demandes/:id', element: <RequestPage /> },
  { path: '/sessions', element: <SessionsPage /> },
  { path: '/sessions/nouvelle', element: <NewSessionPage /> },
  { path: '/sessions/:id', element: <SessionPage /> },
  { path: '/participants', element: <ParticipantsPage /> },
  { path: '/mes-demandes-de-correction', element: <MyCorrectionsPage /> },
  { path: '/corrections', element: <CorrectionsPage /> },
  { path: '/fiches-supprimees', element: <DeletedRecordsPage /> },
  { path: '/participants/:id', element: <ParticipantPage /> },
  { path: '/vue-ensemble', element: <OverviewPage /> },
  ...MENU.filter((item) => !BUILT.has(item.key)).map((item) => ({
    path: item.path,
    element: <SectionPage menuKey={item.key} />,
  })),
  // Pages ouvertes.
  { path: '/connexion', element: <LoginPage /> },
  { path: '/mot-de-passe', element: <SetPasswordPage /> },
  { path: '/mot-de-passe-oublie', element: <ForgotPasswordPage /> },
])
