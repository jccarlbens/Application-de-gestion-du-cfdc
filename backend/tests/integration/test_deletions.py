"""Supprimer une fiche sans l'effacer, et la restaurer (US-023), sur un vrai
PostgreSQL : ce qui bloque, ce qui disparaît avec la fiche, qui la voit encore,
la restauration, et la demande de suppression validée d'un coup."""

import uuid
from datetime import UTC, date, datetime, time

import pytest

from app.bll.bll_correction import BllCorrection
from app.bll.bll_deletion import BllDeletion
from app.bll.bll_history import BllHistory
from app.bll.bll_participant import BllParticipant
from app.bll.bll_schedule_block import BllScheduleBlock
from app.bll.bll_training import BllTraining
from app.bll.bll_training_request import BllTrainingRequest
from app.bll.bll_training_session import BllTrainingSession
from app.bll.bll_user import AccountInput, BllUser
from app.core.exceptions import DeletedRecordError, ForbiddenError, InvalidInputError
from app.dal.dal_audit import DalAudit
from app.dal.dal_correction import DalCorrection
from app.dal.dal_deletion import DalDeletion
from app.dal.dal_participant import DalParticipant
from app.dal.dal_schedule_block import DalScheduleBlock
from app.dal.dal_training import DalTraining
from app.dal.dal_training_request import DalTrainingRequest
from app.dal.dal_training_session import DalTrainingSession
from app.dal.dal_user import DalUser
from app.entities.ent_user import EntActor, Role
from tests.unit.fakes import FakeEmail

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")
TODAY = date(2026, 12, 3)


def _digits() -> str:
    return str(uuid.uuid4().int)[:10]


def test_delete_block_hide_restore_and_validate(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 12, 3, tzinfo=UTC))

    def account(badge, role):
        user = users.create_user(None, AccountInput(badge, "Prénom", badge, f"{uuid.uuid4()}@example.test", None, [role]))
        return user, EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    _, admin = account("B31-31", "it_admin")
    _, secretary = account("B32-32", "secretary")
    paul, paul_actor = account("B33-33", "trainer")
    dal_training = DalTraining(session_factory)
    trainings = BllTraining(dal_training)
    title = f"Doublon {uuid.uuid4().hex[:6]}"
    training = trainings.create_training(admin, title, None, RAMP)
    module = trainings.add_module(admin, training.id, "Vitesses", None, paul.id)
    requests = BllTrainingRequest(DalTrainingRequest(session_factory), dal_training, today=lambda: TODAY)
    request = requests.create(admin, {"requesting_service": "Sûreté", "training_id": training.id, "expected_participants": 5,
                                      "starts_on": date(2026, 12, 1), "ends_on": date(2026, 12, 4)})
    dal_sessions, dal_blocks = DalTrainingSession(session_factory), DalScheduleBlock(session_factory)
    sessions = BllTrainingSession(dal_sessions, today=lambda: TODAY)
    session = dal_sessions.get(request.session_id)
    hours = BllScheduleBlock(dal_blocks, dal_sessions, today=lambda: TODAY)
    hours.add(admin, session.id, date(2026, 12, 1), time(8), time(12), module.id)
    participants = BllParticipant(DalParticipant(session_factory), dal_sessions, today=lambda: TODAY)
    cin = _digits()
    enrollment = participants.enroll(admin, session.id, participant={
        "last_name": f"Zz{uuid.uuid4().hex[:6]}", "first_name": "Jean", "job_title": "Agent", "organization": "Sûreté", "cin": cin})
    bll = BllDeletion(DalDeletion(session_factory))

    # Ce qui bloque (décision 1).
    for target_type, target_id, message in [
        ("training", training.id, "Cette formation ne peut pas être supprimée : elle a des sessions et elle a des demandes de formation."),
        ("module", module.id, "Ce module ne peut pas être supprimé : il a des horaires."),
        ("training_request", request.id, "Cette demande de formation ne peut pas être supprimée : sa session a des inscrits."),
        ("training_session", session.id, "Cette session ne peut pas être supprimée : "
                                         "elle naît d'une demande de formation, supprimez plutôt la demande et elle a des inscrits."),
        ("participant", enrollment.participant.id, "Ce participant ne peut pas être supprimé : il est encore inscrit à une session."),
    ]:
        with pytest.raises(InvalidInputError) as refused:
            bll.delete(admin, target_type, target_id, "Doublon")
        assert str(refused.value) == message
    with pytest.raises(ForbiddenError):
        bll.delete(secretary, "training", training.id, "Doublon")
    with pytest.raises(InvalidInputError, match="motif"):
        bll.delete(admin, "training", training.id, " ")

    # Retirer l'inscrit libère la demande ; la supprimer emporte sa session et ses horaires (US-039, décision 4).
    participants.withdraw(admin, enrollment.id, "Inscrit par erreur")
    with pytest.raises(InvalidInputError, match="supprimez plutôt la demande"):
        bll.delete(admin, "training_session", session.id, "Saisie en double")
    bll.delete(admin, "training_request", request.id, "Demande en double")
    assert session.id not in [s.id for s in dal_sessions.list()]
    assert participants.my_sessions(paul_actor) == []
    with pytest.raises(DeletedRecordError, match="Cette fiche a été supprimée."):
        sessions.get(secretary, session.id)
    assert sessions.get(admin, session.id).deletion_reason == "Demande en double"
    with pytest.raises(InvalidInputError, match="supprimée"):
        participants.enroll(admin, session.id, participant_id=enrollment.participant.id)

    # Puis la formation : son module disparaît avec elle.
    bll.delete(admin, "training", training.id, "Formation en double")
    assert training.id not in [t.id for t in dal_training.list_trainings()]
    assert all(m.id != module.id for _, m in dal_training.list_trainer_modules(paul.id))
    with pytest.raises(InvalidInputError, match="supprimée"):
        trainings.add_module(admin, training.id, "Balisage", None, None)

    # La liste des fiches supprimées, les plus récentes d'abord.
    mine = [r for r in bll.deleted(admin) if r.target_id in (session.id, request.id, training.id)]
    assert [r.target_type for r in mine] == ["training", "training_request", "training_session"]
    assert mine[0].label == f"Formation « {title} »" and mine[0].deleted_by_name == "Prénom B31-31 (B31-31)"

    # Restaurer : le parent d'abord ; la demande ramène sa session et ses horaires.
    with pytest.raises(InvalidInputError, match="Restaurez d'abord la formation"):
        bll.restore(admin, "training_session", session.id, "Erreur")
    bll.restore(admin, "training", training.id, "Supprimée par erreur")
    with pytest.raises(InvalidInputError, match="Restaurez d'abord la demande de formation"):
        bll.restore(admin, "training_session", session.id, "Erreur")
    bll.restore(admin, "training_request", request.id, "Erreur")
    assert [s.module_title for s in hours.list(admin, session.id)] == ["Vitesses"]
    assert sessions.get(secretary, session.id).deleted_at is None

    # L'historique de la formation raconte la suppression et la restauration.
    entries = [e for e in BllHistory(DalAudit(session_factory)).history(secretary, "trainings", str(training.id)) if e.table_name == "trainings"]
    assert [(e.after.get("deleted_at") is not None, e.after.get("deletion_reason")) for e in entries[-2:]] == [
        (True, "Formation en double"), (False, "Restaurée : Supprimée par erreur")]

    # Un participant retiré de ses sessions se supprime ; il ne se retrouve plus, et son numéro le dit.
    corrections = BllCorrection(DalCorrection(session_factory), BllCorrection.targets_for(session_factory))
    asked = corrections.create(secretary, "participant", enrollment.participant.id, "deletion", "Inscrit deux fois.")
    corrections.delete_and_validate(admin, asked.id, "Doublon de Jean", None)
    assert participants.lookup(secretary, None, cin) is None
    with pytest.raises(InvalidInputError, match="fiche supprimée"):
        participants.enroll(admin, session.id, participant={
            "last_name": "Autre", "first_name": "Jean", "job_title": "Agent", "organization": "Sûreté", "cin": cin})
    with pytest.raises(DeletedRecordError):
        participants.record(secretary, enrollment.participant.id)

    # Une demande de suppression d'un horaire se valide après le geste existant ; une demande de formation, d'un coup.
    block = hours.list(admin, session.id)[0]
    block_request = corrections.create(secretary, "schedule_block", block.id, "deletion", "Horaire en trop.")
    hours.remove(admin, block.id)
    assert corrections.decide(admin, block_request.id, "corrected", None, "Horaire retiré.").status.value == "corrected"
    asked_request = corrections.create(secretary, "training_request", request.id, "deletion", "Demande en double.")
    with pytest.raises(InvalidInputError, match="Supprimer la fiche et valider"):
        corrections.decide(admin, asked_request.id, "corrected", None, None)
    done = corrections.delete_and_validate(admin, asked_request.id, "Demande en double", "Supprimée.")
    assert (done.status.value, done.decision_note) == ("corrected", "Supprimée.")
    assert DalDeletion(session_factory).is_deleted("training_session", session.id)
