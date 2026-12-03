"""
Firma XMLDSig como la exige el SII (docs/BOLETA_SII.md §5), sólo con lxml y cryptography:

- canonicalización C14N inclusiva 2001 (http://www.w3.org/TR/2001/REC-xml-c14n-20010315);
- firma rsa-sha1 y digest sha1 (el SII no usa SHA-256);
- KeyInfo con KeyValue/RSAKeyValue **y** X509Data/X509Certificate;
- Base64 en líneas de 76 caracteres.

La C14N inclusiva incluye las declaraciones de namespace de los ANCESTROS del elemento
firmado: el digest depende de dónde está el elemento. Por eso se firma con el elemento ya
puesto en su lugar definitivo, y `dte.py` declara los mismos namespaces en el DTE suelto y en
el sobre (así la firma del documento sigue valiendo dentro del sobre).

Funciones puras: sin base de datos ni red.
"""

import base64
import hashlib
from dataclasses import dataclass

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from lxml import etree

NS_DSIG = "http://www.w3.org/2000/09/xmldsig#"
C14N_2001 = "http://www.w3.org/TR/2001/REC-xml-c14n-20010315"
RSA_SHA1 = "http://www.w3.org/2000/09/xmldsig#rsa-sha1"
SHA1 = "http://www.w3.org/2000/09/xmldsig#sha1"
ENVELOPED = "http://www.w3.org/2000/09/xmldsig#enveloped-signature"


class FirmaError(Exception):
    """El certificado no sirve o la firma no se pudo hacer o verificar."""


@dataclass(frozen=True)
class Certificado:
    """Certificado digital del firmante (archivo .pfx) ya abierto."""

    llave_privada: rsa.RSAPrivateKey
    certificado: x509.Certificate


def cargar_certificado(contenido_pfx, clave):
    """Abre un .pfx/.p12. `clave` es texto; nunca se guarda ni se registra en el log."""
    try:
        llave, certificado, _ = pkcs12.load_key_and_certificates(
            contenido_pfx, clave.encode() if clave else None
        )
    except ValueError as error:
        raise FirmaError("No se pudo abrir el certificado: revisa el archivo y su clave.") from error
    if not isinstance(llave, rsa.RSAPrivateKey) or certificado is None:
        raise FirmaError("El certificado debe traer una llave RSA y su certificado X.509.")
    return Certificado(llave, certificado)


def base64_76(datos):
    """Base64 en líneas de 76 caracteres, como los ejemplos del SII."""
    texto = base64.b64encode(datos).decode("ascii")
    return "\n".join(texto[i : i + 76] for i in range(0, len(texto), 76))


def _entero_a_base64(numero):
    return base64_76(numero.to_bytes((numero.bit_length() + 7) // 8, "big"))


def c14n(elemento):
    """C14N inclusiva 2001, sin comentarios, del elemento EN SU CONTEXTO actual."""
    return etree.tostring(elemento, method="c14n", exclusive=False, with_comments=False)


def _sub(padre, nombre, texto=None, **atributos):
    hijo = etree.SubElement(padre, f"{{{NS_DSIG}}}{nombre}", **atributos)
    if texto is not None:
        hijo.text = texto
    return hijo


def firmar(padre, referenciado, certificado, *, enveloped=False):
    """
    Agrega `<Signature>` como último hijo de `padre` y firma `referenciado`.

    - Normal (DTE, sobre): `referenciado` lleva un atributo ID y la referencia es «#ID».
    - `enveloped=True` (pedido del token): la firma va DENTRO del elemento firmado
      (`padre is referenciado`), con URI="" y la transformación enveloped-signature.

    Devuelve el elemento Signature. No reformatear el XML después de firmar.
    """
    if enveloped:
        if padre is not referenciado:
            raise FirmaError("Con enveloped, la firma va dentro del elemento firmado.")
        uri = ""
        # Digest del elemento SIN la firma: se calcula antes de agregarla.
        digest = hashlib.sha1(c14n(referenciado)).digest()
    else:
        id_ref = referenciado.get("ID")
        if not id_ref:
            raise FirmaError("El elemento a firmar necesita un atributo ID.")
        uri = f"#{id_ref}"
        digest = None

    firma = etree.SubElement(padre, f"{{{NS_DSIG}}}Signature", nsmap={None: NS_DSIG})
    info = _sub(firma, "SignedInfo")
    _sub(info, "CanonicalizationMethod", Algorithm=C14N_2001)
    _sub(info, "SignatureMethod", Algorithm=RSA_SHA1)
    referencia = _sub(info, "Reference", URI=uri)
    if enveloped:
        _sub(_sub(referencia, "Transforms"), "Transform", Algorithm=ENVELOPED)
    _sub(referencia, "DigestMethod", Algorithm=SHA1)
    if digest is None:
        # El referenciado no contiene la firma (es hermano): su C14N no cambia al agregarla.
        digest = hashlib.sha1(c14n(referenciado)).digest()
    _sub(referencia, "DigestValue", base64.b64encode(digest).decode("ascii"))

    valor = certificado.llave_privada.sign(c14n(info), padding.PKCS1v15(), hashes.SHA1())
    _sub(firma, "SignatureValue", base64_76(valor))

    numeros = certificado.llave_privada.public_key().public_numbers()
    llave_rsa = _sub(_sub(firma, "KeyInfo"), "KeyValue")
    rsa_valor = _sub(llave_rsa, "RSAKeyValue")
    _sub(rsa_valor, "Modulus", _entero_a_base64(numeros.n))
    _sub(rsa_valor, "Exponent", _entero_a_base64(numeros.e))
    der = certificado.certificado.public_bytes(serialization.Encoding.DER)
    _sub(_sub(firma.find(f"{{{NS_DSIG}}}KeyInfo"), "X509Data"), "X509Certificate", base64_76(der))
    return firma


def verificar(firma):
    """
    Verifica una `<Signature>` en su contexto: el digest de lo referenciado y la firma de
    SignedInfo con la llave del X509Certificate. Lanza FirmaError si algo no calza.
    Sirve para las pruebas y para revisar un documento antes de enviarlo.
    """
    ns = {"ds": NS_DSIG}
    info = firma.find("ds:SignedInfo", ns)
    referencia = info.find("ds:Reference", ns)
    uri = referencia.get("URI")
    padre = firma.getparent()
    if uri == "":
        referenciado = padre
        posicion = list(padre).index(firma)
        padre.remove(firma)
        try:
            digest = hashlib.sha1(c14n(referenciado)).digest()
        finally:
            padre.insert(posicion, firma)
    else:
        candidatos = padre.getroottree().xpath("//*[@ID=$id]", id=uri[1:])
        if len(candidatos) != 1:
            raise FirmaError(f"La referencia {uri} no apunta a un único elemento.")
        digest = hashlib.sha1(c14n(candidatos[0])).digest()

    esperado = base64.b64decode(referencia.findtext("ds:DigestValue", namespaces=ns))
    if digest != esperado:
        raise FirmaError("El digest no coincide: el contenido cambió después de firmar.")

    der = base64.b64decode(firma.findtext("ds:KeyInfo/ds:X509Data/ds:X509Certificate", namespaces=ns))
    publica = x509.load_der_x509_certificate(der).public_key()
    valor = base64.b64decode(firma.findtext("ds:SignatureValue", namespaces=ns))
    try:
        publica.verify(valor, c14n(info), padding.PKCS1v15(), hashes.SHA1())
    except Exception as error:  # InvalidSignature y similares
        raise FirmaError("La firma no corresponde al certificado.") from error
