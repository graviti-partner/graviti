#!/usr/bin/env python3
"""Erzeugt favicon.svg, favicon.ico, favicon-48/96/192/512.png und apple-touch-icon.png.

Gleiches Motiv wie das Favicon, das die Seite per Skript setzt (faviconHref in index.html):
dunkles abgerundetes Quadrat, heller Kreis, kleiner blauer Punkt. Ohne externe Abhängigkeiten.
    python3 _build_favicons.py
"""
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NIGHT, ON_NIGHT, GLOW = "#0a1426", "#eef2f8", "#a9c6ff"

SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="{NIGHT}"/><circle cx="27" cy="27" r="14.5" fill="{ON_NIGHT}"/><circle cx="45.5" cy="45.5" r="5.6" fill="{GLOW}"/></svg>
"""


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def inside_rounded(x, y, size, r):
    cx = min(max(x, r), size - r)
    cy = min(max(y, r), size - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def render(px, rounded=True):
    """Zeichnet das Motiv in px×px mit 4×4-Supersampling, gibt RGBA-Zeilen zurück."""
    ss, s = 4, 64 / px
    shapes = [((27, 27), 14.5, rgb(ON_NIGHT)), ((45.5, 45.5), 5.6, rgb(GLOW))]
    bg = rgb(NIGHT)
    rows = []
    for py in range(px):
        row = bytearray()
        for pxl in range(px):
            acc = [0, 0, 0, 0]
            for sy in range(ss):
                for sx in range(ss):
                    x = (pxl + (sx + .5) / ss) * s
                    y = (py + (sy + .5) / ss) * s
                    if rounded and not inside_rounded(x, y, 64, 14):
                        continue
                    col = bg
                    for (cx, cy), r, c in shapes:
                        if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                            col = c
                    acc[0] += col[0]; acc[1] += col[1]; acc[2] += col[2]; acc[3] += 255
            n = ss * ss
            a = acc[3] / n
            if a:
                row += bytes([round(acc[0] / (acc[3] / 255)), round(acc[1] / (acc[3] / 255)), round(acc[2] / (acc[3] / 255)), round(a)])
            else:
                row += b"\0\0\0\0"
        rows.append(bytes(row))
    return rows


def png(rows):
    w, h = len(rows[0]) // 4, len(rows)
    raw = b"".join(b"\0" + r for r in rows)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def ico(images):
    """ICO-Datei mit eingebetteten PNGs."""
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries, data = b"", b""
    for size, blob in images:
        entries += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(blob), offset + len(data))
        data += blob
    return header + entries + data


def main():
    (ROOT / "favicon.svg").write_text(SVG, encoding="utf-8")
    for size in (48, 96, 192, 512):
        (ROOT / f"favicon-{size}.png").write_bytes(png(render(size)))
    # Apple rundet selbst ab und mag keine Transparenz
    (ROOT / "apple-touch-icon.png").write_bytes(png(render(180, rounded=False)))
    (ROOT / "favicon.ico").write_bytes(ico([(s, png(render(s))) for s in (16, 32, 48)]))
    print("Favicons erzeugt")


if __name__ == "__main__":
    main()
