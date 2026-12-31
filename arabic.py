"""قاموس عربي: معاجم التراث (khizanat-almaajim) + المرادفات والأضداد. Dhammaan offline."""
import csv
import json
import re
import sqlite3

from engine import base_dir, key, load_glossary

BOOKS = [("mufradat", "المفردات في غريب القرآن - الراغب الأصفهاني"),
         ("sijistani", "غريب القرآن - السجستاني"),
         ("mukhtar", "مختار الصحاح"), ("misbah", "المصباح المنير"), ("maqayis", "مقاييس اللغة"),
         ("sihah", "الصحاح"), ("qamus", "القاموس المحيط"), ("lisan", "لسان العرب"),
         ("furuq", "الفروق اللغوية - العسكري"), ("addad", "الأضداد - ابن الأنباري")]


# erayada asalkoodu ka duwan yahay qoraalkooda
IRREGULAR = {"ماء": ("موه",), "مياه": ("موه",), "فم": ("فوه",), "اب": ("ابو",), "اخ": ("اخو",),
             "اسم": ("سمو",), "ابن": ("بني", "بنو"), "دم": ("دمي", "دمو"), "يد": ("يدي",),
             "سنة": ("سنه", "سنو"), "شفة": ("شفه",), "لغة": ("لغو",)}


def norm(word):
    word = re.sub("[\u064b-\u065f\u0670\u0640]", "", word or "").strip()
    return re.sub("[أإآٱ]", "ا", word).replace("ى", "ي")


def build(data_dir, out="arabic.db"):
    """data_dir: folder-ka data/ ee khizanat-almaajim."""
    from pathlib import Path
    Path(out).unlink(missing_ok=True)
    db = sqlite3.connect(out)
    db.execute("CREATE TABLE e(book TEXT, root TEXT, head TEXT, text TEXT)")
    for book, _ in BOOKS:
        files = [f for f in sorted(Path(data_dir, book).glob("*.json")) if f.name != "meta.json"]
        assert files, book
        for f in files:
            db.executemany("INSERT INTO e VALUES(?,?,?,?)", [
                (book, norm(x.get("root")), norm(x.get("head")), x["text"])
                for x in json.loads(f.read_text(encoding="utf-8"))])
    db.execute("CREATE INDEX r ON e(root)")
    db.execute("CREATE INDEX h ON e(head)")
    db.commit()
    db.close()


def candidates(word):
    """Ereyga, kaddib qiyaasta asalka (الجذر)."""
    w = norm(word)
    yield w
    w = re.sub(r"^(و|ف|ب|ك|ل)?ال", "", w)
    yield w
    w = re.sub(r"(ات|ون|ين|ان|ها|هم|ة|ه)$", "", w) if len(w) > 3 else w
    yield w
    for form in (re.sub(r"^(است|مست|ان|ا|م|ت|ي)", "", w) if len(w) > 3 else w, w):
        yield form
        bare = re.sub("[اوي]", "", form)
        yield bare
        if len(bare) == 2:
            yield bare + bare[-1]
        if len(form) == 4:
            yield form[:2] + form[3]


def entries(db, word):
    for c in candidates(word):
        if len(c) < 2:
            continue
        rows = db.execute("SELECT book, head, text FROM e WHERE root=? OR head=?", (c, c)).fetchall()
        if rows:
            return c, rows
    return None, []


def synonyms(word):
    key = norm(word)
    parts = []
    path = base_dir() / "muraadif_hubsan.csv"
    if path.exists():
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                syn, ant = r["syn"].split("|"), r["ant"].split("|")
                if key == norm(r["word"]) or key in map(norm, syn):
                    same = [x for x in [r["word"]] + syn if norm(x) != key]
                    parts += ["المرادفات: " + "، ".join(same), "الأضداد: " + "، ".join(ant)]
                elif key in map(norm, ant):
                    parts += ["الأضداد: " + "، ".join([r["word"]] + syn)]
    path = base_dir() / "muraadif_weyn.json"
    found = False
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        bare = re.sub("^ال", "", key)
        hit = data.get(key) or data.get(bare) or data.get("ال" + bare)
        if hit:
            found = True
            if hit[0]:
                parts.append("مرادفات: " + "، ".join(hit[0][:40]))
            if hit[1]:
                parts.append("أضداد: " + "، ".join(hit[1][:40]))
    path = base_dir() / "muraadif.json"
    if path.exists() and not found:
        hit = json.loads(path.read_text(encoding="utf-8")).get(key)
        if hit:
            parts.append("\n(آلي من Arabic WordNet، قد يكون فيه خطأ)")
            if hit[0]:
                parts.append("مرادفات محتملة: " + "، ".join(hit[0][:15]))
            if hit[1]:
                parts.append("أضداد محتملة: " + "، ".join(hit[1][:10]))
    return "\n".join(parts)


def lookup(word):
    """Qaamuus kasta waxa uu ka yiri ereyga, oo dhan (waxba lama gaabiyo)."""
    if not norm(word):
        return ""
    out = [synonyms(word) or "لم توجد مرادفات أو أضداد."]
    path = base_dir() / "arabic.db"
    if not path.exists():
        return out[0] + "\n\nقاعدة المعاجم غير موجودة."
    db = sqlite3.connect(path)
    root, rows = entries(db, word)
    # ereyga saxda ah oo madax ka ah qaamuus kale oo aan asalka ku qorin
    exact = {norm(word), re.sub("^ال", "", norm(word))}
    for c in list(exact):
        exact.update(IRREGULAR.get(c, ()))
        if len(c) == 3 and c[1] == "ا":  # قال -> قول، باع -> بيع
            exact.update((c[0] + "و" + c[2], c[0] + "ي" + c[2]))
    for c in exact:
        for row in db.execute("SELECT book, head, text FROM e WHERE head=? OR root=?", (c, c)):
            if row not in rows:
                rows.append(row)
    db.close()
    somali = load_glossary(base_dir() / "qaamuus_ar.csv").get(("Carabi", "Soomaali", key(word)))
    if somali:
        out.append(f"════ قاموس عربي - صومالي ════\n{somali}")
    if not rows:
        return "\n\n".join(out + ["لم توجد الكلمة في المعاجم. جرّب الجذر (مثلا: ظلم)."])
    have = [title for book, title in BOOKS if any(r[0] == book for r in rows)]
    missing = [title for _, title in BOOKS if title not in have]
    out.append(f"الجذر / المادة: {root or norm(word)}\nوردت في {len(have)} من {len(BOOKS)}: " + "، ".join(have))
    if missing:
        out.append("لم ترد في: " + "، ".join(missing))
    for book, title in BOOKS:
        found = [t for b, _, t in rows if b == book]
        if found:
            out.append(f"════ {title} ════\n" + "\n\n".join(found))
    return "\n\n".join(out)


def rummani_pages(word):
    """Bogagga 'الألفاظ المترادفة' ee ereygu ku jiro (raadinta OCR; waxbaa ka lumi kara)."""
    path = base_dir() / "rummani" / "index.json"
    bare = re.sub("^ال", "", norm(word))
    if len(bare) < 2 or not path.exists():
        return []
    find = re.compile(rf"(?<!\w)(و|ف|ب|ل)?(ال)?{re.escape(bare)}(?!\w)")
    heads = base_dir() / "rummani" / "fusul.json"
    first = [int(n) for n, t in json.loads(heads.read_text(encoding="utf-8")).items()
             if find.search(norm(t.replace("|", " ")))] if heads.exists() else []
    rest = [n for n, text in enumerate(json.loads(path.read_text(encoding="utf-8")), 1)
            if find.search(norm(text))]
    return first + [n for n in rest if n not in first]
