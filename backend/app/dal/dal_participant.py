"""Les participants et leurs inscriptions (US-018), journalisés.

Un participant se journalise sous **sa propre fiche** (`participants`) ; son
NIF, son CIN et son téléphone sont des champs personnels, gardés en entier
au journal et masqués à la lecture. Une inscription se journalise **sous sa
session**. Le nom `enrollments` évite l'homonyme avec « session »."""

import uuid
from contextlib import contextmanager
from datetime import date, datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, String, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, aliased, mapped_column, sessionmaker

from app.core.exceptions import DuplicateNameError, RecordNotFoundError
from app.dal.dal_audit import AuditPolicy
from app.dal.dal_training import ModuleModel, TrainingModel
from app.dal.dal_training_session import ScheduleBlockModel, TrainingSessionModel
from app.dal.dal_user import UserModel
from app.dal.database import Base, SessionLocal, SoftDeleted
from app.entities.ent_participant import (
    EntEnrolledName,
    EntEnrollment,
    EntMyScheduleBlock,
    EntParticipant,
    EntParticipantInput,
    EntParticipantRecord,
    EntParticipantRow,
)


class ParticipantModel(SoftDeleted, Base):
    __tablename__ = "participants"
    __audit__ = AuditPolicy(subject=lambda p: ("participants", p.id), personal=frozenset({"nif", "cin", "phone"}))
    __table_args__ = (CheckConstraint("nif IS NOT NULL OR cin IS NOT NULL", name="ck_participants_nif_or_cin"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    last_name: Mapped[str] = mapped_column(String(100))
    first_name: Mapped[str] = mapped_column(String(100))
    # « nom prénom » sans accents ni majuscules, pour la recherche par nom.
    search_key: Mapped[str] = mapped_column(String(201), index=True)
    job_title: Mapped[str] = mapped_column(String(150))
    organization: Mapped[str] = mapped_column(String(150))
    is_external: Mapped[bool] = mapped_column(Boolean, default=False)
    # Chiffres seuls : 10 pour le NIF (affiché 000-000-000-0), 10 pour le CIN.
    nif: Mapped[str | None] = mapped_column(String(10), unique=True)
    cin: Mapped[str | None] = mapped_column(String(10), unique=True)
    # Format international (E.164), par exemple +50937001234.
    phone: Mapped[str | None] = mapped_column(String(20))
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())


class EnrollmentModel(Base):
    __tablename__ = "enrollments"
    __audit__ = AuditPolicy(subject=lambda e: ("training_sessions", e.session_id))
    # Une seule inscription **active** d'une personne dans une session ; une
    # inscription retirée reste, et l'administrateur peut réinscrire.
    __table_args__ = (
        Index(
            "uq_enrollments_active", "session_id", "participant_id", unique=True,
            postgresql_where=text("withdrawn_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("training_sessions.id"), index=True)
    participant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("participants.id"), index=True)
    enrolled_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    enrolled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())
    withdrawn_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    withdrawal_reason: Mapped[str | None] = mapped_column(String(2000))


_DUPLICATES = {
    "participants_nif_key": "Ce NIF est déjà celui d'une personne enregistrée : retrouvez-la par son numéro.",
    "participants_cin_key": "Ce CIN est déjà celui d'une personne enregistrée : retrouvez-la par son numéro.",
    "uq_enrollments_active": "Cette personne est déjà inscrite à cette session.",
}

_ENROLLER = aliased(UserModel)
_WITHDRAWER = aliased(UserModel)


def _name(user):
    return user.first_name + " " + user.last_name + " (" + user.badge + ")"


def _participant(model: ParticipantModel) -> EntParticipant:
    return EntParticipant(
        id=model.id, last_name=model.last_name, first_name=model.first_name, job_title=model.job_title,
        organization=model.organization, is_external=model.is_external, nif=model.nif, cin=model.cin,
        phone=model.phone, created_at=model.created_at, deleted_at=model.deleted_at,
        deletion_reason=model.deletion_reason,
    )


def _enrollment_select():
    return (
        select(EnrollmentModel, ParticipantModel, _name(_ENROLLER).label("enroller"), _name(_WITHDRAWER).label("withdrawer"))
        .join(ParticipantModel, ParticipantModel.id == EnrollmentModel.participant_id)
        .join(_ENROLLER, _ENROLLER.id == EnrollmentModel.enrolled_by)
        .outerjoin(_WITHDRAWER, _WITHDRAWER.id == EnrollmentModel.withdrawn_by)
    )


def _enrollment(model: EnrollmentModel, participant: ParticipantModel, enroller: str, withdrawer: str | None) -> EntEnrollment:
    return EntEnrollment(
        id=model.id, session_id=model.session_id, participant=_participant(participant), enrolled_by_name=enroller,
        enrolled_at=model.enrolled_at, withdrawn_at=model.withdrawn_at, withdrawn_by_name=withdrawer,
        withdrawal_reason=model.withdrawal_reason,
    )


def _contains(key: str) -> str:
    """Le motif LIKE « contient `key` », caractères spéciaux échappés."""
    return "%" + key.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


@contextmanager
def _clear_duplicates(session: Session):
    """Un numéro déjà pris ou une double inscription devient un message clair."""
    try:
        yield
    except IntegrityError as error:
        session.rollback()
        message = str(error.orig)
        for constraint, text_ in _DUPLICATES.items():
            if constraint in message:
                raise DuplicateNameError(text_) from error
        raise


class DalParticipant:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def get(self, participant_id: uuid.UUID) -> EntParticipant:
        with self._sessions() as session:
            model = session.get(ParticipantModel, participant_id)
            if model is None:
                raise RecordNotFoundError("Ce participant n'existe pas.")
            return _participant(model)

    def find_by_number(self, nif: str | None = None, cin: str | None = None) -> EntParticipant | None:
        with self._sessions() as session:
            query = select(ParticipantModel)
            query = query.where(ParticipantModel.nif == nif) if nif else query.where(ParticipantModel.cin == cin)
            model = session.scalars(query).one_or_none()
            return _participant(model) if model else None

    def record(self, participant_id: uuid.UUID) -> EntParticipantRecord:
        """La fiche, avec qui l'a enregistrée (US-019)."""
        with self._sessions() as session:
            row = session.execute(
                select(ParticipantModel, _name(UserModel))
                .join(UserModel, UserModel.id == ParticipantModel.created_by)
                .where(ParticipantModel.id == participant_id)
            ).one_or_none()
            if row is None:
                raise RecordNotFoundError("Ce participant n'existe pas.")
            return EntParticipantRecord(_participant(row[0]), row[1])

    def page(
        self, key: str | None, number: str | None, offset: int, limit: int
    ) -> list[EntParticipantRow]:
        """Une page de la liste, par nom, avec le nombre de sessions suivies
        (inscriptions actives). `key` filtre le nom ; `number` cherche un NIF ou un CIN."""
        count = (
            select(func.count(EnrollmentModel.id))
            .where(EnrollmentModel.participant_id == ParticipantModel.id, EnrollmentModel.withdrawn_at.is_(None))
            .scalar_subquery()
        )
        query = select(ParticipantModel, count).where(ParticipantModel.deleted_at.is_(None))
        if number:
            query = query.where(or_(ParticipantModel.nif == number, ParticipantModel.cin == number))
        elif key:
            query = query.where(ParticipantModel.search_key.like(_contains(key), escape="\\"))
        query = query.order_by(ParticipantModel.last_name, ParticipantModel.first_name, ParticipantModel.created_at, ParticipantModel.id)
        with self._sessions() as session:
            rows = session.execute(query.offset(offset).limit(limit))
            return [EntParticipantRow(_participant(m), n) for m, n in rows]

    def active_session_ids(self, participant_id: uuid.UUID) -> list[uuid.UUID]:
        with self._sessions() as session:
            return list(session.scalars(
                select(EnrollmentModel.session_id)
                .where(EnrollmentModel.participant_id == participant_id, EnrollmentModel.withdrawn_at.is_(None))
            ))

    # --- « Mes sessions » du formateur (US-020) --------------------------------

    def trainer_session_ids(self, trainer_id: uuid.UUID, ending_from: date) -> list[uuid.UUID]:
        """Les sessions non échouées, finissant à partir de `ending_from`, où ce
        compte a un horaire d'un module dont il est le formateur actuel."""
        with self._sessions() as session:
            return list(session.scalars(
                select(ScheduleBlockModel.session_id).distinct()
                .join(ModuleModel, ModuleModel.id == ScheduleBlockModel.module_id)
                .join(TrainingSessionModel, TrainingSessionModel.id == ScheduleBlockModel.session_id)
                .join(TrainingModel, TrainingModel.id == ModuleModel.training_id)
                .where(
                    ModuleModel.trainer_id == trainer_id,
                    TrainingSessionModel.status != "failed",
                    TrainingSessionModel.ends_on >= ending_from,
                    # Une session, un module ou une formation supprimés ne comptent plus (US-023).
                    TrainingSessionModel.deleted_at.is_(None),
                    ModuleModel.deleted_at.is_(None),
                    TrainingModel.deleted_at.is_(None),
                )
            ))

    def trainer_blocks(self, trainer_id: uuid.UUID, session_ids: list[uuid.UUID]) -> list[EntMyScheduleBlock]:
        if not session_ids:
            return []
        with self._sessions() as session:
            rows = session.execute(
                select(ScheduleBlockModel, ModuleModel.title)
                .join(ModuleModel, ModuleModel.id == ScheduleBlockModel.module_id)
                .where(
                    ModuleModel.trainer_id == trainer_id, ScheduleBlockModel.session_id.in_(session_ids),
                    ModuleModel.deleted_at.is_(None),
                )
                .order_by(ScheduleBlockModel.day, ScheduleBlockModel.starts_at)
            )
            return [EntMyScheduleBlock(s.session_id, s.day, s.starts_at, s.ends_at, title, s.id) for s, title in rows]

    def enrolled_names(self, session_ids: list[uuid.UUID]) -> list[EntEnrolledName]:
        """Le prénom et le nom des inscrits actifs, par nom ; rien d'autre ne sort."""
        if not session_ids:
            return []
        with self._sessions() as session:
            rows = session.execute(
                select(EnrollmentModel.session_id, ParticipantModel.first_name, ParticipantModel.last_name, EnrollmentModel.id)
                .join(ParticipantModel, ParticipantModel.id == EnrollmentModel.participant_id)
                .where(EnrollmentModel.session_id.in_(session_ids), EnrollmentModel.withdrawn_at.is_(None))
                .order_by(ParticipantModel.last_name, ParticipantModel.first_name)
            )
            return [EntEnrolledName(sid, first, last, eid) for sid, first, last, eid in rows]

    def update(self, participant_id: uuid.UUID, data: EntParticipantInput, search_key: str) -> EntParticipant:
        """Une correction ordinaire, champ par champ, que le journal voit."""
        with self._sessions() as session:
            model = session.get(ParticipantModel, participant_id)
            if model is None:
                raise RecordNotFoundError("Ce participant n'existe pas.")
            with _clear_duplicates(session):
                for field, value in data.__dict__.items():
                    setattr(model, field, value)
                model.search_key = search_key
                session.commit()
        return self.get(participant_id)

    def search(self, key: str, limit: int) -> list[EntParticipant]:
        """Les participants dont le nom ou le prénom contient `key` (déjà sans accents)."""
        with self._sessions() as session:
            query = (
                select(ParticipantModel)
                .where(ParticipantModel.search_key.like(_contains(key), escape="\\"), ParticipantModel.deleted_at.is_(None))
                .order_by(ParticipantModel.last_name, ParticipantModel.first_name, ParticipantModel.created_at)
                .limit(limit)
            )
            return [_participant(m) for m in session.scalars(query)]

    def enrollments(self, session_id: uuid.UUID) -> list[EntEnrollment]:
        """Toutes les inscriptions d'une session, retirées comprises, par nom."""
        with self._sessions() as session:
            query = (
                _enrollment_select()
                .where(EnrollmentModel.session_id == session_id)
                .order_by(ParticipantModel.last_name, ParticipantModel.first_name, EnrollmentModel.enrolled_at)
            )
            return [_enrollment(*row) for row in session.execute(query)]

    def get_enrollment(self, enrollment_id: uuid.UUID) -> EntEnrollment:
        with self._sessions() as session:
            row = session.execute(_enrollment_select().where(EnrollmentModel.id == enrollment_id)).one_or_none()
            if row is None:
                raise RecordNotFoundError("Cette inscription n'existe pas.")
            return _enrollment(*row)

    def enroll(
        self,
        session_id: uuid.UUID,
        enrolled_by: uuid.UUID,
        participant_id: uuid.UUID | None = None,
        new_participant: EntParticipantInput | None = None,
        search_key: str | None = None,
    ) -> EntEnrollment:
        """Inscrit une personne connue, ou enregistre une nouvelle fiche et
        l'inscrit, dans la même transaction."""
        with self._sessions() as session:
            if session.get(TrainingSessionModel, session_id) is None:
                raise RecordNotFoundError("Cette session n'existe pas.")
            with _clear_duplicates(session):
                if new_participant is not None:
                    participant = ParticipantModel(**new_participant.__dict__, search_key=search_key, created_by=enrolled_by)
                    session.add(participant)
                    session.flush()
                    participant_id = participant.id
                model = EnrollmentModel(session_id=session_id, participant_id=participant_id, enrolled_by=enrolled_by)
                session.add(model)
                session.commit()
            enrollment_id = model.id
        return self.get_enrollment(enrollment_id)

    def withdraw(self, enrollment_id: uuid.UUID, withdrawn_by: uuid.UUID, reason: str, now: datetime) -> EntEnrollment:
        with self._sessions() as session:
            model = session.get(EnrollmentModel, enrollment_id)
            if model is None:
                raise RecordNotFoundError("Cette inscription n'existe pas.")
            model.withdrawn_by = withdrawn_by
            model.withdrawn_at = now
            model.withdrawal_reason = reason
            session.commit()
        return self.get_enrollment(enrollment_id)
