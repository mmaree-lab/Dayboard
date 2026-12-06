"""Writes the PWA icons as PNG using only the standard library (no image packages needed).
Design: solid Dayboard green with a white 'D' mark."""
import struct, zlib
from pathlib import Path

GREEN = (11, 110, 79)
WHITE = (255, 255, 255)

def in_d(x, y, n):
    cx, cy = n * 0.42, n * 0.5
    bar = n * 0.26 <= x <= n * 0.36 and n * 0.24 <= y <= n * 0.76
    dx, dy = x - cx, y - cy
    dist = (dx * dx + dy * dy) ** 0.5
    ring = x >= cx and n * 0.12 <= dist <= n * 0.26 * 1.0 and abs(dy) <= n * 0.26
    return bar or ring

def png(n: int) -> bytes:
    rows = []
    for y in range(n):
        row = bytearray([0])  # filter type: none
        for x in range(n):
            row += bytes(WHITE if in_d(x, y, n) else GREEN)
        rows.append(bytes(row))
    raw = b"".join(rows)
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")

if __name__ == "__main__":
    out = Path("app/pwa/icons"); out.mkdir(parents=True, exist_ok=True)
    for name, n in [("icon-192.png", 192), ("icon-512.png", 512), ("apple-touch-icon.png", 180)]:
        (out / name).write_bytes(png(n))
        print("wrote", out / name)
