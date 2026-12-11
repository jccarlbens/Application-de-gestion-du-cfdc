from dataclasses import dataclass
from datetime import time
from uuid import UUID

from app.entities.ent_schedule_block import EntScheduleConflict


@dataclass(frozen=True)
class EntScheduleTemplateBlock:
    """Un horaire de l'horaire type d'une formation (US-036 ; GLOSSARY.md :
    Horaire type) : un jour numéroté (jour 1, jour 2…), pas une date. Le
    formateur est celui, **actuel**, du module."""

    id: UUID
    training_id: UUID
    day_number: int
    starts_at: time
    ends_at: time
    module_id: UUID | None
    module_title: str | None
    trainer_name: str | None


@dataclass(frozen=True)
class EntScheduleCopy:
    """Ce que la recopie de l'horaire type dans une nouvelle session a laissé de
    côté (US-036, décisions 2 et 4) : les jours qui ne tiennent pas dans ses
    jours ouvrables, et les chevauchements de formateur découverts."""

    copied: int
    skipped_days: list[int]
    warnings: list[EntScheduleConflict]
