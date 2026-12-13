"""Draw the Shell Central icon and write every file that carries it.

The icon: a charcoal tile with a white hub of six devices, the top one amber,
spokes in to a centre with a green ring and a ``>_`` prompt.  ADB Central has
the same hub with a phone in the centre: the two make one family.

It is drawn from three SVG masters, each made for a range of sizes (thicker
lines and bigger devices the smaller it gets):

    large   64 px and up
    32      32 and 48 px
    16-24   16 and 24 px (the centre a solid green disc with a bold ">")

and in two tiles: the charcoal one, and a light one for light taskbars and the
light themes (a light tile with a hairline edge, charcoal devices and prompt,
the same amber and green).  Qt's SVG renderer draws every size from its own
master; each ICO holds those per-size PNGs.

    python scripts/draw_icon.py [--preview DIR]

writes

    shellcentral/assets/icon.png        1024 px, charcoal tile
    shellcentral/assets/icon.ico        16, 24, 32, 48, 64, 128, 256
    shellcentral/assets/icon-light.png  the light tile
    shellcentral/assets/icon-light.ico
    docs/logo.png                     512 px, the website's logo
    docs/favicon.ico                  16, 24, 32, 48

and with ``--preview DIR`` the six SVG masters and a sheet of every size in
both tiles on dark and light backgrounds, to look at before committing.
"""
import argparse
import math
import os
import struct
import sys

# (Qt's offscreen platform finds no fonts on Windows: the sheet's labels need them)
os.environ.setdefault("QT_QPA_PLATFORM",
                      "windows:dpiawareness=0" if os.name == "nt" else "offscreen")
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "shellcentral", "assets")
DOCS = os.path.join(ROOT, "docs")

ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
FAVICON_SIZES = (16, 24, 32, 48)

# The masters, in a 512-unit square.  Six spokes from the centre: inner and
# outer radius, stroke; a device (disc) at each outer end; the centre's disc
# and green ring; the prompt's chevron and underscore.  The smallest master has
# no ring: its centre is a solid green disc with the chevron alone.
MASTERS = {
    "large": dict(spoke=(100, 176), spoke_w=18, device_r=42, hub_r=90, ring_w=24,
                  chevron=((216, 222), (252, 256), (216, 290)),
                  underscore=((262, 290), (298, 290)), glyph_w=20),
    "32": dict(spoke=(100, 168), spoke_w=30, device_r=54, hub_r=84, ring_w=36,
               chevron=((212, 214), (254, 256), (212, 298)),
               underscore=((264, 298), (304, 298)), glyph_w=30),
    "16-24": dict(spoke=(110, 166), spoke_w=30, device_r=56, hub_r=96, ring_w=0,
                  chevron=((226, 206), (276, 256), (226, 306)),
                  underscore=None, glyph_w=40),
}

TILES = {
    "dark": dict(tile=("#2C2F35", "#141518"), edge=None, device="#F4F5F7",
                 hub="#1A1C20", glyph="#F4F5F7", glyph_on_green="#1A1C20"),
    "light": dict(tile=("#F4F5F7", "#F4F5F7"), edge="#C4CCD4", device="#2A2D33",
                  hub="#FFFFFF", glyph="#2A2D33", glyph_on_green="#2A2D33"),
}
AMBER = "#F7B13C"
GREEN = "#3DDC84"


def master_for(size):
    """The master drawn at *size* px."""
    return "16-24" if size <= 24 else "32" if size <= 48 else "large"


def _f(v):
    return f"{v:.1f}"


def svg(master, tile, size=256):
    """The SVG text of *master* in *tile* ("dark" or "light").  *size* is only
    used for the light tile's hairline edge: one pixel up to 256 px, thicker
    above so it still shows at 1024."""
    m, t = MASTERS[master], TILES[tile]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">']
    top, bottom = t["tile"]
    if t["edge"] is None:
        out.append('<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="0" '
                   f'x2="512" y2="512"><stop offset="0" stop-color="{top}"/>'
                   f'<stop offset="1" stop-color="{bottom}"/></linearGradient></defs>')
        out.append('<rect width="512" height="512" rx="112" fill="url(#g)"/>')
    else:
        w = max(1.0, size / 256.0) * 512.0 / size   # the edge, in master units
        out.append(f'<rect x="{w / 2:.3f}" y="{w / 2:.3f}" width="{512 - w:.3f}" '
                   f'height="{512 - w:.3f}" rx="{112 - w / 2:.3f}" fill="{top}" '
                   f'stroke="{t["edge"]}" stroke-width="{w:.3f}"/>')
    inner, outer = m["spoke"]
    ends = []
    for i in range(6):
        a = math.radians(-90 + 60 * i)
        x0, y0 = 256 + inner * math.cos(a), 256 + inner * math.sin(a)
        x1, y1 = 256 + outer * math.cos(a), 256 + outer * math.sin(a)
        ends.append((x1, y1))
        out.append(f'<line x1="{_f(x0)}" y1="{_f(y0)}" x2="{_f(x1)}" y2="{_f(y1)}" '
                   f'stroke="{t["device"]}" stroke-width="{m["spoke_w"]}" stroke-linecap="round"/>')
    for i, (x, y) in enumerate(ends):
        out.append(f'<circle cx="{_f(x)}" cy="{_f(y)}" r="{m["device_r"]}" '
                   f'fill="{AMBER if i == 0 else t["device"]}"/>')
    if m["ring_w"]:
        out.append(f'<circle cx="256" cy="256" r="{m["hub_r"]}" fill="{t["hub"]}" '
                   f'stroke="{GREEN}" stroke-width="{m["ring_w"]}"/>')
        ink = t["glyph"]
    else:
        out.append(f'<circle cx="256" cy="256" r="{m["hub_r"]}" fill="{GREEN}"/>')
        ink = t["glyph_on_green"]
    (ax, ay), (bx, by), (cx, cy) = m["chevron"]
    out.append(f'<path d="M{ax} {ay} L{bx} {by} L{cx} {cy}" fill="none" stroke="{ink}" '
               f'stroke-width="{m["glyph_w"]}" stroke-linecap="round" stroke-linejoin="round"/>')
    if m["underscore"]:
        (ux, uy), (vx, vy) = m["underscore"]
        out.append(f'<line x1="{ux}" y1="{uy}" x2="{vx}" y2="{vy}" stroke="{ink}" '
                   f'stroke-width="{m["glyph_w"]}" stroke-linecap="round"/>')
    out.append("</svg>")
    return "".join(out)


def render(size, tile):
    """The icon at *size* px in *tile*, from the master for that size."""
    renderer = QSvgRenderer(QByteArray(svg(master_for(size), tile, size).encode()))
    if not renderer.isValid():
        raise RuntimeError("the SVG master did not parse")
    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    renderer.render(p, QRectF(0, 0, size, size))
    p.end()
    return img


def _png(img):
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return bytes(data)


def write_ico(path, tile, sizes):
    """An ICO of PNG images, one per size, each drawn from its own master."""
    blobs = [_png(render(size, tile)) for size in sizes]
    head = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for size, blob in zip(sizes, blobs):
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
    with open(path, "wb") as fh:
        fh.write(head + entries + b"".join(blobs))


def write_all():
    for tile, base in (("dark", "icon"), ("light", "icon-light")):
        render(1024, tile).save(os.path.join(ASSETS, base + ".png"))
        write_ico(os.path.join(ASSETS, base + ".ico"), tile, ICO_SIZES)
    render(512, "dark").save(os.path.join(DOCS, "logo.png"))
    write_ico(os.path.join(DOCS, "favicon.ico"), "dark", FAVICON_SIZES)


def write_preview(out):
    """The masters as SVG files, and a sheet: both tiles large, then every ICO
    size at 1:1 and the small ones magnified, on a dark and a light strip."""
    os.makedirs(out, exist_ok=True)
    for master in MASTERS:
        for tile in TILES:
            with open(os.path.join(out, f"shellcentral-{master}-{tile}.svg"), "w") as fh:
                fh.write(svg(master, tile))
    W, H = 1500, 1000
    sheet = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    sheet.fill(QColor("#e9ebee"))
    p = QPainter(sheet)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QColor("#1d2329"))
    p.setFont(QFont("Segoe UI", 16, QFont.Bold))
    p.drawText(QRectF(24, 10, 1400, 34), Qt.AlignLeft | Qt.AlignVCenter,
               "Shell Central icon: every size from its own master, 1:1, then the small sizes x4")
    for row, (bg, tile) in enumerate((("#141518", "dark"), ("#ffffff", "dark"),
                                       ("#202124", "light"), ("#f3f3f3", "light"))):
        y = 52 + row * 236
        p.fillRect(QRectF(16, y, W - 32, 224), QColor(bg))
        p.drawImage(QPointF(28, y + 12), render(176, tile))
        x = 230
        ink = QColor("#9aa0a6")
        for size in reversed(ICO_SIZES[:-1]):
            img = render(size, tile)
            p.drawImage(QPointF(x, y + 100 - size / 2), img)
            p.setPen(ink)
            p.setFont(QFont("Segoe UI", 8))
            p.drawText(QRectF(x - 14, y + 202, size + 28, 16), Qt.AlignHCenter, f"{size}")
            x += size + 26
        for size in (48, 32, 24, 16):            # magnified, pixel for pixel
            img = render(size, tile).scaled(size * 4, size * 4, Qt.IgnoreAspectRatio,
                                            Qt.FastTransformation)
            p.drawImage(QPointF(x, y + 100 - size * 2), img)
            p.setPen(ink)
            p.drawText(QRectF(x, y + 202, size * 4, 16), Qt.AlignHCenter, f"{size} x4")
            x += size * 4 + 18
        p.setPen(ink)
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(QRectF(W - 220, y + 4, 196, 18), Qt.AlignRight, f"{tile} tile")
    p.end()
    sheet.save(os.path.join(out, "icon-sheet.png"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--preview", metavar="DIR", help="also write the masters and a sheet here")
    args = ap.parse_args(argv)
    _app = QGuiApplication.instance() or QGuiApplication([])  # noqa: F841 (fonts need it)
    write_all()
    print("written:", ASSETS, "and", DOCS)
    if args.preview:
        write_preview(args.preview)
        print("preview:", args.preview)


if __name__ == "__main__":
    sys.exit(main())
