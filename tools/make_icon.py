"""Generate the app icons (no third-party libraries needed).

Draws a navy rounded square with a white graduation cap and writes:
    assets/app.ico   Windows (exe, shortcuts, window icon)
    assets/app.png   window icon on macOS / Linux
    assets/app.icns  macOS .app bundle
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

NAVY = (31, 78, 121, 255)
GOLD = (242, 177, 52, 255)
WHITE = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)


def pixel(x: float, y: float) -> tuple:
    """x, y in [0, 1). Returns RGBA."""
    # Rounded square background
    r = 0.18
    cx = min(max(x, r), 1 - r)
    cy = min(max(y, r), 1 - r)
    if (x - cx) ** 2 + (y - cy) ** 2 > r * r:
        return CLEAR
    # Mortarboard (diamond)
    if abs(x - 0.5) / 0.36 + abs(y - 0.40) / 0.15 <= 1:
        return WHITE
    # Cap base
    if 0.31 <= x <= 0.69 and 0.44 <= y <= 0.62 and (x - 0.5) ** 2 / 0.036 + (y - 0.62) ** 2 / 0.006 <= 1.6:
        return WHITE
    # Tassel
    if 0.78 <= x <= 0.80 and 0.40 <= y <= 0.66:
        return GOLD
    if (x - 0.79) ** 2 + (y - 0.69) ** 2 <= 0.03 ** 2:
        return GOLD
    return NAVY


def render_png(size: int) -> bytes:
    ss = 4  # supersampling for smooth edges
    raw = bytearray()
    for py in range(size):
        raw.append(0)
        for px in range(size):
            acc = [0, 0, 0, 0]
            for sy in range(ss):
                for sx in range(ss):
                    c = pixel((px + (sx + 0.5) / ss) / size, (py + (sy + 0.5) / ss) / size)
                    a = c[3]
                    acc[0] += c[0] * a
                    acc[1] += c[1] * a
                    acc[2] += c[2] * a
                    acc[3] += a
            n = ss * ss
            alpha = acc[3] / n
            if acc[3]:
                rgb = [round(acc[i] / acc[3]) for i in range(3)]
            else:
                rgb = [0, 0, 0]
            raw += bytes([*rgb, round(alpha)])

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def write_ico(folder: Path) -> Path:
    sizes = [16, 24, 32, 48, 64, 128, 256]
    images = [render_png(s) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for s, img in zip(sizes, images):
        dim = 0 if s == 256 else s
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(img), offset)
        offset += len(img)
    out = folder / "app.ico"
    out.write_bytes(header + entries + b"".join(images))
    return out


def write_icns(folder: Path) -> Path:
    """macOS icon: an 'icns' container holding PNGs at the standard sizes."""
    kinds = [(b"ic11", 32), (b"ic12", 64), (b"ic07", 128), (b"ic13", 256),
             (b"ic08", 256), (b"ic14", 512), (b"ic09", 512)]
    cache: dict[int, bytes] = {}
    body = b""
    for tag, size in kinds:
        png = cache.setdefault(size, render_png(size))
        body += tag + struct.pack(">I", len(png) + 8) + png
    out = folder / "app.icns"
    out.write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)
    return out


def main() -> None:
    folder = Path(__file__).resolve().parent.parent / "assets"
    folder.mkdir(exist_ok=True)
    print(f"Wrote {write_ico(folder)}")               # Windows
    png = folder / "app.png"                          # window icon on macOS/Linux
    png.write_bytes(render_png(256))
    print(f"Wrote {png}")
    print(f"Wrote {write_icns(folder)}")              # macOS app bundle


if __name__ == "__main__":
    main()
