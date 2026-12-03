"""
CAF (folios autorizados por el SII) y timbre electrónico (TED) de cada documento.
Fuente: instructivo técnico del SII, anexos 1 y 2 (docs/BOLETA_SII.md §5).

- El CAF llega como un XML `<AUTORIZACION>` con el rango de folios, la firma del SII y la
  llave privada RSASK. `separar_llave_privada()` la saca: la base guarda el CAF SIN ella
  (restricción ck_caf_sin_clave_privada) y la llave va a Key Vault o a un archivo local.
- El TED firma con esa llave (SHA1withRSA, PKCS#1 v1.5) el elemento `<DD>` serializado sin
  espacios ni saltos entre tags, sin namespaces y en ISO-8859-1.

Funciones puras: sin base de datos ni red.
"""

import base64
import re
from dataclasses import dataclass
from datetime import date, datetime

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from lxml import etree

from .textos import texto_sii


class CafError(Exception):
    """El archivo de folios (CAF) no es válido o no corresponde."""


@dataclass(frozen=True)
class DatosCaf:
    rut_emisor: str
    tipo_dte: int
    folio_desde: int
    folio_hasta: int
    fecha_autorizacion: date
    elemento: etree._Element  # <CAF version="1.0"> tal como lo entregó el SII


def _parsear(xml):
    if isinstance(xml, str):
        xml = xml.encode("ISO-8859-1")
    try:
        # Sin resolver entidades ni red: el CAF viene de afuera.
        return etree.fromstring(xml, etree.XMLParser(resolve_entities=False, no_network=True))
    except etree.XMLSyntaxError as error:
        raise CafError("El archivo de folios no es un XML válido.") from error


def separar_llave_privada(xml_caf_completo):
    """
    Del CAF tal como lo descarga el almacén, devuelve (xml_sin_llave, pem_llave_privada).
    `xml_sin_llave` es lo que se guarda en `caf.xml_caf`.
    """
    raiz = _parsear(xml_caf_completo)
    rsask = raiz.find("RSASK")
    if rsask is None or not (rsask.text or "").strip():
        raise CafError("El archivo de folios no trae la llave privada (RSASK).")
    pem = rsask.text.strip()
    raiz.remove(rsask)
    return etree.tostring(raiz, encoding="unicode"), pem


def leer_caf(xml_caf):
    """Datos del CAF (con o sin RSASK)."""
    raiz = _parsear(xml_caf)
    caf = raiz.find("CAF")
    if caf is None or caf.find("DA") is None:
        raise CafError("El archivo de folios no tiene el elemento CAF/DA.")
    da = caf.find("DA")
    try:
        return DatosCaf(
            rut_emisor=da.findtext("RE").strip(),
            tipo_dte=int(da.findtext("TD")),
            folio_desde=int(da.findtext("RNG/D")),
            folio_hasta=int(da.findtext("RNG/H")),
            fecha_autorizacion=date.fromisoformat(da.findtext("FA").strip()),
            elemento=caf,
        )
    except (AttributeError, ValueError) as error:
        raise CafError("Faltan datos en el archivo de folios (RE, TD, RNG o FA).") from error


def cargar_llave_caf(pem):
    llave = serialization.load_pem_private_key(pem.encode("ascii"), password=None)
    return llave


@dataclass(frozen=True)
class DatosTimbre:
    rut_emisor: str  # RE, «12345678-9»
    tipo_dte: int  # TD
    folio: int  # F
    fecha_emision: date  # FE
    rut_receptor: str  # RR
    razon_social_receptor: str  # RSR (máx. 40)
    monto_total: int  # MNT
    primer_item: str  # IT1 (máx. 40)
    momento_timbre: datetime  # TSTED, hora local del almacén


def _texto_dd(dd):
    """DD serializado como lo firma el SII: sin espacios entre tags, ISO-8859-1."""
    crudo = etree.tostring(dd, encoding="ISO-8859-1", xml_declaration=False)
    return re.sub(rb">\s+<", b"><", crudo)


def generar_ted(datos, caf, llave_caf):
    """
    Arma `<TED version="1.0">` (sin namespace: lo hereda del documento donde se inserta).
    Valida que el folio, el tipo y el RUT calcen con el CAF antes de timbrar.
    """
    if datos.tipo_dte != caf.tipo_dte:
        raise CafError("El tipo de documento no corresponde a estos folios.")
    if not caf.folio_desde <= datos.folio <= caf.folio_hasta:
        raise CafError(f"El folio {datos.folio} está fuera del rango autorizado.")
    if datos.rut_emisor != caf.rut_emisor:
        raise CafError("Los folios son de otro RUT.")

    ted = etree.Element("TED", version="1.0")
    dd = etree.SubElement(ted, "DD")
    for nombre, valor in [
        ("RE", datos.rut_emisor),
        ("TD", str(datos.tipo_dte)),
        ("F", str(datos.folio)),
        ("FE", datos.fecha_emision.isoformat()),
        ("RR", datos.rut_receptor),
        ("RSR", texto_sii(datos.razon_social_receptor, 40)),
        ("MNT", str(datos.monto_total)),
        ("IT1", texto_sii(datos.primer_item, 40)),
    ]:
        etree.SubElement(dd, nombre).text = valor
    # El CAF va tal como lo entregó el SII (copia profunda: no se mueve del original).
    dd.append(etree.fromstring(etree.tostring(caf.elemento)))
    etree.SubElement(dd, "TSTED").text = datos.momento_timbre.strftime("%Y-%m-%dT%H:%M:%S")

    firma = llave_caf.sign(_texto_dd(dd), padding.PKCS1v15(), hashes.SHA1())
    frmt = etree.SubElement(ted, "FRMT", algoritmo="SHA1withRSA")
    frmt.text = base64.b64encode(firma).decode("ascii")
    return ted


def verificar_ted(ted, llave_publica):
    """Verifica el FRMT con la llave pública del CAF (para pruebas y revisión)."""
    dd = ted.find("DD")
    if dd is None:
        dd = ted.find("{*}DD")
    copia = etree.fromstring(etree.tostring(dd))
    # Fuera del documento, sin el namespace heredado.
    for elemento in copia.iter():
        if isinstance(elemento.tag, str) and elemento.tag.startswith("{"):
            elemento.tag = elemento.tag.split("}", 1)[1]
    etree.cleanup_namespaces(copia)
    firma = base64.b64decode(ted.findtext("FRMT") or ted.findtext("{*}FRMT"))
    llave_publica.verify(firma, _texto_dd(copia), padding.PKCS1v15(), hashes.SHA1())
