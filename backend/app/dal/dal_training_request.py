"""Les demandes de formation (US-014), journalisées. Le nom `training_requests`
évite l'homonyme avec les demandes de correction (Epic 5).

Depuis US-039, enregistrer une demande crée sa session, et ajuster ses dates
déplace sa session, dans la même transaction."""

import uuid
from collections.abc import Sequence
from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    func,
    select,
    true,
)
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from app.core.exceptions import RecordNotFoundError
from app.dal.dal_audit import AuditPolicy
from app.dal.dal_training import TrainingModel
from app.dal.dal_user import UserModel
from app.dal.database import Base, SessionLocal, SoftDeleted
from app.entities.ent_training_request import (
    EntTrainingRequest,
    EntTrainingRequestInput,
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
    comment: Mapped[str | None] = mapped_column(String(2000))
    recorded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())


def _main_session():
    """Sa session (US-039) : la première créée, non supprimée. Import tardif :
    le module des sessions importe déjà celui-ci."""
    from app.dal.dal_training_session import TrainingSessionModel as S

    return (
        select(S.id.label("session_id"), S.starts_on, S.ends_on, S.status)
        .where(S.request_id == TrainingRequestModel.id, S.deleted_at.is_(None))
        .order_by(S.created_at)
        .limit(1)
        .lateral("main_session")
    )


def _select():
    recorder = (UserModel.first_name + " " + UserModel.last_name + " (" + UserModel.badge + ")").label("recorder")
    main = _main_session()
    return (
        select(TrainingRequestModel, TrainingModel.title, recorder, main.c.session_id, main.c.starts_on, main.c.ends_on, main.c.status)
        .join(TrainingModel, TrainingModel.id == TrainingRequestModel.training_id)
        .join(UserModel, UserModel.id == TrainingRequestModel.recorded_by)
        .outerjoin(main, true())
    )


def _entity(
    model: TrainingRequestModel, training_title: str, recorder: str,
    session_id: uuid.UUID | None, starts_on: date | None, ends_on: date | None, status: str | None,
) -> EntTrainingRequest:
    return EntTrainingRequest(
        id=model.id,
        requesting_service=model.requesting_service,
        is_external=model.is_external,
        received_on=model.received_on,
        training_id=model.training_id,
        training_title=training_title,
        expected_participants=model.expected_participants,
        comment=model.comment,
        recorded_by_name=recorder,
        created_at=model.created_at,
        session_id=session_id,
        starts_on=starts_on,
        ends_on=ends_on,
        session_status=status,
        deleted_at=model.deleted_at,
        deletion_reason=model.deletion_reason,
    )


class DalTrainingRequest:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def list(self) -> list[EntTrainingRequest]:
        """De la plus récente à la plus ancienne (US-014, décision 5). La BLL
        filtre par état : « terminée » dépend du jour."""
        with self._sessions() as session:
            query = (
                _select()
                .where(TrainingRequestModel.deleted_at.is_(None))
                .order_by(TrainingRequestModel.received_on.desc(), TrainingRequestModel.created_at.desc())
            )
            return [_entity(*row) for row in session.execute(query)]

    def get(self, request_id: uuid.UUID) -> EntTrainingRequest:
        with self._sessions() as session:
            row = session.execute(_select().where(TrainingRequestModel.id == request_id)).one_or_none()
            if row is None:
                raise RecordNotFoundError("Cette demande de formation n'existe pas.")
            return _entity(*row)

    def create(
        self, data: EntTrainingRequestInput, starts_on: date, ends_on: date, recorded_by: uuid.UUID,
        blocks: Sequence[tuple[date, time, time, uuid.UUID | None]] | None = None,
    ) -> EntTrainingRequest:
        """La demande et sa session, dans une seule transaction (US-039), avec les
        horaires recopiés de l'horaire type de la formation (US-036)."""
        from app.dal.dal_training_session import ScheduleBlockModel, TrainingSessionModel

        with self._sessions() as session:
            model = TrainingRequestModel(**data.__dict__, recorded_by=recorded_by)
            session.add(model)
            session.flush()
            training_session = TrainingSessionModel(
                training_id=model.training_id, request_id=model.id, starts_on=starts_on, ends_on=ends_on,
                planned_by=recorded_by, status=SessionStatus.PLANNED.value,
            )
            session.add(training_session)
            session.flush()
            # Un par un, dans l'ordre des dates : le journal les raconte dans cet ordre.
            for day, starts_at, ends_at, module_id in sorted(blocks or [], key=lambda b: (b[0], b[1])):
                session.add(ScheduleBlockModel(
                    session_id=training_session.id, day=day, starts_at=starts_at, ends_at=ends_at,
                    module_id=module_id, added_by=recorded_by,
                ))
                session.flush()
            session.commit()
            request_id = model.id
        return self.get(request_id)

    def update(
        self, request_id: uuid.UUID, data: EntTrainingRequestInput,
        session_id: uuid.UUID | None = None, dates: tuple[date, date] | None = None,
    ) -> EntTrainingRequest:
        """Une modification ordinaire, champ par champ, que le journal voit ; avec
        `dates`, sa session se déplace dans la même transaction (US-039)."""
        from app.dal.dal_training_session import move_session

        with self._sessions() as session:
            model = self._model(session, request_id)
            for key, value in data.__dict__.items():
                setattr(model, key, value)
            session.flush()
            if session_id is not None and dates is not None:
                move_session(session, session_id, *dates)
            session.commit()
        return self.get(request_id)

    @staticmethod
    def _model(session: Session, request_id: uuid.UUID) -> TrainingRequestModel:
        model = session.get(TrainingRequestModel, request_id)
        if model is None:
            raise RecordNotFoundError("Cette demande de formation n'existe pas.")
        return model
