"""Convert a parsed Document into a self-contained HTML string."""
from __future__ import annotations

import html as _html

from .hwpx_parser import Document, Paragraph, Table, TextRun

_ALIGN: dict[str, str] = {
    "left": "left",
    "center": "center",
    "right": "right",
    "justify": "justify",
}

_CSS = """
*, *::before, *::after { box-sizing: border-box; }
body {
    font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif;
    font-size: 11pt;
    line-height: 1.8;
    max-width: 860px;
    margin: 0 auto;
    padding: 48px 64px;
    color: #1a1a1a;
    background: #ffffff;
}
p { margin: 0.25em 0; min-height: 1.2em; }
table {
    border-collapse: collapse;
    width: 100%;
    margin: 1.2em 0;
    font-size: 10pt;
}
td, th {
    border: 1px solid #aaa;
    padding: 6px 10px;
    vertical-align: top;
}
"""


def _run(r: TextRun) -> str:
    text = _html.escape(r.text)
    styles: list[str] = []

    if r.underline:
        styles.append("text-decoration:underline")
    if r.font_size > 0:
        styles.append(f"font-size:{r.font_size / 2:.0f}pt")
    if r.color and r.color.lower() not in ("", "#000000", "000000", "black"):
        c = r.color if r.color.startswith("#") else f"#{r.color}"
        styles.append(f"color:{c}")

    inner = f'<span style="{";".join(styles)}">{text}</span>' if styles else text
    if r.bold:
        inner = f"<strong>{inner}</strong>"
    if r.italic:
        inner = f"<em>{inner}</em>"
    return inner


def _paragraph(p: Paragraph) -> str:
    if not p.runs or not any(r.text.strip() for r in p.runs):
        return "<p>&nbsp;</p>"
    align = _ALIGN.get(p.align, "left")
    inner = "".join(_run(r) for r in p.runs)
    return f'<p style="text-align:{align}">{inner}</p>'


def _table(t: Table) -> str:
    rows: list[str] = []
    for row in t.rows:
        cells: list[str] = []
        for cell in row.cells:
            attrs = ""
            if cell.col_span > 1:
                attrs += f' colspan="{cell.col_span}"'
            if cell.row_span > 1:
                attrs += f' rowspan="{cell.row_span}"'
            inner = "\n".join(_paragraph(p) for p in cell.paragraphs)
            cells.append(f"<td{attrs}>{inner}</td>")
        rows.append(f"<tr>{''.join(cells)}</tr>")
    return f"<table>{''.join(rows)}</table>"


def render_html(doc: Document) -> str:
    parts: list[str] = []
    for node in doc.nodes:
        if node.kind == "paragraph":
            parts.append(_paragraph(node.content))  # type: ignore[arg-type]
        elif node.kind == "table":
            parts.append(_table(node.content))       # type: ignore[arg-type]

    title = _html.escape(doc.title) if doc.title else "문서"
    body = "\n".join(parts)

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>{_CSS}</style>
</head>
<body>
{body}
</body>
</html>"""
