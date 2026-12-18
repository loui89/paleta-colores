"""Animaciones del paquete: cómo instalar, cómo aplicar y demo vertical sobre la foto del producto."""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw

from ui_anim import (ACCENT, BG, LINE, MUTED, OK, PANEL, PANEL2, TEXT, WHITE, caption, cursor, ease,
                     file_icon, font, knob_x, lerp, lerp_pt, rrect, save_gif, slider, spinner, text, window)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tests"))
from fusion_sim import Macro, Renderer, load_footage  # noqa: E402

T = {
    "es": {
        "downloads": "Descargas", "app": "DaVinci Resolve",
        "i1": "Abre DaVinci Resolve",
        "i2": "Arrastra el archivo .drfx sobre la ventana de Resolve",
        "i3": "Confirma con «Instalar»",
        "i4": "Cierra y vuelve a abrir DaVinci Resolve",
        "idone": "Listo: lo encontrarás en Efectos › CineFrame HUD",
        "dlg_t": "Instalar paquete", "dlg_q": "¿Quieres instalar «%s»?",
        "cancel": "Cancelar", "install": "Instalar",
        "ok_t": "Instalación completa", "ok_m": "Reinicia DaVinci Resolve para usar el efecto.",
        "restart": "Reiniciando…",
        "effects": "Efectos", "search": "Buscar", "inspector": "Inspector", "noclip": "Selecciona un clip",
        "cats": ["Transiciones de video", "Títulos", "Generadores", "Efectos", "Open FX"],
        "a1": "Abre Efectos y busca «CineFrame»",
        "a2": "Arrastra el efecto sobre tu clip",
        "a3": "Ajusta todo desde el Inspector",
        "adone": "Cada parámetro se puede animar y guardar en tu proyecto",
        "s_w": "Ancho de ventana", "s_b": "Nivel de batería (%)", "s_y": "Posición Y",
        "s_t": "Escala general del texto",
        "pages": ["Marco", "Imagen", "Datos", "REC", "Estilo"],
        "file": "CineFrame-HUD-ES.drfx",
    },
    "en": {
        "downloads": "Downloads", "app": "DaVinci Resolve",
        "i1": "Open DaVinci Resolve",
        "i2": "Drag the .drfx file onto the Resolve window",
        "i3": "Confirm with “Install”",
        "i4": "Close and reopen DaVinci Resolve",
        "idone": "Done: you'll find it under Effects › CineFrame HUD",
        "dlg_t": "Install bundle", "dlg_q": "Do you want to install “%s”?",
        "cancel": "Cancel", "install": "Install",
        "ok_t": "Installation complete", "ok_m": "Restart DaVinci Resolve to use the effect.",
        "restart": "Restarting…",
        "effects": "Effects", "search": "Search", "inspector": "Inspector", "noclip": "Select a clip",
        "cats": ["Video Transitions", "Titles", "Generators", "Effects", "Open FX"],
        "a1": "Open Effects and search for “CineFrame”",
        "a2": "Drag the effect onto your clip",
        "a3": "Adjust everything from the Inspector",
        "adone": "Every parameter can be animated and saved with your project",
        "s_w": "Window width", "s_b": "Battery level (%)", "s_y": "Position Y",
        "s_t": "Overall text scale",
        "pages": ["Frame", "Image", "Data", "REC", "Style"],
        "file": "CineFrame-HUD-EN.drfx",
    },
}

W, H = 1280, 720
FPS = 15


def desktop():
    img = Image.new("RGBA", (W, H), BG + (255,))
    g = np.linspace(0, 1, H)[:, None]
    arr = np.zeros((H, W, 4), np.uint8)
    arr[..., 0] = (22 + 14 * g).astype(np.uint8)
    arr[..., 1] = (24 + 12 * g).astype(np.uint8)
    arr[..., 2] = (32 + 18 * g).astype(np.uint8)
    arr[..., 3] = 255
    return Image.fromarray(arr, "RGBA")


def app_body(d, box, dim=0.0):
    """Interior esquemático de un editor: visor, paneles y pistas."""
    x0, y0, x1, y1 = box
    y0 += 44
    c = PANEL2
    rrect(d, (x0 + 12, y0, x0 + 170, y1 - 140), 6, fill=c)
    rrect(d, (x0 + 182, y0, x1 - 182, y1 - 140), 6, fill=(10, 10, 12))
    rrect(d, (x1 - 170, y0, x1 - 12, y1 - 140), 6, fill=c)
    for i in range(3):
        yy = y1 - 126 + i * 36
        rrect(d, (x0 + 12, yy, x1 - 12, yy + 28), 4, fill=c)
        rrect(d, (x0 + 120 + i * 60, yy + 4, x0 + 380 + i * 80, yy + 24), 3, fill=(64, 92, 130) if i == 0 else (60, 64, 74))
    for i in range(6):
        rrect(d, (x0 + 24, y0 + 14 + i * 26, x0 + 158 - (i % 3) * 22, y0 + 28 + i * 26), 3, fill=LINE)


# ---------------------------------------------------------------------------
# Cómo instalar
# ---------------------------------------------------------------------------
def install_gif(lang, path):
    t = T[lang]
    FW = (70, 140, 450, 460)
    AW = (520, 70, 1230, 590)
    icon = (225, 230)
    frames = []

    def base(step, msg, active=False, dialog=None, pressed=False, dim=False):
        img = desktop()
        d = ImageDraw.Draw(img)
        window(d, FW, t["downloads"])
        window(d, AW, t["app"], active)
        app_body(d, AW)
        if dim:
            ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).rectangle((AW[0] + 1, AW[1] + 35, AW[2] - 1, AW[3] - 1), fill=(0, 0, 0, 150))
            img.alpha_composite(ov)
            d = ImageDraw.Draw(img)
        caption(img, step, 4, msg)
        return img, d

    def dialog_box(d, kind, pressed=False):
        cx, cy = (AW[0] + AW[2]) / 2, (AW[1] + AW[3]) / 2 - 10
        bx = (cx - 250, cy - 100, cx + 250, cy + 100)
        rrect(d, (bx[0] + 4, bx[1] + 8, bx[2] + 4, bx[3] + 8), 12, fill=(0, 0, 0))
        rrect(d, bx, 12, fill=(44, 47, 55), outline=(70, 75, 86))
        if kind == "ask":
            text(d, (bx[0] + 28, bx[1] + 28), t["dlg_t"], 20, "SemiBold")
            text(d, (bx[0] + 28, bx[1] + 70), t["dlg_q"] % t["file"], 16, "Regular", MUTED)
            b1 = (bx[2] - 290, bx[3] - 62, bx[2] - 160, bx[3] - 24)
            b2 = (bx[2] - 148, bx[3] - 62, bx[2] - 28, bx[3] - 24)
            rrect(d, b1, 7, fill=PANEL2, outline=LINE)
            text(d, ((b1[0] + b1[2]) / 2, (b1[1] + b1[3]) / 2), t["cancel"], 16, "Medium", TEXT, "mm")
            rrect(d, b2, 7, fill=(190, 50, 56) if pressed else ACCENT)
            text(d, ((b2[0] + b2[2]) / 2, (b2[1] + b2[3]) / 2), t["install"], 16, "SemiBold", WHITE, "mm")
            return ((b2[0] + b2[2]) / 2, (b2[1] + b2[3]) / 2 + 4)
        d.ellipse((bx[0] + 28, bx[1] + 30, bx[0] + 64, bx[1] + 66), fill=OK)
        text(d, (bx[0] + 46, bx[1] + 49), "✓", 20, "Bold", WHITE, "mm")
        text(d, (bx[0] + 80, bx[1] + 34), t["ok_t"], 20, "SemiBold")
        text(d, (bx[0] + 80, bx[1] + 74), t["ok_m"], 16, "Regular", MUTED)
        b = (bx[2] - 120, bx[3] - 62, bx[2] - 28, bx[3] - 24)
        rrect(d, b, 7, fill=ACCENT)
        text(d, ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), "OK", 16, "SemiBold", WHITE, "mm")
        return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2 + 4)

    def put(img, cur, pressed=False):
        cursor(img, cur, pressed)
        frames.append(img)

    rest = (820, 420)
    on_icon = (icon[0] + 30, icon[1] + 40)
    drop = (870, 330)
    for _ in range(20):
        img, d = base(1, t["i1"])
        file_icon(d, *icon, t["file"])
        put(img, rest)
    for i in range(16):
        img, d = base(2, t["i2"])
        file_icon(d, *icon, t["file"])
        put(img, lerp_pt(rest, on_icon, ease(i / 15)))
    for i in range(5):
        img, d = base(2, t["i2"])
        file_icon(d, *icon, t["file"], highlight=True)
        put(img, on_icon, pressed=True)
    for i in range(24):
        k = ease(i / 23)
        cur = lerp_pt(on_icon, drop, k)
        inside = AW[0] < cur[0] < AW[2] and AW[1] < cur[1] < AW[3]
        img, d = base(2, t["i2"], active=inside)
        file_icon(d, *icon, t["file"], highlight=True)
        ghost = Image.new("RGBA", img.size, (0, 0, 0, 0))
        file_icon(ImageDraw.Draw(ghost), cur[0] - 30, cur[1] - 40, None)
        ghost.putalpha(ghost.getchannel("A").point(lambda a: a * 0.75))
        img.alpha_composite(ghost)
        put(img, cur, pressed=True)
    for i in range(6):
        img, d = base(2, t["i2"], active=True)
        file_icon(d, *icon, t["file"])
        put(img, drop)
    btn = None
    for i in range(30):
        img, d = base(3, t["i3"])
        file_icon(d, *icon, t["file"])
        btn = dialog_box(d, "ask", pressed=i >= 26)
        put(img, lerp_pt(drop, btn, ease((i - 6) / 16)), pressed=i >= 26)
    for i in range(32):
        img, d = base(4, t["i4"])
        file_icon(d, *icon, t["file"])
        ok = dialog_box(d, "ok", pressed=i >= 28)
        put(img, lerp_pt(btn, ok, ease((i - 6) / 16)), pressed=i >= 28)
    for i in range(22):
        img, d = base(4, t["i4"], dim=True)
        file_icon(d, *icon, t["file"])
        c = ((AW[0] + AW[2]) / 2, (AW[1] + AW[3]) / 2 - 20)
        spinner(d, c, 20, i / 12)
        text(d, (c[0], c[1] + 46), t["restart"], 16, "Medium", MUTED, "mm")
        put(img, ok)
    for i in range(34):
        img, d = base(0, t["idone"])
        file_icon(d, *icon, t["file"])
        # panel de efectos con la carpeta nueva
        px = (AW[0] + 12, AW[1] + 44, AW[0] + 260, AW[3] - 140)
        rrect(d, px, 6, fill=PANEL2, outline=ACCENT, width=2)
        text(d, (px[0] + 14, px[1] + 14), "›  CineFrame HUD", 15, "SemiBold", TEXT)
        for j, n in enumerate(["CineFrame HUD", "CineFrame HUD Clean", "CineFrame HUD Minimal",
                               "CineFrame HUD Vertical"]):
            if i >= 3 + j * 3:
                yy = px[1] + 48 + j * 30
                rrect(d, (px[0] + 24, yy, px[0] + 44, yy + 20), 4, fill=ACCENT)
                text(d, (px[0] + 34, yy + 10), "fx", 11, "Bold", WHITE, "mm")
                text(d, (px[0] + 54, yy + 10), n, 14, "Regular", TEXT, "lm")
        put(img, (900, 470))
    save_gif(frames, path, FPS)
    return len(frames)


# ---------------------------------------------------------------------------
# Cómo aplicar
# ---------------------------------------------------------------------------
class HudViewer:
    """Renderiza la variante Vertical sobre la foto del producto para el visor."""

    def __init__(self, preset_path, footage_path, vw, vh, ss=2):
        self.m = Macro(preset_path, "CineFrameHUDVertical")
        self.vw, self.vh, self.ss = vw, vh, ss
        self.RW, self.RH = vw * ss, vh * ss
        self.m.set_frame(self.RW, self.RH)
        self.m.set("Ctrl", "TcManual", "18:42:07:00")
        self.foot = load_footage(footage_path, self.RW, self.RH)
        self.raw = Image.fromarray((self.foot[..., :3] * 255).astype(np.uint8)).resize((vw, vh), Image.LANCZOS)
        self.cache = {}

    def frame(self, time, **ctrl):
        key = (time,) + tuple(sorted(ctrl.items()))
        if key not in self.cache:
            for k, v in ctrl.items():
                self.m.set("Ctrl", k, v)
            self.m.set_time(time)
            a = Renderer(self.m, self.RW, self.RH, self.foot).render("MrgOut")
            im = Image.fromarray((np.clip(a[..., :3], 0, 1) * 255 + 0.5).astype(np.uint8))
            self.cache[key] = im.resize((self.vw, self.vh), Image.LANCZOS)
        return self.cache[key]


def apply_gif(lang, path, preset_path, footage_path):
    t = T[lang]
    LP = (16, 56, 316, 520)          # panel de efectos
    VP = (328, 56, 952, 520)         # visor
    IP = (964, 56, 1264, 520)        # inspector
    TL = (16, 532, 1264, 620)        # timeline
    vh = VP[3] - VP[1] - 20
    vw = int(round(vh * 9 / 16)) // 2 * 2
    vx = (VP[0] + VP[2]) // 2 - vw // 2
    vy = VP[1] + 10
    hv = HudViewer(preset_path, footage_path, vw, vh)
    clip = (140, 556, 900, 606)
    thumb = hv.raw.resize((int(36 * 9 / 16 * 1.6), 36))
    frames = []
    query = "CineFrame"
    items = ["CineFrame HUD", "CineFrame HUD Clean", "CineFrame HUD Minimal", "CineFrame HUD Vertical"]
    sl = {"w": (IP[0] + 18, IP[1] + 120, IP[2] - 18, 0), "y": (IP[0] + 18, IP[1] + 190, IP[2] - 18, 0),
          "b": (IP[0] + 18, IP[1] + 260, IP[2] - 18, 0), "t": (IP[0] + 18, IP[1] + 330, IP[2] - 18, 0)}

    def base(step, msg, typed="", results=False, sel=None, applied=False, clip_hot=False, vals=None,
             active=None, time=0, total=3):
        img = Image.new("RGBA", (W, H), BG + (255,))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 44), fill=(24, 26, 31))
        text(d, (W / 2, 22), "DaVinci Resolve", 15, "Medium", MUTED, "mm")
        # Efectos
        rrect(d, LP, 8, fill=PANEL)
        text(d, (LP[0] + 16, LP[1] + 16), t["effects"], 16, "SemiBold")
        sb = (LP[0] + 14, LP[1] + 48, LP[2] - 14, LP[1] + 82)
        rrect(d, sb, 6, fill=(20, 21, 25), outline=ACCENT if typed else LINE)
        d.ellipse((sb[0] + 12, sb[1] + 10, sb[0] + 24, sb[1] + 22), outline=MUTED, width=2)
        d.line((sb[0] + 22, sb[1] + 21, sb[0] + 27, sb[1] + 26), fill=MUTED, width=2)
        text(d, (sb[0] + 36, (sb[1] + sb[3]) / 2), typed or t["search"], 15, "Regular",
             TEXT if typed else MUTED, "lm")
        rows = []
        if results:
            for i, n in enumerate(items):
                yy = LP[1] + 100 + i * 40
                box = (LP[0] + 10, yy, LP[2] - 10, yy + 34)
                if sel == i:
                    rrect(d, box, 6, fill=(60, 44, 48))
                rrect(d, (box[0] + 8, yy + 7, box[0] + 28, yy + 27), 4, fill=ACCENT)
                text(d, (box[0] + 18, yy + 17), "fx", 11, "Bold", WHITE, "mm")
                text(d, (box[0] + 38, yy + 17), n, 14, "Regular", TEXT, "lm")
                rows.append(box)
        else:
            for i, n in enumerate(t["cats"]):
                yy = LP[1] + 100 + i * 40
                text(d, (LP[0] + 22, yy + 17), "›   " + n, 14, "Regular", MUTED, "lm")
        # Visor
        rrect(d, VP, 8, fill=(8, 8, 10))
        img.paste(hv.frame(time, **(vals or {})) if applied else hv.raw, (vx, vy))
        # Inspector
        rrect(d, IP, 8, fill=PANEL)
        text(d, (IP[0] + 16, IP[1] + 16), t["inspector"], 16, "SemiBold")
        if applied:
            x = IP[0] + 16
            for i, p in enumerate(t["pages"]):
                w = d.textlength(p, font=font(12, "Medium")) + 16
                rrect(d, (x, IP[1] + 52, x + w, IP[1] + 76), 5, fill=ACCENT if i == 0 else PANEL2)
                text(d, (x + w / 2, IP[1] + 64), p, 12, "Medium", WHITE if i == 0 else MUTED, "mm")
                x += w + 6
            v = vals or {}
            slider(d, sl["w"], t["s_w"], v.get("WinW", 0.9), 0.05, 1.0, active=active == "w")
            slider(d, sl["y"], t["s_y"], v.get("WinY", 0.5), 0.0, 1.0, active=active == "y")
            slider(d, sl["b"], t["s_b"], v.get("BattLevel", 23), 0, 100, "%d", active=active == "b")
            slider(d, sl["t"], t["s_t"], v.get("TextScale", 1.25), 0.2, 3.0, active=active == "t")
        else:
            text(d, ((IP[0] + IP[2]) / 2, (IP[1] + IP[3]) / 2), t["noclip"], 15, "Regular", MUTED, "mm")
        # Timeline
        rrect(d, TL, 8, fill=PANEL)
        text(d, (TL[0] + 20, (clip[1] + clip[3]) / 2), "V1", 14, "SemiBold", MUTED, "lm")
        rrect(d, clip, 5, fill=(52, 84, 122), outline=ACCENT if clip_hot else (80, 116, 160), width=2)
        x = clip[0] + 4
        while x + thumb.size[0] < clip[2] - 4:
            img.paste(thumb, (x, clip[1] + 7))
            x += thumb.size[0] + 2
        if applied:
            rrect(d, (clip[2] - 40, clip[1] + 6, clip[2] - 8, clip[1] + 24), 4, fill=ACCENT)
            text(d, (clip[2] - 24, clip[1] + 15), "fx", 11, "Bold", WHITE, "mm")
        ph = clip[0] + 60 + time * 1.2
        d.line((ph, TL[1] + 6, ph, TL[3] - 6), fill=ACCENT, width=2)
        caption(img, step, total, msg)
        return img, d, rows, sb

    def put(img, cur, pressed=False):
        cursor(img, cur, pressed)
        frames.append(img)

    start = (640, 300)
    img, d, rows, sb = base(1, t["a1"])
    sbc = (sb[0] + 120, (sb[1] + sb[3]) / 2)
    for i in range(14):
        img, *_ = base(1, t["a1"])
        put(img, lerp_pt(start, sbc, ease(i / 13)))
    for i in range(len(query) * 2 + 8):
        n = min(len(query), i // 2)
        img, *_ = base(1, t["a1"], query[:n], results=n == len(query))
        put(img, sbc)
    img, d, rows, sb = base(2, t["a2"], query, results=True)
    target = 3
    grab = (rows[target][0] + 60, (rows[target][1] + rows[target][3]) / 2)
    drop = ((clip[0] + clip[2]) / 2, (clip[1] + clip[3]) / 2)
    for i in range(14):
        img, *_ = base(2, t["a2"], query, results=True, sel=target if i > 10 else None)
        put(img, lerp_pt(sbc, grab, ease(i / 12)), pressed=i > 10)
    for i in range(22):
        cur = lerp_pt(grab, drop, ease(i / 21))
        hot = clip[0] < cur[0] < clip[2] and clip[1] - 20 < cur[1] < clip[3] + 10
        img, d, *_ = base(2, t["a2"], query, results=True, sel=target, clip_hot=hot)
        rrect(d, (cur[0] + 14, cur[1] + 18, cur[0] + 214, cur[1] + 48), 6, fill=(60, 44, 48), outline=ACCENT)
        text(d, (cur[0] + 26, cur[1] + 33), "fx  " + items[target], 13, "Medium", TEXT, "lm")
        put(img, cur, pressed=True)
    tm = 0
    vals = {"WinW": 0.9, "WinY": 0.5, "BattLevel": 23, "TextScale": 1.25}
    for i in range(16):
        img, *_ = base(2, t["a2"], query, results=True, sel=target, applied=True, vals=vals, time=tm)
        put(img, drop)
        tm += 2
    kb = (knob_x(sl["b"], vals["BattLevel"], 0, 100), sl["b"][1] + 30)
    for i in range(14):
        img, *_ = base(3, t["a3"], query, results=True, applied=True, vals=vals, time=tm)
        put(img, lerp_pt(drop, kb, ease(i / 13)))
        tm += 2
    for i in range(24):
        lv = int(round(lerp(23, 85, ease(i / 23))))
        v = dict(vals, BattLevel=lv)
        img, *_ = base(3, t["a3"], query, results=True, applied=True, vals=v, active="b", time=tm)
        put(img, (knob_x(sl["b"], lv, 0, 100), kb[1]), pressed=True)
        tm += 2
    vals["BattLevel"] = 85
    kw = (knob_x(sl["w"], vals["WinW"], 0.05, 1.0), sl["w"][1] + 30)
    for i in range(12):
        img, *_ = base(3, t["a3"], query, results=True, applied=True, vals=vals, time=tm)
        put(img, lerp_pt((knob_x(sl["b"], 85, 0, 100), kb[1]), kw, ease(i / 11)))
        tm += 2
    for i in range(24):
        ww = round(lerp(0.9, 0.62, ease(i / 23)), 2)
        v = dict(vals, WinW=ww)
        img, *_ = base(3, t["a3"], query, results=True, applied=True, vals=v, active="w", time=tm)
        put(img, (knob_x(sl["w"], ww, 0.05, 1.0), kw[1]), pressed=True)
        tm += 2
    vals["WinW"] = 0.62
    for i in range(30):
        img, *_ = base(0, t["adone"], query, results=True, applied=True, vals=vals, time=tm)
        put(img, (knob_x(sl["w"], 0.62, 0.05, 1.0) + 30, kw[1] + 60))
        tm += 2
    save_gif(frames, path, FPS)
    return len(frames)


# ---------------------------------------------------------------------------
# Demo vertical 9:16 sobre la foto
# ---------------------------------------------------------------------------
def demo_gif(path, preset_path, footage_path, lang="es", size=(540, 960), fps=12.5):
    m = Macro(preset_path, "CineFrameHUDVertical")
    w, h = size
    m.set_frame(w, h)
    m.set("Ctrl", "TcManual", "18:42:07:00")
    foot = load_footage(footage_path, w, h)
    frames = []
    n = 90
    for i in range(n):
        m.set_time(i * 2)  # 25 fps de timeline, 12.5 fps de GIF
        k = i / (n - 1)
        if k < 0.33:
            batt = 62
        else:
            batt = int(round(lerp(62, 8, ease((k - 0.33) / 0.4))))
        m.set("Ctrl", "BattLevel", batt)
        m.set("Ctrl", "Zoom", lerp(1.0, 1.18, ease(k)))
        a = Renderer(m, w, h, foot).render("MrgOut")
        frames.append(Image.fromarray((np.clip(a[..., :3], 0, 1) * 255 + 0.5).astype(np.uint8)))
    save_gif(frames, path, fps, sample_every=10, key_colors=False, dither=7.0,
             extra_colors=[(235, 41, 36), (180, 35, 32), (120, 30, 30), (255, 255, 255), (210, 210, 210),
                           (150, 150, 150), (60, 190, 90)])
    return len(frames)
