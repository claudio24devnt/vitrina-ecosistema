# Boleta electrónica del SII — requisitos verificados (fase 1 de `PLAN_BOLETA_SII.md`)

Investigación del 2026-11-22. Cada requisito lleva su fuente. **Oficial** = sii.cl; **terceros** =
otra fuente. Lo que no se pudo confirmar dice **NO CONFIRMADO** y está en §8.
Las resoluciones 53/2025 y 207/2025 se leyeron en su texto original; el resto, en informes de
investigación con la cita y la URL de cada dato.

---

## 1. Normativa vigente

| Tema | Regla | Fuente (oficial) |
|---|---|---|
| Cuándo hay boleta | Efectivo y transferencia: **siempre boleta**. Tarjeta (débito, crédito, prepago): el **voucher vale como boleta**. Es el modelo por defecto si el almacén no declara otro | Res. Ex. 176/2020; Res. Ex. 76/2021 |
| Cambio de modelo | Se declara en sii.cl; se puede cambiar una vez al día | Página «boleta electrónica voucher» del SII |
| Monto mínimo | **$1**: toda venta lleva boleta (desde el 1/7/2023) | Res. Ex. 60/2023 |
| Envío al SII | **Inmediato, máximo 1 hora.** Sin cobertura de datos se emite igual y la hora corre desde que vuelve la conexión | Res. Ex. 74/2020, letra F N°6 |
| Entrega al cliente | **Impresa o virtual, a elección** del comercio (deja sin efecto la Res. 12/2025). Virtual: correo, SMS, mensajería, foto, NFC, QR | Res. Ex. 53/2025 (texto leído) |
| Impreso | Título «Boleta Electrónica»; papel de **5,7 cm** de ancho como mínimo. Contenido mínimo virtual: nombre, folio, fecha, emisor, IVA, total | Res. Ex. 74/2020, letra G |
| Timbre en el papel | **Opcional desde el 1/1/2026**; sigue obligatorio **dentro del XML**. La resolución habla de la boleta de ventas y servicios | Res. Ex. 207/2025 (texto leído) |
| IVA | Separado en el documento | Res. Ex. 74/2020, letra F N°4 |
| Receptor | Genérico **66.666.666-6** si no hay RUT (no se imprime) | Res. Ex. 74/2020, anexo 1 |
| Anular o corregir | **Sólo con nota de crédito electrónica (tipo 61)**; no se borra ni se modifica una boleta, ni el mismo día. Receptor de la NC sin dato: el RUT de la propia empresa | Res. Ex. 74/2020, letra F N°8; guía SII de anulación (jun. 2025) |
| Resumen de Ventas Diarias (ex RCOF) | **Eliminado desde el 1/8/2022**, sin excepciones | Res. Ex. 53/2022 |
| Conservación | El emisor guarda los XML **6 años**; el CAF, «en forma segura» | Res. Ex. 74/2020, letra F N°1 y N°10 |
| Software propio | Exige **certificación** y luego **declaración de cumplimiento**; inicio de actividades en 1.ª categoría; firmante con certificado digital vigente; informar al SII el proveedor de software | Res. Ex. 74/2020, letras B a E |

## 2. Esquemas XML oficiales (descargados el 2026-11-22)

De https://www.sii.cl/servicios_online/3532-formato_xml-3811.html. Se copian a `apps/boletas/xsd/`
en la fase 2 y las pruebas validan contra ellos.

| Archivo | Origen | SHA-256 |
|---|---|---|
| `EnvioBOLETA_v11.xsd` | `schema_envio_bol.zip` (2024-12-05) | `e0fbbaf70b0ac8ea2c0ac2310edac41bdd3773cef20fccf6d97e5b92ebeedaa9` |
| `xmldsignature_v10.xsd` | ambos zip | `427e3225cd379ae92bae464b892dbf964665af92d453ac61774cffab38b95edb` |
| `DTE_v10.xsd` | `schema_dte.zip` (2026-02-19) | `85518401b7dddac1bc0b7b99646a1ce353a4afa645344ea5f10af3a2e6676b37` |
| `EnvioDTE_v10.xsd` | `schema_dte.zip` | `33ea8dd38c895c359dddbcd21feb5acf8a4717f7f67524a6b0dd9a83d76920eb` |
| `SiiTypes_v10.xsd` | `schema_dte.zip` | `ce9a84bde70aa9d0f9269d99acd3b0ea81d868022517ac31064b6cdfa0c45bdf` |

- `EnvioBOLETA_v11` sólo admite los tipos **39 y 41**. **La nota de crédito 61 va en `EnvioDTE`.**
- No usar `schema_envio_bol_720.zip` (2020), aunque lo enlace el Swagger.
- Documentos de formato: *Formato Boletas Electrónicas* v4.2 (8/9/2025) y *Formato DTE* v2.5 (feb. 2026).

## 3. Dos canales de envío

| | Boleta (39) | Nota de crédito (61) |
|---|---|---|
| Sobre | `EnvioBOLETA` (máx. 500; el SII recomienda ~50) | `EnvioDTE` |
| Canal | **API REST** (OpenAPI 3.0.1, v1.0.5) | **Upload SOAP/DTEUpload** de factura electrónica |
| Certificación | `apicert.sii.cl/recursos/v1`; envío en `pangal.sii.cl` | `maullin.sii.cl` |
| Producción | `api.sii.cl/recursos/v1`; envío en `rahue.sii.cl` | `palena.sii.cl` |
| Autenticación | Token de boleta (no sirve el de factura) | Token de factura |

**API REST de boleta** (`https://www4c.sii.cl/bolcoreinternetui/api/openapi.json`):
- `GET /boleta.electronica.semilla`: la semilla dura 2 min.
- `POST /boleta.electronica.token`: XML `<getToken><item><Semilla/></item>` firmado (enveloped),
  exactamente dos líneas y **sin salto de línea final**. El token dura 1 h y se renueva al usarlo.
- `POST /boleta.electronica.envio`: `multipart/form-data` con `rutSender`, `dvSender`, `rutCompany`,
  `dvCompany` y `archivo`. Cabeceras `Cookie: TOKEN=…` y `User-Agent`. Responde `trackid` (15 dígitos)
  y estado `REC`.
- `GET /boleta.electronica.envio/{rut}-{dv}-{trackid}`: estado del envío y detalle de reparos o
  rechazos por folio, con sección, nivel y código.
- `GET /boleta.electronica/{rut}-{dv}-{tipo}-{folio}/estado`: estado de una boleta (`ANC` = anulada
  por NC).
- TLS 1.2 o superior; esperar unos 10 min antes de consultar el estado.

## 4. Estructura de la boleta (tipo 39)

`EnvioBOLETA` → `SetDTE` (Caratula: RutEmisor, RutEnvia, RutReceptor 60803000-K, FchResol,
NroResol, TmstFirmaEnv, SubTotDTE) → `DTE` → `Documento ID` → Encabezado, Detalle (1–1000),
Referencia, **TED**, TmstFirma → firma.

- **IdDoc:** TipoDTE 39, Folio, FchEmis, **IndServicio 3**; `MedioPago` es obligatorio sobre 135 UF.
- **Emisor:** RUTEmisor obligatorio; razón social, giro, dirección y comuna recomendados.
- **Receptor:** 66666666-6.
- **Totales:** MntTotal obligatorio. Las líneas van **con IVA incluido**; neto = afecto / 1,19.
- **Detalle:** NmbItem, QtyItem, PrcItem, MontoItem (y el código de barras en CdgItem).
- **NC 61:** según `DTE_v10`, con Referencia TpoDocRef 39, FolioRef, FchRef y **CodRef 1 = anula**.

## 5. Timbre, firma y CAF

- **TED:** `DD` (RE, TD, F, FE, RR, RSR, MNT, IT1, CAF, TSTED) firmado **SHA1withRSA (PKCS#1 v1.5)**
  con la llave privada `RSASK` del CAF. Se firma el `DD` **sin espacios ni saltos entre tags**,
  en **ISO-8859-1**, con el CAF tal como lo entregó el SII.
- **XMLDSig** del documento, del sobre y del token: C14N inclusiva (2001), **rsa-sha1 y digest sha1**
  (el SII no usa SHA-256). KeyInfo con `RSAKeyValue` **y** `X509Certificate`; Base64 en líneas de 76.
- **Errores típicos de rechazo:** reformatear el XML después de firmar, codificarlo en UTF-8, usar
  caracteres fuera de ISO-8859-1 y dejar un salto de línea final en el token.
- **CAF:** `AUTORIZACION/CAF/DA` (rango de folios, llave pública), `FRMA` del SII, `RSASK` (llave privada
  PEM, **secreta**) y `RSAPUBK`.
- **PDF417** (opcional en el papel): modo byte, corrección de errores nivel 5, ≥ 300 dpi; contiene el
  XML del TED; leyenda «Timbre electrónico SII / verifique en www.sii.cl».

## 6. Certificación de boleta (software propio)

Según la pregunta frecuente del SII (actualizada el 19/11/2026,
https://www.sii.cl/preguntas_frecuentes/bol_electr_vtas_serv/001_380_7667.htm):

1. Postular y descargar el set de pruebas (https://www4.sii.cl/certBolElectDteInternet/?SET=1).
2. Pedir folios de prueba (CAF de 10 boletas) en el ambiente de certificación.
3. Construir y enviar las boletas del set, con las notas de crédito que el set pida.
4. Pedir la revisión (10 a 15 días hábiles). El visto bueno exige una **URL de consulta de la boleta
   impresa y funcionando**.
5. Declaración de cumplimiento.

Ya **no exige estar inscrito en factura electrónica**. Una guía antigua del SII pide además libro de
boletas y consumo de folios: está desactualizada.

## 7. Dependencias Python (D4) — consultado en PyPI el 2026-11-22

| Paquete | Última versión | Versiones en 2 años | Licencia | Wheels Py 3.12 (Win/Linux) | Uso |
|---|---|---|---|---|---|
| `lxml` | 6.1.3 (2/9/2026) | 16 | BSD-3 | Sí / Sí | XML, C14N, validación XSD |
| `cryptography` | 50.0.2 (30/9/2026) | 27 | Apache-2.0 o BSD-3 | Sí / Sí | Leer `.pfx`, firmar RSA-SHA1 |
| `signxml` | 5.3.1 (22/11/2026) | 17 | Apache | Pura | XMLDSig (alternativa) |
| `xmlsec` | 1.3.18 (29/10/2026) | 4 | MIT | Sí / Sí (nativa) | XMLDSig (alternativa) |
| `pdf417gen` | 0.8.1 (23/1/2025) | 1 | «PDF417-Py License» | Pura | PDF417 |

**Recomendación: sólo `lxml` y `cryptography`.**
- Ambas son pilares del ecosistema Python, con releases frecuentes. Cubren XML, C14N, XSD, `.pfx` y RSA.
- La firma que pide el SII es simple (C14N inclusiva, una referencia, rsa-sha1). Se implementa con esas
  dos en `firma.py` y se prueba verificando con la llave pública.
- **No `signxml`:** la biblioteca de alto nivel desaconseja SHA-1 y podría eliminarlo, y el SII lo
  exige. Queda como plan B si la firma propia no pasa la validación del SII.
- **No `xmlsec`:** depende de la biblioteca nativa libxmlsec1, más difícil de mantener en App Service.
- **No `pdf417gen` por ahora:** el timbre es opcional en el papel (Res. 207/2025), tiene un solo release
  en dos años y una licencia propia. Se reevalúa si se quiere imprimir el timbre.
- **NO CONFIRMADO:** que `cryptography` siga permitiendo firmar con SHA-1 en versiones futuras. Hoy lo
  permite; las pruebas lo detectarían al actualizar.

## 8. Pendiente (NO CONFIRMADO)

1. Si un almacén que **sólo** emite boleta puede enviar la **NC 61 por el canal de factura** sin estar
   inscrito en factura electrónica, y cómo se informa su receptor. Afecta a la fase 6.
2. Por qué canal va el **set de certificación** de boleta (REST o upload) y si la NC del set va aparte.
3. Si `pangal` y `rahue` siguen siendo obligatorios para el envío (el Swagger los llama «temporales»).
4. Si el SII caído se trata igual que la falta de conexión (Res. Ex. 99/2019, por leer).
5. Si la NC impresa debe llevar el PDF417 (la Res. 207/2025 sólo habla de la boleta).
6. Firmar el `Documento` ya insertado en el sobre, por la C14N inclusiva (dato de terceros).
7. **Precio y proveedores del certificado digital (D2):** la investigación se cortó por falta de
   créditos de uso. Se consulta antes de la fase 7.

Los puntos 1 a 3 se resuelven con la mesa de ayuda del SII o probando en el ambiente de certificación
(fase 7). No bloquean las fases 2 a 5.
