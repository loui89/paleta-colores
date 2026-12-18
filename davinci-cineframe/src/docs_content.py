"""Textos del paquete para clientes (guía, licencia, léeme) y de la ficha de tienda, en español e inglés."""

PRODUCT = "CineFrame HUD"
VERSION = "1.0"

# ---------------------------------------------------------------------------
# Guía (HTML -> PDF)
# ---------------------------------------------------------------------------
GUIDE = {
    "es": {
        "title": "Guía de instalación y uso",
        "subtitle": "Marcos de visor de cámara con datos de captura para DaVinci Resolve",
        "sections": [
            ("Qué es", """
<p><b>CineFrame HUD</b> pone sobre tu clip un marco tipo visor de cámara con los datos de la toma:
LENS, SHUTTER, ISO, WB, IRIS, FPS, exposición (EV), REC con timecode y batería.
Todo se ajusta desde el Inspector con sliders, cajas de texto y menús.</p>
<p>Se instala como un <b>Efecto</b> nativo de DaVinci Resolve. No necesita plugins externos y funciona
igual en la versión gratuita y en Studio.</p>
"""),
            ("Contenido del paquete", """
<table>
<tr><td><code>CineFrame-HUD-ES.drfx</code></td><td>Instalador de doble clic con las 4 variantes (interfaz en español).</td></tr>
<tr><td><code>Instalacion-manual/</code></td><td>Los mismos efectos como archivos <code>.setting</code>, por si prefieres copiarlos a mano.</td></tr>
<tr><td><code>GIFs/</code></td><td>Animaciones de cómo instalar y cómo aplicar el efecto.</td></tr>
<tr><td><code>LICENCIA.txt</code></td><td>Términos de uso.</td></tr>
</table>
<h3>Las 4 variantes</h3>
<table>
<tr><td><b>CineFrame HUD</b></td><td>El look completo, con el borde interior rojo translúcido.</td></tr>
<tr><td><b>CineFrame HUD Clean</b></td><td>Solo la línea blanca, sin borde tintado.</td></tr>
<tr><td><b>CineFrame HUD Vertical</b></td><td>Para timelines 9:16: ventana 2.39:1 al centro y fondo con la misma toma desenfocada.</td></tr>
<tr><td><b>CineFrame HUD Minimal</b></td><td>Sin borde tintado, sin batería ni EV y con punto REC fijo.</td></tr>
</table>
<p class="note">Las cuatro son el mismo efecto con distintos valores de inicio: desde cualquiera puedes llegar a las demás moviendo los controles.</p>
"""),
            ("Requisitos", """
<ul>
<li>DaVinci Resolve 18 o superior, gratis o Studio.</li>
<li>macOS (Apple Silicon M1, M2, M3, M4 e Intel), Windows o Linux.</li>
<li>Cualquier resolución y formato de timeline: 16:9, 9:16, 1:1, 4:5, 4:3, 2.39:1 o 1.85:1.</li>
</ul>
"""),
            ("Instalación", """
<h3>Opción A: instalador .drfx (recomendada)</h3>
<ol>
<li>Abre DaVinci Resolve.</li>
<li>Arrastra <code>CineFrame-HUD-ES.drfx</code> sobre la ventana de Resolve, o haz doble clic en el archivo.</li>
<li>Confirma con <b>Instalar</b>.</li>
<li>Cierra y vuelve a abrir DaVinci Resolve.</li>
</ol>
<img class="gif" src="{gif_install}">
<h3>Opción B: instalación manual</h3>
<p>Copia los archivos de <code>Instalacion-manual/</code> en esta carpeta (créala si no existe):</p>
<table>
<tr><td>macOS</td><td><code>~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Templates/Edit/Effects/</code></td></tr>
<tr><td>Windows</td><td><code>%APPDATA%\\Blackmagic Design\\DaVinci Resolve\\Support\\Fusion\\Templates\\Edit\\Effects\\</code></td></tr>
<tr><td>Linux</td><td><code>~/.local/share/DaVinciResolve/Fusion/Templates/Edit/Effects/</code></td></tr>
</table>
<p class="note">En Mac la carpeta <i>Library</i> está oculta: en Finder usa <b>Ir → Ir a la carpeta…</b> (⇧⌘G) y pega la ruta. Después reinicia Resolve.</p>
<p class="note"><b>Instala un solo idioma.</b> Las versiones en español e inglés usan los mismos nombres de efecto. Si instalas las dos, verás duplicados.</p>
"""),
            ("Cómo aplicarlo", """
<ol>
<li>En la página <b>Edit</b> abre <b>Effects</b> y busca <b>CineFrame</b>. Está en <i>Toolbox › Effects</i>.</li>
<li>Arrastra la variante que quieras <b>sobre tu clip</b>.</li>
<li>Selecciona el clip y abre el <b>Inspector</b> → pestaña <b>Effects</b>. Los controles están en 5 páginas: Marco, Imagen, Datos, REC y Batería, Estilo.</li>
</ol>
<img class="gif" src="{gif_apply}">
<p class="note"><b>Consejo:</b> para usar el mismo marco en todo un video, ponlo sobre un <i>Adjustment Clip</i> en una pista superior. Así afecta a todos los clips que tenga debajo.</p>
"""),
            ("Controles", """
<h3>Marco</h3>
<ul>
<li><b>Formato del timeline</b>: Automático o elegido a mano (16:9, 9:16, 1:1, 4:5, 4:3, 2.39:1, 1.85:1).</li>
<li><b>Proporción de la ventana</b>: Libre (ancho y alto por separado), 2.39:1 Scope, 2:1, 1.85:1, 16:9, 3:2, 4:3, 1:1, 4:5 o 9:16.</li>
<li>Ancho, alto y posición X/Y de la ventana.</li>
<li>Línea del marco: mostrar, grosor y color.</li>
<li>Borde interior tintado: mostrar, grosor, opacidad y color.</li>
<li>Fondo exterior: color sólido o imagen desenfocada, con desenfoque y brillo.</li>
</ul>
<h3>Imagen (el video dentro de la ventana)</h3>
<ul>
<li><b>Ajuste</b>: Rellenar ventana (recorta), Ajustar dentro (sin recorte) o Tamaño original.</li>
<li>Escala/Zoom, mover izquierda ↔ derecha, mover abajo ↔ arriba, estirar ancho/alto, rotación y voltear.</li>
</ul>
<h3>Datos</h3>
<p>Mostrar u ocultar cada dato. La etiqueta y el valor de LENS, SHUTTER, ISO, WB, IRIS, FPS y EV son cajas de texto: puedes escribir <code>LENTE</code>, <code>35MM</code> o lo que quieras, y el diseño se recoloca solo.</p>
<h3>REC y Batería</h3>
<ul>
<li>REC: mostrar, texto, color, punto (parpadeando, fijo o sin punto), forma (círculo o cuadrado) y velocidad de parpadeo.</li>
<li>Timecode: ver la sección siguiente.</li>
<li>Batería: nivel de 0 a 100 %, umbral de batería baja, color de la carga (automático: se pone rojo cuando está baja) y tamaño del ícono.</li>
</ul>
<h3>Estilo</h3>
<ul>
<li>Fuente de etiquetas y de valores, escala general del texto, tamaños y colores.</li>
<li>Espaciados: etiqueta ↔ valor, margen lateral y distancia de cada fila.</li>
<li><b>Calibración de ancho de fuente</b>: ver “Solución de problemas”.</li>
</ul>
<p class="note">Todos los controles se pueden animar con keyframes. Para reutilizar un ajuste, haz clic derecho sobre el efecto en el Inspector y elige <i>Save as preset</i>.</p>
"""),
            ("Timecode", """
<table>
<tr><td><b>Corre desde el timecode inicial</b></td><td>Escribe la hora de inicio en <i>Timecode inicial</i>, por ejemplo <code>18:42:07:00</code>. El contador avanza con el video.</td></tr>
<tr><td><b>Corre desde 00:00:00:00</b></td><td>Empieza en cero al inicio del clip.</td></tr>
<tr><td><b>Fijo (no corre)</b></td><td>Muestra exactamente el texto que escribas.</td></tr>
</table>
<p>Elige en <b>FPS del timecode</b> los cuadros por segundo de tu timeline (23.976 a 60). <b>Ajuste fino</b> mueve el contador cuadro por cuadro. También acepta <code>;</code> como separador y horas de 1 dígito.</p>
"""),
            ("Rendimiento", """
<p>El efecto usa solo nodos nativos de Fusion y está optimizado para reproducirse con fluidez en Macs con Apple Silicon (M1 en adelante).</p>
<ul>
<li>El fondo <b>Imagen desenfocada</b> es la opción que más recursos usa. Si no la necesitas, deja <b>Color sólido</b>.</li>
<li>En timelines 4K o con muchos efectos: <b>Playback → Render Cache → Smart</b>, o <i>Timeline Proxy Resolution → Half</i> mientras editas.</li>
</ul>
"""),
            ("Solución de problemas", """
<table>
<tr><td>No aparece en Effects</td><td>Reinicia DaVinci Resolve. Si sigue sin aparecer, usa la instalación manual y revisa la ruta de la carpeta.</td></tr>
<tr><td>La separación entre etiqueta y valor se ve rara</td><td>Ajusta <b>Estilo → Calibración de ancho de fuente</b>. Solo hace falta una vez, y también sirve si cambias de fuente.</td></tr>
<tr><td>En un timeline vertical algo se ve deformado</td><td>Cambia <b>Marco → Formato del timeline</b> al formato de tu proyecto.</td></tr>
<tr><td>El timecode no avanza</td><td>Revisa que <b>Modo de timecode</b> no esté en <i>Fijo</i>.</td></tr>
<tr><td>Los textos quedan lejos o pegados al marco</td><td>Usa <b>Estilo → Distancia fila superior / inferior</b>.</td></tr>
</table>
<p><b>Desinstalar:</b> borra la carpeta <code>CineFrame HUD</code> (o los archivos <code>.setting</code>) de la carpeta de Effects indicada arriba y reinicia Resolve.</p>
"""),
            ("Licencia", """
<p>Puedes usar CineFrame HUD en proyectos personales y comerciales ilimitados, incluidos videos para clientes y redes sociales. No está permitido revender, compartir ni redistribuir los archivos del efecto. Consulta <code>LICENCIA.txt</code>.</p>
"""),
        ],
        "footer": "CineFrame HUD %s · DaVinci Resolve es una marca de Blackmagic Design. Este producto no está afiliado a Blackmagic Design.",
        "toc": "Contenido",
        "highlights": "<b>4 variantes</b> listas para usar<br>Datos de cámara <b>editables</b><br>REC con <b>timecode que corre</b><br>Batería con <b>nivel ajustable</b><br>Horizontal y <b>vertical 9:16</b><br>Resolve <b>gratis y Studio</b>",
    },
    "en": {
        "title": "Installation & User Guide",
        "subtitle": "Camera viewfinder frames with capture data for DaVinci Resolve",
        "sections": [
            ("What it is", """
<p><b>CineFrame HUD</b> places a camera-viewfinder style frame over your clip with the shot data:
LENS, SHUTTER, ISO, WB, IRIS, FPS, exposure (EV), REC with timecode and battery.
Everything is adjusted from the Inspector with sliders, text boxes and drop-down menus.</p>
<p>It installs as a native DaVinci Resolve <b>Effect</b>. It needs no third-party plugins and works the same
in the free version and in Studio.</p>
"""),
            ("What's included", """
<table>
<tr><td><code>CineFrame-HUD-EN.drfx</code></td><td>Double-click installer with all 4 variants (English interface).</td></tr>
<tr><td><code>Manual-install/</code></td><td>The same effects as <code>.setting</code> files, if you prefer to copy them by hand.</td></tr>
<tr><td><code>GIFs/</code></td><td>Animations showing how to install and apply the effect.</td></tr>
<tr><td><code>LICENSE.txt</code></td><td>Terms of use.</td></tr>
</table>
<h3>The 4 variants</h3>
<table>
<tr><td><b>CineFrame HUD</b></td><td>The full look, with the translucent red inner border.</td></tr>
<tr><td><b>CineFrame HUD Clean</b></td><td>Only the white frame line, no tinted border.</td></tr>
<tr><td><b>CineFrame HUD Vertical</b></td><td>For 9:16 timelines: a 2.39:1 window in the center over a blurred copy of the same shot.</td></tr>
<tr><td><b>CineFrame HUD Minimal</b></td><td>No tinted border, no battery or EV, steady REC dot.</td></tr>
</table>
<p class="note">All four are the same effect with different starting values: you can get from any of them to the others by moving the controls.</p>
"""),
            ("Requirements", """
<ul>
<li>DaVinci Resolve 18 or later, free or Studio.</li>
<li>macOS (Apple Silicon M1, M2, M3, M4 and Intel), Windows or Linux.</li>
<li>Any timeline resolution and format: 16:9, 9:16, 1:1, 4:5, 4:3, 2.39:1 or 1.85:1.</li>
</ul>
"""),
            ("Installation", """
<h3>Option A: .drfx installer (recommended)</h3>
<ol>
<li>Open DaVinci Resolve.</li>
<li>Drag <code>CineFrame-HUD-EN.drfx</code> onto the Resolve window, or double-click the file.</li>
<li>Confirm with <b>Install</b>.</li>
<li>Close and reopen DaVinci Resolve.</li>
</ol>
<img class="gif" src="{gif_install}">
<h3>Option B: manual installation</h3>
<p>Copy the files from <code>Manual-install/</code> into this folder (create it if it doesn't exist):</p>
<table>
<tr><td>macOS</td><td><code>~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Templates/Edit/Effects/</code></td></tr>
<tr><td>Windows</td><td><code>%APPDATA%\\Blackmagic Design\\DaVinci Resolve\\Support\\Fusion\\Templates\\Edit\\Effects\\</code></td></tr>
<tr><td>Linux</td><td><code>~/.local/share/DaVinciResolve/Fusion/Templates/Edit/Effects/</code></td></tr>
</table>
<p class="note">On a Mac the <i>Library</i> folder is hidden: in Finder use <b>Go → Go to Folder…</b> (⇧⌘G) and paste the path. Then restart Resolve.</p>
<p class="note"><b>Install one language only.</b> The Spanish and English versions use the same effect names. If you install both, you'll see duplicates.</p>
"""),
            ("How to apply it", """
<ol>
<li>On the <b>Edit</b> page open <b>Effects</b> and search for <b>CineFrame</b>. It's under <i>Toolbox › Effects</i>.</li>
<li>Drag the variant you want <b>onto your clip</b>.</li>
<li>Select the clip and open the <b>Inspector</b> → <b>Effects</b> tab. The controls are on 5 pages: Frame, Image, Data, REC &amp; Battery, Style.</li>
</ol>
<img class="gif" src="{gif_apply}">
<p class="note"><b>Tip:</b> to use the same frame across a whole video, put it on an <i>Adjustment Clip</i> on a higher track. It then affects every clip below it.</p>
"""),
            ("Controls", """
<h3>Frame</h3>
<ul>
<li><b>Timeline format</b>: Automatic or set by hand (16:9, 9:16, 1:1, 4:5, 4:3, 2.39:1, 1.85:1).</li>
<li><b>Window aspect ratio</b>: Free (width and height separately), 2.39:1 Scope, 2:1, 1.85:1, 16:9, 3:2, 4:3, 1:1, 4:5 or 9:16.</li>
<li>Window width, height and X/Y position.</li>
<li>Frame line: show, thickness and color.</li>
<li>Tinted inner border: show, thickness, opacity and color.</li>
<li>Outer background: solid color or blurred image, with blur amount and brightness.</li>
</ul>
<h3>Image (the video inside the window)</h3>
<ul>
<li><b>Fit</b>: Fill window (crops), Fit inside (no crop) or Original size.</li>
<li>Scale/Zoom, move left ↔ right, move down ↔ up, stretch width/height, rotation and flip.</li>
</ul>
<h3>Data</h3>
<p>Show or hide each item. The label and value of LENS, SHUTTER, ISO, WB, IRIS, FPS and EV are text boxes: type <code>35MM</code>, <code>1/100</code> or anything you like, and the layout rearranges itself.</p>
<h3>REC &amp; Battery</h3>
<ul>
<li>REC: show, text, color, dot (blinking, steady or none), shape (circle or square) and blink rate.</li>
<li>Timecode: see the next section.</li>
<li>Battery: level from 0 to 100 %, low-battery threshold, charge color (automatic: turns red when low) and icon size.</li>
</ul>
<h3>Style</h3>
<ul>
<li>Label and value fonts, overall text scale, sizes and colors.</li>
<li>Spacing: label ↔ value, side margin and distance of each row.</li>
<li><b>Font width calibration</b>: see “Troubleshooting”.</li>
</ul>
<p class="note">Every control can be animated with keyframes. To reuse a look, right-click the effect in the Inspector and choose <i>Save as preset</i>.</p>
"""),
            ("Timecode", """
<table>
<tr><td><b>Runs from start timecode</b></td><td>Type the start time in <i>Start timecode</i>, for example <code>18:42:07:00</code>. The counter advances with the video.</td></tr>
<tr><td><b>Runs from 00:00:00:00</b></td><td>Starts at zero at the beginning of the clip.</td></tr>
<tr><td><b>Fixed (does not run)</b></td><td>Shows exactly the text you type.</td></tr>
</table>
<p>Set <b>Timecode FPS</b> to your timeline frame rate (23.976 to 60). <b>Fine offset</b> moves the counter frame by frame. It also accepts <code>;</code> as a separator and single-digit hours.</p>
"""),
            ("Performance", """
<p>The effect uses only native Fusion nodes and is optimized to play back smoothly on Apple Silicon Macs (M1 and later).</p>
<ul>
<li>The <b>Blurred image</b> background is the most demanding option. If you don't need it, keep <b>Solid color</b>.</li>
<li>On 4K timelines or with many effects: <b>Playback → Render Cache → Smart</b>, or <i>Timeline Proxy Resolution → Half</i> while editing.</li>
</ul>
"""),
            ("Troubleshooting", """
<table>
<tr><td>It doesn't show up in Effects</td><td>Restart DaVinci Resolve. If it's still missing, use the manual installation and check the folder path.</td></tr>
<tr><td>The gap between label and value looks off</td><td>Adjust <b>Style → Font width calibration</b>. You only need to do it once, and it also helps if you change the font.</td></tr>
<tr><td>Something looks stretched on a vertical timeline</td><td>Set <b>Frame → Timeline format</b> to your project's format.</td></tr>
<tr><td>The timecode doesn't advance</td><td>Make sure <b>Timecode mode</b> isn't set to <i>Fixed</i>.</td></tr>
<tr><td>Text sits too far from or too close to the frame</td><td>Use <b>Style → Top / Bottom row distance</b>.</td></tr>
</table>
<p><b>Uninstall:</b> delete the <code>CineFrame HUD</code> folder (or the <code>.setting</code> files) from the Effects folder above and restart Resolve.</p>
"""),
            ("License", """
<p>You may use CineFrame HUD in unlimited personal and commercial projects, including client work and social media videos. You may not resell, share or redistribute the effect files. See <code>LICENSE.txt</code>.</p>
"""),
        ],
        "footer": "CineFrame HUD %s · DaVinci Resolve is a trademark of Blackmagic Design. This product is not affiliated with Blackmagic Design.",
        "toc": "Contents",
        "highlights": "<b>4 variants</b> ready to use<br><b>Editable</b> camera data<br>REC with <b>running timecode</b><br>Battery with <b>adjustable level</b><br>Horizontal and <b>vertical 9:16</b><br>Resolve <b>free and Studio</b>",
    },
}

# ---------------------------------------------------------------------------
# Licencias
# ---------------------------------------------------------------------------
LICENSE = {
    "es": """CINEFRAME HUD — LICENCIA DE USO
Versión %(v)s

Al descargar o instalar CineFrame HUD ("el Producto") aceptas estos términos.

1. QUÉ PUEDES HACER
   - Instalar el Producto en las computadoras que uses tú.
   - Usarlo en proyectos personales y comerciales ilimitados: videos para ti,
     para clientes, publicidad, redes sociales, cine, televisión y streaming.
   - Distribuir y monetizar los videos que hagas con el Producto, sin pagar
     regalías.
   - Modificar los ajustes y guardar tus propios presets para uso personal.

2. QUÉ NO PUEDES HACER
   - Revender, sublicenciar, compartir, regalar o publicar los archivos del
     Producto (.drfx o .setting), modificados o no.
   - Incluir el Producto o partes de él en otro pack, plantilla o herramienta
     que se distribuya o se venda.
   - Presentar el Producto, o una versión modificada, como obra propia.

3. LICENCIAS PARA EQUIPOS
   Cada licencia es para una persona. Si un equipo o estudio lo va a usar en
   varias estaciones de trabajo, se necesita una licencia por persona.

4. GARANTÍA
   El Producto se entrega "tal cual". Se ha probado con cuidado, pero no se
   garantiza que funcione sin errores en todas las configuraciones. El autor
   no es responsable de daños o pérdidas derivados de su uso.

5. MARCAS
   DaVinci Resolve y Fusion son marcas de Blackmagic Design Pty. Ltd.
   El Producto no está afiliado ni respaldado por Blackmagic Design.

Gracias por apoyar a creadores independientes.
""",
    "en": """CINEFRAME HUD — LICENSE AGREEMENT
Version %(v)s

By downloading or installing CineFrame HUD ("the Product") you agree to these terms.

1. WHAT YOU CAN DO
   - Install the Product on the computers you personally use.
   - Use it in unlimited personal and commercial projects: your own videos,
     client work, advertising, social media, film, TV and streaming.
   - Distribute and monetize the videos you make with the Product, royalty-free.
   - Change its settings and save your own presets for personal use.

2. WHAT YOU CANNOT DO
   - Resell, sublicense, share, give away or publish the Product files
     (.drfx or .setting), modified or not.
   - Include the Product, or any part of it, in another pack, template or tool
     that is distributed or sold.
   - Present the Product, or a modified version of it, as your own work.

3. TEAM LICENSES
   Each license is for one person. If a team or studio will use it on several
   workstations, one license per person is required.

4. WARRANTY
   The Product is provided "as is". It has been carefully tested, but it is
   not guaranteed to work without errors in every configuration. The author is
   not liable for any damage or loss arising from its use.

5. TRADEMARKS
   DaVinci Resolve and Fusion are trademarks of Blackmagic Design Pty. Ltd.
   The Product is not affiliated with or endorsed by Blackmagic Design.

Thank you for supporting independent creators.
""",
}

README_TXT = """CINEFRAME HUD %(v)s
==================

ESPAÑOL
-------
1. Abre la carpeta "Español".
2. Arrastra "CineFrame-HUD-ES.drfx" sobre la ventana de DaVinci Resolve
   (o haz doble clic) y confirma con "Instalar".
3. Reinicia DaVinci Resolve.
4. Página Edit > Effects > busca "CineFrame" y arrástralo sobre tu clip.
La guía completa en PDF está en la misma carpeta.

ENGLISH
-------
1. Open the "English" folder.
2. Drag "CineFrame-HUD-EN.drfx" onto the DaVinci Resolve window
   (or double-click it) and confirm with "Install".
3. Restart DaVinci Resolve.
4. Edit page > Effects > search for "CineFrame" and drag it onto your clip.
The full PDF guide is in the same folder.

Instala un solo idioma / Install one language only.
"""

# ---------------------------------------------------------------------------
# Ficha de tienda (material para el vendedor, no va en la descarga del cliente)
# ---------------------------------------------------------------------------
LISTING = {
    "es": """CINEFRAME HUD — Marcos de visor de cámara para DaVinci Resolve
==============================================================

TÍTULO
CineFrame HUD — Marco de visor de cámara con datos de captura para DaVinci Resolve

DESCRIPCIÓN CORTA
Dale a tus videos el look de visor de cámara de cine: LENS, SHUTTER, ISO, WB, IRIS, FPS, REC con timecode que corre y batería. Todo editable desde el Inspector. Arrastra, suelta y listo.

DESCRIPCIÓN
CineFrame HUD es un efecto para DaVinci Resolve que convierte cualquier clip en una toma vista a través del visor de una cámara de cine. Pon tus propios datos de grabación, elige la proporción de la ventana, ajusta la imagen dentro del marco y publica.

Funciona en timelines horizontales y verticales. Es ideal para reels, TikTok, YouTube, videos de viaje, behind the scenes y portafolios de cinematografía.

QUÉ INCLUYE
• 4 variantes listas para usar: HUD, Clean, Vertical y Minimal.
• Interfaz en español y en inglés.
• Instalador de doble clic (.drfx) y archivos para instalación manual.
• Guía en PDF y GIFs de instalación y uso.

CARACTERÍSTICAS
• Datos editables: LENS, SHUTTER, ISO, WB, IRIS, FPS y EV. Escribe lo que quieras y el diseño se acomoda solo.
• REC con punto rojo parpadeante (círculo o cuadrado) y timecode que corre desde la hora que escribas.
• Ícono de batería con nivel ajustable de 0 a 100 %. Se pone rojo cuando está baja.
• Ventana libre o con proporciones de cine: 2.39:1, 2:1, 1.85:1, 16:9, 4:3, 1:1, 4:5 y 9:16.
• Imagen ajustable dentro del marco: rellenar, ajustar, zoom, mover, estirar, rotar y voltear.
• Línea del marco y borde interior tintado con grosor, color y opacidad.
• Fondo exterior de color sólido o con la misma toma desenfocada.
• Fuentes, tamaños, colores y espaciados personalizables. Todo se puede animar con keyframes.
• Se adapta a cualquier formato de timeline: 16:9, 9:16, 1:1, 4:5 y más.

COMPATIBILIDAD
• DaVinci Resolve 18 o superior, versión gratuita y Studio.
• macOS (optimizado para Apple Silicon M1 en adelante), Windows y Linux.
• No necesita plugins externos.

LICENCIA
Uso personal y comercial ilimitado. No se permite revender ni redistribuir los archivos.

ETIQUETAS
davinci resolve, plantilla davinci, efecto davinci, fusion macro, camera overlay, viewfinder, hud, marco de cámara, rec overlay, timecode, reels, cinematic, filmmaker
""",
    "en": """CINEFRAME HUD — Camera viewfinder frames for DaVinci Resolve
=============================================================

TITLE
CineFrame HUD — Camera viewfinder frame with capture data for DaVinci Resolve

SHORT DESCRIPTION
Give your videos the cinema-camera viewfinder look: LENS, SHUTTER, ISO, WB, IRIS, FPS, REC with running timecode and battery. Everything is editable in the Inspector. Drag, drop, done.

DESCRIPTION
CineFrame HUD is a DaVinci Resolve effect that turns any clip into a shot seen through a cinema camera's viewfinder. Add your own recording data, pick the window aspect ratio, adjust the image inside the frame and publish.

It works on horizontal and vertical timelines. It's ideal for reels, TikTok, YouTube, travel videos, behind-the-scenes and cinematography portfolios.

WHAT'S INCLUDED
• 4 ready-to-use variants: HUD, Clean, Vertical and Minimal.
• English and Spanish interface.
• Double-click installer (.drfx) plus files for manual installation.
• PDF guide and install/usage GIFs.

FEATURES
• Editable data: LENS, SHUTTER, ISO, WB, IRIS, FPS and EV. Type anything and the layout adapts.
• REC with a blinking red dot (circle or square) and timecode that runs from any start time you type.
• Battery icon with an adjustable level from 0 to 100 %. It turns red when low.
• Free window or cinema aspect ratios: 2.39:1, 2:1, 1.85:1, 16:9, 4:3, 1:1, 4:5 and 9:16.
• Adjustable image inside the frame: fill, fit, zoom, move, stretch, rotate and flip.
• Frame line and tinted inner border with thickness, color and opacity.
• Outer background in a solid color or a blurred copy of the same shot.
• Custom fonts, sizes, colors and spacing. Everything can be keyframed.
• Adapts to any timeline format: 16:9, 9:16, 1:1, 4:5 and more.

COMPATIBILITY
• DaVinci Resolve 18 or later, free and Studio.
• macOS (optimized for Apple Silicon M1 and later), Windows and Linux.
• No third-party plugins needed.

LICENSE
Unlimited personal and commercial use. Reselling or redistributing the files is not allowed.

TAGS
davinci resolve, davinci template, resolve effect, fusion macro, camera overlay, viewfinder, hud, camera frame, rec overlay, timecode, reels, cinematic, filmmaker
""",
}
