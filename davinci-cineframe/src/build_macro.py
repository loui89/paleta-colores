#!/usr/bin/env python3
"""
Generador de la macro de Fusion "CineFrame HUD" para DaVinci Resolve.

Produce un archivo .setting (macro de Fusion) que se instala como *Efecto*
en la página Edit/Cut. Toda la lógica de layout vive en expresiones Lua de
Fusion; este script solo arma el grafo de nodos y escribe el archivo.

Uso:
    python3 build_macro.py            # escribe ../CineFrame HUD.setting y ../CineFrame-HUD.drfx
"""
from __future__ import annotations

import os
import zipfile
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MACRO_NAME = "CineFrameHUD"
SETTING_FILE = os.path.join(ROOT, "CineFrame HUD.setting")
VERSION = "1.0.0"

# Anchos de avance de Open Sans Regular (fuente incluida en Resolve) para los
# caracteres ASCII 32..126, en milésimas de em, 3 dígitos cada uno.
# Generado con fontTools desde OpenSans-Regular.ttf.
OPEN_SANS_ADV = (
    "260267401646572823730221296296552572245322266367572572572572572572572572572572"
    "266266572572572429899633648631729556516728738279267614519903754779602779618549"
    "553728595926577560571329367329542448577556613476613561339548614253253525253930"
    "614604613613408477353614501778524504468379551379572"
)
assert len(OPEN_SANS_ADV) == 95 * 3
CAP_RATIO = 0.714  # altura de mayúsculas de Open Sans / em


# ----------------------------------------------------------------------------
# Pequeño DSL para describir inputs
# ----------------------------------------------------------------------------
class V:  # valor literal
    def __init__(self, value):
        self.value = value


class E:  # expresión de Fusion (opcionalmente con valor de respaldo)
    def __init__(self, expr, value=None):
        self.expr = expr
        self.value = value


class C:  # conexión a la salida de otro nodo
    def __init__(self, op, source="Output"):
        self.op = op
        self.source = source


class FuID:
    def __init__(self, s):
        self.s = s


def lua_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def lua_val(v, indent=0) -> str:
    pad = "\t" * indent
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        if isinstance(v, float):
            r = repr(round(v, 10))
            return r
        return str(v)
    if isinstance(v, str):
        return lua_str(v)
    if isinstance(v, FuID):
        return "FuID { %s }" % lua_str(v.s)
    if isinstance(v, tuple):  # punto / lista simple
        return "{ " + ", ".join(lua_val(x) for x in v) + " }"
    if isinstance(v, list):  # entradas de array (p.ej. CCS_AddString)
        return "{ " + ", ".join(lua_val(x) for x in v) + " }"
    if isinstance(v, dict):
        lines = ["{"]
        for k, x in v.items():
            if isinstance(k, int):
                lines.append(pad + "\t" + lua_val(x, indent + 1) + ",")
            else:
                lines.append(pad + "\t" + k + " = " + lua_val(x, indent + 1) + ",")
        lines.append(pad + "}")
        return "\n".join(lines)
    raise TypeError(v)


# ----------------------------------------------------------------------------
# Grafo
# ----------------------------------------------------------------------------
class Tool:
    def __init__(self, name, kind, pos):
        self.name = name
        self.kind = kind
        self.pos = pos
        self.inputs: "OrderedDict[str, object]" = OrderedDict()
        self.user_controls: "OrderedDict[str, dict]" = OrderedDict()

    def set(self, **kw):
        for k, v in kw.items():
            self.inputs[k] = v
        return self


TOOLS: "OrderedDict[str, Tool]" = OrderedDict()
INSTANCE_INPUTS: list = []  # (key, dict)


def tool(name, kind, pos, **inputs):
    t = Tool(name, kind, pos)
    t.set(**inputs)
    TOOLS[name] = t
    return t


# ----------------------------------------------------------------------------
# Helpers de user controls (todos viven en el nodo "Ctrl")
# ----------------------------------------------------------------------------
def uc_slider(t: Tool, key, name, default, lo, hi, page, integer=False, min_allowed=None, max_allowed=None, visible=True):
    d = OrderedDict(
        LINKS_Name=name,
        LINKID_DataType="Number",
        INPID_InputControl="SliderControl",
        INP_Default=default,
        INP_MinScale=lo,
        INP_MaxScale=hi,
        INP_Integer=integer,
        ICS_ControlPage=page,
    )
    if min_allowed is not None:
        d["INP_MinAllowed"] = min_allowed
    if max_allowed is not None:
        d["INP_MaxAllowed"] = max_allowed
    if not visible:
        d["IC_Visible"] = False
    t.user_controls[key] = d
    return key


def uc_combo(t: Tool, key, name, options, default, page):
    d = OrderedDict(
        LINKS_Name=name,
        LINKID_DataType="Number",
        INPID_InputControl="ComboControl",
        INP_Default=default,
        INP_Integer=True,
        INP_MinScale=0,
        INP_MaxScale=len(options) - 1,
        CC_LabelPosition="Horizontal",
        ICS_ControlPage=page,
    )
    for i, o in enumerate(options):
        d[i + 1] = OrderedDict(CCS_AddString=o)
    t.user_controls[key] = d
    return key


def uc_check(t: Tool, key, name, default, page):
    t.user_controls[key] = OrderedDict(
        LINKS_Name=name,
        LINKID_DataType="Number",
        INPID_InputControl="CheckboxControl",
        INP_Default=default,
        INP_Integer=True,
        CBC_TriState=False,
        ICS_ControlPage=page,
    )
    return key


def uc_text(t: Tool, key, name, default, page):
    t.user_controls[key] = OrderedDict(
        LINKS_Name=name,
        LINKID_DataType="Text",
        INPID_InputControl="TextEditControl",
        TEC_Lines=1,
        ICS_ControlPage=page,
    )
    t.inputs[key] = V(default)
    return key


def uc_label(t: Tool, key, name, page):
    t.user_controls[key] = OrderedDict(
        LINKS_Name=name,
        LINKID_DataType="Number",
        INPID_InputControl="LabelControl",
        LBLC_DropDownButton=False,
        INP_External=False,
        INP_Passive=True,
        ICS_ControlPage=page,
    )
    return key


def uc_hidden(t: Tool, key, expr, default=0.0):
    t.user_controls[key] = OrderedDict(
        LINKS_Name=key,
        LINKID_DataType="Number",
        INPID_InputControl="SliderControl",
        INP_Default=default,
        INP_MinScale=-1,
        INP_MaxScale=1,
        IC_Visible=False,
        ICS_ControlPage="Calc",
    )
    t.inputs[key] = E(expr)
    return key


def publish(source_op, source, page, name=None, group=None, default=None):
    d = OrderedDict(SourceOp=source_op, Source=source, Page=page)
    if name is not None:
        d["Name"] = name
    if group is not None:
        d["ControlGroup"] = group
    if default is not None:
        d["Default"] = default
    INSTANCE_INPUTS.append(d)


_cg = [10]


def publish_color(source_op, prefix, page, name, rgba, alpha=True):
    """Publica un grupo de color (R,G,B[,A]) como un solo selector de color."""
    _cg[0] += 1
    g = _cg[0]
    chans = ["Red", "Green", "Blue"] + (["Alpha"] if alpha else [])
    for i, ch in enumerate(chans):
        src = prefix % ch
        publish(source_op, src, page, name=name if i == 0 else None, group=g, default=rgba[i])


# ----------------------------------------------------------------------------
# Código Lua compartido por las expresiones de layout
# ----------------------------------------------------------------------------
LUA_HELPERS = (
    'local A="' + OPEN_SANS_ADV + '"\n'
    "local K=Ctrl.WidthCal\n"
    "local function S(v) if type(v)==\"string\" then return v end if v==nil then return \"\" end "
    "local ok,r=pcall(function() return v.Value end) if ok and type(r)==\"string\" then return r end "
    "ok,r=pcall(function() return v:GetValue() end) if ok and type(r)==\"string\" then return r end "
    "ok,r=pcall(tostring,v) if ok and type(r)==\"string\" and not r:find(\"0x%x\") then return r end return nil end\n"
    "local function W(v,sz,fb) local s=S(v) if s==nil then s=fb or \"\" end local n=0 for i=1,#s do local b=s:byte(i) "
    "if b>=32 and b<=126 then n=n+tonumber(A:sub((b-32)*3+1,(b-32)*3+3)) elseif b>=192 then n=n+600 end end "
    "return n/1000*sz*K end\n"
)


def mexpr(body: str) -> str:
    """Expresión multilínea de Fusion con los helpers de medición de texto."""
    return ":" + LUA_HELPERS + body


# ----------------------------------------------------------------------------
# Construcción del grafo
# ----------------------------------------------------------------------------
def build():
    TOOLS.clear()
    INSTANCE_INPUTS.clear()
    _cg[0] = 10

    # ---- Nodo de control: lienzo + todos los parámetros de usuario --------
    ctrl = tool(
        "Ctrl", "Background", (0, -3),
        UseFrameFormatSettings=V(1),
        TopLeftRed=V(0.0), TopLeftGreen=V(0.0), TopLeftBlue=V(0.0), TopLeftAlpha=V(1.0),
    )
    P_FR, P_IMG, P_DATA, P_REC, P_STY = "Marco", "Imagen", "Datos", "REC y Batería", "Estilo"

    # Página Marco
    uc_label(ctrl, "HdrFormat", "FORMATO Y VENTANA", P_FR)
    uc_combo(ctrl, "Format", "Formato del timeline",
             ["Automático (detectar)", "16:9 horizontal", "9:16 vertical", "1:1 cuadrado",
              "4:5 vertical", "4:3", "2.39:1", "1.85:1"], 0, P_FR)
    uc_combo(ctrl, "WinShape", "Proporción de la ventana",
             ["Libre (ancho y alto)", "2.39:1 Scope", "2:1", "1.85:1", "16:9", "3:2", "4:3",
              "1:1", "4:5", "9:16"], 0, P_FR)
    uc_slider(ctrl, "WinW", "Ancho de ventana", 0.92, 0.05, 1.0, P_FR, min_allowed=0.01, max_allowed=1.5)
    uc_slider(ctrl, "WinH", "Alto de ventana (modo libre)", 0.76, 0.05, 1.0, P_FR, min_allowed=0.01, max_allowed=1.5)
    uc_slider(ctrl, "WinX", "Posición X (izq ↔ der)", 0.5, 0.0, 1.0, P_FR)
    uc_slider(ctrl, "WinY", "Posición Y (abajo ↔ arriba)", 0.525, 0.0, 1.0, P_FR)
    uc_label(ctrl, "HdrLine", "LÍNEA DEL MARCO", P_FR)
    uc_check(ctrl, "ShowLine", "Mostrar línea", 1, P_FR)
    uc_slider(ctrl, "LineT", "Grosor de línea", 0.0011, 0.0, 0.01, P_FR, min_allowed=0.0)
    uc_label(ctrl, "HdrTint", "BORDE INTERIOR TINTADO", P_FR)
    uc_check(ctrl, "ShowTint", "Mostrar borde tintado", 1, P_FR)
    uc_slider(ctrl, "TintT", "Grosor del borde tintado", 0.013, 0.0, 0.06, P_FR, min_allowed=0.0)
    uc_slider(ctrl, "TintOpacity", "Opacidad del borde tintado", 0.5, 0.0, 1.0, P_FR, min_allowed=0.0, max_allowed=1.0)
    uc_label(ctrl, "HdrBg", "FONDO EXTERIOR", P_FR)
    uc_combo(ctrl, "BgMode", "Tipo de fondo", ["Color sólido", "Imagen desenfocada"], 0, P_FR)
    uc_slider(ctrl, "BgBlur", "Desenfoque del fondo", 35.0, 0.0, 100.0, P_FR, min_allowed=0.0)
    uc_slider(ctrl, "BgImgOpacity", "Brillo de la imagen de fondo", 0.35, 0.0, 1.0, P_FR, min_allowed=0.0, max_allowed=1.0)

    # Página Imagen
    uc_label(ctrl, "HdrImg", "IMAGEN DENTRO DEL MARCO", P_IMG)
    uc_combo(ctrl, "FitMode", "Ajuste",
             ["Rellenar ventana (recorta)", "Ajustar dentro (sin recorte)", "Tamaño original (100%)"], 0, P_IMG)
    uc_slider(ctrl, "Zoom", "Escala / Zoom", 1.0, 0.1, 4.0, P_IMG, min_allowed=0.01)
    uc_slider(ctrl, "PanX", "Mover izquierda ↔ derecha", 0.0, -0.5, 0.5, P_IMG)
    uc_slider(ctrl, "PanY", "Mover abajo ↔ arriba", 0.0, -0.5, 0.5, P_IMG)
    uc_slider(ctrl, "Stretch", "Estirar ancho/alto", 1.0, 0.5, 2.0, P_IMG, min_allowed=0.05)
    uc_slider(ctrl, "Angle", "Rotación", 0.0, -180.0, 180.0, P_IMG)
    uc_check(ctrl, "FlipH", "Voltear horizontal", 0, P_IMG)
    uc_check(ctrl, "FlipV", "Voltear vertical", 0, P_IMG)

    # Página Datos (las cajas de texto se publican directamente desde cada Text+)
    uc_label(ctrl, "HdrTop", "FILA SUPERIOR", P_DATA)
    uc_check(ctrl, "ShowLens", "Mostrar LENS", 1, P_DATA)
    uc_check(ctrl, "ShowShutter", "Mostrar SHUTTER", 1, P_DATA)
    uc_check(ctrl, "ShowIso", "Mostrar ISO", 1, P_DATA)
    uc_label(ctrl, "HdrBot", "FILA INFERIOR", P_DATA)
    uc_check(ctrl, "ShowWb", "Mostrar WB", 1, P_DATA)
    uc_check(ctrl, "ShowIris", "Mostrar IRIS", 1, P_DATA)
    uc_check(ctrl, "ShowFps", "Mostrar FPS", 1, P_DATA)
    uc_check(ctrl, "ShowEv", "Mostrar exposición (EV)", 1, P_DATA)

    # Página REC y batería
    uc_label(ctrl, "HdrRec", "GRABACIÓN", P_REC)
    uc_check(ctrl, "ShowRec", "Mostrar REC", 1, P_REC)
    uc_combo(ctrl, "RecMode", "Punto de grabación", ["Parpadeando", "Fijo", "Sin punto"], 0, P_REC)
    uc_combo(ctrl, "RecShape", "Forma del punto", ["Círculo", "Cuadrado"], 0, P_REC)
    uc_slider(ctrl, "BlinkRate", "Velocidad de parpadeo (Hz)", 1.0, 0.2, 4.0, P_REC, min_allowed=0.05)
    uc_label(ctrl, "HdrTc", "TIMECODE", P_REC)
    uc_check(ctrl, "ShowTc", "Mostrar timecode", 1, P_REC)
    uc_combo(ctrl, "TcMode", "Modo de timecode",
             ["Corre desde el timecode inicial", "Corre desde 00:00:00:00", "Fijo (no corre)"], 0, P_REC)
    uc_combo(ctrl, "TcFps", "FPS del timecode",
             ["23.976", "24", "25", "29.97", "30", "48", "50", "59.94", "60"], 2, P_REC)
    uc_text(ctrl, "TcManual", "Timecode inicial (HH:MM:SS:FF)", "00:00:00:00", P_REC)
    uc_slider(ctrl, "TcOffset", "Ajuste fino (frames)", 0, 0, 1000, P_REC, integer=True, min_allowed=0)
    uc_label(ctrl, "HdrBatt", "BATERÍA", P_REC)
    uc_check(ctrl, "ShowBatt", "Mostrar batería", 1, P_REC)
    uc_slider(ctrl, "BattLevel", "Nivel de batería (%)", 23, 0, 100, P_REC, integer=True, min_allowed=0, max_allowed=100)
    uc_combo(ctrl, "BattColorMode", "Color de la carga",
             ["Automático (rojo si está baja)", "Color del texto", "Verde", "Rojo"], 0, P_REC)
    uc_slider(ctrl, "BattLow", "Umbral de batería baja (%)", 20, 0, 100, P_REC, integer=True, min_allowed=0, max_allowed=100)
    uc_slider(ctrl, "BattScale", "Tamaño del ícono", 1.3, 0.3, 3.0, P_REC, min_allowed=0.05)

    # Página Estilo
    uc_label(ctrl, "HdrFont", "TIPOGRAFÍA", P_STY)
    uc_slider(ctrl, "TextScale", "Escala general del texto", 1.0, 0.2, 3.0, P_STY, min_allowed=0.01)
    uc_slider(ctrl, "ValSize", "Tamaño de valores", 0.021, 0.005, 0.08, P_STY, min_allowed=0.001)
    uc_slider(ctrl, "LabelRatio", "Tamaño de etiquetas (relativo)", 0.64, 0.3, 1.5, P_STY, min_allowed=0.05)
    uc_label(ctrl, "HdrSpace", "ESPACIADO", P_STY)
    uc_slider(ctrl, "GapLV", "Separación etiqueta ↔ valor", 0.006, 0.0, 0.03, P_STY)
    uc_slider(ctrl, "TextInsetX", "Margen lateral del texto", 0.0, -0.05, 0.05, P_STY)
    uc_slider(ctrl, "TopGap", "Distancia fila superior", 0.016, 0.0, 0.08, P_STY)
    uc_slider(ctrl, "BotGap", "Distancia fila inferior", 0.014, 0.0, 0.08, P_STY)
    uc_slider(ctrl, "RowGap", "Distancia segunda fila", 0.016, 0.0, 0.08, P_STY)
    uc_slider(ctrl, "LabelYOff", "Ajuste vertical de etiquetas", 0.0, -0.02, 0.02, P_STY)
    uc_label(ctrl, "HdrCal", "CALIBRACIÓN", P_STY)
    uc_slider(ctrl, "WidthCal", "Calibración de ancho de fuente", 1.0, 0.5, 1.5, P_STY, min_allowed=0.1)

    # ---- Nodo de cálculo: valores geométricos derivados (ocultos) ----------
    calc = tool(
        "Calc", "Background", (0, -1),
        UseFrameFormatSettings=V(1),
        TopLeftRed=V(0.0), TopLeftGreen=V(0.0), TopLeftBlue=V(0.0), TopLeftAlpha=V(0.0),
    )
    uc_hidden(calc, "FA",
              ":local m = Ctrl.Format\n"
              "local t = {0, 9/16, 16/9, 1, 5/4, 3/4, 1/2.39, 1/1.85}\n"
              "if m ~= nil and m >= 1 and t[m+1] then return t[m+1] end\n"
              "local fa = nil\n"
              "if type(pcall) == \"function\" then\n"
              "  local ok, r = pcall(function()\n"
              "    local w = comp:GetPrefs(\"Comp.FrameFormat.Width\")\n"
              "    local h = comp:GetPrefs(\"Comp.FrameFormat.Height\")\n"
              "    if type(w) == \"number\" and type(h) == \"number\" and w > 0 and h > 0 then return h / w end\n"
              "    return nil\n"
              "  end)\n"
              "  if ok and type(r) == \"number\" then fa = r end\n"
              "end\n"
              "return fa or 9/16", 0.5625)
    ratios = "{0, 2.39, 2, 1.85, 16/9, 1.5, 4/3, 1, 0.8, 9/16}"
    uc_hidden(calc, "WW",
              ":local r = (%s)[Ctrl.WinShape + 1] or 0\n"
              "local w = Ctrl.WinW\n"
              "if r > 0 and w / (r * Calc.FA) > 1 then w = r * Calc.FA end\n"
              "return math.max(w, 0.001)" % ratios, 0.92)
    uc_hidden(calc, "WH",
              ":local r = (%s)[Ctrl.WinShape + 1] or 0\n"
              "local h = Ctrl.WinH\n"
              "if r > 0 then h = Calc.WW / (r * Calc.FA) end\n"
              "return math.max(math.min(h, 1.5), 0.001)" % ratios, 0.76)
    uc_hidden(calc, "WL", "Ctrl.WinX - Calc.WW / 2")
    uc_hidden(calc, "WR", "Ctrl.WinX + Calc.WW / 2")
    uc_hidden(calc, "WT", "Ctrl.WinY + Calc.WH / 2")
    uc_hidden(calc, "WB", "Ctrl.WinY - Calc.WH / 2")
    uc_hidden(calc, "IL", "Calc.WL + Ctrl.TextInsetX")
    uc_hidden(calc, "IR", "Calc.WR - Ctrl.TextInsetX")
    uc_hidden(calc, "LT", "Ctrl.LineT * Ctrl.ShowLine")
    uc_hidden(calc, "TT", "math.min(Ctrl.TintT, Calc.WW / 2 - 0.0005)")
    uc_hidden(calc, "VS", "Ctrl.ValSize * Ctrl.TextScale")
    uc_hidden(calc, "LS", "Calc.VS * Ctrl.LabelRatio")
    uc_hidden(calc, "CapV", "%s * Calc.VS * Ctrl.WidthCal" % CAP_RATIO)
    uc_hidden(calc, "GAP", "Ctrl.GapLV * Ctrl.TextScale")
    uc_hidden(calc, "TopY", "Calc.WT + (Calc.LT + Ctrl.TopGap * Ctrl.TextScale) / Calc.FA")
    uc_hidden(calc, "Row1Y", "Calc.WB - (Calc.LT + Ctrl.BotGap * Ctrl.TextScale + Calc.CapV) / Calc.FA")
    uc_hidden(calc, "Row2Y", "Calc.Row1Y - (Ctrl.RowGap * Ctrl.TextScale + Calc.CapV) / Calc.FA")
    uc_hidden(calc, "LYO", "Ctrl.LabelYOff * Ctrl.TextScale / Calc.FA")

    # ---- Fuentes sólidas para generar rectángulos ---------------------------
    def solid(name, pos, rgba, exprs=None):
        t = tool(name, "Background", pos, UseFrameFormatSettings=V(1))
        for ch, val in zip(["Red", "Green", "Blue", "Alpha"], rgba):
            key = "TopLeft" + ch
            if exprs and ch in exprs:
                t.inputs[key] = E(exprs[ch], val)
            else:
                t.inputs[key] = V(val)
        return t

    solid("SolidWhite", (2, -3), (1.0, 1.0, 1.0, 1.0))
    solid("SolidLine", (3, -3), (1.0, 1.0, 1.0, 1.0))
    solid("SolidTint", (4, -3), (0.55, 0.07, 0.07, 1.0))
    solid("SolidRec", (5, -3), (0.92, 0.16, 0.14, 1.0))
    solid("SolidBatt", (6, -3), (0.95, 0.95, 0.95, 1.0),
          {"Red": "TxtLensV.Red1", "Green": "TxtLensV.Green1", "Blue": "TxtLensV.Blue1", "Alpha": "TxtLensV.Alpha1"})
    batt_fill = {
        ch: (":local m = Ctrl.BattColorMode\n"
             "local low = Ctrl.BattLevel <= Ctrl.BattLow\n"
             "if m == 3 or (m == 0 and low) then return %s end\n"
             "if m == 2 then return %s end\n"
             "return TxtLensV.%s1" % (r, g, ch))
        for ch, r, g in [("Red", "0.92", "0.30"), ("Green", "0.18", "0.85"), ("Blue", "0.16", "0.40")]
    }
    batt_fill["Alpha"] = "TxtLensV.Alpha1"
    solid("SolidBattFill", (7, -3), (0.92, 0.18, 0.16, 1.0), batt_fill)

    # ---- Entrada (clip) ------------------------------------------------------
    tool("InRouter", "PipeRouter", (-3, 0))

    # Fondo desenfocado opcional
    tool("BgBlur", "Blur", (-3, 1),
         Input=C("InRouter"),
         XBlurSize=E("iif(Ctrl.BgMode == 1, Ctrl.BgBlur, 0)", 0.0))
    tool("MrgBg", "Merge", (0, 1),
         Background=C("Ctrl"), Foreground=C("BgBlur"),
         Blend=E("iif(Ctrl.BgMode == 1, Ctrl.BgImgOpacity, 0)", 0.0),
         PerformDepthMerge=V(0))

    # Imagen transformada dentro de la ventana
    tool("ImgXf", "Transform", (-3, 2),
         Input=C("InRouter"),
         Center=E("Point(Ctrl.WinX + Ctrl.PanX, Ctrl.WinY + Ctrl.PanY)", (0.5, 0.5)),
         Size=E(":local w, h = Calc.WW, Calc.WH\n"
                "local m = Ctrl.FitMode\n"
                "local s = 1\n"
                "if m == 0 then s = math.max(w, h) elseif m == 1 then s = math.min(w, h) end\n"
                "return s * Ctrl.Zoom", 1.0),
         Aspect=E("Ctrl.Stretch", 1.0),
         Angle=E("Ctrl.Angle", 0.0),
         FlipHoriz=E("Ctrl.FlipH", 0),
         FlipVert=E("Ctrl.FlipV", 0))

    # Máscaras (rectángulos blancos a resolución completa)
    tool("WinScale", "Scale", (2, -2), Input=C("SolidWhite"), LockXY=V(0),
         XSize=E("Calc.WW", 0.92), YSize=E("Calc.WH", 0.76))
    tool("WinMask", "Merge", (2, -1), Background=C("Calc"), Foreground=C("WinScale"),
         Center=E("Point(Ctrl.WinX, Ctrl.WinY)", (0.5, 0.5)), PerformDepthMerge=V(0))
    tool("InScale", "Scale", (3, -2), Input=C("SolidWhite"), LockXY=V(0),
         XSize=E("math.max(Calc.WW - 2 * Calc.TT, 0.0002)", 0.9),
         YSize=E("math.max(Calc.WH - 2 * Calc.TT / Calc.FA, 0.0002)", 0.7))
    tool("InMask", "Merge", (3, -1), Background=C("Calc"), Foreground=C("InScale"),
         Center=E("Point(Ctrl.WinX, Ctrl.WinY)", (0.5, 0.5)), PerformDepthMerge=V(0))

    tool("MrgImg", "Merge", (0, 2), Background=C("MrgBg"), Foreground=C("ImgXf"),
         EffectMask=C("WinMask"), PerformDepthMerge=V(0))

    # Borde interior tintado
    tool("TintScale", "Scale", (4, -2), Input=C("SolidTint"), LockXY=V(0),
         XSize=E("Calc.WW", 0.92), YSize=E("Calc.WH", 0.76))
    tool("MrgTint", "Merge", (0, 3), Background=C("MrgImg"), Foreground=C("TintScale"),
         Center=E("Point(Ctrl.WinX, Ctrl.WinY)", (0.5, 0.5)),
         EffectMask=C("InMask"), ApplyMaskInverted=V(1),
         Blend=E("Ctrl.ShowTint * Ctrl.TintOpacity", 0.5), PerformDepthMerge=V(0))

    # Línea exterior
    tool("LineScale", "Scale", (5, -2), Input=C("SolidLine"), LockXY=V(0),
         XSize=E("Calc.WW + 2 * Calc.LT", 0.92), YSize=E("Calc.WH + 2 * Calc.LT / Calc.FA", 0.76))
    tool("MrgLine", "Merge", (0, 4), Background=C("MrgTint"), Foreground=C("LineScale"),
         Center=E("Point(Ctrl.WinX, Ctrl.WinY)", (0.5, 0.5)),
         EffectMask=C("WinMask"), ApplyMaskInverted=V(1),
         Blend=E("Ctrl.ShowLine", 1), PerformDepthMerge=V(0))

    # ---- Textos --------------------------------------------------------------
    def text(name, pos, txt, size_expr, center_expr, halign, color_master=None, font_master=None,
             rgba=(1, 1, 1, 1), size_val=0.02):
        t = tool(name, "TextPlus", pos, UseFrameFormatSettings=V(1))
        t.inputs["StyledText"] = txt if isinstance(txt, E) else V(txt)
        if font_master:
            t.inputs["Font"] = E("%s.Font" % font_master, "Open Sans")
            t.inputs["Style"] = E("%s.Style" % font_master, "Regular")
        else:
            t.inputs["Font"] = V("Open Sans")
            t.inputs["Style"] = V("Regular")
        t.inputs["Size"] = E(size_expr, size_val)
        t.inputs["Center"] = E(center_expr, (0.5, 0.5))
        t.inputs["HorizontalLeftCenterRight"] = V(halign)
        t.inputs["VerticalTopCenterBottom"] = V(1)  # anclado abajo (línea base)
        for ch, val in zip(["Red", "Green", "Blue", "Alpha"], rgba):
            if color_master:
                if isinstance(color_master, dict):
                    t.inputs[ch + "1"] = E(color_master[ch], val)
                else:
                    t.inputs[ch + "1"] = E("%s.%s1" % (color_master, ch), val)
            else:
                t.inputs[ch + "1"] = V(val)
        return t

    LBL_RGBA = (0.62, 0.62, 0.62, 1.0)
    VAL_RGBA = (0.96, 0.96, 0.96, 1.0)

    def pair(prefix, label, value, align, row_y, col, show):
        """Crea etiqueta+valor alineados a izquierda/centro/derecha de la ventana."""
        L, Vn = "Txt%sL" % prefix, "Txt%sV" % prefix
        ly = "%s + Calc.LYO" % row_y
        # La etiqueta se ancla por su borde DERECHO y el valor por su borde IZQUIERDO
        # en el mismo punto de corte (+ separación): aunque la medición del ancho
        # fallara, nunca se pueden encimar.
        common = ("local g = Calc.GAP\n"
                  "local lw = W(%s.StyledText, Calc.LS, %s)\n"
                  "local vw = W(%s.StyledText, Calc.VS, %s)\n" % (L, lua_str(label), Vn, lua_str(value)))
        if align == "left":
            common += "local cut = Calc.IL + lw\n"
        elif align == "center":
            common += "local cut = (Calc.WL + Calc.WR) / 2 - (lw + g + vw) / 2 + lw\n"
        else:
            common += "local cut = Calc.IR - vw - g\n"
        lc = mexpr(common + "return Point(cut, %s)" % ly)
        vc = mexpr(common + "return Point(cut + g, %s)" % row_y)
        lh, vh = 1, -1
        is_master = prefix == "Lens"
        text(L, (col, 6), label, "Calc.LS", lc, lh,
             color_master=None if is_master else "TxtLensL",
             font_master=None if is_master else "TxtLensL", rgba=LBL_RGBA, size_val=0.0134)
        text(Vn, (col + 1, 6), value, "Calc.VS", vc, vh,
             color_master=None if is_master else "TxtLensV",
             font_master=None if is_master else "TxtLensV", rgba=VAL_RGBA, size_val=0.021)
        return [(L, show), (Vn, show)]

    top_items = []
    top_items += pair("Lens", "LENS", "60MM", "left", "Calc.TopY", 2, "Ctrl.ShowLens")
    top_items += pair("Shut", "SHUTTER", "1/50", "center", "Calc.TopY", 4, "Ctrl.ShowShutter")
    top_items += pair("Iso", "ISO", "4000", "right", "Calc.TopY", 6, "Ctrl.ShowIso")
    bot_items = []
    bot_items += pair("Wb", "WB", "5600K", "left", "Calc.Row1Y", 8, "Ctrl.ShowWb")
    bot_items += pair("Iris", "IRIS", "F2.8", "center", "Calc.Row1Y", 10, "Ctrl.ShowIris")
    bot_items += pair("Fps", "FPS", "25", "right", "Calc.Row1Y", 12, "Ctrl.ShowFps")

    # EV (segunda fila, izquierda)
    text("TxtEv", (14, 6), "+0.7 EV", "Calc.VS", "Point(Calc.IL, Calc.Row2Y)", -1,
         color_master="TxtLensL", font_master="TxtLensV", rgba=LBL_RGBA)
    bot_items.append(("TxtEv", "Ctrl.ShowEv"))

    # Grupo REC (segunda fila, centro): [punto] REC  00:00:00:00
    tc_expr = (":local fpsT = {24, 24, 25, 30, 30, 48, 50, 60, 60}\n"
               "local fps = fpsT[(Ctrl.TcFps or 2) + 1] or 25\n"
               "local v = Ctrl.TcManual\n"
               "if type(v) ~= \"string\" then\n"
               "  local ok, r = pcall(function() return v.Value end)\n"
               "  if ok and type(r) == \"string\" then v = r else v = \"\" end\n"
               "end\n"
               "local mode = Ctrl.TcMode\n"
               "if mode == 2 then return Text(v) end\n"
               "local start = 0\n"
               "if mode == 0 then\n"
               "  local n = {}\n"
               "  for d in string.gmatch(v, \"%d+\") do n[#n + 1] = tonumber(d) end\n"
               "  while #n < 4 do table.insert(n, 1, 0) end\n"
               "  local k = #n\n"
               "  start = ((n[k-3] * 60 + n[k-2]) * 60 + n[k-1]) * fps + n[k]\n"
               "end\n"
               "local f = math.floor(time + start + Ctrl.TcOffset + 0.5)\n"
               "if f < 0 then f = 0 end\n"
               "local ff = f % fps\n"
               "local s = math.floor(f / fps)\n"
               "return Text(string.format(\"%02d:%02d:%02d:%02d\", math.floor(s / 3600) % 24, math.floor(s / 60) % 60, s % 60, ff))")
    base_bot = tool("BaseBot", "TextPlus", (16, 4), UseFrameFormatSettings=V(1), StyledText=V(""),
                    Font=V("Open Sans"), Style=V("Regular"), Size=V(0.05))
    # Cálculos del grupo REC y batería (ocultos) en BaseBot
    uc_hidden(base_bot, "DotS", "0.8 * Calc.CapV")
    uc_hidden(base_bot, "DotOn", "Ctrl.ShowRec * iif(Ctrl.RecMode < 2, 1, 0)")
    uc_hidden(base_bot, "RecL", mexpr(
        "local d = BaseBot.DotS\n"
        "local tot = 0\n"
        "if BaseBot.DotOn > 0 then tot = tot + d + 0.5 * d end\n"
        "if Ctrl.ShowRec > 0 then tot = tot + W(TxtRec.StyledText, Calc.VS, \"REC\") end\n"
        "if Ctrl.ShowRec > 0 and Ctrl.ShowTc > 0 then tot = tot + 1.6 * Calc.GAP end\n"
        "if Ctrl.ShowTc > 0 then tot = tot + W(TxtTc.StyledText, Calc.VS, \"00:00:00:00\") end\n"
        "return (Calc.WL + Calc.WR) / 2 - tot / 2"))
    uc_hidden(base_bot, "RecTX", "BaseBot.RecL + iif(BaseBot.DotOn > 0, 1.5 * BaseBot.DotS, 0)")
    uc_hidden(base_bot, "RecCut", mexpr(
        "if Ctrl.ShowRec > 0 then return BaseBot.RecTX + W(TxtRec.StyledText, Calc.VS, \"REC\") end\n"
        "return BaseBot.RecTX"))
    uc_hidden(base_bot, "TcX", "BaseBot.RecCut + iif(Ctrl.ShowRec > 0, 1.6 * Calc.GAP, 0)")
    uc_hidden(base_bot, "MidY", "Calc.Row2Y + Calc.CapV / 2 / Calc.FA")
    uc_hidden(base_bot, "BH", "Calc.CapV * Ctrl.BattScale")
    uc_hidden(base_bot, "BXR", "Calc.IR")
    # Geometría del ícono (unidades de ancho): cuerpo bw x bh, trazo bt, tapa cw x ch, hueco gi
    uc_hidden(base_bot, "BW", "BaseBot.BH * 2.3")
    uc_hidden(base_bot, "BT", "math.max(BaseBot.BH * 0.11, 0.0004)")
    uc_hidden(base_bot, "CW", "BaseBot.BH * 0.14")
    uc_hidden(base_bot, "BXL", "BaseBot.BXR - BaseBot.CW - BaseBot.BW")
    uc_hidden(base_bot, "GI", "BaseBot.BH * 0.09")
    uc_hidden(base_bot, "FW", "math.max((BaseBot.BW - 2 * BaseBot.BT - 2 * BaseBot.GI) * Ctrl.BattLevel / 100, 0.0002)")

    rec_rgba = (0.92, 0.16, 0.14, 1.0)
    text("TxtRec", (17, 6), "REC", "Calc.VS", "Point(BaseBot.RecCut, Calc.Row2Y)", 1,
         color_master={"Red": "SolidRec.TopLeftRed", "Green": "SolidRec.TopLeftGreen",
                       "Blue": "SolidRec.TopLeftBlue", "Alpha": "SolidRec.TopLeftAlpha"},
         font_master="TxtLensV", rgba=rec_rgba)
    text("TxtTc", (18, 6), E(tc_expr, "00:00:00:00"), "Calc.VS", "Point(BaseBot.TcX, Calc.Row2Y)", -1,
         color_master="TxtLensV", font_master="TxtLensV", rgba=VAL_RGBA)

    # Rectángulos pequeños (punto REC + batería): Scale de un sólido
    def rect(name, pos, src, xs, ys, mini=1.0):
        # mini < 1: la fuente ya es un proxy reducido del sólido, se compensa el factor
        k = "" if mini == 1.0 else " * %g" % (1.0 / mini)
        tool(name, "Scale", pos, Input=C(src), LockXY=V(0),
             XSize=E("math.max(%s, 0.0002)%s" % (xs, k), 0.01), YSize=E("math.max(%s, 0.0002)%s" % (ys, k), 0.01))

    # Proxy de 1/8 del color de la batería: las 5 piezas del ícono se escalan desde aquí
    # (un sólido se ve igual a cualquier resolución) en vez de leer 5 cuadros completos.
    MINI = 0.125
    tool("SolidBattMini", "Scale", (20, 1), Input=C("SolidBatt"), LockXY=V(1), XSize=V(MINI))

    rect("RecDotS", (17, 1), "SolidRec", "BaseBot.DotS", "BaseBot.DotS / Calc.FA")
    rect("RecDotClr", (18, 1), "Calc", "BaseBot.DotS", "BaseBot.DotS / Calc.FA")
    # La máscara se evalúa a la resolución del cuadrado (1:1), así que Width = Height = 1 es un círculo
    tool("RecDotEll", "EllipseMask", (18, 2), Center=V((0.5, 0.5)),
         Width=E("iif(Ctrl.RecShape == 1, 3, 1)", 1.0), Height=E("iif(Ctrl.RecShape == 1, 3, 1)", 1.0))
    tool("RecDot", "Merge", (17, 3), Background=C("RecDotClr"), Foreground=C("RecDotS"),
         EffectMask=C("RecDotEll", "Mask"), PerformDepthMerge=V(0))
    rect("BattTopS", (20, 3), "SolidBattMini", "BaseBot.BW", "BaseBot.BT / Calc.FA", mini=MINI)
    rect("BattBotS", (21, 3), "SolidBattMini", "BaseBot.BW", "BaseBot.BT / Calc.FA", mini=MINI)
    rect("BattLeftS", (22, 3), "SolidBattMini", "BaseBot.BT", "(BaseBot.BH - 2 * BaseBot.BT) / Calc.FA", mini=MINI)
    rect("BattRightS", (23, 3), "SolidBattMini", "BaseBot.BT", "(BaseBot.BH - 2 * BaseBot.BT) / Calc.FA", mini=MINI)
    rect("BattCapS", (24, 3), "SolidBattMini", "BaseBot.CW", "BaseBot.BH * 0.42 / Calc.FA", mini=MINI)
    rect("BattFillS", (25, 3), "SolidBattFill", "BaseBot.FW", "(BaseBot.BH - 2 * BaseBot.BT - 2 * BaseBot.GI) / Calc.FA")

    blink = (":local m = Ctrl.RecMode\n"
             "if m >= 2 or Ctrl.ShowRec < 1 then return 0 end\n"
             "if m == 1 then return 1 end\n"
             "local fpsT = {23.976, 24, 25, 29.97, 30, 48, 50, 59.94, 60}\n"
             "local fps = fpsT[(Ctrl.TcFps or 2) + 1] or 25\n"
             "local p = time / fps * Ctrl.BlinkRate\n"
             "if p - math.floor(p) < 0.5 then return 1 end\n"
             "return 0")
    bot_items.append(("RecDot", blink, "Point(BaseBot.RecL + BaseBot.DotS / 2, BaseBot.MidY)"))
    bot_items.append(("TxtRec", "Ctrl.ShowRec"))
    bot_items.append(("TxtTc", "Ctrl.ShowTc"))
    half_h = "(BaseBot.BH / 2 - BaseBot.BT / 2) / Calc.FA"
    bot_items.append(("BattTopS", "Ctrl.ShowBatt", "Point(BaseBot.BXL + BaseBot.BW / 2, BaseBot.MidY + %s)" % half_h))
    bot_items.append(("BattBotS", "Ctrl.ShowBatt", "Point(BaseBot.BXL + BaseBot.BW / 2, BaseBot.MidY - %s)" % half_h))
    bot_items.append(("BattLeftS", "Ctrl.ShowBatt", "Point(BaseBot.BXL + BaseBot.BT / 2, BaseBot.MidY)"))
    bot_items.append(("BattRightS", "Ctrl.ShowBatt", "Point(BaseBot.BXL + BaseBot.BW - BaseBot.BT / 2, BaseBot.MidY)"))
    bot_items.append(("BattCapS", "Ctrl.ShowBatt", "Point(BaseBot.BXL + BaseBot.BW + BaseBot.CW / 2, BaseBot.MidY)"))
    bot_items.append(("BattFillS", "Ctrl.ShowBatt * iif(Ctrl.BattLevel > 0, 1, 0)",
                      "Point(BaseBot.BXL + BaseBot.BT + BaseBot.GI + BaseBot.FW / 2, BaseBot.MidY)"))

    # Cadenas de Merge con DoD pequeño: cada fila se compone sobre un Text+ vacío
    tool("BaseTop", "TextPlus", (2, 4), UseFrameFormatSettings=V(1), StyledText=V(""),
         Font=V("Open Sans"), Style=V("Regular"), Size=V(0.05))

    def chain(base, items, prefix, row):
        prev = base
        for i, it in enumerate(items):
            fg, blend = it[0], it[1]
            m = tool("%s%02d" % (prefix, i + 1), "Merge", (TOOLS[fg].pos[0], row),
                     Background=C(prev), Foreground=C(fg),
                     Blend=E(blend, 1.0), PerformDepthMerge=V(0))
            if len(it) > 2:
                m.inputs["Center"] = E(it[2], (0.5, 0.5))
            prev = m.name
        return prev

    top_last = chain("BaseTop", top_items, "MTop", 5)
    bot_last = chain("BaseBot", bot_items, "MBot", 5)

    tool("MrgTop", "Merge", (0, 5), Background=C("MrgLine"), Foreground=C(top_last), PerformDepthMerge=V(0))
    tool("MrgOut", "Merge", (0, 6), Background=C("MrgTop"), Foreground=C(bot_last), PerformDepthMerge=V(0))

    # ---- Publicación de controles (orden = orden en el Inspector) -----------
    def pub_ctrl(key, page):
        uc = ctrl.user_controls[key]
        d = {"default": uc.get("INP_Default")} if uc.get("LINKID_DataType") == "Number" else {}
        publish("Ctrl", key, page, **d)

    for key in ["HdrFormat", "Format", "WinShape", "WinW", "WinH", "WinX", "WinY",
                "HdrLine", "ShowLine", "LineT"]:
        pub_ctrl(key, P_FR)
    publish_color("SolidLine", "TopLeft%s", P_FR, "Color de línea", (1, 1, 1, 1))
    for key in ["HdrTint", "ShowTint", "TintT", "TintOpacity"]:
        pub_ctrl(key, P_FR)
    publish_color("SolidTint", "TopLeft%s", P_FR, "Color del borde tintado", (0.55, 0.07, 0.07), alpha=False)
    for key in ["HdrBg", "BgMode"]:
        pub_ctrl(key, P_FR)
    publish_color("Ctrl", "TopLeft%s", P_FR, "Color de fondo", (0, 0, 0, 1))
    for key in ["BgBlur", "BgImgOpacity"]:
        pub_ctrl(key, P_FR)

    for key in ["HdrImg", "FitMode", "Zoom", "PanX", "PanY", "Stretch", "Angle", "FlipH", "FlipV"]:
        pub_ctrl(key, P_IMG)

    def pub_pair(show, prefix, title):
        pub_ctrl(show, P_DATA)
        publish("Txt%sL" % prefix, "StyledText", P_DATA, name="%s · etiqueta" % title)
        publish("Txt%sV" % prefix, "StyledText", P_DATA, name="%s · valor" % title)

    pub_ctrl("HdrTop", P_DATA)
    pub_pair("ShowLens", "Lens", "Lente")
    pub_pair("ShowShutter", "Shut", "Obturación")
    pub_pair("ShowIso", "Iso", "ISO")
    pub_ctrl("HdrBot", P_DATA)
    pub_pair("ShowWb", "Wb", "Balance de blancos")
    pub_pair("ShowIris", "Iris", "Diafragma")
    pub_pair("ShowFps", "Fps", "FPS")
    pub_ctrl("ShowEv", P_DATA)
    publish("TxtEv", "StyledText", P_DATA, name="Exposición (EV)")

    for key in ["HdrRec", "ShowRec"]:
        pub_ctrl(key, P_REC)
    publish("TxtRec", "StyledText", P_REC, name="Texto REC")
    for key in ["RecMode", "RecShape", "BlinkRate"]:
        pub_ctrl(key, P_REC)
    publish_color("SolidRec", "TopLeft%s", P_REC, "Color REC", (0.92, 0.16, 0.14), alpha=False)
    for key in ["HdrTc", "ShowTc", "TcMode", "TcManual", "TcFps", "TcOffset",
                "HdrBatt", "ShowBatt", "BattLevel", "BattColorMode", "BattLow", "BattScale"]:
        pub_ctrl(key, P_REC)

    pub_ctrl("HdrFont", P_STY)
    publish("TxtLensL", "Font", P_STY, name="Fuente de etiquetas", group=90)
    publish("TxtLensL", "Style", P_STY, group=90)
    publish("TxtLensV", "Font", P_STY, name="Fuente de valores", group=91)
    publish("TxtLensV", "Style", P_STY, group=91)
    for key in ["TextScale", "ValSize", "LabelRatio"]:
        pub_ctrl(key, P_STY)
    publish_color("TxtLensL", "%s1", P_STY, "Color de etiquetas", LBL_RGBA)
    publish_color("TxtLensV", "%s1", P_STY, "Color de valores", VAL_RGBA)
    for key in ["HdrSpace", "GapLV", "TextInsetX", "TopGap", "BotGap", "RowGap", "LabelYOff",
                "HdrCal", "WidthCal"]:
        pub_ctrl(key, P_STY)


# ----------------------------------------------------------------------------
# Serialización a .setting
# ----------------------------------------------------------------------------
def emit_input(v) -> str:
    if isinstance(v, C):
        return "Input { SourceOp = %s, Source = %s, }" % (lua_str(v.op), lua_str(v.source))
    if isinstance(v, E):
        parts = []
        if v.value is not None:
            parts.append("Value = %s," % lua_val(v.value))
        parts.append("Expression = %s," % lua_str(v.expr))
        return "Input { " + " ".join(parts) + " }"
    if isinstance(v, V):
        return "Input { Value = %s, }" % lua_val(v.value)
    raise TypeError(v)


def emit() -> str:
    out = []
    w = out.append
    w("{")
    w("\tTools = ordered() {")
    w("\t\t%s = MacroOperator {" % MACRO_NAME)
    w("\t\t\tCtrlWZoom = false,")
    w("\t\t\tNameSet = true,")
    w("\t\t\tInputs = ordered() {")
    w("\t\t\t\tMainInput1 = InstanceInput {")
    w("\t\t\t\t\tSourceOp = \"InRouter\",")
    w("\t\t\t\t\tSource = \"Input\",")
    w("\t\t\t\t},")
    for i, d in enumerate(INSTANCE_INPUTS, start=1):
        w("\t\t\t\tInput%d = InstanceInput {" % i)
        for k, v in d.items():
            w("\t\t\t\t\t%s = %s," % (k, lua_val(v)))
        w("\t\t\t\t},")
    w("\t\t\t},")
    w("\t\t\tOutputs = {")
    w("\t\t\t\tMainOutput1 = InstanceOutput {")
    w("\t\t\t\t\tSourceOp = \"MrgOut\",")
    w("\t\t\t\t\tSource = \"Output\",")
    w("\t\t\t\t},")
    w("\t\t\t},")
    w("\t\t\tViewInfo = GroupInfo { Pos = { 0, 0 }, },")
    w("\t\t\tTools = ordered() {")
    for t in TOOLS.values():
        w("\t\t\t\t%s = %s {" % (t.name, t.kind))
        w("\t\t\t\t\tCtrlWZoom = false,")
        if t.kind != "PipeRouter" or t.inputs:
            w("\t\t\t\t\tInputs = {")
            for k, v in t.inputs.items():
                w("\t\t\t\t\t\t%s = %s," % (k, emit_input(v)))
            w("\t\t\t\t\t},")
        w("\t\t\t\t\tViewInfo = OperatorInfo { Pos = { %d, %d } },"
          % (t.pos[0] * 110, t.pos[1] * 66))
        if t.user_controls:
            w("\t\t\t\t\tUserControls = ordered() {")
            for k, d in t.user_controls.items():
                w("\t\t\t\t\t\t%s = %s," % (k, lua_val(d, 6)))
            w("\t\t\t\t\t},")
        w("\t\t\t\t},")
    w("\t\t\t},")
    w("\t\t},")
    w("\t},")
    w("\tActiveTool = \"%s\"" % MACRO_NAME)
    w("}")
    return "\n".join(out) + "\n"


# Variantes que se instalan como efectos separados (mismo motor, otros valores por defecto)
VARIANTS = OrderedDict([
    ("CineFrame HUD", {}),
    ("CineFrame HUD Clean", {"ShowTint": 0, "LineT": 0.0014, "BattLevel": 62}),
    ("CineFrame HUD Vertical", {"WinShape": 1, "WinW": 0.9, "WinY": 0.5, "BgMode": 1,
                                "TextScale": 1.25, "BattScale": 1.2}),
    ("CineFrame HUD Minimal", {"ShowTint": 0, "ShowBatt": 0, "ShowEv": 0, "RecMode": 1,
                               "WinW": 0.86, "WinH": 0.72, "TextScale": 1.15}),
])
DRFX_FOLDER = "Edit/Effects/CineFrame HUD/"


def apply_overrides(overrides):
    ctrl = TOOLS["Ctrl"]
    for key, val in overrides.items():
        uc = ctrl.user_controls[key]
        uc["INP_Default"] = val
        for d in INSTANCE_INPUTS:
            if d["SourceOp"] == "Ctrl" and d["Source"] == key:
                d["Default"] = val


def build_variant(title, overrides):
    global MACRO_NAME
    MACRO_NAME = title.replace(" ", "")
    build()
    apply_overrides(overrides)
    return emit()


LANGS = ("es", "en")


def drfx_path(lang):
    return os.path.join(ROOT, "CineFrame-HUD-%s.drfx" % lang.upper())


def main():
    from i18n import localize
    texts = OrderedDict((title, build_variant(title, ov)) for title, ov in VARIANTS.items())
    with open(SETTING_FILE, "w", encoding="utf-8") as f:
        f.write(texts["CineFrame HUD"])
    for lang in LANGS:
        preset_dir = os.path.join(ROOT, "presets", lang)
        os.makedirs(preset_dir, exist_ok=True)
        # .drfx = zip con la estructura de Templates (Resolve 18+ lo instala con doble clic)
        with zipfile.ZipFile(drfx_path(lang), "w", zipfile.ZIP_DEFLATED) as z:
            for title, text in texts.items():
                text = localize(text, lang)
                with open(os.path.join(preset_dir, title + ".setting"), "w", encoding="utf-8") as f:
                    f.write(text)
                z.writestr(DRFX_FOLDER + title + ".setting", text)
    build_variant("CineFrame HUD", {})  # deja el grafo principal cargado para las pruebas
    print("OK: %d nodos, %d controles publicados, %d variantes x %d idiomas"
          % (len(TOOLS), len(INSTANCE_INPUTS), len(texts), len(LANGS)))
    print(" ->", SETTING_FILE)
    for lang in LANGS:
        print(" ->", drfx_path(lang))


if __name__ == "__main__":
    main()
