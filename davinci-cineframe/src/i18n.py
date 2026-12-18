"""Textos de la interfaz del Inspector en inglés (la versión base está en español)."""
import re

EN = {
    # Páginas
    "Marco": "Frame", "Imagen": "Image", "Datos": "Data", "REC y Batería": "REC & Battery", "Estilo": "Style",
    # Encabezados
    "FORMATO Y VENTANA": "FORMAT & WINDOW", "LÍNEA DEL MARCO": "FRAME LINE",
    "BORDE INTERIOR TINTADO": "TINTED INNER BORDER", "FONDO EXTERIOR": "OUTER BACKGROUND",
    "IMAGEN DENTRO DEL MARCO": "IMAGE INSIDE THE FRAME", "FILA SUPERIOR": "TOP ROW",
    "FILA INFERIOR": "BOTTOM ROW", "GRABACIÓN": "RECORDING", "BATERÍA": "BATTERY",
    "TIPOGRAFÍA": "TYPOGRAPHY", "ESPACIADO": "SPACING", "CALIBRACIÓN": "CALIBRATION",
    # Marco
    "Formato del timeline": "Timeline format", "Automático (detectar)": "Automatic (detect)",
    "16:9 horizontal": "16:9 landscape", "9:16 vertical": "9:16 vertical", "1:1 cuadrado": "1:1 square",
    "4:5 vertical": "4:5 portrait", "Proporción de la ventana": "Window aspect ratio",
    "Libre (ancho y alto)": "Free (width & height)", "Ancho de ventana": "Window width",
    "Alto de ventana (modo libre)": "Window height (free mode)", "Posición X (izq ↔ der)": "Position X (left ↔ right)",
    "Posición Y (abajo ↔ arriba)": "Position Y (down ↔ up)", "Mostrar línea": "Show line",
    "Grosor de línea": "Line thickness", "Color de línea": "Line color",
    "Mostrar borde tintado": "Show tinted border", "Grosor del borde tintado": "Tinted border thickness",
    "Opacidad del borde tintado": "Tinted border opacity", "Color del borde tintado": "Tinted border color",
    "Tipo de fondo": "Background type", "Color sólido": "Solid color", "Imagen desenfocada": "Blurred image",
    "Color de fondo": "Background color", "Desenfoque del fondo": "Background blur",
    "Brillo de la imagen de fondo": "Background image brightness",
    # Imagen
    "Ajuste": "Fit", "Rellenar ventana (recorta)": "Fill window (crops)",
    "Ajustar dentro (sin recorte)": "Fit inside (no crop)", "Tamaño original (100%)": "Original size (100%)",
    "Escala / Zoom": "Scale / Zoom", "Mover izquierda ↔ derecha": "Move left ↔ right",
    "Mover abajo ↔ arriba": "Move down ↔ up", "Estirar ancho/alto": "Stretch width/height",
    "Rotación": "Rotation", "Voltear horizontal": "Flip horizontal", "Voltear vertical": "Flip vertical",
    # Datos
    "Mostrar LENS": "Show LENS", "Lente · etiqueta": "Lens · label", "Lente · valor": "Lens · value",
    "Mostrar SHUTTER": "Show SHUTTER", "Obturación · etiqueta": "Shutter · label", "Obturación · valor": "Shutter · value",
    "Mostrar ISO": "Show ISO", "ISO · etiqueta": "ISO · label", "ISO · valor": "ISO · value",
    "Mostrar WB": "Show WB", "Balance de blancos · etiqueta": "White balance · label",
    "Balance de blancos · valor": "White balance · value",
    "Mostrar IRIS": "Show IRIS", "Diafragma · etiqueta": "Iris · label", "Diafragma · valor": "Iris · value",
    "Mostrar FPS": "Show FPS", "FPS · etiqueta": "FPS · label", "FPS · valor": "FPS · value",
    "Mostrar exposición (EV)": "Show exposure (EV)", "Exposición (EV)": "Exposure (EV)",
    # REC y batería
    "Mostrar REC": "Show REC", "Texto REC": "REC text", "Punto de grabación": "Record dot",
    "Parpadeando": "Blinking", "Fijo": "Steady", "Sin punto": "No dot", "Forma del punto": "Dot shape",
    "Círculo": "Circle", "Cuadrado": "Square", "Velocidad de parpadeo (Hz)": "Blink rate (Hz)",
    "Color REC": "REC color", "Mostrar timecode": "Show timecode", "Modo de timecode": "Timecode mode",
    "Corre desde el timecode inicial": "Runs from start timecode", "Corre desde 00:00:00:00": "Runs from 00:00:00:00",
    "Fijo (no corre)": "Fixed (does not run)", "Timecode inicial (HH:MM:SS:FF)": "Start timecode (HH:MM:SS:FF)",
    "FPS del timecode": "Timecode FPS", "Ajuste fino (frames)": "Fine offset (frames)",
    "Mostrar batería": "Show battery", "Nivel de batería (%)": "Battery level (%)",
    "Color de la carga": "Charge color", "Automático (rojo si está baja)": "Automatic (red when low)",
    "Rojo": "Red", "Verde": "Green", "Umbral de batería baja (%)": "Low battery threshold (%)",
    "Tamaño del ícono": "Icon size",
    # Estilo
    "Escala general del texto": "Overall text scale", "Tamaño de valores": "Value size",
    "Tamaño de etiquetas (relativo)": "Label size (relative)", "Fuente de etiquetas": "Label font",
    "Fuente de valores": "Value font", "Color de etiquetas": "Label color", "Color de valores": "Value color",
    "Color del texto": "Text color", "Separación etiqueta ↔ valor": "Label ↔ value spacing",
    "Margen lateral del texto": "Text side margin", "Distancia fila superior": "Top row distance",
    "Distancia fila inferior": "Bottom row distance", "Distancia segunda fila": "Second row distance",
    "Ajuste vertical de etiquetas": "Label vertical offset",
    "Calibración de ancho de fuente": "Font width calibration",
}

_FIELD = re.compile(r'((?:LINKS_Name|CCS_AddString|ICS_ControlPage|Page|Name) = )"([^"]*)"')


def localize(text, lang):
    if lang == "es":
        return text
    table = {"en": EN}[lang]
    return _FIELD.sub(lambda m: m.group(1) + '"%s"' % table.get(m.group(2), m.group(2)), text)
