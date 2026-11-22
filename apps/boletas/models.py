"""
Boleta electrónica del SII (v2, cambio de modelo aprobado por el autor el 2026-11-22).
Requisitos y fuentes: docs/BOLETA_SII.md. Plan: docs/PLAN_BOLETA_SII.md.

- `caf`: rango de folios que el SII autoriza a un almacén para un tipo de documento.
  La llave privada del CAF (RSASK) NUNCA se guarda en la base: vive en Key Vault (o en un
  archivo local fuera del repositorio) y aquí sólo va el nombre del secreto.
- `documento_tributario`: cada boleta (39) o nota de crédito (61) emitida, con su XML firmado
  (el emisor debe conservarlo 6 años) y el estado de su envío al SII.

Coherencia que no expresa un CHECK y garantiza el servicio (como en detalle_venta):
documento.id_almacen == venta.id_almacen == caf.id_almacen, documento.tipo_dte == caf.tipo_dte
y el folio dentro del rango del CAF.
"""

from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Now
from django.utils import timezone

from apps.almacenes.aislamiento import ModeloDeAlmacen


class TipoDTE(models.IntegerChoices):
    BOLETA = 39, "Boleta electrónica"
    NOTA_CREDITO = 61, "Nota de crédito electrónica"


class EstadoDocumento(models.TextChoices):
    PENDIENTE = "pendiente", "Pendiente de envío"
    ENVIADO = "enviado", "Enviado al SII"
    ACEPTADO = "aceptado", "Aceptado por el SII"
    ACEPTADO_REPAROS = "aceptado_reparos", "Aceptado con reparos"
    RECHAZADO = "rechazado", "Rechazado por el SII"


class Caf(ModeloDeAlmacen):
    id_caf = models.BigAutoField(primary_key=True, db_column="id_caf")
    tipo_dte = models.SmallIntegerField(choices=TipoDTE.choices)
    folio_desde = models.IntegerField()
    folio_hasta = models.IntegerField()
    # Próximo folio a usar; folio_hasta + 1 = agotado.
    folio_siguiente = models.IntegerField()
    fecha_autorizacion = models.DateField()
    # El XML del CAF tal como lo entregó el SII, SIN el elemento RSASK.
    xml_caf = models.TextField()
    # Nombre del secreto que guarda la llave privada (Key Vault en producción).
    ref_clave_privada = models.CharField(max_length=200)
    fecha_carga = models.DateTimeField(default=timezone.now, db_default=Now())

    class Meta:
        db_table = "caf"
        default_manager_name = "sin_aislamiento"
        verbose_name = "CAF (folios autorizados)"
        verbose_name_plural = "CAF (folios autorizados)"
        constraints = [
            models.CheckConstraint(
                condition=Q(tipo_dte__in=TipoDTE.values), name="ck_caf_tipo_dte"
            ),
            models.CheckConstraint(
                condition=Q(folio_desde__gte=1)
                & Q(folio_desde__lte=F("folio_hasta"))
                & Q(folio_siguiente__gte=F("folio_desde"))
                & Q(folio_siguiente__lte=F("folio_hasta") + 1),
                name="ck_caf_rango",
            ),
            # Defensa en profundidad: la llave privada no puede quedar en la base.
            models.CheckConstraint(
                condition=~Q(xml_caf__contains="RSASK"), name="ck_caf_sin_clave_privada"
            ),
            models.UniqueConstraint(
                fields=["id_almacen", "tipo_dte", "folio_desde"], name="uq_caf"
            ),
        ]
        indexes = [
            # El CAF del que se toma el próximo folio: el que todavía tiene folios.
            models.Index(
                fields=["id_almacen", "tipo_dte"],
                name="ix_caf_vigente",
                condition=Q(folio_siguiente__lte=F("folio_hasta")),
            )
        ]

    def __str__(self):
        return f"{self.get_tipo_dte_display()} {self.folio_desde}–{self.folio_hasta}"

    @property
    def folios_disponibles(self):
        return self.folio_hasta - self.folio_siguiente + 1


class DocumentoTributario(ModeloDeAlmacen):
    id_documento = models.BigAutoField(primary_key=True, db_column="id_documento")
    id_venta = models.ForeignKey(
        "ventas.Venta",
        on_delete=models.PROTECT,
        db_column="id_venta",
        related_name="documentos_tributarios",
        db_index=False,
    )
    id_caf = models.ForeignKey(
        Caf,
        on_delete=models.PROTECT,
        db_column="id_caf",
        related_name="documentos",
        db_index=False,
    )
    tipo_dte = models.SmallIntegerField(choices=TipoDTE.choices)
    folio = models.IntegerField()
    fecha_emision = models.DateTimeField(default=timezone.now, db_default=Now())
    monto_total = models.DecimalField(max_digits=12, decimal_places=0)
    xml_firmado = models.TextField()
    estado = models.CharField(
        max_length=20,
        choices=EstadoDocumento.choices,
        default=EstadoDocumento.PENDIENTE,
        db_default=EstadoDocumento.PENDIENTE,
    )
    track_id = models.CharField(max_length=15, null=True, blank=True)
    fecha_envio = models.DateTimeField(null=True, blank=True)
    intentos_envio = models.SmallIntegerField(default=0, db_default=0)
    detalle_estado = models.CharField(max_length=300, null=True, blank=True)
    # La nota de crédito apunta a la boleta que anula.
    id_documento_referencia = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        db_column="id_documento_referencia",
        related_name="notas_de_credito",
        null=True,
        blank=True,
        db_index=False,
    )

    class Meta:
        db_table = "documento_tributario"
        default_manager_name = "sin_aislamiento"
        verbose_name = "documento tributario"
        verbose_name_plural = "documentos tributarios"
        constraints = [
            models.CheckConstraint(
                condition=Q(tipo_dte__in=TipoDTE.values), name="ck_documento_tipo_dte"
            ),
            models.CheckConstraint(
                condition=Q(estado__in=EstadoDocumento.values), name="ck_documento_estado"
            ),
            models.CheckConstraint(condition=Q(folio__gte=1), name="ck_documento_folio"),
            # Monto mínimo de la boleta: $1 (Res. Ex. 60/2023).
            models.CheckConstraint(condition=Q(monto_total__gte=1), name="ck_documento_monto"),
            models.CheckConstraint(
                condition=Q(intentos_envio__gte=0), name="ck_documento_intentos"
            ),
            # Pendiente <=> todavía no tiene número de seguimiento del SII.
            models.CheckConstraint(
                condition=Q(estado=EstadoDocumento.PENDIENTE, track_id__isnull=True)
                | (
                    ~Q(estado=EstadoDocumento.PENDIENTE)
                    & Q(track_id__isnull=False, fecha_envio__isnull=False)
                ),
                name="ck_documento_envio_coherente",
            ),
            # La nota de crédito referencia una boleta; la boleta no referencia nada.
            models.CheckConstraint(
                condition=Q(tipo_dte=TipoDTE.BOLETA, id_documento_referencia__isnull=True)
                | Q(tipo_dte=TipoDTE.NOTA_CREDITO, id_documento_referencia__isnull=False),
                name="ck_documento_referencia",
            ),
            models.UniqueConstraint(
                fields=["id_almacen", "tipo_dte", "folio"], name="uq_documento_folio"
            ),
            # Una venta tiene a lo más una boleta y una nota de crédito.
            models.UniqueConstraint(
                fields=["id_venta", "tipo_dte"], name="uq_documento_venta_tipo"
            ),
        ]
        indexes = [
            models.Index(
                fields=["id_almacen", "fecha_emision"],
                name="ix_documento_pendientes",
                condition=Q(estado=EstadoDocumento.PENDIENTE),
            ),
            models.Index(fields=["id_caf"], name="ix_documento_caf"),
        ]

    def __str__(self):
        return f"{self.get_tipo_dte_display()} N° {self.folio}"
