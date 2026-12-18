#!/bin/bash
# Instala CineFrame HUD como Efecto de Fusion en DaVinci Resolve (macOS).
# Doble clic en este archivo (o ejecútalo en Terminal) y reinicia Resolve.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE/../CineFrame HUD.setting"
DEST="$HOME/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Templates/Edit/Effects/CineFrame"
mkdir -p "$DEST"
cp "$SRC" "$DEST/"
echo "Instalado en: $DEST"
echo "Reinicia DaVinci Resolve. Lo encontrarás en Effects > Toolbox/Effects > CineFrame > CineFrame HUD."
