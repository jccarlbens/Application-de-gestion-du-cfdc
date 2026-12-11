from dataclasses import dataclass
from datetime import date, time
from uuid import UUID


@dataclass(frozen=True)
class EntScheduleBlock:
    """Un horaire d'une session (US-016 ; GLOSSARY.md : Horaire). Date et heures
    du calendrier de l'AAN, sans fuseau. Le formateur est celui, **actuel**, du
    module."""

    id: UUID
    session_id: UUID
    day: date
    starts_at: time
    ends_at: time
    module_id: UUID | None
    module_title: str | None
    trainer_id: UUID | None
    trainer_name: str | None


@dataclass(frozen=True)
class EntScheduleConflict:
    """Un horaire qui en chevauche un autre : le même formateur ailleurs, ou la
    même session. Un avertissement, pas un refus (US-016, décision 4)."""

    block_id: UUID
    session_id: UUID
    training_title: str
    session_label: str | None
    day: date
    starts_at: time
    ends_at: time
    same_session: bool


@dataclass(frozen=True)
class EntTrainerScheduleBlock:
    """Un prochain horaire du formateur, pour « Mes modules » (US-017) : tout ce
    qu'il doit savoir, puisqu'il n'ouvre pas la fiche de la session."""

    id: UUID
    module_id: UUID
    training_title: str
    session_label: str | None
    day: date
    starts_at: time
    ends_at: time
