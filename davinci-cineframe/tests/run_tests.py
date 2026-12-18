#!/usr/bin/env python3
"""
Pruebas automáticas de la macro CineFrame HUD (entorno controlado, sin Resolve).

    python3 tests/run_tests.py            # pruebas
    python3 tests/run_tests.py --previews # además genera previews/*.png
"""
from __future__ import annotations

import itertools
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import build_macro  # noqa: E402
from fusion_sim import Macro, Renderer, synthetic_footage, to_png  # noqa: E402

SETTING = os.path.join(ROOT, "CineFrame HUD.setting")

# IDs de inputs nativos que la macro usa, por tipo de nodo de Fusion
KNOWN_INPUTS = {
    "Background": {"UseFrameFormatSettings", "Width", "Height", "TopLeftRed", "TopLeftGreen",
                   "TopLeftBlue", "TopLeftAlpha"},
    "Merge": {"Background", "Foreground", "EffectMask", "Center", "Size", "Angle", "Blend",
              "ApplyMode", "Operator", "PerformDepthMerge", "ApplyMaskInverted"},
    "Scale": {"Input", "XSize", "YSize", "LockXY"},
    "Transform": {"Input", "Center", "Pivot", "Size", "Aspect", "Angle", "FlipHoriz", "FlipVert"},
    "Blur": {"Input", "XBlurSize"},
    "TextPlus": {"UseFrameFormatSettings", "StyledText", "Font", "Style", "Size", "Center",
                 "HorizontalLeftCenterRight", "VerticalTopCenterBottom", "Red1", "Green1", "Blue1", "Alpha1"},
    "PipeRouter": {"Input"},
    "EllipseMask": {"Center", "Width", "Height"},
}
IMAGE_INPUTS = {"Background", "Foreground", "EffectMask", "Input"}
TEXT_INPUTS = {"StyledText", "Font", "Style"}
POINT_INPUTS = {"Center", "Pivot"}

FORMATS = [(1920, 1080), (3840, 2160), (1080, 1920), (1080, 1080), (1080, 1350), (2048, 858), (1440, 1080)]

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    if not cond:
        print("  FALLA:", name, detail)
    return cond


# ----------------------------------------------------------------------------
def test_build_and_parse():
    build_macro.main()
    m = Macro(SETTING)
    check("parse: el .setting carga en LuaJIT", m is not None)
    allowed = {"MacroOperator", "InstanceInput", "InstanceOutput", "GroupInfo", "OperatorInfo", "Input"} | set(KNOWN_INPUTS)
    check("parse: solo constructores conocidos", m.ctors <= allowed, str(m.ctors - allowed))
    check("estructura: nombres de nodos únicos (sin sobrescritura)", len(m.tools) == len(build_macro.TOOLS),
          "%d vs %d" % (len(m.tools), len(build_macro.TOOLS)))
    check("estructura: no hay Fuses ni scripts por píxel", all(t["kind"] in KNOWN_INPUTS for t in m.tools.values()))
    return m


def test_structure(m: Macro):
    tools = m.tools
    bad = []
    for name, t in tools.items():
        for key, inp in t["inputs"].items():
            if isinstance(inp, dict) and "SourceOp" in inp:
                if inp["SourceOp"] not in tools:
                    bad.append("%s.%s -> %s" % (name, key, inp["SourceOp"]))
                if key not in IMAGE_INPUTS:
                    bad.append("%s.%s no es entrada de imagen" % (name, key))
            if key not in KNOWN_INPUTS[t["kind"]] and key not in t["uc"]:
                bad.append("%s.%s desconocido para %s" % (name, key, t["kind"]))
    check("estructura: conexiones e IDs de inputs válidos", not bad, "; ".join(bad[:5]))

    ii = m.instance_inputs
    check("estructura: MainInput1 publicado", "MainInput1" in ii and ii["MainInput1"]["SourceOp"] == "InRouter")
    check("estructura: MainOutput1 publicado", m.outputs.get("MainOutput1", {}).get("SourceOp") == "MrgOut")
    bad = []
    for k, d in ii.items():
        t = tools.get(d["SourceOp"])
        if t is None or (d["Source"] not in t["uc"] and d["Source"] not in KNOWN_INPUTS[t["kind"]]):
            bad.append("%s -> %s.%s" % (k, d["SourceOp"], d["Source"]))
    check("estructura: todos los controles publicados apuntan a inputs reales", not bad, "; ".join(bad[:5]))

    # grupos de color completos (R,G,B[,A] con el mismo ControlGroup)
    groups = {}
    for d in ii.values():
        if "ControlGroup" in d:
            groups.setdefault(d["ControlGroup"], []).append(d["Source"])
    ok = all(len(v) in (2, 3, 4) for v in groups.values())
    check("estructura: grupos de color/fuente completos", ok, str(groups))

    # cada combo con opciones
    combos = [(n, k, uc) for n, t in tools.items() for k, uc in t["uc"].items()
              if uc.get("INPID_InputControl") == "ComboControl"]
    check("UI: %d menús desplegables con opciones" % len(combos),
          combos and all(any(isinstance(x, dict) and "CCS_AddString" in x for x in uc.values()) for _, _, uc in combos))

    # grafo acíclico de imágenes
    seen, onstack, cyc = set(), set(), []

    def dfs(n):
        if n in onstack:
            cyc.append(n)
            return
        if n in seen:
            return
        onstack.add(n)
        for key, inp in tools[n]["inputs"].items():
            if isinstance(inp, dict) and "SourceOp" in inp:
                dfs(inp["SourceOp"])
        onstack.discard(n)
        seen.add(n)

    dfs("MrgOut")
    check("estructura: grafo de imágenes sin ciclos", not cyc, str(cyc))
    unused = set(tools) - seen
    check("estructura: no hay nodos huérfanos", not unused, str(unused))


def expr_inputs(m):
    for name, t in m.tools.items():
        for key, inp in t["inputs"].items():
            if isinstance(inp, dict) and "Expression" in inp:
                yield name, key


def test_expressions_matrix(m: Macro):
    exprs = list(expr_inputs(m))
    check("expresiones: hay %d expresiones" % len(exprs), len(exprs) > 50)
    scenarios = []
    for (w, h), comp_ok, fmt in itertools.product(FORMATS, [True, False], [0, 1, 2, 6]):
        scenarios.append(dict(frame=(w, h, comp_ok), ctrl={"Format": fmt}))
    for shape in range(10):
        scenarios.append(dict(frame=(1080, 1920, True), ctrl={"WinShape": shape, "WinW": 0.95}))
        scenarios.append(dict(frame=(1920, 1080, True), ctrl={"WinShape": shape, "WinW": 1.0}))
    for fit, rec, tcm, bcm, ts in itertools.product(range(3), range(3), range(3), range(4), [0.3, 1, 2.5]):
        scenarios.append(dict(frame=(1920, 1080, True),
                              ctrl={"FitMode": fit, "RecMode": rec, "TcMode": tcm, "BattColorMode": bcm,
                                    "TextScale": ts, "BattLevel": (0, 7, 50, 100)[bcm]}))
    # textos raros: vacío, unicode, muy largo
    for lbl in ["", "ÑANDÚ", "ÓPTICA 35–70", "X" * 40]:
        scenarios.append(dict(frame=(1920, 1080, True), ctrl={}, texts={"TxtShutL": lbl, "TxtLensV": lbl}))
    # límites de sliders
    scenarios.append(dict(frame=(1920, 1080, True), ctrl={"WinW": 0.01, "WinH": 0.01, "TintT": 0.06, "LineT": 0.01}))
    scenarios.append(dict(frame=(1920, 1080, True), ctrl={"WinW": 1.5, "WinH": 1.5, "Zoom": 0.01, "Stretch": 0.05}))
    scenarios.append(dict(frame=(1920, 1080, True), ctrl={"TcFps": 8, "TcOffset": 10 ** 6}, time=10 ** 5))

    errors, type_errors, nonfinite = [], [], []
    modes = [("table", False), ("cdata", False), ("opaque", False), ("table", True)]
    for textmode, textstrings in modes:
        m.E.textstrings = textstrings
        m.E.textmode = textmode
        for sc in scenarios:
            m.clear()
            w, h, comp_ok = sc["frame"]
            m.set_frame(w, h, comp_ok)
            m.set_time(sc.get("time", 37))
            for k, v in sc["ctrl"].items():
                m.set("Ctrl", k, v)
            for tool, s in sc.get("texts", {}).items():
                m.set(tool, "StyledText", s)
            for name, key in exprs:
                try:
                    kind = m.kind(name, key)
                except Exception as e:  # noqa: BLE001
                    errors.append("%s.%s: %s" % (name, key, str(e)[:160]))
                    continue
                want = "text" if key in TEXT_INPUTS else "point" if key in POINT_INPUTS else "number"
                if kind != want and not (want == "text" and kind == "string" and key != "StyledText"):
                    type_errors.append("%s.%s -> %s (esperado %s)" % (name, key, kind, want))
                    continue
                v = m.get(name, key)
                vals = v if isinstance(v, tuple) else (v,) if isinstance(v, float) else ()
                if any(not math.isfinite(x) for x in vals):
                    nonfinite.append("%s.%s" % (name, key))
    m.E.textstrings = False
    m.E.textmode = "table"
    n = len(scenarios) * len(modes) * len(exprs)
    check("expresiones: %d evaluaciones sin errores" % n, not errors, "; ".join(sorted(set(errors))[:4]))
    check("expresiones: tipos correctos (Point/Text/número)", not type_errors, "; ".join(sorted(set(type_errors))[:4]))
    check("expresiones: valores finitos", not nonfinite, "; ".join(sorted(set(nonfinite))[:4]))


def test_aspect(m: Macro):
    m.clear()
    m.set_frame(1080, 1920, True)
    check("formato: auto-detección 9:16", abs(m.get("Calc", "FA") - 16 / 9) < 1e-9)
    m.set_frame(1080, 1920, False)
    check("formato: sin acceso a comp cae a 16:9", abs(m.get("Calc", "FA") - 9 / 16) < 1e-9)
    m.set("Ctrl", "Format", 2)
    check("formato: selección manual 9:16", abs(m.get("Calc", "FA") - 16 / 9) < 1e-9)
    # proporción de ventana exacta en píxeles
    bad = []
    for (w, h) in FORMATS:
        for shape, r in [(1, 2.39), (4, 16 / 9), (7, 1.0), (9, 9 / 16)]:
            m.clear()
            m.set_frame(w, h, True)
            m.set("Ctrl", "WinShape", shape)
            m.set("Ctrl", "WinW", 0.9)
            ww, wh = m.get("Calc", "WW") * w, m.get("Calc", "WH") * h
            if abs(ww / wh - r) > 1e-6 or ww > w * 0.9 + 1e-6 or wh > h * 1.5 + 1e-6:
                bad.append("%dx%d %.3f -> %.4f" % (w, h, r, ww / wh))
    check("ventana: presets de proporción exactos en todos los formatos", not bad, "; ".join(bad[:4]))


def merge_for(m, fg):
    return next(n for n, t in m.tools.items() if t["kind"] == "Merge"
                and t["inputs"].get("Foreground", {}).get("SourceOp") == fg)


def test_timecode_blink_battery(m: Macro):
    m.clear()
    m.set_frame(1920, 1080, True)
    m.set_time(59)
    check("timecode: frame 59 @25 -> 00:00:02:09", m.get("TxtTc", "StyledText") == "00:00:02:09",
          m.get("TxtTc", "StyledText"))
    m.set("Ctrl", "TcFps", 1)
    m.set_time(86400)
    check("timecode: 86400 frames @24 -> 01:00:00:00", m.get("TxtTc", "StyledText") == "01:00:00:00")
    m.set("Ctrl", "TcOffset", 24 * 3600)
    m.set_time(0)
    check("timecode: ajuste fino en frames", m.get("TxtTc", "StyledText") == "01:00:00:00")
    m.clear()
    m.set_frame(1920, 1080, True)
    m.set("Ctrl", "TcManual", "12:34:56:20")
    seq = []
    for t in (0, 4, 5, 30):
        m.set_time(t)
        seq.append(m.get("TxtTc", "StyledText"))
    check("timecode: corre desde el timecode escrito (12:34:56:20 @25)",
          seq == ["12:34:56:20", "12:34:56:24", "12:34:57:00", "12:34:58:00"], str(seq))
    m.set("Ctrl", "TcManual", "23:59:59:24")
    m.set_time(1)
    check("timecode: da la vuelta a las 24 h", m.get("TxtTc", "StyledText") == "00:00:00:00")
    for raw, want in [("1:02:03:04", "01:02:03:04"), ("02:03:04", "00:02:03:04"), ("10;20;30;05", "10:20:30:05"), ("", "00:00:00:00")]:
        m.set("Ctrl", "TcManual", raw)
        m.set_time(0)
        check("timecode: entiende \"%s\"" % raw, m.get("TxtTc", "StyledText") == want, m.get("TxtTc", "StyledText"))
    m.set("Ctrl", "TcManual", "12:34:56:20")
    m.set("Ctrl", "TcMode", 1)
    m.set_time(30)
    check("timecode: modo desde 00:00:00:00", m.get("TxtTc", "StyledText") == "00:00:01:05")
    m.set("Ctrl", "TcMode", 2)
    check("timecode: modo fijo no corre", m.get("TxtTc", "StyledText") == "12:34:56:20")
    m.E.textmode = "cdata"
    m.set("Ctrl", "TcMode", 0)
    m.set_time(5)
    check("timecode: lectura con objetos nativos (cdata)", m.get("TxtTc", "StyledText") == "12:34:57:00")
    m.E.textmode = "table"

    m.clear()
    m.set_frame(1920, 1080, True)
    seq = []
    for f in range(0, 50):
        m.set_time(f)
        seq.append(int(m.get(merge_for(m, "RecDot"), "Blend")))
    check("REC: parpadeo 1 Hz @25 fps (on 13 frames / off 12)", seq[:25].count(1) in (12, 13) and seq[0] == 1
          and seq[13] == 0 and seq[25] == 1, str(seq))
    m.set("Ctrl", "RecMode", 1)
    check("REC: punto fijo", m.get(merge_for(m, "RecDot"), "Blend") == 1)
    m.set("Ctrl", "RecMode", 2)
    check("REC: sin punto", m.get(merge_for(m, "RecDot"), "Blend") == 0)

    m.clear()
    m.set_frame(1920, 1080, True)
    full = (m.get("BaseBot", "BW") - 2 * m.get("BaseBot", "BT") - 2 * m.get("BaseBot", "GI"))
    m.set("Ctrl", "BattLevel", 50)
    check("batería: relleno proporcional al nivel", abs(m.get("BaseBot", "FW") - full / 2) < 1e-9)
    check("batería: color normal sobre el umbral", m.get("SolidBattFill", "TopLeftRed") > 0.9
          and m.get("SolidBattFill", "TopLeftGreen") > 0.9)
    m.set("Ctrl", "BattLevel", 15)
    check("batería: roja bajo el umbral (modo automático)", m.get("SolidBattFill", "TopLeftGreen") < 0.3)
    m.set("Ctrl", "BattColorMode", 2)
    check("batería: modo verde", m.get("SolidBattFill", "TopLeftGreen") > 0.8 and m.get("SolidBattFill", "TopLeftRed") < 0.4)


def text_boxes(r: Renderer):
    """Cajas en píxeles (x0,y0,x1,y1, y hacia abajo) de cada Text+ visible, con métricas reales de la fuente."""
    m = r.m
    boxes = {}
    for name, t in m.tools.items():
        if t["kind"] != "TextPlus" or name.startswith("Base"):
            continue
        txt = m.get(name, "StyledText")
        if not txt:
            continue
        size = m.get(name, "Size")
        font = r.font(m.get(name, "Font"), m.get(name, "Style"), size * r.W * r.K_REAL)
        cx, cy = m.get(name, "Center")
        ha = int(m.get(name, "HorizontalLeftCenterRight"))
        anchor = {-1: "l", 0: "m", 1: "r"}[ha] + "s"
        boxes[name] = font.getbbox(txt, anchor=anchor)
        x0, y0, x1, y1 = boxes[name]
        px, py = cx * r.W, (1 - cy) * r.H
        boxes[name] = (x0 + px, y0 + py, x1 + px, y1 + py)
    # punto REC e ícono de batería (rectángulos generados con Scale)
    W, H, FA = r.W, r.H, m.get("Calc", "FA")
    d, cy = m.get("BaseBot", "DotS"), m.get("BaseBot", "MidY")
    if m.get("BaseBot", "DotOn") > 0:
        x0 = m.get("BaseBot", "RecL") * W
        boxes["RecDot"] = (x0, (1 - cy) * H - d * W / 2, x0 + d * W, (1 - cy) * H + d * W / 2)
    if m.get("Ctrl", "ShowBatt") > 0:
        bxl, bh = m.get("BaseBot", "BXL"), m.get("BaseBot", "BH")
        bxr = bxl + m.get("BaseBot", "BW") + m.get("BaseBot", "CW")
        boxes["Battery"] = (bxl * W, (1 - cy) * H - bh * W / 2, bxr * W, (1 - cy) * H + bh * W / 2)
    return boxes


def overlap(a, b, pad=0.0):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def test_layout(m: Macro, mode="table"):
    """mode: cómo entrega Fusion los textos (ver fusion_sim). En "opaque" la medición de ancho
    falla a propósito: solo se exige que nada se encime."""
    m.E.textmode = mode
    strict = mode != "opaque"
    bad = []
    for (w, h) in FORMATS:
        for ts, shape in [(1.0, 0), (0.6, 1), (1.6, 0), (1.0, 4)]:
            m.clear()
            m.set_frame(w, h, True)
            m.set("Ctrl", "TextScale", ts)
            m.set("Ctrl", "WinShape", shape)
            if h > w:
                m.set("Ctrl", "WinY", 0.5)
            r = Renderer(m, w, h, None)
            b = text_boxes(r)
            wl, wr = m.get("Calc", "WL") * w, m.get("Calc", "WR") * w
            wt, wb = (1 - m.get("Calc", "WT")) * h, (1 - m.get("Calc", "WB")) * h
            gap_px = m.get("Calc", "GAP") * w
            for p in ["Lens", "Shut", "Iso", "Wb", "Iris", "Fps"]:
                L, V = b["Txt%sL" % p], b["Txt%sV" % p]
                real_gap = V[0] - L[2]
                if real_gap < gap_px * 0.4:  # bbox de tinta < avance: tolerancia
                    bad.append("%dx%d ts%.1f %s gap %.1fpx" % (w, h, ts, p, real_gap))
            for a, c in [("RecDot", "TxtRec"), ("TxtRec", "TxtTc")]:
                if b[c][0] - b[a][2] < gap_px * 0.4:
                    bad.append("%dx%d ts%.1f %s/%s encimados" % (w, h, ts, a, c))
            if not strict:
                continue
            items = list(b.items())
            for (n1, b1), (n2, b2) in itertools.combinations(items, 2):
                if overlap(b1, b2, 1):
                    bad.append("%dx%d ts%.1f solapan %s/%s" % (w, h, ts, n1, n2))
            if b["Battery"][2] > wr + 1:
                bad.append("%dx%d batería se sale del marco" % (w, h))
            for n in ["TxtLensL", "TxtShutV", "TxtIsoV"]:
                if b[n][3] > wt - 1:
                    bad.append("%dx%d %s toca la ventana" % (w, h, n))
            for n in ["TxtWbV", "TxtIrisV", "TxtFpsV"]:
                if b[n][1] < wb + 1:
                    bad.append("%dx%d %s toca la ventana" % (w, h, n))
            # alineación con los bordes de la ventana
            if abs(b["TxtLensL"][0] - wl) > 0.02 * w or abs(b["TxtIsoV"][2] - wr) > 0.01 * w:
                bad.append("%dx%d alineación lateral" % (w, h))
            # centrado de los grupos del centro
            cx = (wl + wr) / 2
            mid = (b["TxtShutL"][0] + b["TxtShutV"][2]) / 2
            if abs(mid - cx) > 0.01 * w:
                bad.append("%dx%d centro SHUTTER desviado %.1fpx" % (w, h, mid - cx))
            # líneas base iguales en cada par
            if abs(b["TxtLensL"][3] - b["TxtLensV"][3]) > 1.5:
                bad.append("%dx%d línea base LENS" % (w, h))
    m.E.textmode = "table"
    label = {"table": "", "cdata": " (textos como objetos nativos cdata)",
             "opaque": " (peor caso: textos ilegibles, sin encimarse)"}[mode]
    check("layout%s: sin solapes, alineado y centrado en %d formatos x 4 estilos" % (label, len(FORMATS)),
          not bad, "; ".join(bad[:6]))


def window_pixels(img, color):
    return np.all(np.abs(img[..., :3] - np.array(color)) < 0.02, axis=2)


def test_render(m: Macro):
    # ventana: la línea y la imagen caen donde dicen los cálculos; modos de ajuste
    bad = []
    for (w, h) in [(1920, 1080), (1080, 1920), (1080, 1080)]:
        foot = np.zeros((h, w, 4), np.float32)
        foot[...] = (0.0, 1.0, 0.0, 1.0)  # verde puro
        for fit in range(3):
            m.clear()
            m.set_frame(w, h, True)
            m.set("Ctrl", "FitMode", fit)
            m.set("Ctrl", "ShowTint", 0)
            m.set("Ctrl", "ShowLine", 0)
            img = Renderer(m, w, h, foot).render("MrgImg")
            green = window_pixels(img, (0, 1, 0))
            ys, xs = np.nonzero(green)
            ex0 = m.get("Calc", "WL") * w
            ex1 = m.get("Calc", "WR") * w
            ey0 = (1 - m.get("Calc", "WT")) * h
            ey1 = (1 - m.get("Calc", "WB")) * h
            area = (ex1 - ex0) * (ey1 - ey0)
            if fit == 0:
                if abs(xs.min() - ex0) > 2 or abs(xs.max() + 1 - ex1) > 2 or abs(ys.min() - ey0) > 2 or abs(ys.max() + 1 - ey1) > 2:
                    bad.append("%dx%d rellenar: bordes" % (w, h))
                if green.sum() < area * 0.98:
                    bad.append("%dx%d rellenar: no cubre (%.3f)" % (w, h, green.sum() / area))
            elif fit == 1:
                if green.sum() > area * 1.01:
                    bad.append("%dx%d ajustar: se sale" % (w, h))
                if not (xs.min() >= ex0 - 2 and xs.max() <= ex1 + 2 and ys.min() >= ey0 - 2 and ys.max() <= ey1 + 2):
                    bad.append("%dx%d ajustar: fuera de ventana" % (w, h))
            outside = green.copy()
            outside[int(ey0) + 2:int(ey1) - 2, int(ex0) + 2:int(ex1) - 2] = False
            if outside[:max(0, int(ey0) - 2)].any() or outside[int(ey1) + 2:].any():
                bad.append("%dx%d modo %d: la imagen se sale de la ventana" % (w, h, fit))
    check("render: recorte de imagen y modos Rellenar/Ajustar/Original", not bad, "; ".join(bad[:5]))

    # grosor de línea uniforme (mismos píxeles arriba que a los lados)
    bad = []
    for (w, h) in [(1920, 1080), (1080, 1920), (3840, 2160)]:
        m.clear()
        m.set_frame(w, h, True)
        m.set("Ctrl", "ShowTint", 0)
        m.set("Ctrl", "LineT", 0.003)
        foot = np.zeros((h, w, 4), np.float32)
        foot[..., 3] = 1
        img = Renderer(m, w, h, foot).render("MrgLine")
        white = window_pixels(img, (1, 1, 1))
        col = white[:, w // 2]
        row = white[h // 2, :]
        top_t = int(col[: h // 2].sum())
        left_t = int(row[: w // 2].sum())
        if abs(top_t - left_t) > 1 or top_t == 0:
            bad.append("%dx%d arriba %dpx vs lado %dpx" % (w, h, top_t, left_t))
    check("render: grosor de línea uniforme en horizontal y vertical", not bad, "; ".join(bad))

    # borde tintado: está dentro de la ventana, con opacidad correcta
    m.clear()
    m.set_frame(1920, 1080, True)
    m.set("Ctrl", "ShowLine", 0)
    m.set("Ctrl", "TintOpacity", 0.5)
    foot = np.zeros((1080, 1920, 4), np.float32)
    foot[...] = (0, 0, 1, 1)
    img = Renderer(m, 1920, 1080, foot).render("MrgTint")
    x = int(m.get("Calc", "WL") * 1920 + 0.5 * m.get("Calc", "TT") * 1920)
    px = img[540, x, :3]
    exp = 0.5 * np.array([0.55, 0.07, 0.07]) + 0.5 * np.array([0, 0, 1])
    check("render: borde tintado mezclado al 50% sobre la imagen", np.allclose(px, exp, atol=0.02), str(px))
    inner = img[540, 960, :3]
    check("render: centro de la ventana sin tinte", np.allclose(inner, (0, 0, 1), atol=0.01))


def test_performance_profile(m: Macro):
    kinds = {}
    for t in m.tools.values():
        kinds[t["kind"]] = kinds.get(t["kind"], 0) + 1
    print("  nodos por tipo:", kinds)
    # cuántos Merge trabajan a cuadro completo: los de la cadena principal
    main_chain = ["MrgBg", "WinMask", "InMask", "MrgImg", "MrgTint", "MrgLine", "MrgTop", "MrgOut"]
    check("rendimiento: solo %d composiciones a cuadro completo" % len(main_chain),
          all(n in m.tools for n in main_chain))
    check("rendimiento: sin nodos de script (Fuse/CustomTool/expresiones por píxel)",
          not any(t["kind"] in ("Fuse", "Custom", "CustomTool") for t in m.tools.values()))
    # coste de evaluar todas las expresiones de un cuadro (en LuaJIT)
    exprs = list(expr_inputs(m))
    m.clear()
    m.set_frame(3840, 2160, True)
    t0 = time.perf_counter()
    for f in range(100):
        m.set_time(f)
        for name, key in exprs:
            m.kind(name, key)
    dt = (time.perf_counter() - t0) / 100 * 1000
    check("rendimiento: expresiones de un cuadro en %.2f ms (LuaJIT)" % dt, dt < 20)


def make_previews(m: Macro):
    out = os.path.join(ROOT, "previews")
    os.makedirs(out, exist_ok=True)
    cases = [
        ("01_horizontal_16x9.png", (1920, 1080), {"ShowTint": 0, "BattLevel": 62}, 59),
        ("02_horizontal_tinte_rojo.png", (1920, 1080), {"BattLevel": 23}, 59),
        ("03_vertical_9x16_scope.png", (1080, 1920), {"WinShape": 1, "WinW": 0.9, "WinY": 0.5, "BgMode": 1,
                                                       "TextScale": 1.25, "BattLevel": 12}, 59),
        ("04_cuadrado_minimal.png", (1080, 1080), {"ShowTint": 0, "ShowBatt": 0, "ShowEv": 0, "RecMode": 1,
                                                   "WinW": 0.86, "WinH": 0.72, "TextScale": 1.3}, 30),
    ]
    for fname, (w, h), ctrl, t in cases:
        m.clear()
        m.set_frame(w, h, True)
        m.set_time(t)
        for k, v in ctrl.items():
            m.set("Ctrl", k, v)
        img = Renderer(m, w, h, synthetic_footage(w, h)).render("MrgOut")
        to_png(img, os.path.join(out, fname))
        print("  preview:", fname)


def test_variants():
    """Cada variante del paquete carga, conserva sus valores por defecto y se ve sin solapes."""
    sys.path.insert(0, os.path.join(ROOT, "src"))
    import build_macro as bm
    bad = []
    from i18n import EN
    for lang, title in [(l, t) for l in bm.LANGS for t in bm.VARIANTS]:
        ov = bm.VARIANTS[title]
        path = os.path.join(ROOT, "presets", lang, title + ".setting")
        try:
            v = Macro(path, title.replace(" ", ""))
        except Exception as e:  # noqa: BLE001
            bad.append("%s no carga: %s" % (title, e))
            continue
        for key, val in ov.items():
            if abs(v.get("Ctrl", key) - val) > 1e-9:
                bad.append("%s.%s=%s" % (title, key, v.get("Ctrl", key)))
        for (w, h) in [(1920, 1080), (1080, 1920)]:
            v.clear()
            v.set_frame(w, h, True)
            r = Renderer(v, w, h, synthetic_footage(w // 4, h // 4))
            b = {k: bx for k, bx in text_boxes(r).items()}
            for (n1, b1), (n2, b2) in itertools.combinations(b.items(), 2):
                if overlap(b1, b2, 1):
                    bad.append("%s %dx%d solapan %s/%s" % (title, w, h, n1, n2))
        Renderer(v, 480, 270, synthetic_footage(480, 270)).render("MrgOut")
        if lang == "en":
            src = open(path, encoding="utf-8").read()
            left = [es for es in EN if '"%s"' % es in src and EN[es] != es]
            if left:
                bad.append("%s EN sin traducir: %s" % (title, left[:3]))
            if any(ord(c) > 127 for c in src.replace("↔", "").replace("·", "")):
                bad.append("%s EN contiene acentos" % title)
    check("variantes ES/EN del paquete (%d): cargan, defaults correctos, sin solapes, EN traducido"
          % (len(bm.VARIANTS) * len(bm.LANGS)),
          not bad, "; ".join(bad[:6]))


def main():
    t0 = time.time()
    print("== Construcción y parseo")
    m = test_build_and_parse()
    print("== Estructura")
    test_structure(m)
    print("== Expresiones (matriz de escenarios)")
    test_expressions_matrix(m)
    print("== Formatos y proporciones")
    test_aspect(m)
    print("== Timecode, REC y batería")
    test_timecode_blink_battery(m)
    print("== Layout de texto")
    test_layout(m)
    test_layout(m, "cdata")
    test_layout(m, "opaque")
    print("== Render del grafo")
    test_render(m)
    print("== Perfil de rendimiento")
    test_performance_profile(m)
    print("== Variantes")
    test_variants()
    if "--previews" in sys.argv:
        print("== Previews")
        make_previews(m)
    ok = sum(1 for _, c, _ in RESULTS if c)
    print()
    for name, c, _ in RESULTS:
        print(("  ✔ " if c else "  ✘ ") + name)
    print("\n%d/%d pruebas OK en %.1fs" % (ok, len(RESULTS), time.time() - t0))
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == "__main__":
    main()
