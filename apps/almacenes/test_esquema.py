"""
El esquema real de PostgreSQL coincide con el modelo físico del brief (§3):
tipos, nulabilidad, defaults, restricciones e índices con nombre.
"""

import pytest
from django.db import connection

# tabla -> {columna: (tipo, admite_null)}
COLUMNAS = {
    "almacen": {
        "id_almacen": ("bigint", False),
        "razon_social": ("character varying(120)", False),
        "rut": ("character varying(12)", False),
        "direccion": ("character varying(200)", True),
        "plan": ("character varying(20)", False),
        "fecha_alta": ("timestamp with time zone", False),
        "activo": ("boolean", False),
        "hora_limite_anulacion": ("time without time zone", False),
        "giro": ("character varying(80)", True),
        "acteco": ("integer", True),
        "comuna": ("character varying(40)", True),
        "modelo_emision": ("character varying(20)", True),
        "fecha_resolucion_sii": ("date", True),
        "numero_resolucion_sii": ("integer", True),
        "boleta_habilitada": ("boolean", False),
    },
    "usuario": {
        "id_usuario": ("bigint", False),
        "id_almacen": ("bigint", False),
        "nombre": ("character varying(120)", False),
        "email": ("character varying(150)", False),
        "hash_password": ("character varying(128)", False),
        "rol": ("character varying(10)", False),
        "fecha_creacion": ("timestamp with time zone", False),
    },
    "categoria": {
        "id_categoria": ("bigint", False),
        "id_almacen": ("bigint", False),
        "nombre": ("character varying(80)", False),
    },
    "producto": {
        "id_producto": ("bigint", False),
        "id_almacen": ("bigint", False),
        "id_categoria": ("bigint", True),
        "codigo_barras": ("character varying(20)", False),
        "nombre": ("character varying(150)", False),
        "precio": ("numeric(10,0)", False),
        "stock_actual": ("integer", False),
        "stock_minimo": ("integer", False),
        "fecha_creacion": ("timestamp with time zone", False),
        "id_usuario_creacion": ("bigint", True),
        "descripcion": ("character varying(300)", True),
        "contenido": ("numeric(8,2)", True),
        "unidad_contenido": ("character varying(10)", True),
        "costo": ("numeric(10,0)", True),
    },
    "venta": {
        "id_venta": ("bigint", False),
        "id_almacen": ("bigint", False),
        "id_usuario": ("bigint", False),
        "fecha_hora": ("timestamp with time zone", False),
        "hora_inicio": ("timestamp with time zone", True),
        "total": ("numeric(12,0)", False),
        "medio_pago": ("character varying(20)", False),
        "estado": ("character varying(10)", False),
        "id_usuario_anulacion": ("bigint", True),
        "motivo_anulacion": ("character varying(200)", True),
        "fecha_anulacion": ("timestamp with time zone", True),
    },
    "detalle_venta": {
        "id_detalle": ("bigint", False),
        "id_almacen": ("bigint", False),
        "id_venta": ("bigint", False),
        "id_producto": ("bigint", False),
        "cantidad": ("integer", False),
        "precio_unitario": ("numeric(10,0)", False),
        "subtotal": ("numeric(12,0)", False),
        "costo_unitario": ("numeric(10,0)", True),
    },
    "movimiento_stock": {
        "id_movimiento": ("bigint", False),
        "id_almacen": ("bigint", False),
        "id_producto": ("bigint", False),
        "id_venta": ("bigint", True),
        "id_usuario": ("bigint", False),
        "tipo": ("character varying(10)", False),
        "cantidad": ("integer", False),
        "motivo": ("character varying(40)", True),
        "fecha_hora": ("timestamp with time zone", False),
    },
    "acceso_reporte": {
        "id_acceso": ("bigint", False),
        "id_almacen": ("bigint", False),
        "id_usuario": ("bigint", False),
        "mes_consultado": ("date", False),
        "tipo_periodo": ("character varying(10)", False),
        "fecha_hora": ("timestamp with time zone", False),
    },
    "franja_horaria": {
        "id_franja": ("bigint", False),
        "id_almacen": ("bigint", False),
        "nombre": ("character varying(20)", False),
        "orden": ("smallint", False),
        "hora_inicio": ("time without time zone", False),
        "hora_fin": ("time without time zone", False),
    },
    "alerta": {
        "id_alerta": ("bigint", False),
        "id_almacen": ("bigint", False),
        "tipo": ("character varying(20)", False),
        "fecha_referencia": ("date", False),
        "mensaje": ("character varying(200)", False),
        "fecha_hora": ("timestamp with time zone", False),
        "fecha_vista": ("timestamp with time zone", True),
        "id_usuario_vista": ("bigint", True),
    },
    "caf": {
        "id_caf": ("bigint", False),
        "id_almacen": ("bigint", False),
        "tipo_dte": ("smallint", False),
        "folio_desde": ("integer", False),
        "folio_hasta": ("integer", False),
        "folio_siguiente": ("integer", False),
        "fecha_autorizacion": ("date", False),
        "xml_caf": ("text", False),
        "ref_clave_privada": ("character varying(200)", False),
        "fecha_carga": ("timestamp with time zone", False),
    },
    "documento_tributario": {
        "id_documento": ("bigint", False),
        "id_almacen": ("bigint", False),
        "id_venta": ("bigint", False),
        "id_caf": ("bigint", False),
        "tipo_dte": ("smallint", False),
        "folio": ("integer", False),
        "fecha_emision": ("timestamp with time zone", False),
        "monto_total": ("numeric(12,0)", False),
        "xml_firmado": ("text", False),
        "estado": ("character varying(20)", False),
        "track_id": ("character varying(15)", True),
        "fecha_envio": ("timestamp with time zone", True),
        "intentos_envio": ("smallint", False),
        "detalle_estado": ("character varying(300)", True),
        "id_documento_referencia": ("bigint", True),
    },
}

RESTRICCIONES = {
    "uq_almacen_rut",
    "uq_usuario_email",
    "ck_usuario_rol",
    "uq_categoria",
    "uq_producto",
    "ck_producto_stock_actual",
    "ck_producto_contenido_coherente",
    "ck_producto_unidad_contenido",
    "ck_producto_costo",
    "ck_venta_estado",
    "ck_venta_anulacion_coherente",
    "ck_venta_anulacion_posterior",
    "ck_detalle_venta_cantidad",
    "ck_detalle_venta_costo_unitario",
    "ck_movimiento_stock_tipo",
    "ck_movimiento_stock_cantidad",
    "ck_movimiento_stock_motivo",
    "uq_franja_almacen_nombre",
    "uq_franja_almacen_orden",
    "ck_alerta_tipo",
    "ck_alerta_vista_coherente",
    "uq_alerta",
    "ck_acceso_reporte_periodo",
    "ck_almacen_modelo_emision",
    "ck_almacen_acteco",
    "ck_almacen_numero_resolucion",
    "ck_almacen_boleta_habilitada",
    "ck_caf_tipo_dte",
    "ck_caf_rango",
    "ck_caf_sin_clave_privada",
    "uq_caf",
    "ck_documento_tipo_dte",
    "ck_documento_estado",
    "ck_documento_folio",
    "ck_documento_monto",
    "ck_documento_intentos",
    "ck_documento_envio_coherente",
    "ck_documento_referencia",
    "uq_documento_folio",
    "uq_documento_venta_tipo",
}

INDICES = {
    "ix_usuario_almacen",
    "ix_producto_codigo",
    "ix_venta_fecha",
    "ix_venta_anuladas",
    "ix_detalle_venta",
    "ix_mov_prod_fecha",
    "ix_mov_almacen_fecha",
    "ix_acceso_almacen_fecha",
    "ix_franja_almacen",
    "ix_alerta_pendientes",
    "ix_caf_vigente",
    "ix_documento_pendientes",
    "ix_documento_caf",
}


def _consultar(sql, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


@pytest.mark.django_db
@pytest.mark.parametrize("tabla", list(COLUMNAS))
def test_columnas_literales(tabla):
    filas = _consultar(
        """
        SELECT a.attname, format_type(a.atttypid, a.atttypmod), NOT a.attnotnull
        FROM pg_attribute a
        WHERE a.attrelid = %s::regclass AND a.attnum > 0 AND NOT a.attisdropped
        """,
        [tabla],
    )
    reales = {nombre: (tipo, nulo) for nombre, tipo, nulo in filas}
    for columna, esperado in COLUMNAS[tabla].items():
        assert reales.get(columna) == esperado, f"{tabla}.{columna}"


@pytest.mark.django_db
def test_restricciones_con_nombre():
    nombres = {fila[0] for fila in _consultar("SELECT conname FROM pg_constraint")}
    assert RESTRICCIONES <= nombres


@pytest.mark.django_db
def test_indices_con_nombre():
    nombres = {
        fila[0]
        for fila in _consultar("SELECT indexname FROM pg_indexes WHERE schemaname='public'")
    }
    assert INDICES <= nombres


@pytest.mark.django_db
def test_indice_de_anuladas_es_parcial():
    (definicion,) = _consultar(
        "SELECT indexdef FROM pg_indexes WHERE indexname = 'ix_venta_anuladas'"
    )[0]
    assert "WHERE" in definicion and "anulada" in definicion


@pytest.mark.django_db
def test_indice_de_alertas_pendientes_es_parcial():
    (definicion,) = _consultar(
        "SELECT indexdef FROM pg_indexes WHERE indexname = 'ix_alerta_pendientes'"
    )[0]
    assert "WHERE (fecha_vista IS NULL)" in definicion


@pytest.mark.django_db
def test_defaults_en_la_base_de_datos():
    """Un INSERT directo (sin Django) recibe los DEFAULT del modelo físico."""
    (fila,) = _consultar("""
        INSERT INTO almacen (razon_social, rut, plan) VALUES ('Ficticio SQL', '1-9', 'basico')
        RETURNING activo, fecha_alta IS NOT NULL, hora_limite_anulacion::text
        """)
    assert fila == (True, True, "23:59:00")


@pytest.mark.django_db
def test_restricciones_del_contenido_del_producto():
    """Las CHECK del contenido (2026-11-15) dicen lo que el brief acordó."""
    filas = dict(
        _consultar(
            "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint "
            "WHERE conname IN (%s, %s)",
            ["ck_producto_contenido_coherente", "ck_producto_unidad_contenido"],
        )
    )
    coherente = filas["ck_producto_contenido_coherente"]
    assert "contenido IS NULL" in coherente and "unidad_contenido IS NULL" in coherente
    assert "contenido > (0)" in coherente
    unidad = filas["ck_producto_unidad_contenido"]
    for valor in ("'g'", "'kg'", "'ml'", "'L'", "'m'", "'un'"):
        assert valor in unidad


@pytest.mark.django_db
def test_restricciones_del_costo():
    """El costo (2026-11-19) es opcional y nunca negativo, en producto y en el detalle."""
    filas = dict(
        _consultar(
            "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint "
            "WHERE conname IN (%s, %s)",
            ["ck_producto_costo", "ck_detalle_venta_costo_unitario"],
        )
    )
    assert "costo IS NULL" in filas["ck_producto_costo"]
    assert "costo >= (0)" in filas["ck_producto_costo"]
    assert "costo_unitario IS NULL" in filas["ck_detalle_venta_costo_unitario"]
    assert "costo_unitario >= (0)" in filas["ck_detalle_venta_costo_unitario"]
