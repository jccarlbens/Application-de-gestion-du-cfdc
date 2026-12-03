from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response

from app.api.v1.security import require_roles
from app.bll.bll_export import BllExport
from app.bll.bll_overview import OVERVIEW_READERS
from app.bll.bll_report_file import MEDIA_TYPES, file_name, render
from app.bll.bll_training import CATALOGUE_READERS
from app.entities.ent_report import EntReport, ExportFormat
from app.entities.ent_user import EntActor

# Les exports Excel et PDF (US-029). Les mêmes rôles que les lectures qu'ils
# reprennent, tous sauf le formateur ; la BLL vérifie de nouveau et retire les
# données personnelles comme à l'écran. Ce routeur s'inclut **avant** celui des
# sessions : sinon « /training-sessions/export » serait lu comme un identifiant.
router = APIRouter(tags=["exports"])
READ = require_roles(*CATALOGUE_READERS)


def get_bll_export() -> BllExport:
    return BllExport()


def _file(report: EntReport, fmt: ExportFormat) -> Response:
    return Response(
        content=render(report, fmt),
        media_type=MEDIA_TYPES[fmt],
        headers={"Content-Disposition": f'attachment; filename="{file_name(report, fmt)}"'},
    )


@router.get("/training-sessions/export")
def export_sessions(
    format: ExportFormat,
    from_: date | None = Query(default=None, alias="from"),
    to: date | None = None,
    training_id: UUID | None = None,
    domain_id: UUID | None = None,
    status: list[str] = Query(default=[]),
    actor: EntActor = Depends(READ),
    bll: BllExport = Depends(get_bll_export),
):
    """La liste des sessions, avec les filtres de la recherche (US-028)."""
    period = (from_, to) if from_ or to else None
    report = bll.sessions(actor, training_id=training_id, period=period, domain_id=domain_id, statuses=set(status) or None)
    return _file(report, format)


@router.get("/training-sessions/{session_id}/enrollments/export")
def export_enrollments(
    session_id: UUID, format: ExportFormat, actor: EntActor = Depends(READ), bll: BllExport = Depends(get_bll_export)
):
    return _file(bll.enrollments(actor, session_id), format)


@router.get("/participants/{participant_id}/export")
def export_participant(
    participant_id: UUID, format: ExportFormat, actor: EntActor = Depends(READ), bll: BllExport = Depends(get_bll_export)
):
    return _file(bll.participant(actor, participant_id), format)


@router.get("/overview/export")
def export_overview(
    format: ExportFormat,
    from_: date | None = Query(default=None, alias="from"),
    to: date | None = None,
    actor: EntActor = Depends(require_roles(*OVERVIEW_READERS)),
    bll: BllExport = Depends(get_bll_export),
):
    """Le bilan de la vue d'ensemble (US-030), mêmes rôles qu'elle."""
    return _file(bll.overview(actor, from_, to), format)
