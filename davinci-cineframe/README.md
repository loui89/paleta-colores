# CineFrame HUD para DaVinci Resolve

Un efecto para DaVinci Resolve que pone sobre tu clip un **marco tipo visor de cámara**, con los datos de cómo se grabó la toma: LENS, SHUTTER, ISO, WB, IRIS, FPS, EV, REC con timecode y batería. Todos los elementos se pueden ajustar con sliders, cajas de texto y menús desplegables.

![16:9](previews/02_horizontal_tinte_rojo.png)

| Vertical 9:16 (historias/reels) | Cuadrado, minimal |
|---|---|
| ![9:16](previews/03_vertical_9x16_scope.png) | ![1:1](previews/04_cuadrado_minimal.png) |



---

## Qué es técnicamente

Es una **macro de Fusion** (`CineFrame HUD.setting`) que se instala como **Efecto** en las páginas Edit y Cut. Usa solo nodos nativos de Fusion (Text+, Merge, Transform, Scale, Background y Blur), así que:

- funciona en **DaVinci Resolve gratis y en Studio** (pensado para Resolve 18, 19 y 20);
- no necesita compilar nada ni instalar plugins OpenFX, y es igual en Mac (Intel, M1, M2, M3, M4…), Windows y Linux;
- no ejecuta scripts por píxel: el trabajo pesado lo hace el motor de Fusion. Solo hay **8 composiciones a cuadro completo**. Los textos y los iconos se componen en capas con DoD (área útil) pequeño.

## Instalación

### Opción A: script (Mac)
1. Doble clic en `install/instalar_mac.command`. Si macOS lo bloquea: clic derecho → Abrir.
2. Reinicia Resolve.

### Opción B: manual (cualquier sistema)
Copia `CineFrame HUD.setting` en esta carpeta (créala si no existe):

| Sistema | Carpeta |
|---|---|
| macOS | `~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Templates/Edit/Effects/` |
| Windows | `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Templates\Edit\Effects\` |
| Linux | `~/.local/share/DaVinciResolve/Fusion/Templates/Edit/Effects/` |

> En Mac, la carpeta `Library` está oculta: en Finder usa **Ir → Ir a la carpeta…** y pega la ruta.

### Opción C: paquete `.drfx` (Resolve 18+)
Arrastra `CineFrame-HUD-ES.drfx` (interfaz en español) o `CineFrame-HUD-EN.drfx` (en inglés) sobre la ventana de Resolve, o haz doble clic, y acepta la instalación. Instala solo uno de los dos.

Cada `.drfx` trae 4 variantes: **CineFrame HUD**, **Clean** (sin borde tintado), **Vertical** (ventana 2.39:1 sobre fondo desenfocado, para 9:16) y **Minimal**. Las mismas variantes están sueltas en `presets/es/` y `presets/en/`.

## Uso

1. Página **Edit** → **Effects** → *Toolbox / Effects* → busca **CineFrame HUD**.
2. Arrástralo **sobre el clip**. También sirve sobre un *Adjustment Clip*, para aplicarlo a varios clips a la vez.
3. Abre el **Inspector** → pestaña **Effects** y ajusta.

### Controles

**Marco**
- *Formato del timeline* (menú): Automático, 16:9, 9:16, 1:1, 4:5, 4:3, 2.39:1, 1.85:1. Si tu timeline es vertical y algo se ve deformado, elige el formato a mano.
- *Proporción de la ventana* (menú): Libre (ancho y alto por separado), 2.39:1 Scope, 2:1, 1.85:1, 16:9, 3:2, 4:3, 1:1, 4:5, 9:16.
- *Ancho*, *Alto*, *Posición X* (izquierda ↔ derecha) y *Posición Y* (abajo ↔ arriba) de la ventana.
- Línea del marco: mostrar, grosor y color (con opacidad).
- Borde interior tintado (el rojo de tus referencias): mostrar, grosor, opacidad y color.
- Fondo exterior (menú): *Color sólido* o *Imagen desenfocada* (la misma toma desenfocada detrás, ideal para vertical), con desenfoque y brillo.

**Imagen** (el video dentro de la ventana)
- *Ajuste* (menú): Rellenar ventana (recorta), Ajustar dentro (sin recorte) o Tamaño original.
- *Escala/Zoom*, *Mover izquierda ↔ derecha*, *Mover abajo ↔ arriba*, *Estirar ancho/alto*, *Rotación* y *Voltear* horizontal o vertical.

**Datos**: casillas para mostrar u ocultar cada dato, y cajas de texto para la etiqueta y el valor de LENS, SHUTTER, ISO, WB, IRIS, FPS y EV. Las etiquetas se pueden reescribir (por ejemplo `LENTE`, `OBTURACIÓN`) y el layout se recoloca solo.

**REC y batería**
- REC: mostrar, texto, color, punto (menú: *Parpadeando*, *Fijo*, *Sin punto*), forma del punto (menú: *Círculo*, *Cuadrado*) y velocidad de parpadeo.
- Timecode (menú): *Corre desde el timecode inicial* (escribes por ejemplo `01:23:45:10` y avanza con el video), *Corre desde 00:00:00:00* o *Fijo (no corre)*. Incluye FPS del timecode (menú, de 23.976 a 60) y un ajuste fino en frames.
- Batería (solo ícono): *Nivel (%)* con slider de 0 a 100 que llena el ícono, umbral de batería baja, color de carga (menú: *Automático*, que se pone rojo si está baja, *Color del texto*, *Verde* o *Rojo*) y tamaño del ícono.

**Estilo**
- Fuente de etiquetas y fuente de valores, con el selector de fuentes nativo.
- Escala general del texto, tamaño de los valores y tamaño de las etiquetas (relativo al de los valores).
- Color de etiquetas y color de valores.
- Espaciados: etiqueta ↔ valor, margen lateral, distancia de cada fila y ajuste vertical de las etiquetas.
- *Calibración de ancho de fuente*: ver abajo.

## Primer uso: calibración (1 minuto)

El efecto calcula el ancho de cada texto para colocar el valor justo después de su etiqueta y para centrar los grupos. Ese cálculo usa las métricas de **Open Sans**, la fuente por defecto que trae Resolve.

- Si la separación entre `LENS` y `60MM` se ve demasiado grande o demasiado chica, mueve **Estilo → Calibración de ancho de fuente** hasta que se vea bien. Se ajusta una sola vez.
- Si cambias a otra fuente, puede que tengas que retocar esa calibración o la *Separación etiqueta ↔ valor*.
- Si las etiquetas pequeñas no quedan alineadas por abajo con los valores grandes, usa *Ajuste vertical de etiquetas*.

Si un ajuste te queda bien, guárdalo: clic derecho sobre el efecto en el Inspector → *Save as preset*. Así lo reutilizas en otros proyectos.

## Rendimiento en Mac (M1 en adelante)

- Todo es nativo de Fusion. No hay Fuses ni scripts que recorran píxeles.
- Las expresiones de layout cuestan unos 0.6 ms por cuadro (medido en LuaJIT).
- El fondo *Imagen desenfocada* es la opción más pesada. Si no la usas, deja *Color sólido*.
- En 4K, si la reproducción no va fluida: **Playback → Render Cache → Smart**, o clic derecho en el clip → *Render Cache Fusion Output → On*. También puedes usar *Timeline Proxy Resolution* en Half.

## Pruebas (entorno controlado)

El repo incluye un **laboratorio de pruebas** que verifica el efecto sin abrir Resolve:

- `tests/fusion_sim.py`: carga el `.setting` real con **LuaJIT** (el mismo dialecto de Lua que usa Fusion), evalúa todas las expresiones con un entorno que imita el de Fusion (`Nodo.Input`, `Point()`, `Text()`, `iif()`, `time`, `comp`) y ejecuta el grafo de nodos con numpy/PIL para generar imágenes.
- `tests/run_tests.py`: 50 pruebas automáticas:
  - el archivo parsea y el grafo no tiene ciclos ni nodos huérfanos;
  - las 226 expresiones se evalúan sin error en más de 135 000 combinaciones (7 resoluciones, todos los menús, textos vacíos, unicode, valores extremos de los sliders);
  - el texto no se solapa y queda alineado y centrado en todos los formatos, también cuando Fusion entrega los textos como objetos nativos;
  - en el peor caso (Fusion no deja leer los textos), los elementos tampoco se enciman;
  - las proporciones de la ventana salen exactas y el grosor de línea es uniforme;
  - funcionan el timecode, el parpadeo del REC y el color y relleno de la batería;
  - los modos Rellenar, Ajustar y Original recortan correctamente;
  - las 8 variantes del paquete (4 en español, 4 en inglés) cargan con sus valores y sin textos sin traducir.
- También hay pruebas de mutación: si se rompe la lógica a propósito, las pruebas fallan.

```bash
pip install lupa numpy pillow fonttools
python3 tests/run_tests.py --previews
```

### Lo que conviene verificar en tu Resolve
El simulador asume cómo se comportan algunos nodos de Fusion (están documentados al inicio de `tests/fusion_sim.py`). Si al abrirlo algo no coincide:

| Síntoma | Qué ajustar |
|---|---|
| Separación etiqueta/valor rara | *Calibración de ancho de fuente* |
| En timeline vertical se ve deformado | *Formato del timeline* → 9:16 |
| Textos pegados o lejos del marco | *Distancia fila superior/inferior* |

Si algo falla más allá de eso, abre la página **Fusion** con el clip seleccionado, revisa la consola (*Workspace → Console*) y comparte el error.

## Modificar o regenerar

La macro se genera con `src/build_macro.py`. Edita ahí los valores por defecto, los textos o el layout, y ejecuta:

```bash
python3 src/build_macro.py    # escribe "CineFrame HUD.setting", presets/ y los .drfx ES/EN
python3 tests/run_tests.py    # vuelve a probar todo
```

Las variantes se definen en `VARIANTS` (al final de `src/build_macro.py`) y los textos en inglés de la interfaz en `src/i18n.py`.

## Paquete de venta

```bash
pip install playwright   # solo para generar los PDF (usa Chromium)
python3 src/build_package.py
```

Genera en `dist/`:
- `CineFrame-HUD-v1.0.zip`: la descarga del cliente (carpetas *Español* y *English* con el `.drfx`, la instalación manual, la guía PDF, la licencia y los GIFs, más *Previews*).
- `CineFrame-HUD-Tienda.zip`: textos de la ficha de tienda en ES/EN, portadas y GIFs para publicar.

Los textos de la guía, la licencia y la ficha están en `src/docs_content.py`. Las animaciones, en `src/gif_scenes.py`. La foto de las previews está en `assets/`.
