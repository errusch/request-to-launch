"""Pictures of the pages a deal points at, and where each of them can be cut."""

from __future__ import annotations

import hashlib
import threading
from collections.abc import Callable, Iterable
from pathlib import Path

from . import documents, scans, seams
from .models import Deal, ShapeError
from .store import DealFolder

PDF_TURN = threading.Lock()  # the PDF library can do one thing at a time


class PageMissing(Exception):
    """The deal has no such page."""


def _mark(path: Path) -> str:
    """A fingerprint of a PDF, so its pictures are drawn again when it is replaced."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except OSError as error:
        raise documents.DocumentError(f"Could not open {path.name}: {error}") from error


def _marks(folder: DealFolder, deal: Deal) -> dict[str, str]:
    """A mark for each document and for the words copied from its pictures. Both decide where its pages can be cut."""
    scans_kept = folder.scans()

    def mark(role: str, path: Path) -> str:
        copied = scans_kept.of(role)
        words_mark = hashlib.sha256(repr(sorted(copied.items())).encode()).hexdigest()[:8] if copied else ""
        return f"{_mark(path)}{words_mark}"

    return {doc.role: mark(doc.role, folder.pdf(doc)) for doc in deal.documents}


def draw(folder: DealFolder, deal: Deal, cited: Iterable[tuple[str, int]]) -> None:
    """Draw every cited page. A picture stays until its PDF or the words copied from it change."""
    before, files = folder.drawn(), _marks(folder, deal)
    copied = folder.scans().pages
    kept = {name: cuts for name, cuts in before.pages.items()
            if (role := name.split("-")[0]) in files and before.files.get(role) == files[role]}
    fresh = {}
    for role, page in sorted(set(cited)):
        name, doc, picture = f"{role}-{page}", deal.document(role), folder.picture(role, page)
        if name in kept and picture.exists():
            continue
        path, index = folder.pdf(doc), page - doc.first_page
        documents.render_page(path, index, picture)
        lines = [line for line in copied.get(name, ()) if line.cells]
        ink = [*documents.ink(path, index), *((x.cells[0].left, x.top, x.cells[-1].right, x.bottom) for x in lines)]
        fresh = {**fresh, name: seams.find(documents.page_image(path, index, seams.WORK), ink)}
    folder.save_drawn(seams.Drawn(files, {**kept, **fresh}))


def _read(folder: DealFolder, deal: Deal, role: str, page: int, how: Callable[[Path, int], bytes | str]) -> bytes | str:
    try:
        doc = deal.document(role)
        with PDF_TURN:
            return how(folder.pdf(doc), page - doc.first_page)
    except (ShapeError, documents.DocumentError) as error:
        raise PageMissing(f"This deal has no {role} page {page}.") from error


def sheet(folder: DealFolder, deal: Deal, role: str, page: int) -> bytes:
    """The picture of any page. The cited ones are saved, the others are drawn when somebody opens them."""
    if f"{role}-{page}" in folder.drawn().pages and folder.picture(role, page).exists():
        return folder.picture(role, page).read_bytes()
    return _read(folder, deal, role, page, documents.page_picture)


def words(folder: DealFolder, deal: Deal, role: str, page: int) -> str:
    """The text of any page, for people who read with a screen reader."""
    text = _read(folder, deal, role, page, documents.page_text)
    return scans.with_words({page: text}, role, folder.scans())[page]
