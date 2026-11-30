"""De petits fichiers de chaque format, pour les tests des documents (US-012)."""

import io
import zipfile


def pdf() -> bytes:
    return b"%PDF-1.4\n% cours\n1 0 obj\n<<>>\nendobj\n%%EOF\n"


def ole2() -> bytes:
    return bytes.fromhex("D0CF11E0A1B11AE1") + b"\x00" * 512


def ooxml(folder: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        # Une date fixe : sans elle, ZIP note l'heure courante, et deux fichiers
        # fabriqués à une seconde d'écart différeraient (test instable, US-017).
        for name, content in (("[Content_Types].xml", "<Types/>"), (f"{folder}document.xml", "<doc/>")):
            archive.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), content)
    return buffer.getvalue()


def docx() -> bytes:
    return ooxml("word/")


def pptx() -> bytes:
    return ooxml("ppt/")
