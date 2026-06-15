"""HWP 5.x binary parser using olefile.

Extracts text from the BodyText/SectionN OLE streams.
Records are compressed with raw deflate (zlib wbits=-15) by default.
"""
from __future__ import annotations

import struct
import zlib
from io import BytesIO
from typing import Iterator

import olefile

from .hwpx_parser import Document, DocumentNode, Paragraph, TextRun

# HWP record tag IDs (from HWP 5.0 spec)
_PARA_HEADER = 0x10   # 16  — marks start of a new paragraph
_PARA_TEXT   = 0x33   # 51  — UTF-16 LE text characters


def _iter_records(data: bytes) -> Iterator[tuple[int, int, bytes]]:
    """Yield (tag, level, payload) tuples from a HWP section stream."""
    buf = BytesIO(data)
    while True:
        raw = buf.read(4)
        if len(raw) < 4:
            break
        word = struct.unpack_from("<I", raw)[0]
        tag   = word & 0x3FF
        level = (word >> 10) & 0x3FF
        size  = (word >> 20) & 0xFFF
        if size == 0xFFF:
            ext = buf.read(4)
            if len(ext) < 4:
                break
            size = struct.unpack_from("<I", ext)[0]
        payload = buf.read(size)
        yield tag, level, payload


def _section_to_paragraphs(raw: bytes, compressed: bool) -> list[Paragraph]:
    if compressed:
        try:
            data = zlib.decompress(raw, -15)
        except zlib.error:
            data = raw
    else:
        data = raw

    paragraphs: list[Paragraph] = []
    pending: list[str] = []

    def flush():
        if pending:
            text = "".join(pending)
            paragraphs.append(Paragraph(runs=[TextRun(text=text)]))
            pending.clear()

    for tag, _level, payload in _iter_records(data):
        if tag == _PARA_HEADER:
            flush()
        elif tag == _PARA_TEXT:
            chars: list[str] = []
            for i in range(0, len(payload) - 1, 2):
                code = struct.unpack_from("<H", payload, i)[0]
                # skip paragraph-end marker (0x0D) and inline control chars
                if code in (0x00, 0x0D):
                    continue
                if code < 0x20:
                    # inline object placeholder — insert a space
                    chars.append(" ")
                    continue
                chars.append(chr(code))
            if chars:
                pending.append("".join(chars))

    flush()
    return paragraphs


def parse_hwp(data: bytes) -> Document:
    """Parse HWP 5.x binary bytes and return a Document (text extraction only)."""
    try:
        ole = olefile.OleFileIO(BytesIO(data))
    except Exception as exc:
        raise ValueError(f"Not a valid HWP file: {exc}") from exc

    # Determine if BodyText streams are compressed (bit 0 of FileHeader flags)
    compressed = True
    if ole.exists("FileHeader"):
        hdr = ole.openstream("FileHeader").read()
        if len(hdr) >= 36:
            flags = struct.unpack_from("<I", hdr, 32)[0]
            compressed = bool(flags & 0x01)

    nodes: list[DocumentNode] = []
    idx = 0
    while ole.exists(f"BodyText/Section{idx}"):
        raw = ole.openstream(f"BodyText/Section{idx}").read()
        for para in _section_to_paragraphs(raw, compressed):
            nodes.append(DocumentNode(kind="paragraph", content=para))
        idx += 1

    ole.close()
    return Document(nodes=nodes)
