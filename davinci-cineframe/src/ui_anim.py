"""Dibujo de las animaciones de instalación y uso (interfaz esquemática, no una captura real)."""
from __future__ import annotations

import math

import numpy as np

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = "/usr/share/fonts/opentype/inter/"
_fonts = {}


def font(size, weight="Regular"):
    key = (size, weight)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONT_DIR + "Inter-%s.otf" % weight, size)
    return _fonts[key]


# Paleta de la interfaz
BG = (18, 19, 23)
PANEL = (30, 32, 38)
PANEL2 = (38, 41, 48)
LINE = (52, 56, 64)
TEXT = (230, 232, 236)
MUTED = (140, 146, 156)
ACCENT = (229, 72, 77)
OK = (70, 190, 120)
WHITE = (255, 255, 255)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_pt(p, q, t):
    return (lerp(p[0], q[0], t), lerp(p[1], q[1], t))


def rrect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)


def text(d, xy, s, size=18, weight="Regular", fill=TEXT, anchor="la"):
    d.text(xy, s, font=font(size, weight), fill=fill, anchor=anchor)


def cursor(img, pos, pressed=False):
    """Flecha de ratón con sombra suave."""
    x, y = pos
    s = 1.15
    pts = [(0, 0), (0, 24), (6, 18.5), (10.5, 28), (14.5, 26.2), (10.2, 17), (18, 17)]
    pts = [(x + px * s, y + py * s) for px, py in pts]
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(px + 2, py + 3) for px, py in pts], fill=(0, 0, 0, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(2.5))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    if pressed:
        d.ellipse((x - 16, y - 16, x + 16, y + 16), outline=(255, 255, 255, 150), width=2)
    d.polygon(pts, fill=WHITE, outline=(10, 10, 10))


def caption(img, step, total, msg, y0=None):
    """Barra inferior con el número de paso y la instrucción."""
    W, H = img.size
    y0 = H - 92 if y0 is None else y0
    d = ImageDraw.Draw(img)
    d.rectangle((0, y0, W, y0 + 92), fill=(12, 13, 16))
    d.line((0, y0, W, y0), fill=LINE)
    cx, cy = 62, y0 + 46
    if step:
        d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=ACCENT)
        text(d, (cx, cy), str(step), 22, "Bold", WHITE, "mm")
        text(d, (W - 40, cy), "%d / %d" % (step, total), 16, "Medium", MUTED, "rm")
    else:
        d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=OK)
        text(d, (cx, cy + 1), "✓", 22, "Bold", WHITE, "mm")
    text(d, (104, cy), msg, 26, "SemiBold", TEXT, "lm")


def window(d, box, title, active=False):
    x0, y0, x1, y1 = box
    rrect(d, box, 10, fill=PANEL, outline=ACCENT if active else LINE, width=3 if active else 1)
    d.rounded_rectangle((x0, y0, x1, y0 + 34), 10, fill=PANEL2)
    d.rectangle((x0, y0 + 24, x1, y0 + 34), fill=PANEL2)
    d.line((x0, y0 + 34, x1, y0 + 34), fill=LINE)
    for i, c in enumerate([(236, 95, 90), (240, 190, 70), (98, 196, 98)]):
        d.ellipse((x0 + 14 + i * 20, y0 + 11, x0 + 26 + i * 20, y0 + 23), fill=c)
    text(d, ((x0 + x1) / 2, y0 + 17), title, 15, "Medium", MUTED, "mm")


def file_icon(d, x, y, label, highlight=False, scale=1.0):
    """Ícono de documento con esquina doblada y etiqueta DRFX."""
    w, h, f = 60 * scale, 76 * scale, 18 * scale
    if highlight:
        rrect(d, (x - 14, y - 10, x + w + 14, y + h + 44 * scale), 8, fill=(54, 62, 80))
    d.polygon([(x, y), (x + w - f, y), (x + w, y + f), (x + w, y + h), (x, y + h)], fill=(236, 238, 242))
    d.polygon([(x + w - f, y), (x + w - f, y + f), (x + w, y + f)], fill=(190, 194, 204))
    rrect(d, (x + 6 * scale, y + h - 30 * scale, x + w - 6 * scale, y + h - 12 * scale), 3, fill=ACCENT)
    text(d, (x + w / 2, y + h - 21 * scale), "DRFX", int(11 * scale), "Bold", WHITE, "mm")
    if label:
        text(d, (x + w / 2, y + h + 18 * scale), label, int(14 * scale), "Medium", TEXT, "mm")


def slider(d, box, label, value, lo, hi, fmt="%.2f", active=False):
    x0, y0, x1, _ = box
    text(d, (x0, y0), label, 14, "Regular", MUTED)
    ty = y0 + 30
    tx0, tx1 = x0, x1 - 62
    d.rounded_rectangle((tx0, ty - 2, tx1, ty + 2), 2, fill=LINE)
    k = (value - lo) / (hi - lo)
    kx = lerp(tx0, tx1, k)
    d.rounded_rectangle((tx0, ty - 2, kx, ty + 2), 2, fill=ACCENT if active else (150, 156, 168))
    d.ellipse((kx - 8, ty - 8, kx + 8, ty + 8), fill=WHITE)
    rrect(d, (x1 - 52, ty - 13, x1, ty + 13), 5, fill=PANEL2, outline=LINE)
    text(d, (x1 - 26, ty), fmt % value, 13, "Medium", TEXT, "mm")
    return (kx, ty), (tx0, tx1)


def knob_x(box, value, lo, hi):
    x0, _, x1, _ = box
    return lerp(x0, x1 - 62, (value - lo) / (hi - lo))


def spinner(d, c, r, phase):
    for i in range(10):
        a = phase * 2 * math.pi + i * 2 * math.pi / 10
        al = int(40 + 215 * i / 9)
        x, y = c[0] + r * math.cos(a), c[1] + r * math.sin(a)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(al, al, al))


KEY_COLORS = [ACCENT, OK, WHITE, TEXT, MUTED, (190, 50, 56), (60, 44, 48), (52, 84, 122)]


_BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16 - 0.5


def ordered_dither(img, amp):
    """Tramado fijo por píxel: suaviza degradados sin que las zonas quietas cambien entre cuadros."""
    a = np.asarray(img, np.float32)
    h, w = a.shape[:2]
    noise = np.tile(_BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * amp
    return Image.fromarray(np.clip(a + noise, 0, 255).astype(np.uint8))


def save_gif(frames, path, fps, colors=255, sample_every=6, key_colors=True, extra_colors=(), dither=0.0):
    """GIF con una sola paleta para todo el clip (sin parpadeo de color entre cuadros)."""
    rgb = [f.convert("RGB") for f in frames]
    if dither:
        rgb = [ordered_dither(f, dither) for f in rgb]
    picks = rgb[::sample_every] or rgb[:1]
    sw, sh = picks[0].size
    tile = Image.new("RGB", (sw, sh * len(picks)))
    for i, p in enumerate(picks):
        tile.paste(p, (0, i * sh))
    tile = tile.resize((sw // 2, sh * len(picks) // 2), Image.BILINEAR)
    keys = (KEY_COLORS if key_colors else []) + list(extra_colors)
    if keys:  # colores de la interfaz garantizados en la paleta
        band = max(8, tile.size[1] // 40)
        ext = Image.new("RGB", (tile.size[0], tile.size[1] + band))
        ext.paste(tile, (0, 0))
        d = ImageDraw.Draw(ext)
        cw = tile.size[0] / len(keys)
        for i, c in enumerate(keys):
            d.rectangle((int(i * cw), tile.size[1], int((i + 1) * cw), tile.size[1] + band), fill=c)
        tile = ext
    pal = tile.quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in rgb]
    dur = int(round(100.0 / fps)) * 10  # el GIF guarda centésimas de segundo
    q[0].save(path, save_all=True, append_images=q[1:], duration=dur, loop=0, optimize=False, disposal=1)
