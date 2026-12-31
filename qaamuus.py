"""Qaamuus: ka raadi ereyga PDF-ka isticmaalaha (kombiitarkiisa ayuu ku kaydsan yahay)."""
import json
import os
import re
from pathlib import Path

from engine import base_dir

STORE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Afyaqaan-qaamuus.json"
HEAD = re.compile(r"^([^\W\d_’'\-]+(?:-[^\W\d_]+)?)[¹²³⁴]?\s+(?:m\.|f\.|s\.|fk\.|qy\.|k\.|u\.|x\.)")


def build(path, progress=None, out=None):
    from pypdf import PdfReader
    pages = PdfReader(path).pages
    index, current = {}, None
    for n, page in enumerate(pages):
        for line in (page.extract_text() or "").split("\n"):
            m = HEAD.match(line.strip())
            if m:
                current = index.setdefault(m.group(1).rstrip('¹²³⁴').lower(), [])
                current.append(line.strip())
            elif current is not None and len(current[-1]) < 2000 and not line.strip().isdigit():
                current[-1] += " " + line.strip()
        if progress and n % 20 == 0:
            progress(n + 1, len(pages))
    if not index:
        raise ValueError("Faylkan erayo qaamuus lagama helin")
    if out is None:  # qaamuus uu isticmaaluhu ku daray: kuwii hore ku dar
        out, old = STORE, _read(STORE)
        for word, items in index.items():
            old.setdefault(word, []).extend(i for i in items if i not in old.get(word, []))
        index = old
    Path(out).write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    return load() if out == STORE else index


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else {}


def load():
    """Qaamuuska software-ka ku dhex jira iyo kuwa lagu daray."""
    index = _read(base_dir() / "qaamuus.json")
    for word, items in _read(STORE).items():
        index.setdefault(word, []).extend(i for i in items if i not in index.get(word, []))
    return index


def search(index, word):
    word = word.strip().lower()
    if word in index:
        return "\n\n".join(index[word])
    near = sorted(w for w in index if w.startswith(word))[:30] if word else []
    return "Erayo u dhow: " + ", ".join(near) if near else "Lama helin."
