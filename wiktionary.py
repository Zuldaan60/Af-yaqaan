"""Qaamuus English casri ah: Wiktionary (kaikki.org), CC BY-SA 4.0. Offline."""
import gzip
import html
import json
import sqlite3
import subprocess
import zlib
from pathlib import Path

from engine import base_dir

URL = "https://kaikki.org/dictionary/raw-wiktextract-data.jsonl.gz"


def slim(item):
    """Inta loo baahan yahay oo keliya: asalka, macnaha, jumlado, erayo la mid ah."""
    senses, syn, ant = [], [], []
    for holder in [item] + item.get("senses", []):
        syn += [x.get("word") for x in holder.get("synonyms", [])]
        ant += [x.get("word") for x in holder.get("antonyms", [])]
    for s in item.get("senses", [])[:40]:
        if s.get("glosses"):
            examples = [x["text"] for x in s.get("examples", []) if x.get("text") and len(x["text"]) < 300]
            senses.append([s["glosses"][-1], examples[:2]])
    unique = lambda words: list(dict.fromkeys(w for w in words if w))[:40]
    return {"w": item["word"], "p": item.get("pos", ""), "e": item.get("etymology_text", "")[:1500],
            "s": senses, "y": unique(syn), "a": unique(ant)}


def build(out="wiktionary.db", source=None, minimum=500_000):
    archive = Path(source or "kaikki.jsonl.gz")
    if source is None:
        subprocess.run(["curl", "-L", "--fail", "--retry", "8", "--retry-all-errors", "-C", "-",
                        "-o", str(archive), URL], check=True)
    Path(out).unlink(missing_ok=True)
    db = sqlite3.connect(out)
    db.execute("CREATE TABLE e(word TEXT, data BLOB)")
    count = 0
    with gzip.open(archive, "rt", encoding="utf-8") as lines:
        for line in lines:
            if '"lang_code": "en"' not in line and '"lang_code":"en"' not in line:
                continue
            item = json.loads(line)
            if item.get("lang_code") != "en" or not item.get("word"):
                continue
            data = json.dumps(slim(item), ensure_ascii=False).encode()
            db.execute("INSERT INTO e VALUES(?,?)", (item["word"].lower(), zlib.compress(data, 9)))
            count += 1
    db.execute("CREATE INDEX w ON e(word)")
    db.commit()
    db.close()
    if count < minimum:
        raise RuntimeError(f"Wiktionary: erayo yar oo keliya ({count})")
    if source is None:
        archive.unlink()
    print("Wiktionary:", count)


def lookup(word):
    """HTML, ama "" haddii aan la helin."""
    path = base_dir() / "wiktionary.db"
    word = " ".join(word.split())
    if not word or not path.exists():
        return ""
    db = sqlite3.connect(path)
    rows = db.execute("SELECT data FROM e WHERE word=?", (word.lower(),)).fetchall()
    db.close()
    if not rows:
        return ""
    esc = html.escape
    items = [json.loads(zlib.decompress(r[0])) for r in rows]
    items.sort(key=lambda x: x["w"] != word)  # "apple" ka hor "Apple"
    out = [f"<h1>{esc(items[0]['w'])}</h1>",
           "<h3 style='background:#1C6DD0;color:white'>&nbsp;Modern English (Wiktionary)&nbsp;</h3>"]
    for x in items:
        out.append(f"<h2>{esc(x['w'])} <i>({esc(x['p'])})</i></h2>")
        if x["e"]:
            out.append(f"<p><b>Origin:</b> {esc(x['e'])}</p>")
        if x["s"]:
            out.append("<p><b>Meanings and examples</b></p><ol>")
            for gloss, examples in x["s"]:
                sample = "".join(f"<br><i style='color:#475569'>“{esc(t)}”</i>" for t in examples)
                out.append(f"<li>{esc(gloss)}{sample}</li>")
            out.append("</ol>")
        for label, key in (("Synonyms", "y"), ("Antonyms", "a")):
            if x[key]:
                out.append(f"<p><b>{label}:</b> {esc(', '.join(x[key]))}</p>")
    return "".join(out)
