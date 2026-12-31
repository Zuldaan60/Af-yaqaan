"""Qaamuus English: qoraallada Webster iyo Johnson (public domain), offline."""
import html
import json
import sqlite3
import urllib.request

from engine import base_dir

BASE = ("https://raw.githubusercontent.com/llkwildcatt/webster-1828-dictionary/"
        "1a7c4d4935f35a9e100a0fa770b88696aeb2b5c1/data/")
BOOKS = [("", "Webster: An American Dictionary of the English Language (1828)"),
         ("webster-1844/", "Webster: An American Dictionary (1844)"),
         ("webster-1913/", "Webster's Unabridged / International lineage (1913)"),
         ("johnson-dictionary-1755/", "Johnson's Dictionary of the English Language (1755)")]


def norm(word):
    return " ".join((word or "").lower().replace("'", "").replace("-", " ").split())


def build(out="english.db", source=None):
    """source: folder data/ oo maxalli ah; haddii kale internet-ka ayaa laga soo dejiyaa."""
    from pathlib import Path
    Path(out).unlink(missing_ok=True)
    db = sqlite3.connect(out)
    db.execute("CREATE TABLE e(book INTEGER, word TEXT, html TEXT)")
    for book, (folder, _) in enumerate(BOOKS):
        for letter in "abcdefghijklmnopqrstuvwxyz":
            name = f"{folder}{letter}.json"
            if source:
                raw = Path(source, name).read_bytes()
            else:
                raw = urllib.request.urlopen(BASE + name, timeout=300).read()
            data = json.loads(raw)
            items = data.values() if isinstance(data, dict) else data
            for item in items:
                for x in item if isinstance(item, list) else [item]:
                    db.execute("INSERT INTO e VALUES(?,?,?)", (book, norm(x["h"]), x["c"]))
    db.execute("CREATE INDEX w ON e(word)")
    db.commit()
    db.close()


def forms(word):
    w = norm(word)
    yield w
    for end, new in (("ies", "y"), ("es", ""), ("s", ""), ("ied", "y"), ("ed", ""), ("ed", "e"),
                     ("ing", ""), ("ing", "e"), ("er", ""), ("est", "")):
        if w.endswith(end) and len(w) - len(end) > 1:
            yield w[:-len(end)] + new


def lookup(word):
    """HTML: qaamuus kasta wixii uu ka yiri ereyga."""
    path = base_dir() / "english.db"
    if not norm(word) or not path.exists():
        return "<p>Type an English word and press Enter.</p>"
    db = sqlite3.connect(path)
    for form in forms(word):
        rows = db.execute("SELECT book, html FROM e WHERE word=?", (form,)).fetchall()
        if rows:
            break
    db.close()
    if not rows:
        return f"<p>“{html.escape(word)}” was not found.</p>"
    found = sorted({b for b, _ in rows})
    out = [f"<h1>{html.escape(form)}</h1><p><i>Found in {len(found)} of {len(BOOKS)} dictionaries</i></p>"]
    for book in found:
        out.append(f"<h3 style='background:#10233F;color:white'>&nbsp;{html.escape(BOOKS[book][1])}&nbsp;</h3>")
        out += [t for b, t in rows if b == book]
    return "".join(out)
