"""Draw the SSH Central icon (a hub: a terminal prompt in the middle, spokes
out to coloured nodes) in a dark and a light tile, and a preview sheet.

    python draw_icon.py <outdir>
"""
import math
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "windows:dpiawareness=0")
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QColor, QFont, QGuiApplication, QImage, QLinearGradient,  # noqa: E402
                           QPainter, QPainterPath, QPen, QRadialGradient)

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
app = QGuiApplication([])

NODES = ["#4f8ff7", "#2ec4b6", "#3ecf6e", "#9b6cf0", "#f0506e", "#f5a524", "#ff7a45",
         "#22b8e6"]           # clockwise from the top
ACCENT = "#28c2d6"


def draw(size, light):
    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 256.0
    # the tile
    tile = QRectF(8 * s, 8 * s, 240 * s, 240 * s)
    path = QPainterPath()
    path.addRoundedRect(tile, 52 * s, 52 * s)
    if light:
        p.fillPath(path, QColor("#ffffff"))
        p.setPen(QPen(QColor("#d5dbe2"), max(1.0, 2 * s)))
        p.drawPath(path)
    else:
        grad = QLinearGradient(tile.topLeft(), tile.bottomRight())
        grad.setColorAt(0, QColor("#1d222a"))
        grad.setColorAt(1, QColor("#0e1116"))
        p.fillPath(path, grad)
        p.setPen(QPen(QColor("#2c333d"), max(1.0, 2 * s)))
        p.drawPath(path)
    c = QPointF(128 * s, 128 * s)
    tiny = size <= 24                      # taskbar / title bar: fewer, bigger parts
    small = size <= 32
    nodes = NODES[::2] if tiny else NODES
    step = 360 / len(nodes)
    spoke = QColor("#c3cad3") if light else QColor("#4a525e")
    hub = 64 if tiny else (54 if small else 48)
    reach = 92 if tiny else (89 if small else 88)
    node_r = 24 if tiny else (17 if small else 14)
    for i, color in enumerate(nodes):
        a = math.radians((-45 if tiny else -90) + i * step)
        inner = QPointF(c.x() + math.cos(a) * (hub + 6) * s, c.y() + math.sin(a) * (hub + 6) * s)
        outer = QPointF(c.x() + math.cos(a) * reach * s, c.y() + math.sin(a) * reach * s)
        p.setPen(QPen(spoke, (12 if tiny else 9 if small else 6) * s, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(inner, outer)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawEllipse(outer, node_r * s, node_r * s)
    # the hub: a dark disc with a cyan ring and a prompt
    if not tiny:
        glow = QRadialGradient(c, (hub + 18) * s)
        glow.setColorAt(0.75, QColor(40, 194, 214, 90 if not light else 50))
        glow.setColorAt(1.0, QColor(40, 194, 214, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(c, (hub + 18) * s, (hub + 18) * s)
    p.setBrush(QColor("#0f2233" if not light else "#14263a"))
    p.setPen(QPen(QColor(ACCENT), (10 if tiny else 7 if small else 5) * s))
    p.drawEllipse(c, hub * s, hub * s)
    k = hub / 48.0                          # the prompt grows with the hub
    width = (15 if tiny else 12 if small else 9) * s
    p.setPen(QPen(QColor("#eafcff"), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPolyline([QPointF((128 - 28 * k) * s, (128 - 20 * k) * s),
                    QPointF((128 - 6 * k) * s, 128 * s),
                    QPointF((128 - 28 * k) * s, (128 + 20 * k) * s)])
    p.setPen(QPen(QColor(ACCENT), width, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF((128 + 4 * k) * s, (128 + 22 * k) * s),
               QPointF((128 + 30 * k) * s, (128 + 22 * k) * s))
    p.end()
    return img


for light in (False, True):
    tag = "light" if light else "dark"
    for size in (256, 64, 48, 32, 24, 16):
        draw(size, light).save(os.path.join(OUT, f"icon-{tag}-{size}.png"))

# the preview sheet: both tiles big, then the small sizes on a dark and a light strip
W, H = 1366, 768
sheet = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
sheet.fill(QColor("#f3f4f6"))
p = QPainter(sheet)
p.setRenderHint(QPainter.Antialiasing)
p.setPen(QColor("#1d2329"))
f = QFont("Segoe UI", 20, QFont.Bold)
p.setFont(f)
p.drawText(QRectF(30, 18, 1300, 40), Qt.AlignLeft | Qt.AlignVCenter,
           "SSH Central: the icon (dark and light tiles, then window / taskbar sizes)")
p.setFont(QFont("Segoe UI", 11))
p.drawText(QRectF(30, 56, 1300, 28), Qt.AlignLeft | Qt.AlignVCenter,
           "A hub: the terminal prompt in the middle, spokes out to coloured nodes (the machines "
           "and ports it reaches). Drawn here, no artwork taken from elsewhere.")
p.drawImage(QPointF(150, 110), draw(320, False))
p.drawImage(QPointF(560, 110), draw(320, True))
for row, (bg, light, label) in enumerate((("#0f1115", False, "dark tile on a dark taskbar"),
                                          ("#ffffff", True, "light tile on a light taskbar"))):
    y = 470 + row * 140
    p.fillRect(QRectF(30, y, 1306, 120), QColor(bg))
    x = 60
    for size in (64, 48, 32, 24, 16):
        img = draw(size, light)
        p.drawImage(QPointF(x, y + (120 - size) / 2), img)
        p.setPen(QColor("#8a8a8a"))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(QRectF(x - 10, y + 100, size + 20, 18), Qt.AlignHCenter, f"{size}px")
        x += size + 70
    p.setPen(QColor("#8a8a8a"))
    p.setFont(QFont("Segoe UI", 11))
    p.drawText(QRectF(x + 40, y, 500, 120), Qt.AlignVCenter | Qt.AlignLeft, label)
    # beside it, the name as the start page would show it
    p.setPen(QColor("#28c2d6") if not light else QColor("#0c7a88"))
    p.setFont(QFont("Segoe UI", 22, QFont.DemiBold))
    p.drawText(QRectF(980, y, 340, 120), Qt.AlignVCenter | Qt.AlignLeft, "SSH Central")
p.end()
sheet.save(os.path.join(OUT, "icon-preview.png"))
print("done", OUT)


# ---- the package's icon files: PNG 256 and a multi-size ICO, both tiles ----
def write_ico(path, light):
    import struct
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    sizes = (16, 24, 32, 48, 64, 128, 256)
    blobs = []
    for size in sizes:
        data = QByteArray()
        buf = QBuffer(data)
        buf.open(QIODevice.WriteOnly)
        draw(size, light).save(buf, "PNG")
        blobs.append(bytes(data))
    head = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for size, blob in zip(sizes, blobs):
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
    with open(path, "wb") as fh:
        fh.write(head + entries + b"".join(blobs))


if len(sys.argv) > 2:
    assets = sys.argv[2]
    for light, base in ((False, "icon"), (True, "icon-light")):
        draw(256, light).save(os.path.join(assets, base + ".png"))
        write_ico(os.path.join(assets, base + ".ico"), light)
    print("assets written", assets)
