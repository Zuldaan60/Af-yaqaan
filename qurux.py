"""Muuqaalka daaqadaha qaamuuska."""
import html

from PySide6.QtWidgets import QTextBrowser


def view():
    box = QTextBrowser()
    box.setStyleSheet("QTextBrowser { background:white; border:1px solid #D5DFEE; border-radius:12px;"
                      " padding:12px; font-size:17px; }")
    box.document().setDefaultStyleSheet("h1 { color:#1C6DD0; } p { line-height:135%; }")
    return box


def pretty(text, rtl=False):
    """Qoraal caadi ah u beddel HTML leh cinwaanno midab leh."""
    out = []
    for line in text.split("\n"):
        if line.startswith("════"):
            out.append(f"<h3 style='background:#10233F;color:white'>&nbsp;{html.escape(line.strip('═ '))}&nbsp;</h3>")
        elif line.strip():
            out.append(f"<p>{html.escape(line)}</p>")
    return f"<div dir='{'rtl' if rtl else 'ltr'}'>{''.join(out)}</div>"
