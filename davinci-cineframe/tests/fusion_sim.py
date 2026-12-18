#!/usr/bin/env python3
"""
Simulador de laboratorio para la macro "CineFrame HUD".

No es Fusion: es un entorno controlado que
  1. carga el .setting tal cual con LuaJIT (el mismo dialecto Lua que usa Fusion),
  2. evalúa TODAS las expresiones con un entorno que imita al de Fusion
     (referencias Nodo.Input, Point(), Text(), iif(), time, comp),
  3. ejecuta el grafo de nodos (Background, Scale, Transform, Merge, Text+, Blur,
     PipeRouter) con numpy/PIL para obtener una imagen de previsualización.

Supuestos de semántica (documentados en el README):
  * Text+  : em de la fuente = Size * ancho_de_imagen * K_REAL, anclaje inferior = línea base.
  * Scale  : XSize/YSize multiplican el tamaño en píxeles (LockXY = 0).
  * Merge  : el foreground se coloca a su tamaño nativo centrado en Center.
  * Transform: escala X = Size * Aspect, escala Y = Size.
"""
from __future__ import annotations

import math
import os

import numpy as np
from lupa import luajit21 as lupa_mod
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = "/usr/share/fonts/truetype/open-sans"
FONT_FILES = {
    ("open sans", "regular"): "OpenSans-Regular.ttf",
    ("open sans", "semibold"): "OpenSans-Semibold.ttf",
    ("open sans", "bold"): "OpenSans-Bold.ttf",
    ("open sans", "light"): "OpenSans-Light.ttf",
}

LUA_ENGINE = r"""
local SET, MACRO_NAME = ...
local macro = SET.Tools[MACRO_NAME]
local tools = macro.Tools
local E = {}
E.tools = tools
E.overrides = {}
E.time = 0
E.comp = nil
E.errors = {}
E.textstrings = false   -- si true, las entradas de texto devuelven string plano en vez de objeto Text
-- Cómo se entregan los objetos Text al leer una entrada de texto desde una expresión:
--   "table"  : tabla Lua con .Value
--   "cdata"  : objeto FFI de LuaJIT con .Value (type(v) == "cdata", como objetos nativos)
--   "opaque" : objeto del que NO se puede leer el texto (peor caso: la medición falla)
E.textmode = "table"
local ffi = require("ffi")
ffi.cdef("typedef struct { int id; } FuTextSim;")
local cstore, cid = {}, 0
local CText = ffi.metatype("FuTextSim", {__index = function(c, k)
  if k == "Value" then return cstore[c.id] end
  error("no field " .. tostring(k))
end})
local OpaqueMT = {__index = function() error("opaque") end, __tostring = function() return "Text: 0x7f00dead" end}

local TextMT = {}
TextMT.__index = TextMT
TextMT.__tostring = function(t) return t.Value end
local function Text(s) return setmetatable({Value = tostring(s or ""), __text = true}, TextMT) end
local PointMT = {}
local function Point(x, y) return setmetatable({X = x, Y = y, __point = true}, PointMT) end
local function iif(c, a, b) if c and c ~= 0 then return a end return b end

local TEXT_INPUTS = {StyledText = true, Font = true, Style = true}
local function is_text(tname, key)
  local t = tools[tname]
  local uc = t.UserControls and t.UserControls[key]
  if uc then return uc.LINKID_DataType == "Text" end
  return TEXT_INPUTS[key] == true
end

local cache, stack = {}, {}
local getv

local function proxy(tname)
  return setmetatable({}, {__index = function(_, key) return getv(tname, key) end})
end

local env = setmetatable({}, {__index = function(_, k)
  if k == "time" then return E.time end
  if k == "comp" then return E.comp end
  if tools[k] then return proxy(k) end
  if k == "Point" then return Point end
  if k == "Text" then return Text end
  if k == "iif" then return iif end
  return _G[k]
end})

local compiled = {}
local function compile(expr, label)
  local f = compiled[expr]
  if f then return f end
  local code
  if expr:sub(1, 1) == ":" then code = expr:sub(2) else code = "return " .. expr end
  local fn, err = loadstring(code, label)
  if not fn then error("SYNTAX " .. label .. ": " .. tostring(err)) end
  setfenv(fn, env)
  compiled[expr] = fn
  return fn
end

local function as_mode(v)
  local s = v
  if type(v) == "table" and rawget(v, "__text") then
    if E.textstrings then return v end
    s = rawget(v, "Value")
  end
  if type(s) ~= "string" then return v end
  if E.textstrings then return s end
  if E.textmode == "cdata" then cid = cid + 1 cstore[cid] = s return CText(cid) end
  if E.textmode == "opaque" then return setmetatable({__opaque = s}, OpaqueMT) end
  return Text(s)
end
local function wrap(tname, key, v)
  if v == nil then return nil end
  if is_text(tname, key) then return as_mode(v) end
  if type(v) == "table" and not rawget(v, "__point") and not rawget(v, "__text") and rawget(v, 1) and rawget(v, 2) then return Point(v[1], v[2]) end
  return v
end

getv = function(tname, key)
  local id = tname .. "." .. key
  if cache[id] ~= nil then return cache[id] end
  if stack[id] then error("CYCLE at " .. id) end
  local t = tools[tname]
  if not t then error("unknown tool " .. tname) end
  local ov = E.overrides[tname] and E.overrides[tname][key]
  local inp = t.Inputs and t.Inputs[key]
  local v
  if ov ~= nil then
    v = ov
  elseif inp and inp.Expression then
    stack[id] = true
    local ok, r = pcall(compile(inp.Expression, id))
    stack[id] = nil
    if not ok then error("EXPR " .. id .. ": " .. tostring(r), 0) end
    v = r
  elseif inp and inp.Value ~= nil then
    v = inp.Value
  else
    local uc = t.UserControls and t.UserControls[key]
    if uc then v = uc.INP_Default end
  end
  v = wrap(tname, key, v)
  if v ~= nil then cache[id] = v end
  return v
end

function E.reset() cache = {} end
function E.get(tname, key)
  local v = getv(tname, key)
  if type(v) == "cdata" then v = Text(v.Value) end
  if type(v) == "table" and rawget(v, "__opaque") then v = Text(rawget(v, "__opaque")) end
  if type(v) == "table" and rawget(v, "__point") then return {kind = "point", x = v.X, y = v.Y} end
  if type(v) == "table" and rawget(v, "__text") then return {kind = "text", s = v.Value} end
  if type(v) == "string" then return {kind = "string", s = v} end
  if type(v) == "number" or type(v) == "boolean" then return {kind = "number", n = tonumber(v) or (v and 1 or 0)} end
  if v == nil then return {kind = "nil"} end
  return {kind = type(v)}
end
function E.set(tname, key, v)
  E.overrides[tname] = E.overrides[tname] or {}
  E.overrides[tname][key] = v
  cache = {}
end
function E.clear() E.overrides = {} cache = {} end
function E.setcomp(w, h)
  if w then
    E.comp = {GetPrefs = function(self, k)
      if k == "Comp.FrameFormat.Width" then return w end
      if k == "Comp.FrameFormat.Height" then return h end
    end}
  else
    E.comp = nil
  end
  cache = {}
end
function E.settime(t) E.time = t cache = {} end
return E
"""

LUA_LOADER = r"""
local src = ...
local ctors = {}
local G = setmetatable({}, {__index = function(_, k)
  if k == "ordered" then return function() return function(t) return t end end end
  if k == "FuID" then return function(t) return t[1] end end
  return function(t) if type(t) == "table" then t.__ctor = k end ctors[k] = true return t end
end})
local fn, err = loadstring("return " .. src, "setting")
if not fn then error(err) end
setfenv(fn, G)
local ok, res = pcall(fn)
if not ok then error(res) end
return res, ctors
"""


def lua_to_py(obj):
    """Convierte tablas Lua a dict/list de Python (recursivo)."""
    if lupa_mod.lua_type(obj) == "table":
        keys = list(obj.keys())
        if keys and all(isinstance(k, int) for k in keys):
            return [lua_to_py(obj[k]) for k in sorted(keys)]
        return {k: lua_to_py(obj[k]) for k in keys}
    return obj


class Macro:
    def __init__(self, path, macro_name="CineFrameHUD"):
        self.path = path
        self.src = open(path, encoding="utf-8").read()
        self.L = lupa_mod.LuaRuntime(unpack_returned_tuples=True)
        setting, ctors = self.L.execute(LUA_LOADER, self.src)
        self.setting = setting
        self.ctors = set(lua_to_py(ctors).keys()) if ctors else set()
        self.name = macro_name
        self.macro = setting["Tools"][macro_name]
        self.E = self.L.execute(LUA_ENGINE, setting, macro_name)
        self.tools = {}
        for name in list(self.macro["Tools"].keys()):
            t = self.macro["Tools"][name]
            self.tools[name] = {
                "kind": t["__ctor"],
                "inputs": lua_to_py(t["Inputs"]) if t["Inputs"] else {},
                "uc": lua_to_py(t["UserControls"]) if t["UserControls"] else {},
            }
        self.instance_inputs = lua_to_py(self.macro["Inputs"])
        self.outputs = lua_to_py(self.macro["Outputs"])

    # --- evaluación -------------------------------------------------------
    def get(self, tool, key):
        r = self.E.get(tool, key)
        kind = r["kind"]
        if kind == "point":
            return (float(r["x"]), float(r["y"]))
        if kind == "number":
            return float(r["n"])
        if kind in ("text", "string"):
            return str(r["s"])
        if kind == "nil":
            return None
        raise TypeError("%s.%s -> %s" % (tool, key, kind))

    def kind(self, tool, key):
        return self.E.get(tool, key)["kind"]

    def set(self, tool, key, value):
        self.E.set(tool, key, value)

    def clear(self):
        self.E.clear()

    def set_frame(self, w, h, comp_available=True):
        self.E.setcomp(w if comp_available else None, h)

    def set_time(self, t):
        self.E.settime(t)


# ----------------------------------------------------------------------------
# Renderizador
# ----------------------------------------------------------------------------
class Renderer:
    K_REAL = 1.0  # supuesto: em = Size * ancho

    def __init__(self, macro: Macro, W: int, H: int, footage: np.ndarray):
        self.m = macro
        self.W, self.H = W, H
        self.footage = footage
        self.memo = {}
        self._fonts = {}

    def font(self, family, style, px):
        key = (family.lower(), style.lower())
        f = FONT_FILES.get(key, FONT_FILES[("open sans", "regular")])
        px = max(1, int(round(px)))
        k2 = (f, px)
        if k2 not in self._fonts:
            self._fonts[k2] = ImageFont.truetype(os.path.join(FONT_DIR, f), px)
        return self._fonts[k2]

    def num(self, tool, key, default):
        v = self.m.get(tool, key)
        return default if v is None else v

    def pt(self, tool, key, default=(0.5, 0.5)):
        v = self.m.get(tool, key)
        return default if v is None else v

    def conn(self, tool, key):
        inp = self.m.tools[tool]["inputs"].get(key)
        if isinstance(inp, dict) and "SourceOp" in inp:
            return self.render(inp["SourceOp"])
        return None

    def render(self, name):
        if name in self.memo:
            return self.memo[name]
        kind = self.m.tools[name]["kind"]
        fn = getattr(self, "r_" + kind)
        img = fn(name)
        self.memo[name] = img
        return img

    # --- nodos -------------------------------------------------------------
    def blank(self, w=None, h=None):
        return np.zeros(((h or self.H), (w or self.W), 4), np.float32)

    def r_PipeRouter(self, name):
        return self.footage.copy()

    def r_Background(self, name):
        r = self.num(name, "TopLeftRed", 0.0)
        g = self.num(name, "TopLeftGreen", 0.0)
        b = self.num(name, "TopLeftBlue", 0.0)
        a = self.num(name, "TopLeftAlpha", 1.0)
        img = self.blank()
        img[...] = (r * a, g * a, b * a, a)
        return img

    def r_Blur(self, name):
        src = self.conn(name, "Input")
        size = self.num(name, "XBlurSize", 0.0)
        if size <= 0:
            return src
        rad = size * self.W / 1920.0 * 0.6
        out = np.empty_like(src)
        for c in range(4):
            im = Image.fromarray((np.clip(src[..., c], 0, 1) * 255).astype(np.uint8), "L")
            out[..., c] = np.asarray(im.filter(ImageFilter.GaussianBlur(rad)), np.float32) / 255.0
        return out

    def r_Scale(self, name):
        src = self.conn(name, "Input")
        xs = self.num(name, "XSize", 1.0)
        lock = self.num(name, "LockXY", 1.0)
        ys = xs if lock else self.num(name, "YSize", 1.0)
        h, w = src.shape[:2]
        nw, nh = max(1, int(round(w * xs))), max(1, int(round(h * ys)))
        out = np.empty((nh, nw, 4), np.float32)
        for c in range(4):
            out[..., c] = np.asarray(Image.fromarray(src[..., c], "F").resize((nw, nh), Image.BILINEAR))
        return out

    def r_Transform(self, name):
        src = self.conn(name, "Input")
        h, w = src.shape[:2]
        cx, cy = self.pt(name, "Center")
        S = self.num(name, "Size", 1.0)
        a = self.num(name, "Aspect", 1.0)
        ang = math.radians(self.num(name, "Angle", 0.0))
        fh = self.num(name, "FlipHoriz", 0.0) > 0.5
        fv = self.num(name, "FlipVert", 0.0) > 0.5
        sx, sy = S * a, S
        if fh:
            sx = -sx
        if fv:
            sy = -sy
        # coordenadas en píxeles con y hacia arriba; mapa inverso salida -> fuente
        ox, oy = cx * w, cy * h
        px, py = w / 2.0, h / 2.0
        ca, sa = math.cos(ang), math.sin(ang)
        # fuente = pivot + Sinv * Rinv * (q - o)
        # en coords de imagen (y hacia abajo) convertimos: Y = h - y
        # construimos la matriz afín para PIL (salida -> entrada) en coords y-abajo
        # q_down = (X, Yd) ; q_up = (X, h - Yd)
        # d = q_up - o ; r = Rinv d ; s = r / (sx, sy) ; src_up = p + s ; src_down = (src_up.x, h - src_up.y)
        a11, a12 = ca / sx, sa / sx
        a21, a22 = -sa / sy, ca / sy
        # src_up.x = px + a11*(X-ox) + a12*((h-Yd)-oy)
        # src_up.y = py + a21*(X-ox) + a22*((h-Yd)-oy)
        # src_down.y = h - src_up.y
        A = a11
        B = -a12
        Cc = px - a11 * ox + a12 * (h - oy)
        D = -a21
        Ee = a22
        F = h - (py - a21 * ox + a22 * (h - oy))
        out = np.empty_like(src)
        for c in range(4):
            im = Image.fromarray(src[..., c], "F").transform((w, h), Image.AFFINE, (A, B, Cc, D, Ee, F),
                                                               resample=Image.BILINEAR, fillcolor=0)
            out[..., c] = np.asarray(im)
        return out

    def mask_for(self, tool, key, w, h):
        inp = self.m.tools[tool]["inputs"].get(key)
        if not (isinstance(inp, dict) and "SourceOp" in inp):
            return None
        src = inp["SourceOp"]
        if self.m.tools[src]["kind"] == "EllipseMask":
            return self.ellipse(src, w, h)
        return self.render(src)

    def ellipse(self, name, w, h):
        """Máscara elíptica a la resolución de la imagen a la que se aplica (tamaños relativos al ancho)."""
        cx, cy = self.pt(name, "Center")
        mw = self.num(name, "Width", 0.5) * w
        mh = self.num(name, "Height", 0.5) * w
        ss = 4
        yy, xx = np.mgrid[0:h * ss, 0:w * ss].astype(np.float32)
        xx = (xx + 0.5) / ss
        yy = (yy + 0.5) / ss
        inside = (((xx - cx * w) / (mw / 2)) ** 2 + ((yy - (1 - cy) * h) / (mh / 2)) ** 2) <= 1.0
        a = inside.reshape(h, ss, w, ss).mean(axis=(1, 3)).astype(np.float32)
        out = np.zeros((h, w, 4), np.float32)
        out[..., 3] = a
        return out

    def r_Merge(self, name):
        bg = self.conn(name, "Background")
        fg = self.conn(name, "Foreground")
        mask = self.mask_for(name, "EffectMask", bg.shape[1], bg.shape[0])
        if fg is None:
            return bg
        H, W = bg.shape[:2]
        fh, fw = fg.shape[:2]
        cx, cy = self.pt(name, "Center")
        blend = self.num(name, "Blend", 1.0)
        inv = self.num(name, "ApplyMaskInverted", 0.0) > 0.5
        layer = np.zeros_like(bg)
        x0 = int(round(cx * W - fw / 2.0))
        y0 = int(round((1 - cy) * H - fh / 2.0))
        xa, ya = max(0, x0), max(0, y0)
        xb, yb = min(W, x0 + fw), min(H, y0 + fh)
        if xb > xa and yb > ya:
            layer[ya:yb, xa:xb] = fg[ya - y0:yb - y0, xa - x0:xb - x0]
        over = layer + bg * (1.0 - layer[..., 3:4])
        res = bg + (over - bg) * blend
        if mask is not None:
            m = mask[..., 3:4]
            if inv:
                m = 1.0 - m
            res = bg + (res - bg) * m
        return res

    def r_TextPlus(self, name):
        txt = self.m.get(name, "StyledText") or ""
        img = self.blank()
        if not txt:
            return img
        size = self.num(name, "Size", 0.08)
        fam = self.m.get(name, "Font") or "Open Sans"
        sty = self.m.get(name, "Style") or "Regular"
        cx, cy = self.pt(name, "Center")
        ha = int(self.num(name, "HorizontalLeftCenterRight", 0))
        va = int(self.num(name, "VerticalTopCenterBottom", 0))
        rgba = [self.num(name, k, 1.0) for k in ("Red1", "Green1", "Blue1", "Alpha1")]
        font = self.font(fam, sty, size * self.W * self.K_REAL)
        anchor = {-1: "l", 0: "m", 1: "r"}[ha] + {-1: "a", 0: "m", 1: "s"}[va]
        layer = Image.new("L", (self.W, self.H), 0)
        ImageDraw.Draw(layer).text((cx * self.W, (1 - cy) * self.H), txt, font=font, fill=255, anchor=anchor)
        a = np.asarray(layer, np.float32)[..., None] / 255.0 * rgba[3]
        img[...] = np.concatenate([a * rgba[0], a * rgba[1], a * rgba[2], a], axis=2)
        return img


def to_png(img: np.ndarray, path: str):
    rgb = np.clip(img[..., :3], 0, 1)
    Image.fromarray((rgb * 255 + 0.5).astype(np.uint8), "RGB").save(path)


def load_footage(path, W, H):
    """Carga una imagen y la recorta/escala a WxH (como haría el timeline)."""
    im = Image.open(path).convert("RGB")
    iw, ih = im.size
    s = max(W / iw, H / ih)
    im = im.resize((max(W, int(round(iw * s))), max(H, int(round(ih * s)))), Image.LANCZOS)
    l = (im.size[0] - W) // 2
    t = (im.size[1] - H) // 2
    im = im.crop((l, t, l + W, t + H))
    arr = np.asarray(im, np.float32) / 255.0
    return np.concatenate([arr, np.ones((H, W, 1), np.float32)], axis=2)


def synthetic_footage(W, H, seed=3):
    """Imagen sintética 'ciudad de noche' para pruebas sin material de terceros."""
    rng = np.random.default_rng(seed)
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    base = np.zeros((H, W, 3), np.float32)
    base[..., 0] = 0.05 + 0.10 * y
    base[..., 1] = 0.06 + 0.05 * y
    base[..., 2] = 0.10 + 0.04 * (1 - y)
    im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im)
    # edificios
    for i in range(26):
        bx = int(rng.uniform(0, W))
        bw = int(rng.uniform(0.03, 0.09) * W)
        bh = int(rng.uniform(0.25, 0.75) * H)
        col = tuple(int(c) for c in rng.uniform(8, 30, 3))
        d.rectangle([bx, H - bh, bx + bw, H], fill=col)
        for _ in range(int(bw * bh / 900)):
            wx = bx + int(rng.uniform(0, bw))
            wy = H - int(rng.uniform(0, bh))
            if rng.random() < 0.5:
                c = (255, int(rng.uniform(170, 230)), int(rng.uniform(90, 160)))
                d.rectangle([wx, wy, wx + max(2, W // 500), wy + max(2, H // 300)], fill=c)
    # luces rojas (reflejos de buses)
    for _ in range(60):
        lx, ly = rng.uniform(0, W), rng.uniform(0.6, 1.0) * H
        r = rng.uniform(2, 9) * W / 1920
        d.ellipse([lx - r, ly - r * 3, lx + r, ly + r * 3], fill=(230, 40, 35))
    im = im.filter(ImageFilter.GaussianBlur(1.2 * W / 1920))
    arr = np.asarray(im, np.float32) / 255.0
    return np.concatenate([arr, np.ones((H, W, 1), np.float32)], axis=2)
