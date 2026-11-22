# Plan de trabajo — Boleta electrónica del SII con integración propia (v2)

Escrito el 2026-11-22. Punto de partida: la versión congelada **`v1.0`** (tag sobre `b6e2d19`,
lo que está en producción). Todo el trabajo de este plan ocurre en la rama
`2.0-boleta-sii`, en local y en el **ambiente de certificación del SII**. No se integra a
`main` ni se despliega antes de la presentación del 15/12 (ver `PLAN_PRESENTACION.md`:
congelamiento desde el 13/12) ni antes de pasar la certificación.

Fuentes leídas el 2026-11-22 (ver §9). Lo marcado **[confirmar]** no está verificado en una
fuente oficial y se resuelve en la fase 1, antes de programar.

---

## 1. Qué se quiere lograr

Que cada venta pagada en **efectivo o transferencia** emita una **boleta electrónica (tipo 39)**
del almacén, la envíe al SII y entregue al cliente su **representación impresa** (decidido por el
autor el 2026-11-22: la boleta física es la principal; enviarla por WhatsApp u otro medio es una
opción secundaria, ver fase 9); y que
anular una venta con boleta emita la **nota de crédito electrónica (tipo 61)** que la corrige.

Las ventas con **débito o crédito** no emiten boleta: el voucher de la máquina de pago vale
como boleta si el almacén declaró en el SII el modelo «No emito Boleta … cuando recibo un pago
electrónico». La caja ya distingue el medio de pago (`MedioPago` en `apps/ventas/models.py`),
así que la regla calza sin cambiar la caja. El modelo de emisión queda parametrizable por
almacén por si alguno declara «Siempre emito».

**Fuera de alcance:** factura electrónica (tipo 33), boleta exenta (41), facturación a
empresas, pago de impuestos (F29) y cobro con tarjeta. «Pago al SII» en este plan significa
**emitir y enviar la boleta**; el IVA lo sigue declarando el almacén con su contador.

## 2. Lo que exige el SII (resumen técnico)

Del *Instructivo técnico de boleta electrónica* del SII (28/10/2021) y de la normativa citada:

- **Por cada almacén (cada uno es un emisor con su RUT):**
  - inicio de actividades en primera categoría vigente;
  - **certificado digital** de una persona autorizada para firmar (archivo `.pfx`);
  - **certificación** del software ante el SII para ese contribuyente;
  - **folios autorizados (CAF)** que el SII entrega por tipo de documento, en rangos.
- **Cada boleta** es un XML de documento tributario electrónico con:
  - el **timbre electrónico (TED)**, firmado con la clave privada que viene dentro del CAF;
  - la **firma XMLDSig** del documento con el certificado del emisor.
- **Envío:** sobres `EnvioBoleta` de hasta **500 boletas**, con firma propia, por la **API
  REST de boleta** del SII (distinta de la de factura, que sigue siendo SOAP):
  - autenticación con **semilla → token** (un token específico para boleta);
  - envío → **número de seguimiento (track id) de 15 dígitos**;
  - **consulta de estado** del envío y de cada boleta por REST;
  - **TLS 1.2 o superior** obligatorio, en certificación y en producción.
  - Documentación oficial (Swagger/OAS 3.0): `https://www4c.sii.cl/bolcoreinternetui/api/`.
- **Ya no se envía el Resumen de Ventas Diarias (ex RCOF):** obligación eliminada desde el
  1/8/2022 (Res. Ex. SII N° 53 de 2022).
- **Representación impresa o virtual, a elección del comercio** (Res. Ex. 53/2025, que dejó sin
  efecto la Res. 12/2025). Impresa: nombre «Boleta Electrónica», ancho mínimo de papel 5,7 cm
  (Res. 74/2020, letra G). Desde el 1/1/2026 el timbre **PDF417 es opcional en el papel**, pero sigue
  obligatorio dentro del XML (Res. Ex. 207/2025). Virtual: correo, SMS, mensajería, foto, NFC o QR.
- **Plazo de envío al SII: máximo 1 hora.** Sin cobertura de datos se emite igual y la hora corre
  desde que vuelve la conexión (Res. 74/2020, letra F N°6).
- **Sin monto mínimo:** toda venta desde $1 lleva boleta (Res. Ex. 60/2023).
- **Conservación:** el emisor guarda los XML al menos 6 años (Res. 74/2020, letra F N°10).
- **No se borra una boleta:** los errores y las anulaciones se corrigen con **nota de crédito
  (tipo 61)** que la referencia.
- **[confirmar]** si el SII caído cuenta igual que la falta de conexión (Res. 99/2019, por leer).
- **[confirmar]** etapas exactas de la certificación de boleta (set de pruebas, muestras de
  impresión, declaración de cumplimiento) y si el set se envía por REST o por SOAP: hay
  fuentes de terceros que se contradicen.

## 3. Decisiones que necesito de ti antes de programar

| # | Decisión | Por qué bloquea | Recomendación |
|---|---|---|---|
| D1 | **Qué contribuyente real** se usa para la certificación — **Reabierta (2026-11-22):** el RUT del autor no tiene inicio de actividades, así que no sirve. Opciones: el RUT del almacén piloto con su autorización por escrito (recomendado: la certificación es por contribuyente y sirve directo para el piloto), hacer el inicio de actividades del autor en 1.ª categoría (obligaciones tributarias; consultar a un contador) o crear una empresa. Bloquea sólo la fase 7. El RUT elegido va sólo en el `.env` local | El ambiente de certificación del SII exige un RUT real y un certificado digital real. **No se puede certificar con datos ficticios** | Tu RUT si califica: no expones datos del almacén (Ley 19.628) |
| D2 | **Comprar el certificado digital** de firma (proveedor acreditado; costo anual) **[confirmar precio]** | Sin él no se firma nada ante el SII | Comprarlo al terminar la fase 3, no antes |
| D3 | **Aprobar el cambio del modelo de datos** (§5). El modelo está congelado | Brief §3: cambios sólo con aprobación | Aprobar al cierre de la fase 1 |
| D4 | **Dependencias nuevas** | Brief §12: una persona mantiene cada dependencia cinco años | **Sólo `lxml` y `cryptography`** (firma XMLDSig propia; sin `signxml`, `xmlsec` ni `pdf417gen`): ver `BOLETA_SII.md` §7 |
| D5 | **Dónde viven el `.pfx`, su clave y la clave privada de cada CAF** | Son secretos por almacén | Local: carpeta fuera del repo e ignorada. Producción: **Key Vault**, nunca en la base sin cifrar |
| D7 | **Representación de la boleta** | Define pantalla e impresora | **Decidido (2026-11-22):** impresa como principal (papel térmico de 58 u 80 mm); WhatsApp u otro medio, opcional (fase 9). **[confirmar en fase 1]** si el impreso lleva el PDF417 (opcional desde 2026) |
| D6 | **Envío al SII:** al confirmar la venta (después del commit) y, si falla, por un **comando programado** (WebJob, como la alerta de stock) que reintenta | La venta **nunca** debe fallar porque el SII esté caído | Las dos cosas; sin Celery |

## 4. Fases (Modelo en V: cada fase cierra con su nivel de prueba en verde)

Estimación para una persona; incluye pruebas. Total aproximado: **10 a 14 semanas** (la NC por un
segundo canal sumó una semana).

### Fase 0 — Congelamiento y preparación (hecho el 2026-11-22)
- Tag `v1.0` en `b6e2d19` (lo desplegado). Rama `2.0-boleta-sii` desde `main`.
- Este plan en `docs/PLAN_BOLETA_SII.md`.
- **Regla:** cualquier arreglo urgente de la v1 va en una rama desde `v1.0`/`main`, nunca
  desde `2.0-boleta-sii`.

### Fase 1 — Investigación normativa y técnica (hecha el 2026-11-22: ver `docs/BOLETA_SII.md`)
- Leer completos: Res. Ex. 74/2020, Res. 53/2022, Res. 12/2025 y Res. 176/2020; el
  *Instructivo técnico de factura electrónica* (formato del documento, schemas XML `EnvioBoleta`,
  autenticación); y la API REST de boleta (Swagger).
- Descargar los **schemas XSD oficiales** al repo (`apps/boletas/xsd/`) para validar contra
  ellos en las pruebas.
- Resolver todo lo **[confirmar]** de §2 y la D4.
- **Entregable:** `docs/BOLETA_SII.md` (requisitos con fuente y fecha) y el modelo de §5
  ajustado, listo para la D3.
- **Prueba de la fase:** revisión tuya del documento. Sin código.

### Fase 2 — Modelo de datos (hecha el 2026-11-22) · D3 aprobada
- App nueva `apps/boletas/`, con todas sus tablas en `ModeloDeAlmacen` (aislamiento
  multi-tenant como el resto).
- Migraciones **aditivas**: no tocan las tablas de la v1, salvo los campos nuevos de
  `almacen` (§5).
- **Pruebas:** unitarias de restricciones (rangos de folio, unicidad de folio por
  almacén y tipo, estados) y de aislamiento con `datos_a`/`datos_b`. `test_esquema.py`
  extendido a las tablas nuevas.

### Fase 3 — Núcleo del documento, sin red (2 a 3 semanas)
`apps/boletas/dte.py`, `timbre.py`, `firma.py`: funciones puras, sin base ni red.
- Armar el XML de la boleta tipo 39 desde una venta (encabezado del emisor, receptor
  genérico, detalle, totales con IVA separado).
- Timbre (TED): firmar con la clave privada del CAF.
- Firma XMLDSig del documento y del sobre `EnvioBoleta` con el certificado.
- Validar el XML contra los XSD oficiales.
- **Para probar sin el SII:** un CAF y un certificado **de prueba generados localmente**
  (`conftest.py`), claramente marcados como ficticios. Sirven para probar la mecánica,
  **no** valen ante el SII.
- **Pruebas:** unitarias. XML válido contra el XSD; el timbre verifica con la clave pública
  del CAF; la firma verifica; casos borde (montos grandes, nombres con tildes y «ñ»,
  codificación del XML **[confirmar ISO-8859-1]**).

### Fase 4 — Cliente de la API del SII con un simulador local (1 a 2 semanas)
`apps/boletas/cliente_sii.py`: semilla, token, envío y consulta de estado.
- La URL base sale de la configuración (`SII_AMBIENTE=certificacion|produccion`); en local
  y en el CI apunta a un **simulador** (respuestas grabadas del Swagger), nunca al SII real.
- Tiempos de espera, reintentos y errores para el almacenero («El SII no responde; la boleta
  quedó guardada y se enviará sola»).
- **Pruebas:** integración contra el simulador: token vencido, envío rechazado, SII caído
  y respuesta inválida.

### Fase 5 — Integración con la venta (2 semanas)
En `apps/ventas/servicios.py` y `apps/boletas/servicios.py`.
- **Dentro de la transacción de la venta** (efectivo o transferencia): tomar el siguiente
  folio con `select_for_update` sobre el CAF vigente, generar y timbrar la boleta y
  guardarla como `pendiente`. Si no hay folios, la venta no se confirma: avisar con
  anticipación (ver alerta abajo).
- **Después del commit** (`transaction.on_commit`): intentar el envío. Si falla, la boleta
  queda `pendiente` y la envía el comando `enviar_boletas_pendientes` (WebJob cada pocos
  minutos, idempotente, recorre almacenes activos).
- **Alerta de folios bajos:** nuevo tipo en `alerta` (requiere ampliar `ck_alerta_tipo`,
  incluido en la D3).
- Comprobante: para efectivo o transferencia, la pantalla muestra la **boleta** (con PDF417 y
  `@media print`); para tarjeta sigue el «Comprobante interno de venta — no es boleta
  electrónica» de la v1.
- **Pruebas:** integración (venta y boleta en una transacción; si falla el timbre, **nada**
  queda registrado, como exige el brief para el stock); sistema (venta completa con login
  real y CSRF, boleta pendiente que se envía con el comando).

### Fase 6 — Anulación con nota de crédito (2 semanas)
- **Hallazgo de la fase 1:** la NC 61 **no** viaja por la API REST de boletas; va en `EnvioDTE` por
  el upload SOAP de factura electrónica, con otro token. Es un segundo cliente (`cliente_sii_dte.py`).
  Antes de empezar, confirmar el punto 1 de `BOLETA_SII.md` §8.
- `anular_venta` (CU-03): si la venta tiene boleta, emite la **nota de crédito tipo 61**
  que la referencia (folio propio, su CAF y el mismo flujo de envío). El plazo de anulación
  y el registro de quién y por qué se mantienen.
- **Pruebas:** unitarias de la nota de crédito; sistema (anular y verificar stock restituido
  y nota de crédito emitida y enviada).

### Fase 7 — Certificación ante el SII (1 a 2 semanas de trabajo, más los tiempos del SII) · requiere D1 y D2
- Postular al contribuyente elegido como emisor de boleta en el ambiente de certificación;
  pedir folios de prueba; correr el set de pruebas; entregar las muestras de impresión y la
  declaración de cumplimiento **[confirmar etapas en la fase 1]**.
- Script `scripts/certificacion_sii.py` que genera y envía el set desde los datos que
  entrega el SII. Sólo corre con `SII_AMBIENTE=certificacion` y pide confirmación.
- **Prueba de la fase:** el SII aprueba la certificación. Es la prueba de aceptación
  externa de esta funcionalidad.

### Fase 8 — Cierre (1 semana)
- Pruebas de sistema de los CU afectados (02 y 03) con boleta; cobertura ≥ 80 % en
  `apps/boletas/servicios.py`, `dte.py`, `timbre.py` y `firma.py`.
- p95 de la caja < 2 s **con** boleta (Locust): timbre y firma son locales, y el envío va
  fuera de la respuesta.
- Actualizar `CLAUDE.md`, `docs/GUIA_TIVOSCANEA.md` e `infra/README.md` (Key Vault por almacén,
  WebJob nuevo).
- **Producción queda para después**, con un plan propio: migrar, cargar los secretos en Key
  Vault y certificar a cada almacén real.

### Fase 9 (opcional) — Enviar la boleta por WhatsApp u otro medio (1 semana)
- Botón «Enviar boleta» en el comprobante: abre WhatsApp (`wa.me`) o el correo con un enlace a la
  representación virtual. El enlace es público pero no adivinable (token aleatorio, caduca) y
  muestra sólo esa boleta.
- Es secundaria a la impresa: se hace sólo si las fases 1 a 8 están cerradas.
- **Pruebas:** el enlace no expone otras boletas ni otros almacenes (aislamiento); el token vencido
  no muestra nada.

## 5. Cambio de modelo (aprobado por el autor el 2026-11-22; hecho en la fase 2)

Implementado en `apps/boletas/models.py`, `apps/almacenes/models.py` y `apps/reporteria/models.py`;
migraciones aditivas `almacenes/0002`, `boletas/0001` y `reporteria/0005` (**aplicar en producción
sólo con el despliegue de la v2**). Diferencias con la propuesta original:
- **Sin columna `agotado`:** se deduce de `folio_siguiente > folio_hasta` (no puede contradecirse).
- **Se agregaron** `fecha_resolucion_sii` y `numero_resolucion_sii` en `almacen` (van en la carátula de
  cada envío), y `fecha_envio` e `intentos_envio` en `documento_tributario` (plazo de 1 hora y reintentos).
- **Estado `aceptado_reparos`:** el SII acepta documentos con reparos leves.

```sql
almacen (+ columnas)
      giro VARCHAR(80) NULL · acteco INTEGER NULL · comuna VARCHAR(40) NULL
      modelo_emision VARCHAR(20) NULL     -- 'voucher_en_tarjeta' | 'siempre_boleta'
      fecha_resolucion_sii DATE NULL · numero_resolucion_sii INTEGER NULL  -- 0 en certificación
      boleta_habilitada BOOLEAN DEFAULT false
  CK  ck_almacen_modelo_emision, ck_almacen_acteco (> 0), ck_almacen_numero_resolucion (>= 0)
  CK  ck_almacen_boleta_habilitada: habilitada => dirección, giro, acteco, comuna, modelo y resolución

caf
  PK  id_caf · FK id_almacen
      tipo_dte SMALLINT · folio_desde, folio_hasta, folio_siguiente INTEGER
      fecha_autorizacion DATE · xml_caf TEXT · ref_clave_privada VARCHAR(200)
      fecha_carga TIMESTAMPTZ DEFAULT now()
  CK  ck_caf_tipo_dte (39, 61) · ck_caf_rango (1 <= desde <= hasta; desde <= siguiente <= hasta + 1)
  CK  ck_caf_sin_clave_privada: xml_caf no contiene «RSASK»
  UQ  uq_caf (id_almacen, tipo_dte, folio_desde)
  IX  ix_caf_vigente (id_almacen, tipo_dte) WHERE folio_siguiente <= folio_hasta

documento_tributario
  PK  id_documento · FK id_almacen · FK id_venta -> venta · FK id_caf -> caf
      tipo_dte SMALLINT · folio INTEGER · fecha_emision TIMESTAMPTZ DEFAULT now()
      monto_total NUMERIC(12,0) · xml_firmado TEXT
      estado VARCHAR(20) DEFAULT 'pendiente'  -- pendiente|enviado|aceptado|aceptado_reparos|rechazado
      track_id VARCHAR(15) NULL · fecha_envio TIMESTAMPTZ NULL · intentos_envio SMALLINT DEFAULT 0
      detalle_estado VARCHAR(300) NULL
  FK  id_documento_referencia NULL -> documento_tributario   -- la NC apunta a la boleta
  CK  ck_documento_tipo_dte · ck_documento_estado · ck_documento_folio (>= 1)
  CK  ck_documento_monto (>= 1, Res. Ex. 60/2023) · ck_documento_intentos (>= 0)
  CK  ck_documento_envio_coherente: pendiente <=> sin track_id; enviado+ => track_id y fecha_envio
  CK  ck_documento_referencia: 39 sin referencia; 61 con referencia
  UQ  uq_documento_folio (id_almacen, tipo_dte, folio) · uq_documento_venta_tipo (id_venta, tipo_dte)
  IX  ix_documento_pendientes (id_almacen, fecha_emision) WHERE estado = 'pendiente' · ix_documento_caf

alerta: ck_alerta_tipo agrega 'folios_bajos'
```

El servicio (fase 5) garantiza lo que un CHECK no puede: mismo almacén en documento, venta y CAF;
mismo tipo en documento y CAF; folio dentro del rango; rangos de CAF sin traslape.

## 6. Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Sin RUT real ni certificado (D1/D2) no hay certificación | Alto: la funcionalidad no se puede usar | Fases 1 a 6 avanzan sin el SII; D1/D2 se resuelven antes de la fase 7 |
| Error en un documento tributario real | Alto (legal) | Nunca apuntar a producción del SII desde local; `SII_AMBIENTE` por defecto `certificacion`; producción sólo con un plan propio |
| SII caído o sin internet en el almacén | Medio | Boleta queda `pendiente` y se reenvía; **[confirmar]** plazo legal de contingencia |
| Fuga del certificado o de la clave de un CAF | Alto | Fuera del repo y de la base; Key Vault en producción; log sin secretos (`tivoscanea.seguridad`) |
| Doble emisión (boleta y voucher en la misma venta) | Medio (el SII la toma como venta duplicada) | La regla por medio de pago y `modelo_emision` por almacén, cubiertas por pruebas |
| Dependencias criptográficas abandonadas | Medio | D4; pocas dependencias, con versión fija |
| Mezclar la v2 con la presentación | Alto | Rama separada; nada a `main` hasta después del 15/12 |

## 7. Qué cambia en las reglas del brief

- §5 dice «SII … fuera de la v1». Esto **es la v2**: el brief no se contradice, pero al
  cerrar la fase 1 hay que agregar el paquete EDT (por ejemplo, **2.1 Boleta electrónica**)
  al §9 y la app `boletas` al §3.
- §8: el comprobante interno de la v1 se mantiene para tarjeta; la interfaz **nunca** llama
  boleta a algo que no lo es.
- Se mantiene: lógica en `servicios.py`, `id_almacen` en toda tabla, aislamiento,
  `TIMESTAMPTZ`, montos `NUMERIC(n,0)` y ninguna prueba toca datos reales.

## 8. Próximo paso

Fase 1. Para empezarla necesito que respondas la **D1** (qué RUT), porque cambia el orden:
si no hay RUT disponible, la fase 7 queda en pausa y conviene avanzar hasta la 6.

## 9. Fuentes (consultadas el 2026-11-22)

- SII, *Instructivo técnico boleta electrónica* (28/10/2021):
  https://www.sii.cl/factura_electronica/factura_mercado/Instructivo_Emision_Boleta_Elect.pdf
- SII, API REST de boleta (Swagger): https://www4c.sii.cl/bolcoreinternetui/api/
- SII, voucher como boleta y modelos de emisión: https://www.sii.cl/destacados/boleta_electronica_voucher/
- SII, preguntas frecuentes: https://www.sii.cl/preguntas_frecuentes/factura_electronica/001_003_7859.htm
  y https://www.sii.cl/preguntas_frecuentes/factura_electronica/001_003_7799.htm
- SII, fin del Resumen de Ventas Diarias (Res. 53/2022): https://www.sii.cl/noticias/2022/040822noti01rp.htm
- SII, Res. Ex. 53/2025 (entrega impresa o virtual; deja sin efecto la Res. 12/2025): https://www.sii.cl/normativa_legislacion/resoluciones/2025/reso53.pdf
- SII, Res. Ex. 207/2025 (timbre opcional en el impreso desde 2026): https://www.sii.cl/normativa_legislacion/resoluciones/2025/reso207.pdf
- SII, Res. Ex. 60/2023 (monto mínimo $1): https://www.sii.cl/normativa_legislacion/resoluciones/2023/reso60.pdf
- Bibliotecas evaluadas: cl-sii (Python, sólo lectura) https://pypi.org/project/cl-sii/ ;
  facturacion_electronica (Python, boleta «no portado aún») https://github.com/bluemindsspa/facturacion_electronica ;
  LibreDTE (PHP, referencia) https://mintlify.com/LibreDTE/libredte-lib-core
