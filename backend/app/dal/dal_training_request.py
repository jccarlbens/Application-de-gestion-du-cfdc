"""Les demandes de formation (US-014), journalisées. Le nom `training_requests`
évite l'homonyme avec les demandes de correction (Epic 5)."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    case,
    func,
    select,
)
from sqlalchemy.orm import Mapped, Session, aliased, mapped_column, sessionmaker

from app.core.exceptions import RecordNotFoundError
from app.dal.dal_audit import AuditPolicy
from app.dal.dal_training import TrainingModel
from app.dal.dal_user import UserModel
from app.dal.database import Base, SessionLocal, SoftDeleted
from app.entities.ent_training_request import (
    EntTrainingRequest,
    EntTrainingRequestInput,
    RequestState,
)
from app.entities.ent_training_session import SessionStatus


class TrainingRequestModel(SoftDeleted, Base):
    __tablename__ = "training_requests"
    __audit__ = AuditPolicy(subject=lambda r: ("training_requests", r.id))

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    requesting_service: Mapped[str] = mapped_column(String(150))
    is_external: Mapped[bool] = mapped_column(Boolean, default=False)
    # Une date du calendrier de l'AAN, sans heure ni fuseau (E3-8).
    received_on: Mapped[date] = mapped_column(Date, index=True)
    training_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trainings.id"), index=True)
    expected_participants: Mapped[int] = mapped_column(Integer)
    desired_period: Mapped[str | None] = mapped_column(String(100))
    comment: Mapped[str | None] = mapped_column(String(2000))
    # Classée sans suite (US-033, décision 3) ; l'état lui-même se calcule.
    closed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    close_reason: Mapped[str | None] = mapped_column(String(2000))
    recorded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())


_CLOSER = aliased(UserModel)
_RECORDER = aliased(UserModel)


def request_state():
    """L'état d'une demande, en SQL (US-033, décision 2) : planifiée dès
    qu'une session non supprimée n'a pas échoué ; sinon sans suite si elle est
    classée ou si toutes ses sessions ont échoué ; sinon reçue. Jusqu'à US-038,
    une session échouée est une session « annulée »."""
    # Import tardif : le module des sessions importe déjà celui-ci.
    from app.dal.dal_training_session import TrainingSessionModel

    sessions = select(func.count(TrainingSessionModel.id)).where(
        TrainingSessionModel.request_id == TrainingRequestModel.id, TrainingSessionModel.deleted_at.is_(None)
    )
    live = sessions.where(TrainingSessionModel.status != SessionStatus.CANCELLED.value).scalar_subquery()
    return case(
        (live > 0, RequestState.PLANNED.value),
        (TrainingRequestModel.closed_at.is_not(None), RequestState.CLOSED.value),
        (sessions.scalar_subquery() > 0, RequestState.CLOSED.value),
        else_=RequestState.RECEIVED.value,
    )


def _name(user):
    return (user.first_name + " " + user.last_name + " (" + user.badge + ")")


def _select():
    return (
        select(
            TrainingRequestModel,
            TrainingModel.title,
            _name(_CLOSER).label("closer"),
            _name(_RECORDER).label("recorder"),
            request_state().label("state"),
        )
        .join(TrainingModel, TrainingModel.id == TrainingRequestModel.training_id)
        .join(_RECORDER, _RECORDER.id == TrainingRequestModel.recorded_by)
        .outerjoin(_CLOSER, _CLOSER.id == TrainingRequestModel.closed_by)
    )


def _entity(
    model: TrainingRequestModel, training_title: str, closer: str | None, recorder: str, state: str
) -> EntTrainingRequest:
    return EntTrainingRequest(
        id=model.id,
        requesting_service=model.requesting_service,
        is_external=model.is_external,
        received_on=model.received_on,
        training_id=model.training_id,
        training_title=training_title,
        expected_participants=model.expected_participants,
        desired_period=model.desired_period,
        comment=model.comment,
        state=RequestState(state),
        closed_by_name=closer,
        closed_at=model.closed_at,
        close_reason=model.close_reason,
        recorded_by_name=recorder,
        created_at=model.created_at,
        deleted_at=model.deleted_at,
        deletion_reason=model.deletion_reason,
    )


class DalTrainingRequest:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def list(self, state: RequestState | None = None) -> list[EntTrainingRequest]:
        """De la plus récente à la plus ancienne (US-014, décision 5)."""
        with self._sessions() as session:
            query = (
                _select()
                .where(TrainingRequestModel.deleted_at.is_(None))
                .order_by(TrainingRequestModel.received_on.desc(), TrainingRequestModel.created_at.desc())
            )
            if state is not None:
                query = query.where(request_state() == state.value)
            return [_entity(*row) for row in session.execute(query)]

    def get(self, request_id: uuid.UUID) -> EntTrainingRequest:
        with self._sessions() as session:
            row = session.execute(_select().where(TrainingRequestModel.id == request_id)).one_or_none()
            if row is None:
                raise RecordNotFoundError("Cette demande de formation n'existe pas.")
            return _entity(*row)

    def create(self, data: EntTrainingRequestInput, recorded_by: uuid.UUID) -> EntTrainingRequest:
        with self._sessions() as session:
            model = TrainingRequestModel(**data.__dict__, recorded_by=recorded_by)
            session.add(model)
            session.commit()
            request_id = model.id
        return self.get(request_id)

    def update(self, request_id: uuid.UUID, data: EntTrainingRequestInput) -> EntTrainingRequest:
        """Une modification ordinaire, champ par champ, que le journal voit."""
        with self._sessions() as session:
            model = self._model(session, request_id)
            for key, value in data.__dict__.items():
                setattr(model, key, value)
            session.commit()
        return self.get(request_id)

    def close(self, request_id: uuid.UUID, closed_by: uuid.UUID, reason: str, now: datetime) -> EntTrainingRequest:
        """Classer sans suite (US-033, décision 3)."""
        with self._sessions() as session:
            model = self._model(session, request_id)
            model.closed_by, model.closed_at, model.close_reason = closed_by, now, reason
            session.commit()
        return self.get(request_id)

    def reopen(self, request_id: uuid.UUID) -> None:
        """Effacer le classement : une session vient d'être planifiée."""
        with self._sessions() as session:
            model = self._model(session, request_id)
            model.closed_by = model.closed_at = model.close_reason = None
            session.commit()

    @staticmethod
    def _model(session: Session, request_id: uuid.UUID) -> TrainingRequestModel:
        model = session.get(TrainingRequestModel, request_id)
        if model is None:
            raise RecordNotFoundError("Cette demande de formation n'existe pas.")
        return model
