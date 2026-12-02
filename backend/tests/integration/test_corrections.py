"""Les demandes de correction sur un vrai PostgreSQL (US-021) : chaque fiche
visée, son rangement dans l'historique, les limites du formateur, le texte
masqué dans l'historique, l'annulation."""

import uuid
from datetime import UTC, date, datetime, time

import pytest

from app.bll.bll_correction import BllCorrection
from app.bll.bll_history import BllHistory
from app.bll.bll_participant import BllParticipant
from app.bll.bll_session_slot import BllSessionSlot
from app.bll.bll_training import BllTraining
from app.bll.bll_training_request import BllTrainingRequest
from app.bll.bll_training_session import BllTrainingSession
from app.bll.bll_user import AccountInput, BllUser
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.dal.dal_audit import DalAudit
from app.dal.dal_correction import DalCorrection
from app.dal.dal_participant import DalParticipant
from app.dal.dal_session_slot import DalSessionSlot
from app.dal.dal_training import DalTraining
from app.dal.dal_training_request import DalTrainingRequest
from app.dal.dal_training_session import DalTrainingSession
from app.dal.dal_user import DalUser
from app.entities.ent_user import EntActor, Role
from tests.unit.fakes import FakeEmail

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")
TODAY = date(2026, 12, 3)


def test_requests_on_every_record_with_the_trainer_limits(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 12, 3, tzinfo=UTC))

    def account(badge, role):
        user = users.create_user(None, AccountInput(badge, "Prénom", badge, f"{uuid.uuid4()}@example.test", None, [role]))
        return user, EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    _, admin = account("R11-11", "it_admin")
    _, secretary = account("R12-12", "secretary")
    _, coordinator = account("R13-13", "coordinator")
    _, direction = account("R14-14", "direction")
    paul, paul_actor = account("R15-15", "trainer")
    rose, rose_actor = account("R16-16", "trainer")

    trainings = BllTraining(DalTraining(session_factory))
    title = f"Rampe {uuid.uuid4().hex[:6]}"
    training = trainings.create_training(admin, title, None, RAMP)
    mine = trainings.add_module(admin, training.id, "Vitesses", None, paul.id)
    hers = trainings.add_module(admin, training.id, "Balisage", None, rose.id)
    requests = BllTrainingRequest(DalTrainingRequest(session_factory), DalTraining(session_factory), today=lambda: TODAY)
    request = requests.create(admin, {"requesting_service": "Sûreté", "training_id": training.id, "expected_participants": 5})
    dal_sessions, dal_slots = DalTrainingSession(session_factory), DalSessionSlot(session_factory)
    sessions = BllTrainingSession(dal_sessions, DalTraining(session_factory), DalTrainingRequest(session_factory),
                                  today=lambda: TODAY, slots=dal_slots)
    session = sessions.plan(admin, training.id, None, "Groupe A", date(2026, 12, 1), date(2026, 12, 4))
    hours = BllSessionSlot(dal_slots, dal_sessions, today=lambda: TODAY)
    slot = hours.add(admin, session.id, date(2026, 12, 1), None, False, time(8), time(12), mine.id).slots[0]
    other_slot = hours.add(admin, session.id, date(2026, 12, 2), None, False, time(8), time(12), hers.id).slots[0]
    participants = BllParticipant(DalParticipant(session_factory), dal_sessions, today=lambda: TODAY)
    enrollment = participants.enroll(admin, session.id, participant={
        "last_name": "Joseph", "first_name": "Marie", "job_title": "Agente", "organization": "Sûreté", "cin": str(uuid.uuid4().int)[:10]})

    bll = BllCorrection(DalCorrection(session_factory), BllCorrection.targets_for(session_factory))

    # La secrétaire vise chaque genre de fiche ; chaque demande se range sous la bonne fiche.
    cases = [
        ("training", training.id, "trainings", training.id, f"Formation « {title} »"),
        ("module", mine.id, "trainings", training.id, f"Module « Vitesses » de la formation « {title} »"),
        ("training_request", request.id, "training_requests", request.id, "Demande de formation du service « Sûreté », reçue le 03/12/2026"),
        ("training_session", session.id, "training_sessions", session.id, f"Session « {title} — Groupe A » (du 01/12/2026 au 04/12/2026)"),
        ("session_slot", slot.id, "training_sessions", session.id, f"Créneau du 01/12/2026, 8 h 00 – 12 h 00, session « {title} — Groupe A » (du 01/12/2026 au 04/12/2026)"),
        ("participant", enrollment.participant.id, "participants", enrollment.participant.id, "Participant Joseph Marie"),
        ("enrollment", enrollment.id, "training_sessions", session.id, f"Inscription de Joseph Marie, session « {title} — Groupe A » (du 01/12/2026 au 04/12/2026)"),
    ]
    for target_type, target_id, subject_type, subject_id, label in cases:
        made = bll.create(secretary, target_type, target_id, "modification", "  L'intitulé est faux.  ")
        assert (made.subject_type, made.subject_id, made.target_label, made.text, made.status.value) == (
            subject_type, subject_id, label, "L'intitulé est faux.", "pending")

    # Le formateur : ses modules, ses sessions, ses créneaux, leurs inscrits ; rien d'autre.
    for target_type, target_id in [("module", mine.id), ("training_session", session.id), ("session_slot", slot.id), ("enrollment", enrollment.id)]:
        assert bll.create(paul_actor, target_type, target_id, "deletion", "Erreur").kind.value == "deletion"
    for target_type, target_id in [("module", hers.id), ("session_slot", other_slot.id), ("training", training.id), ("participant", enrollment.participant.id)]:
        with pytest.raises(ForbiddenError):
            bll.create(paul_actor, target_type, target_id, "modification", "Erreur")
    later = sessions.plan(admin, training.id, None, "Groupe B", date(2026, 12, 10), date(2026, 12, 11))
    with pytest.raises(ForbiddenError, match="pas l'une des vôtres"):
        bll.create(paul_actor, "training_session", later.id, "modification", "Erreur")
    with pytest.raises(ForbiddenError):
        bll.create(direction, "training", training.id, "modification", "Erreur")
    with pytest.raises(InvalidInputError, match="n'existe pas"):
        bll.create(secretary, "training", uuid.uuid4(), "modification", "Erreur")
    with pytest.raises(InvalidInputError, match="Décrivez"):
        bll.create(secretary, "training", training.id, "modification", "  ")
    with pytest.raises(InvalidInputError, match="2000"):
        bll.create(secretary, "training", training.id, "modification", "x" * 2001)

    # Mes demandes : les plus récentes d'abord ; seul l'auteur annule, une fois.
    mine_list = bll.mine(secretary)
    assert len(mine_list) == 7 and mine_list[0].target_type.value == "enrollment"
    first = mine_list[-1]
    with pytest.raises(ForbiddenError, match="Seul l'auteur"):
        bll.cancel(coordinator, first.id)
    assert bll.cancel(secretary, first.id).status.value == "cancelled"
    with pytest.raises(InvalidInputError, match="plus en attente"):
        bll.cancel(secretary, first.id)

    # L'historique de la formation dit le fait ; le texte n'est lu que par le coordonnateur et l'administrateur.
    history = BllHistory(DalAudit(session_factory))
    seen_by_direction = [e for e in history.history(direction, "trainings", str(training.id)) if e.table_name == "correction_requests"]
    # Sous la formation : la demande sur la formation, celles sur le module (secrétaire, formateur), puis l'annulation.
    assert [e.action.value for e in seen_by_direction] == ["create", "create", "create", "update"]
    assert seen_by_direction[-1].after["status"] == "cancelled"
    assert all(e.after["text"] == "[masqué]" for e in seen_by_direction)
    seen_by_coordinator = [e for e in history.history(coordinator, "trainings", str(training.id)) if e.table_name == "correction_requests"]
    assert seen_by_coordinator[0].after["text"] == "L'intitulé est faux."


def test_the_admin_decides_and_the_coordinator_reads(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 12, 3, tzinfo=UTC))

    def account(badge, role):
        user = users.create_user(None, AccountInput(badge, "Prénom", badge, f"{uuid.uuid4()}@example.test", None, [role]))
        return EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    admin, secretary = account("R21-21", "it_admin"), account("R22-22", "secretary")
    coordinator, direction = account("R23-23", "coordinator"), account("R24-24", "direction")
    training = BllTraining(DalTraining(session_factory)).create_training(admin, f"Rampe {uuid.uuid4().hex[:6]}", None, RAMP)
    bll = BllCorrection(DalCorrection(session_factory), BllCorrection.targets_for(session_factory),
                        clock=lambda: datetime(2026, 12, 3, 15, tzinfo=UTC))
    before = bll.pending_count(admin)
    first = bll.create(secretary, "training", training.id, "modification", "Intitulé faux.")
    second = bll.create(secretary, "training", training.id, "modification", "Description vide.")
    deletion = bll.create(secretary, "training", training.id, "deletion", "Formation en double.")
    assert bll.pending_count(admin) == before + 3
    pending = [r.id for r in bll.all(coordinator, "pending")]
    assert pending.index(first.id) < pending.index(second.id) < pending.index(deletion.id)  # les plus anciennes d'abord

    # Valider avec un mot ; refuser avec un motif ; une suppression se valide par « Supprimer la fiche et valider » (US-023) ; la décision est définitive.
    done = bll.decide(admin, first.id, "corrected", "ignoré", "  Intitulé corrigé.  ")
    assert (done.status.value, done.decision_note, done.decision_reason, done.decided_by_name) == (
        "corrected", "Intitulé corrigé.", None, "Prénom R21-21 (R21-21)")
    with pytest.raises(InvalidInputError, match="motif"):
        bll.decide(admin, second.id, "refused", " ", None)
    assert bll.decide(admin, second.id, "refused", "La description est voulue.", None).decision_reason == "La description est voulue."
    with pytest.raises(InvalidInputError, match="Supprimer la fiche et valider"):
        bll.decide(admin, deletion.id, "corrected", None, None)
    with pytest.raises(InvalidInputError, match="définitive"):
        bll.decide(admin, first.id, "refused", "Changement d'avis", None)
    with pytest.raises(InvalidInputError, match="corrigée"):
        bll.decide(admin, deletion.id, "pending", None, None)
    for who in (coordinator, secretary):
        with pytest.raises(ForbiddenError):
            bll.decide(who, deletion.id, "refused", "Non", None)
    with pytest.raises(ForbiddenError):
        bll.all(direction, None)
    with pytest.raises(ForbiddenError):
        bll.pending_count(coordinator)
    assert bll.pending_count(admin) == before + 1

    # Le demandeur voit la décision ; l'historique dit le fait, le mot reste masqué pour la direction.
    statuses = {r.id: (r.status.value, r.decision_note, r.decision_reason) for r in bll.mine(secretary)}
    assert statuses[first.id] == ("corrected", "Intitulé corrigé.", None)
    entries = [e for e in BllHistory(DalAudit(session_factory)).history(direction, "trainings", str(training.id))
               if e.table_name == "correction_requests" and e.action.value == "update"]
    assert [e.after["status"] for e in entries] == ["corrected", "refused"]
    assert entries[0].after["decision_note"] == "[masqué]" and entries[1].after["decision_reason"] == "[masqué]"
