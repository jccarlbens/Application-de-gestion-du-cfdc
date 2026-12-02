"""Les demandes de correction (US-021), journalisées **sous la fiche visée**
(un module sous sa formation, un créneau ou une inscription sous sa session).
Le texte et le motif d'un refus sont des champs « personnels » du journal :
gardés en entier, ils ne se lisent dans l'historique que par l'administrateur
et le coordonnateur (US-021, décision 2). Le nom `correction_requests` évite
l'homonyme avec `training_requests`."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func, select
from sqlalchemy.orm import Mapped, Session, aliased, mapped_column, sessionmaker

from app.core.exceptions import RecordNotFoundError
from app.dal.dal_audit import AuditPolicy
from app.dal.dal_user import UserModel
from app.dal.database import Base, SessionLocal
from app.entities.ent_correction import (
    CorrectionKind,
    CorrectionStatus,
    CorrectionTarget,
    EntCorrectionInput,
    EntCorrectionRequest,
)


class CorrectionRequestModel(Base):
    __tablename__ = "correction_requests"
    __audit__ = AuditPolicy(
        subject=lambda r: (r.subject_type, r.subject_id), personal=frozenset({"text", "decision_reason", "decision_note"})
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    target_type: Mapped[str] = mapped_column(String(20))
    target_id: Mapped[uuid.UUID] = mapped_column(index=True)
    target_label: Mapped[str] = mapped_column(String(300))
    subject_type: Mapped[str] = mapped_column(String(30))
    subject_id: Mapped[uuid.UUID] = mapped_column(index=True)
    kind: Mapped[str] = mapped_column(String(15))
    text: Mapped[str] = mapped_column(String(2000))
    status: Mapped[str] = mapped_column(String(10), default=CorrectionStatus.PENDING.value, index=True)
    requested_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())
    decided_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_reason: Mapped[str | None] = mapped_column(String(2000))
    decision_note: Mapped[str | None] = mapped_column(String(2000))


_REQUESTER = aliased(UserModel)
_DECIDER = aliased(UserModel)


def _name(user):
    return user.first_name + " " + user.last_name + " (" + user.badge + ")"


def _select():
    return (
        select(CorrectionRequestModel, _name(_REQUESTER).label("requester"), _name(_DECIDER).label("decider"))
        .join(_REQUESTER, _REQUESTER.id == CorrectionRequestModel.requested_by)
        .outerjoin(_DECIDER, _DECIDER.id == CorrectionRequestModel.decided_by)
    )


def _entity(model: CorrectionRequestModel, requester: str, decider: str | None) -> EntCorrectionRequest:
    return EntCorrectionRequest(
        id=model.id, target_type=CorrectionTarget(model.target_type), target_id=model.target_id,
        target_label=model.target_label, subject_type=model.subject_type, subject_id=model.subject_id,
        kind=CorrectionKind(model.kind), text=model.text, status=CorrectionStatus(model.status),
        requested_by=model.requested_by, requested_by_name=requester, requested_at=model.requested_at,
        decided_by_name=decider, decided_at=model.decided_at, decision_reason=model.decision_reason,
        decision_note=model.decision_note,
    )


class DalCorrection:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def get(self, request_id: uuid.UUID) -> EntCorrectionRequest:
        with self._sessions() as session:
            row = session.execute(_select().where(CorrectionRequestModel.id == request_id)).one_or_none()
            if row is None:
                raise RecordNotFoundError("Cette demande de correction n'existe pas.")
            return _entity(*row)

    def list_by_requester(self, user_id: uuid.UUID) -> list[EntCorrectionRequest]:
        """Les demandes d'une personne, les plus récentes d'abord."""
        with self._sessions() as session:
            query = (
                _select()
                .where(CorrectionRequestModel.requested_by == user_id)
                .order_by(CorrectionRequestModel.requested_at.desc())
            )
            return [_entity(*row) for row in session.execute(query)]

    def list_all(self, status: CorrectionStatus | None) -> list[EntCorrectionRequest]:
        """Toutes les demandes (US-022) : en attente, les plus anciennes d'abord ;
        sinon les plus récentes d'abord."""
        with self._sessions() as session:
            query = _select()
            if status is CorrectionStatus.PENDING:
                query = query.where(CorrectionRequestModel.status == status.value).order_by(CorrectionRequestModel.requested_at)
            else:
                if status is not None:
                    query = query.where(CorrectionRequestModel.status == status.value)
                query = query.order_by(CorrectionRequestModel.requested_at.desc())
            return [_entity(*row) for row in session.execute(query)]

    def count_pending(self) -> int:
        with self._sessions() as session:
            return session.scalar(
                select(func.count(CorrectionRequestModel.id)).where(CorrectionRequestModel.status == CorrectionStatus.PENDING.value)
            ) or 0

    def decide(
        self, request_id: uuid.UUID, status: CorrectionStatus, decided_by: uuid.UUID, now: datetime,
        reason: str | None, note: str | None,
    ) -> EntCorrectionRequest:
        with self._sessions() as session:
            model = session.get(CorrectionRequestModel, request_id)
            if model is None:
                raise RecordNotFoundError("Cette demande de correction n'existe pas.")
            model.status = status.value
            model.decided_by = decided_by
            model.decided_at = now
            model.decision_reason = reason
            model.decision_note = note
            session.commit()
        return self.get(request_id)

    def create(self, data: EntCorrectionInput, requested_by: uuid.UUID) -> EntCorrectionRequest:
        with self._sessions() as session:
            model = CorrectionRequestModel(
                target_type=data.target_type.value, target_id=data.target_id, target_label=data.target_label,
                subject_type=data.subject_type, subject_id=data.subject_id, kind=data.kind.value, text=data.text,
                status=CorrectionStatus.PENDING.value, requested_by=requested_by,
            )
            session.add(model)
            session.commit()
            request_id = model.id
        return self.get(request_id)

    def cancel(self, request_id: uuid.UUID) -> EntCorrectionRequest:
        """Une modification ordinaire du statut, que le journal voit."""
        with self._sessions() as session:
            model = session.get(CorrectionRequestModel, request_id)
            if model is None:
                raise RecordNotFoundError("Cette demande de correction n'existe pas.")
            model.status = CorrectionStatus.CANCELLED.value
            session.commit()
        return self.get(request_id)
