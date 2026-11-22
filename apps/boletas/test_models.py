"""
Restricciones del modelo de la boleta electrónica (fase 2 de docs/PLAN_BOLETA_SII.md).
Los CAF y documentos son FICTICIOS: no los emitió el SII ni tienen validez tributaria.
"""

from datetime import date
from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from apps.almacenes.models import Almacen, ModeloEmision
from apps.boletas.models import Caf, DocumentoTributario, EstadoDocumento, TipoDTE
from apps.reporteria.models import Alerta, TipoAlerta
from apps.ventas.models import MedioPago, Venta

pytestmark = pytest.mark.django_db

XML_CAF_FICTICIO = '<AUTORIZACION><CAF version="1.0">ficticio</CAF></AUTORIZACION>'


def falla(funcion):
    with pytest.raises(IntegrityError), transaction.atomic():
        funcion()


def nuevo_caf(datos, **cambios):
    valores = dict(
        tipo_dte=TipoDTE.BOLETA,
        folio_desde=101,
        folio_hasta=200,
        folio_siguiente=101,
        fecha_autorizacion=date(2026, 10, 1),
        xml_caf=XML_CAF_FICTICIO,
        ref_clave_privada="caf-ficticio",
    )
    valores.update(cambios)
    return Caf.objects.del_almacen(datos.almacen).create(**valores)


def nuevo_documento(datos, **cambios):
    valores = dict(
        id_caf=datos.caf,
        tipo_dte=TipoDTE.BOLETA,
        folio=50,
        monto_total=Decimal("1500"),
        xml_firmado="<DTE>ficticio</DTE>",
    )
    valores.update(cambios)
    # Cada documento nuevo, con su propia venta (la de datos_a ya tiene boleta).
    valores.setdefault("id_venta", _otra_venta(datos))
    return DocumentoTributario.objects.del_almacen(datos.almacen).create(**valores)


class TestCaf:
    def test_un_rango_valido_se_guarda(self, datos_a):
        caf = nuevo_caf(datos_a)
        assert caf.folios_disponibles == 100

    @pytest.mark.parametrize(
        "cambios",
        [
            dict(folio_desde=0),
            dict(folio_desde=300),  # desde > hasta
            dict(folio_siguiente=100),  # antes del rango
            dict(folio_siguiente=202),  # más allá de agotado (hasta + 1)
        ],
        ids=["desde-cero", "desde-mayor-que-hasta", "siguiente-bajo", "siguiente-alto"],
    )
    def test_rango_incoherente_se_rechaza(self, datos_a, cambios):
        falla(lambda: nuevo_caf(datos_a, **cambios))

    def test_agotado_es_hasta_mas_uno(self, datos_a):
        assert nuevo_caf(datos_a, folio_siguiente=201).folios_disponibles == 0

    def test_tipo_desconocido_se_rechaza(self, datos_a):
        falla(lambda: nuevo_caf(datos_a, tipo_dte=33))

    def test_la_llave_privada_no_entra_a_la_base(self, datos_a):
        con_llave = XML_CAF_FICTICIO.replace("ficticio", "<RSASK>ficticia</RSASK>")
        falla(lambda: nuevo_caf(datos_a, xml_caf=con_llave))

    def test_mismo_inicio_de_rango_dos_veces_se_rechaza(self, datos_a):
        nuevo_caf(datos_a)
        falla(lambda: nuevo_caf(datos_a))

    def test_otro_almacen_puede_tener_el_mismo_rango(self, datos_a, datos_b):
        nuevo_caf(datos_a)
        nuevo_caf(datos_b)


class TestDocumentoTributario:
    def test_nace_pendiente_y_sin_envio(self, datos_a):
        documento = nuevo_documento(datos_a)
        documento.refresh_from_db()
        assert documento.estado == EstadoDocumento.PENDIENTE
        assert documento.track_id is None and documento.intentos_envio == 0

    def test_enviado_exige_numero_de_seguimiento_y_fecha(self, datos_a):
        falla(lambda: nuevo_documento(datos_a, estado=EstadoDocumento.ENVIADO))
        falla(
            lambda: nuevo_documento(
                datos_a, estado=EstadoDocumento.ENVIADO, track_id="123456789012345"
            )
        )
        nuevo_documento(
            datos_a,
            estado=EstadoDocumento.ENVIADO,
            track_id="123456789012345",
            fecha_envio=timezone.now(),
        )

    def test_pendiente_no_tiene_numero_de_seguimiento(self, datos_a):
        falla(lambda: nuevo_documento(datos_a, track_id="123456789012345"))

    def test_folio_repetido_en_el_almacen_se_rechaza(self, datos_a):
        # datos_a ya tiene la boleta folio 1 de su venta; otra venta del mismo almacén.
        falla(lambda: nuevo_documento(datos_a, folio=1))

    def test_una_venta_tiene_una_sola_boleta(self, datos_a):
        falla(lambda: nuevo_documento(datos_a, folio=2, id_venta=datos_a.venta))

    def test_monto_bajo_un_peso_se_rechaza(self, datos_a):
        falla(lambda: nuevo_documento(datos_a, monto_total=0))

    @pytest.mark.parametrize("campo, valor", [("folio", 0), ("tipo_dte", 33), ("estado", "x")])
    def test_valores_invalidos_se_rechazan(self, datos_a, campo, valor):
        falla(lambda: nuevo_documento(datos_a, **{campo: valor}))

    def test_nota_de_credito_exige_la_boleta_que_anula(self, datos_a):
        caf_nc = nuevo_caf(datos_a, tipo_dte=TipoDTE.NOTA_CREDITO, folio_desde=1)
        falla(lambda: nuevo_documento(datos_a, id_caf=caf_nc, tipo_dte=TipoDTE.NOTA_CREDITO))
        nota = nuevo_documento(
            datos_a,
            id_caf=caf_nc,
            tipo_dte=TipoDTE.NOTA_CREDITO,
            folio=1,
            id_venta=datos_a.venta,  # la misma venta de la boleta que anula
            id_documento_referencia=datos_a.documento,
        )
        assert list(datos_a.documento.notas_de_credito.all()) == [nota]

    def test_la_boleta_no_referencia_otro_documento(self, datos_a):
        falla(
            lambda: nuevo_documento(
                datos_a,
                id_documento_referencia=datos_a.documento,
            )
        )

    def test_la_venta_con_boleta_no_se_puede_borrar(self, datos_a):
        with pytest.raises(ProtectedError), transaction.atomic():
            datos_a.venta.delete()


class TestAlmacenHabilitadoParaBoleta:
    def test_por_defecto_no_esta_habilitado(self, datos_a):
        datos_a.almacen.refresh_from_db()
        assert datos_a.almacen.boleta_habilitada is False

    def test_habilitar_sin_los_datos_del_emisor_se_rechaza(self, datos_a):
        falla(
            lambda: Almacen.sin_aislamiento.filter(pk=datos_a.almacen.pk).update(
                boleta_habilitada=True
            )
        )

    def test_habilitar_con_todos_los_datos(self, datos_a):
        Almacen.sin_aislamiento.filter(pk=datos_a.almacen.pk).update(
            direccion="Calle Ficticia 123",
            giro="Almacén de barrio",
            acteco=472101,  # código ficticio para la prueba
            comuna="Comuna Ficticia",
            modelo_emision=ModeloEmision.VOUCHER_EN_TARJETA,
            fecha_resolucion_sii=date(2026, 11, 1),
            numero_resolucion_sii=0,  # 0 = ambiente de certificación
            boleta_habilitada=True,
        )

    @pytest.mark.parametrize(
        "campo, valor",
        [("modelo_emision", "otro"), ("acteco", 0), ("numero_resolucion_sii", -1)],
    )
    def test_valores_invalidos_se_rechazan(self, datos_a, campo, valor):
        falla(
            lambda: Almacen.sin_aislamiento.filter(pk=datos_a.almacen.pk).update(
                **{campo: valor}
            )
        )


def test_alerta_de_folios_bajos(datos_a):
    Alerta.objects.del_almacen(datos_a.almacen).create(
        tipo=TipoAlerta.FOLIOS_BAJOS, fecha_referencia=date(2026, 11, 22), mensaje="Ficticia"
    )


def _otra_venta(datos):
    return Venta.objects.del_almacen(datos.almacen).create(
        id_usuario=datos.vendedor, total=Decimal("1500"), medio_pago=MedioPago.EFECTIVO
    )
