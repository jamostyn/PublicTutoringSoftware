"""A small PDF writer: pages of text, lines and boxes, links between pages, and
bookmarks. Standard library only, so it uses the fonts every PDF reader has built in
(Helvetica and Courier), which can only show Western European letters; anything else
is swapped for something close (see _SWAPS) or '?'.

Coordinates are points (1/72 inch) from the bottom-left corner of the page, as in PDF.
"""

from __future__ import annotations

import zlib
from pathlib import Path

PAGE_W, PAGE_H = 612, 792          # US Letter

# Built-in fonts: (family, bold, italic) -> PDF name.
FONTS = {
    ("sans", False, False): "Helvetica", ("sans", True, False): "Helvetica-Bold",
    ("sans", False, True): "Helvetica-Oblique", ("sans", True, True): "Helvetica-BoldOblique",
    ("mono", False, False): "Courier", ("mono", True, False): "Courier-Bold",
    ("mono", False, True): "Courier-Oblique", ("mono", True, True): "Courier-BoldOblique",
}

# Character widths (1/1000 of the font size) of ' ' to '~', from Adobe's published
# metrics for Helvetica and Helvetica-Bold (the slanted versions have the same widths).
_HELVETICA = [
    278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278,
    556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556,
    1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
    667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556,
    333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556,
    556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]
_HELVETICA_BOLD = [
    278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278,
    556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 333, 333, 584, 584, 584, 611,
    975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778,
    667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556,
    333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611,
    611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584]
_OTHER_WIDTH = 600      # accented letters and symbols: a little wide, so lines never overflow
_COURIER_WIDTH = 600    # every Courier character

# Characters the built-in fonts lack, written in ones they have.
_SWAPS = {"◦": "–", "▪": "•", "■": "•", "→": "->", "←": "<-", "⇒": "=>", "≤": "<=",
          "≥": ">=", "≠": "!=", "≈": "~", "−": "-", "√": "sqrt", "π": "pi", "∞": "infinity",
          "θ": "theta", "Δ": "Delta", "α": "alpha", "β": "beta", "✓": "v", "✔": "v",
          "✗": "x", " ": " ", " ": " ", "​": "", "﻿": ""}


def plain_text(text: str) -> bytes:
    """Text as the built-in fonts' bytes (Windows-1252), with stand-ins for the rest."""
    text = "".join(_SWAPS.get(c, c) for c in text)
    return text.encode("cp1252", errors="replace")


def text_width(text: str, font: str, size: float) -> float:
    """Width in points of ``text`` in one of FONTS at ``size``."""
    if font.startswith("Courier"):
        return len(plain_text(text)) * _COURIER_WIDTH * size / 1000
    table = _HELVETICA_BOLD if "Bold" in font else _HELVETICA
    total = 0
    for byte in plain_text(text):
        total += table[byte - 32] if 32 <= byte <= 126 else _OTHER_WIDTH
    return total * size / 1000


def _escape(data: bytes) -> bytes:
    return data.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _rgb(colour: str | None) -> str:
    """'#rrggbb' -> 'r g b' (0-1) for PDF; black if missing."""
    if not colour or len(colour) != 7:
        return "0 0 0"
    return " ".join(f"{int(colour[i:i + 2], 16) / 255:.3f}" for i in (1, 3, 5))


class Page:
    def __init__(self):
        self.ops: list[bytes] = []
        self.links: list[tuple[tuple[float, float, float, float], int]] = []

    def text(self, x, y, text, font="Helvetica", size=11.0, colour=None, underline=False):
        self.ops.append(f"BT {_rgb(colour)} rg /{font.replace('-', '')} {size:.2f} Tf "
                        f"{x:.2f} {y:.2f} Td (".encode() + _escape(plain_text(text)) + b") Tj ET")
        if underline:
            w = text_width(text, font, size)
            self.line(x, y - size * 0.12, x + w, y - size * 0.12, width=size / 18, colour=colour)

    def line(self, x1, y1, x2, y2, width=0.75, colour="#000000"):
        self.ops.append(f"{_rgb(colour)} RG {width:.2f} w {x1:.2f} {y1:.2f} m "
                        f"{x2:.2f} {y2:.2f} l S".encode())

    def box(self, x, y, w, h, colour):
        self.ops.append(f"{_rgb(colour)} rg {x:.2f} {y:.2f} {w:.2f} {h:.2f} re f".encode())

    def link(self, rect, page_index: int):
        """Clicking inside rect (x1, y1, x2, y2) goes to page ``page_index`` (from 0)."""
        self.links.append((rect, page_index))


class Document:
    def __init__(self, title: str = ""):
        self.title = title
        self.pages: list[Page] = []
        self.bookmarks: list[tuple[str, int]] = []      # (label, page index)

    def new_page(self) -> Page:
        page = Page()
        self.pages.append(page)
        return page

    def bookmark(self, label: str, page_index: int) -> None:
        self.bookmarks.append((label, page_index))

    def save(self, path: Path) -> None:
        Path(path).write_bytes(self.to_bytes())

    def to_bytes(self) -> bytes:
        objects: list[bytes] = []          # object n is objects[n - 1]

        def reserve() -> int:
            objects.append(b"")
            return len(objects)

        catalog, pages_obj = reserve(), reserve()
        font_ids = {}
        for name in FONTS.values():
            font_ids[name] = reserve()
            objects[font_ids[name] - 1] = (
                f"<< /Type /Font /Subtype /Type1 /BaseFont /{name} "
                "/Encoding /WinAnsiEncoding >>").encode()
        fonts = " ".join(f"/{n.replace('-', '')} {i} 0 R" for n, i in font_ids.items())
        page_ids = [reserve() for _ in self.pages]
        for page, pid in zip(self.pages, page_ids):
            stream = zlib.compress(b"\n".join(page.ops))
            content = reserve()
            objects[content - 1] = (f"<< /Length {len(stream)} /Filter /FlateDecode >>\n"
                                    "stream\n").encode() + stream + b"\nendstream"
            annots = " ".join(
                f"<< /Type /Annot /Subtype /Link /Border [0 0 0] "
                f"/Rect [{r[0]:.2f} {r[1]:.2f} {r[2]:.2f} {r[3]:.2f}] "
                f"/Dest [{page_ids[target]} 0 R /XYZ null null null] >>"
                for r, target in page.links if 0 <= target < len(page_ids))
            objects[pid - 1] = (
                f"<< /Type /Page /Parent {pages_obj} 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                f"/Resources << /Font << {fonts} >> >> /Contents {content} 0 R"
                + (f" /Annots [{annots}]" if annots else "") + " >>").encode()
        objects[pages_obj - 1] = (f"<< /Type /Pages /Count {len(page_ids)} /Kids ["
                                  + " ".join(f"{p} 0 R" for p in page_ids) + "] >>").encode()
        outline = self._outline(objects, reserve, page_ids)
        objects[catalog - 1] = (f"<< /Type /Catalog /Pages {pages_obj} 0 R"
                                + (f" /Outlines {outline} 0 R /PageMode /UseOutlines"
                                   if outline else "") + " >>").encode()
        info = reserve()
        objects[info - 1] = b"<< /Title (" + _escape(plain_text(self.title)) + b") >>"

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for n, body in enumerate(objects, start=1):
            offsets.append(len(out))
            out += f"{n} 0 obj\n".encode() + body + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
        out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
        out += (f"trailer\n<< /Size {len(objects) + 1} /Root {catalog} 0 R /Info {info} 0 R >>\n"
                f"startxref\n{xref}\n%%EOF\n").encode()
        return bytes(out)

    def _outline(self, objects, reserve, page_ids) -> int | None:
        """The bookmarks panel: one entry per bookmark, in order."""
        marks = [(label, i) for label, i in self.bookmarks if 0 <= i < len(page_ids)]
        if not marks:
            return None
        root = reserve()
        ids = [reserve() for _ in marks]
        for n, ((label, page), oid) in enumerate(zip(marks, ids)):
            links = [f"/Parent {root} 0 R", f"/Dest [{page_ids[page]} 0 R /XYZ null null null]"]
            if n:
                links.append(f"/Prev {ids[n - 1]} 0 R")
            if n + 1 < len(ids):
                links.append(f"/Next {ids[n + 1]} 0 R")
            objects[oid - 1] = (b"<< /Title (" + _escape(plain_text(label)) + b") "
                                + " ".join(links).encode() + b" >>")
        objects[root - 1] = (f"<< /Type /Outlines /First {ids[0]} 0 R /Last {ids[-1]} 0 R "
                             f"/Count {len(ids)} >>").encode()
        return root
