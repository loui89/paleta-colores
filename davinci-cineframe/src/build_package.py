"""Arma el paquete de venta de CineFrame HUD.

    python3 src/build_package.py            # todo
    python3 src/build_package.py --fast     # sin volver a generar GIFs si ya existen

Salida en dist/:
    CineFrame-HUD-v1.0.zip       lo que descarga el cliente
    CineFrame-HUD-Tienda.zip     ficha de tienda, portadas y demo para publicar
"""
from __future__ import annotations

import os
import shutil
import sys
import zipfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import build_macro  # noqa: E402
import docs_content as DC  # noqa: E402
import gif_scenes  # noqa: E402
from fusion_sim import Macro, Renderer, load_footage  # noqa: E402

DIST = os.path.join(ROOT, "dist")
WORK = os.path.join(DIST, "_work")
NAME = "CineFrame-HUD-v%s" % DC.VERSION
PKG = os.path.join(DIST, NAME)
SHOP = os.path.join(DIST, "CineFrame-HUD-Tienda")
FOOT_169 = os.path.join(ROOT, "assets", "road_source.jpg")
FOOT_916 = os.path.join(ROOT, "assets", "road_916.jpg")

FOLDERS = {
    "es": {"dir": "Español", "manual": "Instalacion-manual", "guide": "Guia-CineFrame-HUD.pdf",
           "license": "LICENCIA.txt", "gif_i": "como-instalar.gif", "gif_a": "como-aplicar.gif"},
    "en": {"dir": "English", "manual": "Manual-install", "guide": "Guide-CineFrame-HUD.pdf",
           "license": "LICENSE.txt", "gif_i": "how-to-install.gif", "gif_a": "how-to-apply.gif"},
}


def preset(lang, title):
    return os.path.join(ROOT, "presets", lang, title + ".setting")


def render_variant(title, w, h, footage, path, **ctrl):
    m = Macro(preset("es", title), title.replace(" ", ""))
    m.set_frame(w, h)
    m.set("Ctrl", "TcManual", "18:42:07:00")
    for k, v in ctrl.items():
        m.set("Ctrl", k, v)
    m.set_time(31)
    a = Renderer(m, w, h, load_footage(footage, w, h)).render("MrgOut")
    Image.fromarray((np.clip(a[..., :3], 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=92)
    return path


def make_previews(out):
    os.makedirs(out, exist_ok=True)
    jobs = [
        ("CineFrame HUD", 1920, 1080, FOOT_169, "01-CineFrame-HUD-16x9.jpg", {}),
        ("CineFrame HUD Clean", 1920, 1080, FOOT_169, "02-CineFrame-HUD-Clean-16x9.jpg", {"BattLevel": 62}),
        ("CineFrame HUD Minimal", 1920, 1080, FOOT_169, "03-CineFrame-HUD-Minimal-16x9.jpg", {}),
        ("CineFrame HUD Vertical", 1080, 1920, FOOT_916, "04-CineFrame-HUD-Vertical-9x16.jpg", {}),
        ("CineFrame HUD", 1080, 1920, FOOT_916, "05-CineFrame-HUD-9x16.jpg", {"WinY": 0.5}),
    ]
    paths = []
    for title, w, h, foot, name, ctrl in jobs:
        print("   preview", name)
        paths.append(render_variant(title, w, h, foot, os.path.join(out, name), **ctrl))
    return paths


def make_gifs(fast=False):
    os.makedirs(WORK, exist_ok=True)
    out = {}
    for lang, f in FOLDERS.items():
        gi = os.path.join(WORK, lang + "_" + f["gif_i"])
        ga = os.path.join(WORK, lang + "_" + f["gif_a"])
        if not (fast and os.path.exists(gi)):
            print("   GIF", os.path.basename(gi))
            gif_scenes.install_gif(lang, gi)
        if not (fast and os.path.exists(ga)):
            print("   GIF", os.path.basename(ga))
            gif_scenes.apply_gif(lang, ga, preset(lang, "CineFrame HUD Vertical"), FOOT_916)
        out[lang] = (gi, ga)
    demo = os.path.join(WORK, "demo-9x16.gif")
    if not (fast and os.path.exists(demo)):
        print("   GIF demo-9x16.gif")
        gif_scenes.demo_gif(demo, preset("es", "CineFrame HUD Vertical"), FOOT_916)
    out["demo"] = demo
    return out


CSS = """
@page { size: A4; }
* { box-sizing: border-box; }
body { font-family: 'Inter', 'Open Sans', sans-serif; color: #1d1f24; font-size: 10.5pt; line-height: 1.5; }
.cover { height: 258mm; page-break-after: always; background: #0c0d10; color: #fff; padding: 13mm;
         border-radius: 4mm; display: flex; flex-direction: column; gap: 6mm; }
.cover h1 { font-size: 34pt; margin: 3mm 0 0; letter-spacing: -0.5pt; }
.cover .sub { font-size: 12.5pt; color: #c4c8d0; margin: 1mm 0 0; }
.cover img { border-radius: 2mm; display: block; }
.cover .row { display: flex; gap: 5mm; align-items: flex-end; }
.cover .hl { flex: 1; font-size: 9.6pt; white-space: nowrap; color: #d6d9df; line-height: 1.9; }
.cover .hl b { color: #fff; }
.cover .tag { display: inline-block; background: #e5484d; color: #fff; font-weight: 600; font-size: 10pt;
              padding: 1.2mm 3mm; border-radius: 1.5mm; }
.toc { page-break-after: always; }
.toc h2 { margin-top: 0; }
.toc ol { font-size: 12pt; line-height: 2; }
h2 { font-size: 17pt; margin: 9mm 0 3mm; padding-bottom: 1.5mm; border-bottom: 0.6mm solid #e5484d; }
h3 { font-size: 12pt; margin: 5mm 0 1.5mm; }
h2, h3 { break-after: avoid; }
table, img, .note, ol, ul { break-inside: avoid; }
table { border-collapse: collapse; width: 100%; margin: 2mm 0; }
td { border-bottom: 0.2mm solid #e1e3e8; padding: 1.8mm 2mm; vertical-align: top; }
td:first-child { width: 34%; }
code { font-family: 'DejaVu Sans Mono', monospace; font-size: 8.8pt; background: #f1f2f5; padding: 0.3mm 1.2mm;
       border-radius: 1mm; word-break: break-all; }
.note { background: #f6f7f9; border-left: 1mm solid #e5484d; padding: 2mm 3mm; border-radius: 1mm; }
img.gif { width: 100%; border-radius: 2mm; margin: 2mm 0; }
.shots { display: flex; gap: 3mm; margin-top: 3mm; }
.shots img { border-radius: 2mm; }
footer { font-size: 8pt; color: #8a8f99; margin-top: 10mm; }
"""


def gif_still(gif, path, frac):
    im = Image.open(gif)
    im.seek(int(frac * (im.n_frames - 1)))
    im.convert("RGB").save(path, quality=90)
    return path


def make_guide(lang, gifs, previews, out_pdf):
    g = DC.GUIDE[lang]
    gi, ga = gifs[lang]
    # en el PDF van cuadros fijos de los GIF (un PDF no anima)
    si = gif_still(gi, os.path.join(WORK, lang + "_still_install.jpg"), 0.62)
    sa = gif_still(ga, os.path.join(WORK, lang + "_still_apply.jpg"), 0.80)
    body = []
    for i, (h, html) in enumerate(g["sections"]):
        html = html.replace("{gif_install}", "file://" + si).replace("{gif_apply}", "file://" + sa)
        body.append('<section><h2>%d. %s</h2>%s</section>' % (i + 1, h, html))
        if i == 0:
            body.append('<div class="shots"><img style="width:49%%" src="file://%s"><img style="width:49%%" '
                        'src="file://%s"></div>' % (previews[1], previews[2]))
    toc = "".join("<li>%s</li>" % h for h, _ in g["sections"])
    html = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>%s</style></head><body>
<div class="cover"><div><span class="tag">DaVinci Resolve · Fusion</span>
<h1>CineFrame HUD</h1><div class="sub">%s<br>%s · v%s</div></div>
<img src="{hero}" style="width:100%%">
<div class="row"><img src="{v1}" style="height:80mm"><img src="{v2}" style="height:80mm">
<div class="hl">{hl}</div></div></div>
<div class="toc"><h2>%s</h2><ol>%s</ol></div>
%s
<footer>%s</footer></body></html>""" % (CSS, g["subtitle"], g["title"],
                                         DC.VERSION, g["toc"], toc, "\n".join(body), g["footer"] % DC.VERSION)
    html = (html.replace("{hero}", "file://" + previews[0]).replace("{v1}", "file://" + previews[3])
            .replace("{v2}", "file://" + previews[4]).replace("{hl}", g["highlights"]))
    tmp = os.path.join(WORK, "guide_%s.html" % lang)
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(html)
    html_to_pdf(tmp, out_pdf)


PDF_JS = r"""
const { chromium } = require('playwright');
(async () => {
  const [src, out] = process.argv.slice(1);
  const b = await chromium.launch();
  const page = await b.newPage();
  await page.goto('file://' + src, { waitUntil: 'networkidle' });
  await page.pdf({ path: out, format: 'A4', printBackground: true, displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:7pt;color:#999;width:100%;text-align:center;">CineFrame HUD · <span class="pageNumber"></span></div>',
    margin: { top: '16mm', bottom: '18mm', left: '16mm', right: '16mm' } });
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
"""


def html_to_pdf(src, out):
    """HTML -> PDF con Chromium (Playwright para Node)."""
    import subprocess
    subprocess.run(["node", "-e", PDF_JS, src, out], check=True)


def zipdir(src, dst):
    if os.path.exists(dst):
        os.remove(dst)
    base = os.path.basename(src)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(src):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                z.write(full, os.path.join(base, os.path.relpath(full, src)))


def main():
    fast = "--fast" in sys.argv
    print("== Efectos")
    build_macro.main()
    for d in (PKG, SHOP):
        shutil.rmtree(d, ignore_errors=True)
    os.makedirs(WORK, exist_ok=True)
    print("== Previews")
    prev_dir = os.path.join(PKG, "Previews")
    previews = make_previews(prev_dir)
    print("== GIFs")
    gifs = make_gifs(fast)
    for lang, f in FOLDERS.items():
        print("== Carpeta", f["dir"])
        d = os.path.join(PKG, f["dir"])
        os.makedirs(os.path.join(d, f["manual"]), exist_ok=True)
        os.makedirs(os.path.join(d, "GIFs"), exist_ok=True)
        shutil.copy(build_macro.drfx_path(lang), d)
        for title in build_macro.VARIANTS:
            shutil.copy(preset(lang, title), os.path.join(d, f["manual"]))
        shutil.copy(gifs[lang][0], os.path.join(d, "GIFs", f["gif_i"]))
        shutil.copy(gifs[lang][1], os.path.join(d, "GIFs", f["gif_a"]))
        with open(os.path.join(d, f["license"]), "w", encoding="utf-8", newline="\r\n") as fh:
            fh.write(DC.LICENSE[lang] % {"v": DC.VERSION})
        make_guide(lang, gifs, previews, os.path.join(d, f["guide"]))
    shutil.copy(gifs["demo"], os.path.join(prev_dir, "demo-9x16.gif"))
    with open(os.path.join(PKG, "LEEME - README.txt"), "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write(DC.README_TXT % {"v": DC.VERSION})
    print("== Material de tienda")
    os.makedirs(SHOP, exist_ok=True)
    for lang in ("es", "en"):
        with open(os.path.join(SHOP, "ficha-tienda-%s.txt" % lang), "w", encoding="utf-8", newline="\r\n") as fh:
            fh.write(DC.LISTING[lang])
    for p in previews:
        shutil.copy(p, SHOP)
    shutil.copy(gifs["demo"], os.path.join(SHOP, "demo-9x16.gif"))
    for lang, f in FOLDERS.items():
        shutil.copy(gifs[lang][0], os.path.join(SHOP, f["gif_i"]))
        shutil.copy(gifs[lang][1], os.path.join(SHOP, f["gif_a"]))
    zipdir(PKG, os.path.join(DIST, NAME + ".zip"))
    zipdir(SHOP, os.path.join(DIST, "CineFrame-HUD-Tienda.zip"))
    for fn in sorted(os.listdir(DIST)):
        p = os.path.join(DIST, fn)
        if os.path.isfile(p):
            print(" -> %s (%.1f MB)" % (p, os.path.getsize(p) / 1e6))


if __name__ == "__main__":
    main()
