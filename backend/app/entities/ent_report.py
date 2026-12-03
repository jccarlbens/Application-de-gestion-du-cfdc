"""Un rapport à exporter (US-029) : décrit une fois, écrit ensuite en Excel ou
en PDF par `bll_report_file`. Il ne contient que ce que l'écran montre au rôle.

Un rapport a une ou plusieurs sections, chacune un tableau : les listes de
US-029 en ont une, sans titre ; le bilan de la vue d'ensemble (US-030) quatre."""

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum


class ColumnKind(StrEnum):
    TEXT = "text"
    DATE = "date"
    NUMBER = "number"


class Orientation(StrEnum):
    PORTRAIT = "portrait"
    LANDSCAPE = "landscape"


class ExportFormat(StrEnum):
    XLSX = "xlsx"
    PDF = "pdf"


Cell = str | int | date | None


@dataclass(frozen=True)
class EntColumn:
    title: str
    kind: ColumnKind = ColumnKind.TEXT
    # Largeur relative : le PDF partage la page en proportion, l'Excel en tire
    # la largeur de la colonne.
    weight: float = 1.0


@dataclass(frozen=True)
class EntSection:
    columns: list[EntColumn]
    rows: list[list[Cell]]
    # Vide pour la section unique d'une liste : le titre du rapport suffit.
    title: str = ""
    empty_text: str = "Aucune ligne."
    # Une phrase sous le tableau : la définition d'un chiffre…
    note: str = ""


@dataclass(frozen=True)
class EntReport:
    title: str
    # Les lignes d'en-tête sous le titre : filtres, formation, participant…
    details: list[str]
    sections: list[EntSection]
    orientation: Orientation
    # Sans extension, sans accents ni espaces : « sessions-2026-12-03 ».
    file_stem: str
    edited_by: str
    # Heure de l'AAN, déjà convertie.
    edited_at: datetime

    # Les colonnes et les lignes d'un rapport à une seule section.
    @property
    def columns(self) -> list[EntColumn]:
        return self._only().columns

    @property
    def rows(self) -> list[list[Cell]]:
        return self._only().rows

    def _only(self) -> EntSection:
        if len(self.sections) != 1:
            raise ValueError("Ce rapport a plusieurs sections.")
        return self.sections[0]
