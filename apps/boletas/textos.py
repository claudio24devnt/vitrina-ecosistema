"""
Textos para el SII: los XML van en ISO-8859-1 y un carácter fuera de esa codificación hace
que el SII rechace el envío («Invalid Character»; docs/BOLETA_SII.md §5). Los nombres de
productos los escribe el almacenero y pueden traer comillas tipográficas, rayas o emojis.
"""

import unicodedata

# Tipográficos frecuentes al copiar desde el celular o un procesador de texto.
_REEMPLAZOS = {
    "‘": "'",
    "’": "'",
    "‚": "'",
    "“": '"',
    "”": '"',
    "„": '"',
    "–": "-",
    "—": "-",
    "…": "...",
    "•": "-",
    "€": "EUR",
    " ": " ",
}


def _a_latin1(caracter):
    if caracter in _REEMPLAZOS:
        return _REEMPLAZOS[caracter]
    try:
        caracter.encode("ISO-8859-1")
    except UnicodeEncodeError:
        # «ő» -> «o»: se queda la letra base si la tiene; si no (emoji), se omite.
        base = unicodedata.normalize("NFKD", caracter)
        base = "".join(c for c in base if not unicodedata.combining(c))
        try:
            base.encode("ISO-8859-1")
            return base
        except UnicodeEncodeError:
            return ""
    if unicodedata.category(caracter) == "Cc":  # controles: saltos, tabs
        return " "
    return caracter


def texto_sii(texto, largo):
    """Texto representable en ISO-8859-1, sin espacios repetidos y cortado a `largo`."""
    limpio = "".join(_a_latin1(c) for c in unicodedata.normalize("NFC", texto or ""))
    return " ".join(limpio.split())[:largo]
