# TivoScanea — Guía de la aplicación

> **Para Claude (Desktop u otro asistente):** este documento describe cómo funciona
> TivoScanea tal como está desplegada (actualizado al 2026-10-17). Úsalo para
> entender la aplicación, responder preguntas sobre ella y ayudar a su autor a
> detectar y describir correcciones. **No tienes acceso al código ni a la base de
> datos**: el código lo modifica Claude Code en el repositorio, siguiendo el brief del
> proyecto (`CLAUDE.md`). Tu trabajo es dejar cada corrección lista para pasársela
> (ver «Cómo reportar una corrección», al final).

---

## 1. Qué es y para quién

Plataforma web que reemplaza el **cuaderno de ventas de un almacén de barrio
chileno**. Proyecto de título de Claudio Escobar (TIHI84, INACAP): se evalúa, se
defiende ante un docente y se pilotea en un almacén real.

- **Usuario real:** almacenero de ~47 años, atiende solo o con un ayudante, hoy anota
  en papel. Regla de diseño: *si una pantalla necesita explicación, está mal diseñada*.
- **Tres capacidades, en orden de importancia:**
  1. Registrar productos **escaneando el código de barras**, sin digitar.
  2. Registrar ventas **descontando el stock en la misma transacción**.
  3. **Reporte por semana, mes o año**: ganancia, más y menos vendidos, productos sin
     ventas, días y horarios de mayor demanda, comparación con períodos anteriores (el
     diferenciador comercial frente a Loyverse o Bsale).
- **Idioma:** español de Chile, con tuteo («Ingresa», «Escribe»), sin voseo.
  Montos en pesos sin decimales (`$1.990`).

**Producción:** https://app-tivoscanea-nppckr.azurewebsites.net

---

## 2. Roles

| Rol | Quién es | Qué puede hacer |
|---|---|---|
| **Operador** | El autor del proyecto (dueño de la plataforma) | Dar de alta almacenes con su primer administrador (pantalla «Almacenes»). Además es administrador de su propio almacén «de operación». |
| **Administrador** | El dueño del almacén | Todo lo del almacén: productos, stock, categorías, vendedores, ajustes de inventario, reporte mensual, alertas. También vende. |
| **Vendedor** | Quien atiende la caja | Registrar y anular ventas, consultar el inventario. **No** ve reportes, costos ni ganancias, **no** cambia precios ni stock a mano, **no** crea usuarios. |

Cada almacén ve **sólo sus propios datos** (multi-almacén aislado): un usuario nunca
puede ver ni tocar productos, ventas o usuarios de otro almacén.

---

## 3. Pantallas

Todas usan Bootstrap 5 y funcionan en computador, tablet y celular (revisado de 360 a 1920 px de ancho): bajo 1200 px el menú se recoge en el botón ☰; en el celular, la caja muestra «×» en vez de «Quitar», Editar y Ajustar del inventario van uno sobre otro y las tarjetas con montos del reporte ocupan todo el ancho. Colores de la marca (los del merchandising): verde #0E6B5C en el menú y los botones principales, una franja naranja #F2663C bajo el menú, fondo crema #FBF7F0; el naranja también marca el día de mayor venta en el gráfico del reporte. Rojo y amarillo quedan para errores y advertencias. Menú superior verde; a la derecha, el nombre del usuario abre «Mi contraseña» y «Salir». Al enviar un formulario, el botón muestra «Procesando…» y los toques repetidos se ignoran (no se envía dos veces).

### Para todos (con sesión)

| Pantalla | Ruta | Qué hace |
|---|---|---|
| Ingresar | `/cuentas/login/` | Correo y contraseña. Enlace «¿Olvidaste tu contraseña?» (ver §4.8). Tras 5 intentos fallidos con un correo (o 20 desde una misma conexión) se bloquea 15 minutos. |
| ¿Olvidaste tu contraseña? | `/cuentas/recuperar/` | Sin sesión. Con correo configurado, envía un enlace; si no, explica a quién pedir una contraseña nueva. |
| Mi contraseña | `/cuentas/contrasena/` | Enlace «Mi contraseña» en el menú: cambia la propia dando la actual. |
| Inicio | `/` | Botones grandes (Abrir caja, Escanear, Inventario, Reporte según el rol), cifras de productos y stock bajo; al administrador le muestra las **alertas** (stock bajo y «ya está disponible el reporte de…») con «Ver» y «Entendido». |
| **Caja** | `/ventas/caja/` | Punto de venta (ver §4.2). El campo de escaneo mantiene el foco: el lector de código de barras «escribe» el código y presiona Enter. |
| Ventas del día | `/ventas/` | Ventas de un día (hoy por omisión), total vendido, anuladas tachadas. |
| Comprobante | `/ventas/<n>/` | Comprobante imprimible de una venta; dice en lugar visible **«Comprobante interno de venta — no es boleta electrónica»**. Desde aquí se anula. |
| Inventario | `/productos/` | Lista de a 50 productos por página. **Buscar** por nombre, código de barras o descripción (cada palabra escrita debe aparecer; distingue tildes: «jabon» no encuentra «Jabón»). Filtros: **categoría** (incluye «Sin categoría», donde quedan los de alta rápida), **stock** (todos / stock bajo / sin stock) y **orden** (nombre, menos stock primero, menor precio primero). «Anterior»/«Siguiente» conservan búsqueda, filtros y orden; si nada coincide lo dice y ofrece «Limpiar filtros». Cada producto muestra su contenido junto al nombre («· 350 ml») y su descripción en una línea. El vendedor busca y filtra igual, pero sólo consulta. |

### Sólo administrador

| Pantalla | Ruta | Qué hace |
|---|---|---|
| Escanear producto | `/productos/escanear/` | Escanear un código: si existe, muestra el producto (con su costo) y permite **sumar stock**, anotando si se quiere el **costo nuevo por unidad**; si no, lleva al alta con el código ya puesto. |
| Nuevo producto | `/productos/nuevo/` | Código, nombre, descripción (opcional), contenido y unidad (opcional), categoría **o una categoría nueva escrita ahí mismo**, precio, stock mínimo, stock inicial. |
| Editar producto | `/productos/<id>/editar/` | Cambia datos, precio, descripción, contenido y categoría (también puede crear una nueva); **no** cambia el stock (eso va por entradas o ajustes). |
| Ajuste de inventario | `/productos/<id>/ajustar/` | Conteo físico → el sistema calcula la diferencia. Motivos: diferencia de inventario, producto dañado, producto vencido, corrección administrativa. |
| Categorías | `/productos/categorias/` | Crear categorías. |
| Vendedores | `/cuentas/vendedores/` | Crear vendedores (correo único en toda la plataforma); por cada uno: «Cambiar contraseña», «Desactivar»/«Reactivar» y «Eliminar» (ver §4.6). |
| Reporte | `/reportes/mensual/?mes=AAAA-MM`, `?periodo=semana&semana=AAAA-MM-DD`, `?periodo=anio&anio=AAAA` | Reporte por semana, mes o año (ver §4.4). |
| Indicadores | `/reportes/indicadores/?mes=AAAA-MM` | Los cuatro indicadores del piloto (ver §4.7). Por omisión, el mes en curso. |

### Sólo operador

| Pantalla | Ruta | Qué hace |
|---|---|---|
| Almacenes | `/plataforma/almacenes/` | Lista de almacenes clientes y alta de uno nuevo: razón social, RUT (se valida el dígito verificador), dirección, plan, y nombre/correo/contraseña inicial del administrador. Crea todo o nada. Abajo, la lista de administradores con «Cambiar contraseña». |

---

## 4. Cómo funcionan los procesos

### 4.1 Registrar producto (CU-01)
Escanear → si el código **no existe**, formulario con el código precargado → guardar.
El stock inicial queda registrado como un movimiento de **entrada**.
- Código ilegible: se digita a mano en el mismo campo.
- Código **ya registrado**: no se duplica; avisa «Ese código de barras ya está
  registrado en *Categoría*» y ofrece **sumar stock**.
- El código de barras es único **por almacén** (dos almacenes pueden tener el mismo).
- **Categoría nueva sin salir del formulario** (2026-11-15): bajo el selector hay un
  campo «… o crea una categoría nueva». Se crea junto con el producto: si el alta
  falla, la categoría tampoco queda. Si el nombre ya existe (sin importar mayúsculas
  ni espacios de más, «  bebidas » = «Bebidas»), **se usa la existente** y el mensaje
  de éxito lo dice («La categoría «Bebidas» ya existía y se usó esa»). Elegir una de
  la lista **y** escribir una nueva da el error «Elige una categoría de la lista o
  escribe una nueva, pero no las dos a la vez».
- **Descripción** (opcional, hasta 300 caracteres): sabor, variedad, marca.
- **Contenido** (opcional): cantidad y unidad del envase, p. ej. 350 ml, 1,5 L, 1 kg,
  6 unidades. Unidades: g, kg, ml (cc), L, m, unidades. Acepta coma decimal. Se puede
  escribir junto («350 ml», «500 cc», «1,5 litros», «250 gr»: la unidad escrita llena el
  selector) o sólo el número y elegir la unidad (2026-11-19). Si lo escrito y lo elegido
  no coinciden, pide dejar uno. Van las dos o ninguna. Es sólo informativo: **no** es venta por peso (eso es v2), no cambia
  stock ni ventas. Se ve en el inventario, en la caja junto al nombre y en el
  comprobante.
- **Costo por unidad** (opcional, 2026-11-19): lo que cobra el proveedor por cada
  unidad, en pesos sin decimales. Sólo lo ve el administrador (alta, edición,
  inventario y escaneo); el vendedor nunca lo ve, tampoco en la caja. Vacío significa
  «no se sabe», nunca cero. Puede ser mayor que el precio (una oferta). Se actualiza al
  editar el producto o al **sumar stock** («Costo por unidad, opcional»: si no cambió,
  se deja vacío). Cada venta **guarda el costo que tenía el producto ese día**: cambiar
  el costo no cambia la ganancia de ventas ya hechas. El inventario muestra la columna
  «Costo» y `?costo=sin` lista los productos sin costo anotado.
- La alta rápida de la caja no pide descripción, contenido ni costo; se completan
  editando.

### 4.2 Registrar venta (CU-02) — el caso crítico
Escanear cada producto → se arma el detalle → total → medio de pago (efectivo,
débito, crédito, transferencia) → confirmar. Al confirmar, **en una sola transacción**:
se descuenta el stock, se registran los movimientos de salida y se emite el
comprobante. Si algo falla, **no queda nada** registrado.
- **Stock insuficiente (6a):** el sistema no deja seguir sin confirmación explícita:
  «El sistema tiene 3 unidades de «X» y estás vendiendo 5. Si continúas, se registra
  una diferencia de inventario de 2 unidades.» Si se confirma, registra un **ajuste**
  por la diferencia y luego la venta. **El stock nunca queda negativo.**
- **Producto no registrado (2a):** desde la caja, cualquier rol puede darlo de alta
  rápido (sólo código, nombre y precio; sin categoría). El administrador completa la
  categoría después. Si la venta se abandona, el producto queda creado con stock 0.
- El **precio lo pone el servidor**, no la pantalla (no se puede alterar desde el
  navegador).
- Se guarda la hora de **apertura** y de **confirmación** de cada venta (sirve para
  medir cuánto tarda una venta).
- **Escaneos rápidos:** si se escanean varios productos seguidos, ninguno se pierde:
  se buscan en orden y se ve «Buscando el producto…». «Cobrar» espera a que terminen.
- **Si el sistema demora:** una búsqueda que tarda más de 8 s se corta con el aviso
  «El sistema está demorando y el código … no se agregó: escanéalo de nuevo». El cobro,
  en cambio, nunca se corta: a los 3 s avisa «No cierres esta pantalla ni cobres de
  nuevo». Si se pierde la conexión al cobrar, avisa que hay que revisar «Ventas» antes
  de cobrar otra vez (la venta pudo quedar registrada).

### 4.3 Anular venta (CU-03)
Desde el comprobante, **administrador o vendedor**. Exige **motivo** (mínimo 5
letras) y registra **quién y cuándo**. La venta no se borra: queda «anulada» y el
stock vuelve con movimientos de entrada.
- **Plazo:** hasta las **23:59 del día de la venta** (hora de Chile). Después se
  rechaza explicando el motivo: cerrado el día, el reporte y la reposición ya se
  decidieron.

### 4.4 Reporte por semana, mes o año (CU-04)
Sólo administrador. Arriba, tres pestañas: **Semana** (lunes a domingo), **Mes** y
**Año**; al lado, un selector con los períodos desde que el almacén empezó. Por
omisión, el último período cerrado (el mes anterior; la semana pasada; el año en curso
si el almacén no tenía registros el año anterior). Muestra:
- **Ventas, total vendido, venta promedio** (total ÷ ventas, con las unidades
  vendidas) y el cambio frente al período anterior. Sólo ventas vigentes.
- **Gráfico:** «Lo vendido cada día» en la semana y el mes (en la semana cada barra
  lleva su día: «lun 7»), «Lo vendido cada mes» en el año. Destaca el día o mes de más
  venta; al pasar el cursor, tocar o llegar con el teclado se ve el monto y las ventas;
  «Ver el detalle» abre lo mismo en tabla. Un período en curso o iniciado a la mitad
  sólo muestra lo transcurrido, sin inventar días en cero.
- **Ganancia** (2026-11-19): lo vendido menos lo que costó, el **margen** (de cada $100
  vendidos) y el costo de lo vendido. Usa el costo guardado en cada venta. Las ventas de
  productos sin costo, y todas las anteriores al 19-11-2026, **no se cuentan como costo
  cero**: quedan fuera y el reporte dice «Ganancia calculada sobre el 87,1 % de lo
  vendido», cuántos productos vendidos no tenían costo y enlaza a completarlos. Si
  ninguna venta tiene costo, explica cómo anotarlo en vez de mostrar una ganancia en
  cero. Vender bajo el costo da ganancia negativa (en rojo).
- **Productos más vendidos** (top 10 por unidades; los empates comparten lugar).
- **Productos menos vendidos:** se vendieron, pero poco (los 10 de más abajo), sin
  repetir los que ya están entre los más vendidos; con el stock de hoy. Con 10
  productos vendidos o menos dice que todos aparecen arriba.
- **Productos sin ventas:** registrados antes de que termine el período y sin ninguna
  venta en él; cuántos son, cuántas unidades tienen en stock, cuánto valen **a precio
  de venta** y **cuánto costaron** (sólo los que tienen costo; dice cuántos no lo
  tienen). Lista los 20 con más stock; marca
  «registrado el dd-mm» a los que se agregaron durante el período.
- **Por categoría:** unidades y monto; los productos sin categoría van aparte.
- **Por día de la semana** (mes y año), con **promedio por día** (un mes trae 4 o 5 de
  cada día). En la semana no aparece: cada día está una vez en el gráfico.
- **Por franja horaria:** Mañana 07:00–10:59 · Mediodía 11:00–13:59 · Tarde
  14:00–17:59 · Noche 18:00–21:59 · Resto 22:00–06:59 (supuestos iniciales, no
  medición).
- **Comparación con períodos anteriores** (8 semanas, 6 meses o 5 años), con
  variación % sólo entre períodos **completos y seguidos**. Si no se puede comparar, lo
  dice y explica por qué: período en curso, anterior sin ventas, o almacén que empezó a
  la mitad.
- Período **sin ventas**: lo dice en vez de mostrar tablas vacías.
- Cada consulta queda registrada con su tipo de período (indicador «uso de la
  reportería»).

### 4.5 Alertas (CU-05 y cierre de mes)
Tareas programadas en Azure (WebJobs), hora de Chile:
- **06:30 — stock bajo:** si hay productos con stock **igual o menor** al mínimo,
  deja la alerta «Hay N productos con stock bajo el mínimo» en el inicio del
  administrador. Si no hay ninguno, no genera alerta.
- **00:15 — cierre de mes:** avisa «Ya está disponible el reporte de *mes*» cuando el
  mes anterior tuvo ventas. Corre a diario pero avisa una sola vez por mes.

### 4.6 Gestionar vendedor (CU-06)
El administrador crea vendedores con nombre, correo y contraseña (con las reglas de
seguridad de Django). Si el correo ya existe en cualquier almacén, lo rechaza.
- **Eliminar:** pide confirmación («Esto no se puede deshacer») y borra la cuenta
  sólo si el vendedor **nunca registró nada** (ventas, anulaciones, movimientos,
  productos). Si ya vendió, no se puede: el sistema guarda quién hizo cada venta. En
  ese caso la pantalla ofrece **desactivar la cuenta**.
- **Desactivar / Reactivar:** la cuenta desactivada no puede ingresar y su sesión
  abierta se cierra; sus ventas se mantienen con su nombre. Aparece al final de la
  lista con la etiqueta «Cuenta desactivada».
- Queda registrado quién eliminó, desactivó o reactivó (log del servidor).

### 4.8 Contraseñas
- **Cambiar la propia:** «Mi contraseña» en el menú; pide la actual.
- **Olvidó la contraseña, sin correo:** el administrador asigna una nueva a un
  vendedor (Vendedores → «Cambiar contraseña»); el operador, a un administrador
  (Almacenes → Administradores). Nadie puede asignarse una a sí mismo por esta vía, y
  el administrador sólo a los vendedores de su almacén. La sesión que esa persona
  tuviera abierta se cierra. Queda registrado quién la cambió (no la contraseña).
- **Intentos fallidos:** después de 5 intentos fallidos con el mismo correo, o 20
  desde la misma conexión, el ingreso se bloquea 15 minutos y la pantalla lo dice. Al
  ingresar bien, o al cambiar la contraseña (por correo o el administrador), se borra
  el contador de ese correo.
- **Olvidó la contraseña, por correo:** «¿Olvidaste tu contraseña?» envía un enlace
  que sirve una vez y vence en una hora. La pantalla responde igual exista o no el
  correo (no revela quién está registrado). Máximo 3 correos por dirección y hora.
  Sólo funciona si se configuró el correo; si no, la pantalla explica a quién
  pedírsela. Se envía con Azure Communication Services desde una dirección
  `DoNotReply@….azurecomm.net` (dominio de prueba de Azure: puede caer en spam y
  admite pocos correos por hora; para producción hace falta un dominio propio).

### 4.7 Indicadores
Miden el efecto de TivoScanea en el almacén piloto. Cada tarjeta muestra el valor del
mes y, como «Antes de TivoScanea», el texto **«Por medir en el levantamiento»**: la
línea base se mide con el almacén al empezar el piloto y nunca se muestra un número
inventado ni un cero en su lugar.
- **Tiempo para registrar una venta:** mediana de (confirmación − apertura de la
  venta), incluidas las anuladas. Una venta con apertura de más de 12 h atrás no se mide.
- **Productos que se quedaron sin stock:** veces que el stock de un producto llegó a
  0 según los movimientos, cuántos productos, tiempo típico hasta reponer y cuántos
  siguen sin reponer.
- **Diferencias de inventario:** ajustes de stock del mes, unidades y productos; no
  cuenta los de «Alta rápida en caja».
- **Uso del reporte mensual:** cuántas veces se abrió y en cuántos días distintos.
  Abrir la pantalla de indicadores no cuenta.

Si no hubo ventas o movimientos en el mes, la tarjeta lo dice en vez de mostrar cero.

---

## 5. Reglas que no se cambian sin decidirlo con el autor

- **Toda variación de stock deja un movimiento** (entrada, salida o ajuste con
  motivo). No hay forma de cambiar el stock «a mano».
- **La venta es una sola transacción**: o queda todo, o nada.
- **El comprobante no es boleta** y la aplicación nunca debe decir que lo es (la v1
  no emite documentos tributarios: Ley 21.210, SII fuera de alcance).
- **Honestidad de los datos:** no se inventan cifras. Sin datos suficientes, la
  pantalla lo dice; los indicadores sin línea base se muestran «por medir».
- **Aislamiento entre almacenes** en toda consulta.
- **Stack fijo:** Python 3.12, Django 5.2, PostgreSQL 16, plantillas Django +
  Bootstrap 5 + JavaScript simple. **No** React, Vue, Celery, Redis ni otros
  frameworks: si una corrección parece requerirlos, hay que plantearlo como decisión.

---

## 6. Datos (resumen del modelo)

| Tabla | Guarda |
|---|---|
| `almacen` | Razón social, RUT, plan, dirección, plazo de anulación |
| `usuario` | Nombre, correo, rol (admin/vendedor), almacén |
| `categoria`, `producto` | Catálogo: código de barras, precio, stock actual y mínimo, autor del alta; descripción, contenido (cantidad + unidad) y costo por unidad opcionales |
| `venta`, `detalle_venta` | Ventas con total, medio de pago, estado, datos de anulación; cada línea guarda precio y costo del momento |
| `movimiento_stock` | Bitácora de entradas, salidas y ajustes (con motivo) |
| `franja_horaria` | Franjas del reporte, por almacén |
| `acceso_reporte` | Cada consulta del reporte |
| `alerta` | Avisos del panel (stock bajo, cierre de mes) y quién los vio |

---

## 7. Dónde corre (infraestructura)

- **Azure, región Brasil Sur**, suscripción Azure for Students (crédito vence el
  30/12/2026).
- **App Service B1 Linux** (la aplicación, HTTPS obligatorio) + **PostgreSQL 16**
  sin acceso desde Internet + **Key Vault** para secretos. ~USD 13–15/mes.
- **Despliegue automático:** cada cambio que entra a la rama `main` en GitHub pasa
  pruebas (CI) y se publica solo en ~5 minutos.
- Decisión de costo: **no hay Application Gateway ni WAF** (costaban ~USD 320/mes).

---

## 8. Limitaciones conocidas (no son errores)

- No emite boleta electrónica ni cobra con pasarela de pago (fuera de la v1).
- No hay registro autoservicio de almacenes: los crea el operador.
- Un almacén que cierra después de medianoche queda mal modelado (la venta de la
  01:30 cuenta para el día calendario en que ocurrió).
- Magallanes (sin horario de invierno) queda desfasado una hora.
- El monitoreo avisa por correo al operador si la app deja de responder, si hay
  errores del servidor, si la base de datos cae o si el disco pasa el 80 %. No hay
  aviso desde fuera de Azure.
- Un producto dado de alta en la caja queda en 0 después de su primera venta y cuenta
  como «se quedó sin stock» (nunca tuvo stock registrado).
- Un producto creado desde el admin de Django con stock, sin movimiento de entrada,
  descuadra su serie de quiebres (todo lo demás pasa por los servicios).
- No hay pantalla para «productos por revisar» de la alta rápida (se identifican por
  el motivo del ajuste).
- Una contraseña asignada por el administrador no obliga a cambiarla al ingresar (el
  modelo de datos no tiene ese campo). El tope de correos de recuperación es por
  proceso del servidor, así que en la práctica puede llegar al doble.
- No hay productos a granel (jamón, queso por peso): la cantidad vendida es siempre
  en unidades enteras. **Decidido para la v2** (2026-11-14): exige cambiar el modelo
  de datos (unidad de venta, cantidades en gramos) y el reporte. El «contenido» del
  producto (350 ml, 1 kg) es sólo descriptivo y no cambia esto.
- La búsqueda del inventario distingue tildes («cafe» no encuentra «Café»). Quitarlo
  exige la extensión `unaccent` de PostgreSQL; no está instalada.
- El comprobante muestra el contenido **actual** del producto, no el que tenía al
  momento de la venta (igual que el nombre).
- La ganancia no se completa hacia atrás: las ventas anteriores al 19-11-2026 y las de
  productos sin costo quedan fuera del cálculo (el reporte dice qué parte cubre). La
  comparación con períodos anteriores sigue siendo por monto vendido, no por ganancia.
  El costo es el último anotado (no promedia lotes comprados a distinto precio).

---

## 9. Cómo reportar una corrección

Ayuda al autor a dejar cada problema así, para pegárselo a Claude Code:

```markdown
### Corrección: <título corto>

- **Pantalla / ruta:** p. ej. Caja (`/ventas/caja/`)
- **Rol con el que se probó:** operador / administrador / vendedor
- **Pasos:** 1. … 2. … 3. …
- **Qué pasó:** (texto exacto del mensaje de error, si hubo)
- **Qué debería pasar:**
- **Tipo:** error · texto/lenguaje · usabilidad · regla de negocio · nueva función
- **¿Contradice alguna regla de la sección 5?** sí/no — cuál
- **Prioridad para el piloto:** bloqueante / importante / puede esperar
```

Recomendaciones para ti al ayudar:
- Distingue un **error** (la app no hace lo que esta guía dice) de un **cambio de
  requisito** (la guía dice otra cosa de lo que el almacenero necesita). Los cambios
  de requisito pueden tocar el informe del proyecto: márcalos así.
- Revisa los textos con el criterio del usuario real: lenguaje de almacén, no de
  programador; tuteo; sin tecnicismos.
- **Nunca** pidas ni anotes contraseñas, ni datos reales de clientes del almacén.
