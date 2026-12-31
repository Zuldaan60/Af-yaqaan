"""Qaamuusyo Carabi ah oo PDF ah oo uu isticmaaluhu ku daro (bog ahaan loo tuso)."""
import json
import os
import unicodedata
from pathlib import Path

from PySide6.QtPdf import QPdfDocument

from arabic import norm

STORE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Afyaqaan-carabi.json"


def books(store=None):
    store = store or STORE
    return json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}


def add(path, progress=None, store=None):
    """Celi tirada bogagga leh qoraal (0 = PDF sawir ah, raadin ma leh)."""
    doc = QPdfDocument(None)
    if doc.load(str(path)) != QPdfDocument.Error.None_:
        raise ValueError("PDF-ka lama furi karo")
    pages = []
    for n in range(doc.pageCount()):
        pages.append(norm(unicodedata.normalize("NFKC", doc.getAllText(n).text())).lower())
        if progress and n % 20 == 0:
            progress(n + 1, doc.pageCount())
    doc.close()
    data = books(store)
    data[str(path)] = pages
    (store or STORE).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return sum(len(p.strip()) > 40 for p in pages)


def search(word, limit=60, store=None):
    w = norm(word).lower()
    if len(w) < 2:
        return {}
    hits = {p: [n for n, t in enumerate(pages, 1) if w in t][:limit] for p, pages in books(store).items()}
    return {p: n for p, n in hits.items() if n}


ENGLISH = STORE.with_name("Afyaqaan-english.json")
