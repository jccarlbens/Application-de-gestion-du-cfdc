"""Supprimer une fiche sans l'effacer, et la restaurer (US-023).

Cinq tables portent les colonnes `deleted_at`, `deleted_by`, `deletion_reason`
(`SoftDeleted`) : formations, modules, demandes de formation, sessions,
participants. Ce qui « disparaît avec la fiche » (modules et documents d'une
formation, documents d'un module, horaires d'une session) n'est pas marqué : les
lectures l'écartent quand sa fiche est supprimée, et la restauration le rend.
Chaque marque est une modification ordinaire, que le journal voit."""

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.exceptions import RecordNotFoundError
from app.dal.dal_correction import CorrectionRequestModel
from app.dal.dal_participant import EnrollmentModel, ParticipantModel
from app.dal.dal_schedule_template import ScheduleTemplateBlockModel
from app.dal.dal_training import ModuleModel, TrainingModel
from app.dal.dal_training_request import TrainingRequestModel
from app.dal.dal_training_session import ScheduleBlockModel, TrainingSessionModel
from app.dal.dal_user import UserModel
from app.dal.database import SessionLocal
from app.entities.ent_correction import CorrectionStatus
from app.entities.ent_deletion import EntDeletedRecord

MODELS = {
    "training": TrainingModel,
    "module": ModuleModel,
    "training_request": TrainingRequestModel,
    "training_session": TrainingSessionModel,
    "participant": ParticipantModel,
}


def _day(value) -> str:
    return value.strftime("%d/%m/%Y")


def _count(session: Session, query) -> int:
    return session.scalar(query) or 0


class DalDeletion:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def _model(self, session: Session, target_type: str, target_id: uuid.UUID):
        model = session.get(MODELS[target_type], target_id)
        if model is None:
            raise RecordNotFoundError("Cette fiche n'existe pas.")
        return model

    def is_deleted(self, target_type: str, target_id: uuid.UUID) -> bool:
        with self._sessions() as session:
            return self._model(session, target_type, target_id).deleted_at is not None

    def blockers(self, target_type: str, target_id: uuid.UUID) -> list[str]:
        """Ce qui empêche la suppression (US-023, décision 1) ; vide si rien."""
        with self._sessions() as session:
            self._model(session, target_type, target_id)
            found: list[str] = []
            live_sessions = TrainingSessionModel.deleted_at.is_(None)
            if target_type == "training":
                if _count(session, select(func.count()).where(TrainingSessionModel.training_id == target_id, live_sessions)):
                    found.append("elle a des sessions")
                if _count(session, select(func.count()).where(
                        TrainingRequestModel.training_id == target_id, TrainingRequestModel.deleted_at.is_(None))):
                    found.append("elle a des demandes de formation")
            elif target_type == "module":
                if _count(session, select(func.count()).select_from(ScheduleBlockModel)
                          .join(TrainingSessionModel, TrainingSessionModel.id == ScheduleBlockModel.session_id)
                          .where(ScheduleBlockModel.module_id == target_id, live_sessions)):
                    found.append("il a des horaires")
                if _count(session, select(func.count()).select_from(ScheduleTemplateBlockModel)
                          .where(ScheduleTemplateBlockModel.module_id == target_id)):
                    found.append("il est dans l'horaire type de sa formation")
            elif target_type == "training_request":
                # Sa session part avec elle (US-039, décision 4), si personne n'y est inscrit.
                if _count(session, select(func.count()).select_from(EnrollmentModel)
                          .join(TrainingSessionModel, TrainingSessionModel.id == EnrollmentModel.session_id)
                          .where(TrainingSessionModel.request_id == target_id, live_sessions, EnrollmentModel.withdrawn_at.is_(None))):
                    found.append("sa session a des inscrits")
            elif target_type == "training_session":
                model = session.get(TrainingSessionModel, target_id)
                if model.request_id is not None and _count(session, select(func.count()).where(
                        TrainingRequestModel.id == model.request_id, TrainingRequestModel.deleted_at.is_(None))):
                    found.append("elle naît d'une demande de formation, supprimez plutôt la demande")
                if _count(session, select(func.count()).where(
                        EnrollmentModel.session_id == target_id, EnrollmentModel.withdrawn_at.is_(None))):
                    found.append("elle a des inscrits")
            elif target_type == "participant":
                # Seules les inscriptions actives bloquent : un participant ne
                # s'enregistre qu'en s'inscrivant (US-018) ; un doublon se retire de
                # ses sessions, puis se supprime (US-023, décidé le 2026-12-02).
                if _count(session, select(func.count()).where(
                        EnrollmentModel.participant_id == target_id, EnrollmentModel.withdrawn_at.is_(None))):
                    found.append("il est encore inscrit à une session")
            return found

    def deleted_parent(self, target_type: str, target_id: uuid.UUID) -> str | None:
        """La fiche dont dépend celle-ci, si elle est supprimée : à restaurer d'abord."""
        with self._sessions() as session:
            model = self._model(session, target_type, target_id)
            parents = []
            if target_type in ("module", "training_request", "training_session"):
                parents.append(("la formation", session.get(TrainingModel, model.training_id)))
            if target_type == "training_session" and model.request_id:
                parents.append(("la demande de formation", session.get(TrainingRequestModel, model.request_id)))
            for name, parent in parents:
                if parent is not None and parent.deleted_at is not None:
                    return name
            return None

    def mark(
        self, target_type: str, target_id: uuid.UUID, by: uuid.UUID, now: datetime, reason: str,
        validates: uuid.UUID | None = None, note: str | None = None,
    ) -> None:
        """Supprime la fiche ; avec `validates`, valide aussi la demande de
        correction, dans la même transaction (US-023, décision 4)."""
        with self._sessions() as session:
            model = self._model(session, target_type, target_id)
            model.deleted_at, model.deleted_by, model.deletion_reason = now, by, reason
            if target_type == "training_request":
                # Sa session part avec elle, à la même heure : la restauration la
                # retrouve ainsi (US-039, décision 4).
                for child in session.scalars(select(TrainingSessionModel).where(
                        TrainingSessionModel.request_id == target_id, TrainingSessionModel.deleted_at.is_(None))):
                    child.deleted_at, child.deleted_by, child.deletion_reason = now, by, reason
            if validates is not None:
                request = session.get(CorrectionRequestModel, validates)
                request.status = CorrectionStatus.CORRECTED.value
                request.decided_by, request.decided_at, request.decision_note = by, now, note
            session.commit()

    def restore(self, target_type: str, target_id: uuid.UUID, reason: str) -> None:
        """Rend la fiche. Le motif de la restauration reste dans
        `deletion_reason`, que le journal garde avec l'avant et l'après."""
        with self._sessions() as session:
            model = self._model(session, target_type, target_id)
            if target_type == "training_request":
                for child in session.scalars(select(TrainingSessionModel).where(
                        TrainingSessionModel.request_id == target_id, TrainingSessionModel.deleted_at == model.deleted_at)):
                    child.deleted_at, child.deleted_by = None, None
                    child.deletion_reason = f"Restaurée : {reason}"
            model.deleted_at, model.deleted_by = None, None
            model.deletion_reason = f"Restaurée : {reason}"
            session.commit()

    def list_deleted(self) -> list[EntDeletedRecord]:
        """Toutes les fiches supprimées, les plus récentes d'abord."""
        name = UserModel.first_name + " " + UserModel.last_name + " (" + UserModel.badge + ")"
        found: list[EntDeletedRecord] = []
        with self._sessions() as session:
            def rows(model, *extra):
                return session.execute(
                    select(model, name, *extra).join(UserModel, UserModel.id == model.deleted_by).where(model.deleted_at.is_not(None))
                )

            def add(target_type, model, label, subject_type, subject_id, who):
                found.append(EntDeletedRecord(target_type, model.id, label, subject_type, subject_id,
                                              model.deleted_at, who, model.deletion_reason or ""))

            for t, who in rows(TrainingModel):
                add("training", t, f"Formation « {t.title} »", "trainings", t.id, who)
            for m, who, title in session.execute(
                select(ModuleModel, name, TrainingModel.title).join(UserModel, UserModel.id == ModuleModel.deleted_by)
                .join(TrainingModel, TrainingModel.id == ModuleModel.training_id).where(ModuleModel.deleted_at.is_not(None))
            ):
                add("module", m, f"Module « {m.title} » de la formation « {title} »", "trainings", m.training_id, who)
            for r, who in rows(TrainingRequestModel):
                add("training_request", r, f"Demande de formation du service « {r.requesting_service} », reçue le {_day(r.received_on)}",
                    "training_requests", r.id, who)
            for s, who, title in session.execute(
                select(TrainingSessionModel, name, TrainingModel.title).join(UserModel, UserModel.id == TrainingSessionModel.deleted_by)
                .join(TrainingModel, TrainingModel.id == TrainingSessionModel.training_id).where(TrainingSessionModel.deleted_at.is_not(None))
            ):
                label = f" — {s.label}" if s.label else ""
                add("training_session", s, f"Session « {title}{label} » (du {_day(s.starts_on)} au {_day(s.ends_on)})",
                    "training_sessions", s.id, who)
            for p, who in rows(ParticipantModel):
                add("participant", p, f"Participant {p.last_name} {p.first_name}", "participants", p.id, who)
        return sorted(found, key=lambda r: r.deleted_at, reverse=True)
