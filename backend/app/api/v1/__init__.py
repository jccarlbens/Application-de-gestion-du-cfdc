from fastapi import APIRouter

from app.api.v1 import auth, corrections, dashboard, deletions, documents, exports, health, history, overview, participants, password, schedule_blocks, schedule_template, training_requests, training_sessions, trainings, users, welcome_message

router = APIRouter()

# Le routeur de chaque ressource s'ajoute ici à mesure qu'il est construit.
router.include_router(health.router)
router.include_router(users.router)
router.include_router(password.router)
router.include_router(history.router)
router.include_router(auth.router)
router.include_router(trainings.router)
router.include_router(documents.router)
router.include_router(training_requests.router)
# Avant les sessions : « /training-sessions/export » n'est pas un identifiant.
router.include_router(exports.router)
router.include_router(training_sessions.router)
router.include_router(schedule_blocks.router)
router.include_router(schedule_template.router)
router.include_router(participants.router)
router.include_router(corrections.router)
router.include_router(deletions.router)
router.include_router(overview.router)
router.include_router(welcome_message.router)
router.include_router(dashboard.router)
