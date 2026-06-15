"""HWPX document parser — HWPX is a ZIP archive containing OWPML XML (KS X 6101)."""
from __future__ import annotations

import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from io import BytesIO
from typing import Any


@dataclass
class TextRun:
    text: str
    bold: bool = False
    italic: bool = False
    underline: bool = False
    font_size: int = 0   # half-points (HWP convention)
    color: str = ""


@dataclass
class Paragraph:
    runs: list[TextRun] = field(default_factory=list)
    align: str = "left"

    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)


@dataclass
class TableCell:
    paragraphs: list[Paragraph] = field(default_factory=list)
    col_span: int = 1
    row_span: int = 1


@dataclass
class TableRow:
    cells: list[TableCell] = field(default_factory=list)


@dataclass
class Table:
    rows: list[TableRow] = field(default_factory=list)


@dataclass
class DocumentNode:
    kind: str  # "paragraph" | "table"
    content: Paragraph | Table = field(default_factory=Paragraph)


@dataclass
class Document:
    nodes: list[DocumentNode] = field(default_factory=list)
    title: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


# Tag name aliases to a canonical set (handles various OWPML versions)
_ALIASES: dict[str, str] = {
    "para": "p", "paragraph": "p",
    "run": "run", "r": "run",
    "t": "t", "ctrl": "t",
    "tbl": "tbl", "table": "tbl",
    "tr": "tr",
    "tc": "tc", "cell": "tc",
    "tbody": "tbody", "thead": "thead",
    "bodytext": "body", "body": "body",
    "section": "section", "sec": "section",
    "rpr": "rpr", "charpr": "rpr", "charstyle": "rpr",
    "ppr": "ppr", "parapr": "ppr", "parastyle": "ppr",
}


def _local(tag: str) -> str:
    """Strip XML namespace URI from tag."""
    return tag.split("}", 1)[1].lower() if "}" in tag else tag.lower()


def _norm(tag: str) -> str:
    return _ALIASES.get(_local(tag), _local(tag))


# ---------------------------------------------------------------------------
# Finders
# ---------------------------------------------------------------------------

def _find_main_content(zf: zipfile.ZipFile) -> str | None:
    names = set(zf.namelist())

    if "META-INF/container.xml" in names:
        try:
            root = ET.fromstring(zf.read("META-INF/container.xml"))
            for elem in root.iter():
                if _local(elem.tag) == "rootfile":
                    path = elem.get("full-path", "")
                    if path and path in names:
                        return path
        except ET.ParseError:
            pass

    for candidate in (
        "Contents/content.hml",
        "contents/content.hml",
        "content.hml",
        "Contents/content.xml",
        "contents/content.xml",
    ):
        if candidate in names:
            return candidate

    for name in sorted(names):
        lower = name.lower()
        if lower.startswith("contents/") and (lower.endswith(".hml") or lower.endswith(".xml")):
            return name

    return None


# ---------------------------------------------------------------------------
# Element parsers
# ---------------------------------------------------------------------------

def _parse_run(elem) -> TextRun:
    parts: list[str] = []
    bold = italic = underline = False
    font_size = 0
    color = ""

    for child in elem:
        n = _norm(child.tag)
        if n == "t":
            parts.append(child.text or "")
        elif n == "rpr":
            bold = child.get("bold", "").lower() in ("true", "1")
            italic = child.get("italic", "").lower() in ("true", "1")
            underline = child.get("underline", "").lower() not in ("", "none", "false", "0")
            sz = child.get("size", child.get("fontSize", ""))
            if sz:
                try:
                    font_size = int(sz)
                except ValueError:
                    pass
            color = child.get("textColor", child.get("color", ""))

    if not parts:
        # Flat text directly in run (some HWPX variants)
        if elem.text:
            parts.append(elem.text)

    return TextRun(text="".join(parts), bold=bold, italic=italic,
                   underline=underline, font_size=font_size, color=color)


def _parse_paragraph(elem) -> Paragraph:
    runs: list[TextRun] = []
    align = "left"

    for child in elem:
        n = _norm(child.tag)
        if n == "run":
            run = _parse_run(child)
            if run.text:
                runs.append(run)
        elif n == "ppr":
            a = child.get("align", child.get("textAlign", "")).lower()
            if a in ("center", "right", "justify"):
                align = a
        elif n == "t":
            # direct <t> under <p>
            if child.text:
                runs.append(TextRun(text=child.text))

    # Flat text directly in <p>
    if not runs and elem.text and elem.text.strip():
        runs.append(TextRun(text=elem.text))

    return Paragraph(runs=runs, align=align)


def _parse_cell(elem) -> TableCell:
    paras: list[Paragraph] = []
    col_span = int(elem.get("colSpan", elem.get("colspan", "1")))
    row_span = int(elem.get("rowSpan", elem.get("rowspan", "1")))
    for child in elem:
        if _norm(child.tag) == "p":
            paras.append(_parse_paragraph(child))
    return TableCell(paragraphs=paras, col_span=col_span, row_span=row_span)


def _parse_row(elem) -> TableRow:
    cells: list[TableCell] = []
    for child in elem:
        if _norm(child.tag) == "tc":
            cells.append(_parse_cell(child))
    return TableRow(cells=cells)


def _parse_table(elem) -> Table:
    rows: list[TableRow] = []
    for child in elem:
        n = _norm(child.tag)
        if n == "tr":
            rows.append(_parse_row(child))
        elif n in ("tbody", "thead"):
            for sub in child:
                if _norm(sub.tag) == "tr":
                    rows.append(_parse_row(sub))
    return Table(rows=rows)


# ---------------------------------------------------------------------------
# Tree walker
# ---------------------------------------------------------------------------

def _walk(elem, nodes: list[DocumentNode]) -> None:
    n = _norm(elem.tag)
    if n == "p":
        nodes.append(DocumentNode(kind="paragraph", content=_parse_paragraph(elem)))
    elif n == "tbl":
        nodes.append(DocumentNode(kind="table", content=_parse_table(elem)))
    elif n not in ("run", "t", "rpr", "ppr"):
        for child in elem:
            _walk(child, nodes)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_hwpx(data: bytes) -> Document:
    """Parse raw HWPX bytes and return a structured Document."""
    try:
        zf = zipfile.ZipFile(BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("Not a valid HWPX file (expected ZIP archive)")

    content_path = _find_main_content(zf)
    if not content_path:
        raise ValueError("Cannot locate main content XML inside the HWPX archive")

    xml_bytes = zf.read(content_path)
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise ValueError(f"Malformed HWPX XML: {exc}") from exc

    nodes: list[DocumentNode] = []
    _walk(root, nodes)

    doc = Document(nodes=nodes)

    # Best-effort title from manifest
    try:
        if "META-INF/manifest.xml" in zf.namelist():
            mroot = ET.fromstring(zf.read("META-INF/manifest.xml"))
            for elem in mroot.iter():
                if _local(elem.tag) == "title" and elem.text:
                    doc.title = elem.text
                    break
    except Exception:
        pass

    zf.close()
    return doc
