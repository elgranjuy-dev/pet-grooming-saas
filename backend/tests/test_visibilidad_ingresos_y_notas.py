import os
from datetime import date, timedelta
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-furgo-ingresos-notas-2026-ok")

from backend.core.database import get_db
from backend.core.security import SecurityManager
from backend.main import app
from backend.tests.test_registro_self_service import FakeRegistroDB


def _db_base_operativo() -> FakeRegistroDB:
    db = FakeRegistroDB()
    for tbl in ("mascotas", "citas", "caja", "inventario", "notas_operativas"):
        db.tables.setdefault(tbl, [])

    db.tables["organizaciones"].append(
        {"id": "org-1", "nombre": "Lomitos Felices GDL", "plan": "Pro", "estado": "Activa"}
    )
    db.tables["sucursales"].append(
        {"id": "suc-1", "organizacion_id": "org-1", "nombre": "Providencia", "activa": True}
    )
    db.tables["usuarios_crm"].extend(
        [
            {"id": "usr-dueno", "organizacion_id": "org-1", "sucursal_id": "suc-1", "nombre": "Paola", "rol": "Dueño", "pin": "1234", "activo": True},
            {"id": "usr-cajero", "organizacion_id": "org-1", "sucursal_id": "suc-1", "nombre": "Mateo", "rol": "Cajero", "pin": "3030", "activo": True},
            {"id": "usr-recep", "organizacion_id": "org-1", "sucursal_id": "suc-1", "nombre": "Daniela", "rol": "Recepcionista", "pin": "2020", "activo": True},
            {"id": "usr-estil", "organizacion_id": "org-1", "sucursal_id": "suc-1", "nombre": "Iván", "rol": "Estilista", "pin": "4040", "activo": True},
        ]
    )
    return db


def test_rbac_ingresos_totales_vs_solo_hoy_en_dashboard_y_caja() -> None:
    db = _db_base_operativo()
    hoy = date(2026, 12, 5)
    ayer = hoy - timedelta(days=1)
    hace_mes = hoy - timedelta(days=30)

    db.tables["caja"].extend(
        [
            {"id": "m-1", "organizacion_id": "org-1", "sucursal_id": "suc-1", "concepto": "Corte hoy", "monto": 550.0, "metodo_pago": "Efectivo", "estilista": "Iván", "fecha": f"{hoy.isoformat()}T10:00:00"},
            {"id": "m-2", "organizacion_id": "org-1", "sucursal_id": "suc-1", "concepto": "Baño ayer", "monto": 350.0, "metodo_pago": "Tarjeta", "estilista": "Iván", "fecha": f"{ayer.isoformat()}T11:00:00"},
            {"id": "m-3", "organizacion_id": "org-1", "sucursal_id": "suc-1", "concepto": "Spa mes pasado", "monto": 10000.0, "metodo_pago": "Transferencia", "estilista": "Iván", "fecha": f"{hace_mes.isoformat()}T12:00:00"},
        ]
    )

    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        jwt_dueno, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1", sucursal_id="suc-1", usuario_id="usr-dueno", usuario_nombre="Paola", rol="Dueño"
        )
        jwt_cajero, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1", sucursal_id="suc-1", usuario_id="usr-cajero", usuario_nombre="Mateo", rol="Cajero"
        )

        # 1. Dueño ve el total histórico acumulado ($10,900) y los 3 movimientos
        r_dash_d = client.get("/api/dashboard", params={"fecha_local": hoy.isoformat()}, headers={"Authorization": f"Bearer {jwt_dueno}"})
        assert r_dash_d.status_code == 200
        assert r_dash_d.json()["kpis"]["solo_dia_actual"] is False
        assert r_dash_d.json()["kpis"]["ingresos_totales"] == 10900.0
        assert r_dash_d.json()["kpis"]["ingresos_hoy"] == 550.0

        r_caja_d = client.get("/api/caja", params={"fecha_local": hoy.isoformat()}, headers={"Authorization": f"Bearer {jwt_dueno}"})
        assert r_caja_d.status_code == 200
        assert r_caja_d.json()["solo_dia_actual"] is False
        assert r_caja_d.json()["total_ingresos"] == 10900.0
        assert len(r_caja_d.json()["movimientos"]) == 3

        # 2. Cajero (sin caja_ver_ingresos_totales por defecto) SOLO ve ingresos de hoy ($550), nunca acumulados
        r_dash_c = client.get("/api/dashboard", params={"fecha_local": hoy.isoformat()}, headers={"Authorization": f"Bearer {jwt_cajero}"})
        assert r_dash_c.status_code == 200
        kpis_c = r_dash_c.json()["kpis"]
        assert kpis_c["solo_dia_actual"] is True
        assert kpis_c["ingresos_totales"] is None
        assert kpis_c["ticket_promedio"] is None
        assert kpis_c["ingresos_hoy"] == 550.0
        assert r_dash_c.json()["predicciones_citas"]["resumen"]["ingreso_estimado_mxn"] is None
        assert "10900" not in r_dash_c.text
        assert "10000" not in r_dash_c.text

        r_caja_c = client.get("/api/caja", params={"fecha_local": hoy.isoformat()}, headers={"Authorization": f"Bearer {jwt_cajero}"})
        assert r_caja_c.status_code == 200
        assert r_caja_c.json()["solo_dia_actual"] is True
        assert r_caja_c.json()["total_ingresos"] == 550.0
        assert len(r_caja_c.json()["movimientos"]) == 1
        assert "10000" not in r_caja_c.text
    finally:
        app.dependency_overrides.clear()


def test_notas_personales_privadas_y_notas_publicas_inmutables_por_perfil() -> None:
    db = _db_base_operativo()
    hoy = "2026-12-05"

    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        jwt_dueno, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1", sucursal_id="suc-1", usuario_id="usr-dueno", usuario_nombre="Paola", rol="Dueño"
        )
        jwt_cajero, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1", sucursal_id="suc-1", usuario_id="usr-cajero", usuario_nombre="Mateo", rol="Cajero"
        )
        jwt_recep, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1", sucursal_id="suc-1", usuario_id="usr-recep", usuario_nombre="Daniela", rol="Recepcionista"
        )
        jwt_estil, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1", sucursal_id="suc-1", usuario_id="usr-estil", usuario_nombre="Iván", rol="Estilista"
        )

        # 1. Cajero crea una NOTA PERSONAL -> otros perfiles (Recep/Estilista) NO la ven; el Dueño SÍ la ve en solo lectura
        r_pers = client.post(
            "/api/notas",
            json={"visibilidad": "personal", "titulo": "Recordatorio mío", "contenido": "Pedir cambio de monedas", "fecha_nota": hoy},
            headers={"Authorization": f"Bearer {jwt_cajero}"},
        )
        assert r_pers.status_code == 201, r_pers.text
        nota_pers_id = r_pers.json()["nota"]["id"]
        assert r_pers.json()["nota"]["puede_editar"] is True

        # Dueño SÍ ve la nota personal del Cajero (pero en solo lectura: puede_editar=False)
        r_dueno_list = client.get("/api/notas", params={"fecha": hoy}, headers={"Authorization": f"Bearer {jwt_dueno}"})
        assert r_dueno_list.status_code == 200
        nota_en_dueno = next((n for n in r_dueno_list.json()["notas"] if n["id"] == nota_pers_id), None)
        assert nota_en_dueno is not None
        assert nota_en_dueno["puede_editar"] is False
        assert nota_en_dueno["puede_eliminar"] is False

        # Recepcionista y Estilista NO ven la nota personal del Cajero
        assert all(n["id"] != nota_pers_id for n in client.get("/api/notas", params={"fecha": hoy}, headers={"Authorization": f"Bearer {jwt_recep}"}).json()["notas"])
        assert all(n["id"] != nota_pers_id for n in client.get("/api/notas", params={"fecha": hoy}, headers={"Authorization": f"Bearer {jwt_estil}"}).json()["notas"])

        # Dueño tampoco puede editar ni borrar la nota personal del Cajero (solo lectura)
        assert client.put(f"/api/notas/{nota_pers_id}", json={"contenido": "Hack"}, headers={"Authorization": f"Bearer {jwt_dueno}"}).status_code == 403
        assert client.delete(f"/api/notas/{nota_pers_id}", headers={"Authorization": f"Bearer {jwt_dueno}"}).status_code == 403

        # Cajero SÍ puede verla y editarla
        r_edit = client.put(
            f"/api/notas/{nota_pers_id}",
            json={"contenido": "Pedir cambio de $500"},
            headers={"Authorization": f"Bearer {jwt_cajero}"},
        )
        assert r_edit.status_code == 200
        assert r_edit.json()["nota"]["contenido"] == "Pedir cambio de $500"

        # 2. Recepcionista intenta crear nota pública SIN seleccionar perfiles -> HTTP 422
        r_bad_pub = client.post(
            "/api/notas",
            json={"visibilidad": "publica", "contenido": "Sin perfiles", "perfiles_visibles": [], "fecha_nota": hoy},
            headers={"Authorization": f"Bearer {jwt_recep}"},
        )
        assert r_bad_pub.status_code == 422

        # 3. Recepcionista crea NOTA PÚBLICA visible solo para Cajero (sin marcar Dueño) -> Dueño igualmente la ve
        r_pub = client.post(
            "/api/notas",
            json={
                "visibilidad": "publica",
                "titulo": "Secadora #2 en revisión",
                "contenido": "Usar únicamente secadora #1 hasta que llegue el técnico.",
                "perfiles_visibles": ["Cajero"],
                "fecha_nota": hoy,
            },
            headers={"Authorization": f"Bearer {jwt_recep}"},
        )
        assert r_pub.status_code == 201, r_pub.text
        nota_pub_id = r_pub.json()["nota"]["id"]
        assert r_pub.json()["nota"]["es_inmutable"] is True
        assert r_pub.json()["nota"]["puede_editar"] is False

        # Dueño, Cajero y la autora Recepcionista SÍ la ven; Estilista NO la ve
        assert any(n["id"] == nota_pub_id for n in client.get("/api/notas", params={"fecha": hoy}, headers={"Authorization": f"Bearer {jwt_dueno}"}).json()["notas"])
        assert any(n["id"] == nota_pub_id for n in client.get("/api/notas", params={"fecha": hoy}, headers={"Authorization": f"Bearer {jwt_cajero}"}).json()["notas"])
        assert any(n["id"] == nota_pub_id for n in client.get("/api/notas", params={"fecha": hoy}, headers={"Authorization": f"Bearer {jwt_recep}"}).json()["notas"])
        assert all(n["id"] != nota_pub_id for n in client.get("/api/notas", params={"fecha": hoy}, headers={"Authorization": f"Bearer {jwt_estil}"}).json()["notas"])

        # 4. Inmutabilidad permanente: NI la autora NI el Dueño pueden editar o eliminar la nota pública (HTTP 403)
        assert client.put(f"/api/notas/{nota_pub_id}", json={"contenido": "Alterada"}, headers={"Authorization": f"Bearer {jwt_recep}"}).status_code == 403
        assert client.delete(f"/api/notas/{nota_pub_id}", headers={"Authorization": f"Bearer {jwt_recep}"}).status_code == 403
        assert client.put(f"/api/notas/{nota_pub_id}", json={"contenido": "Alterada"}, headers={"Authorization": f"Bearer {jwt_dueno}"}).status_code == 403
        assert client.delete(f"/api/notas/{nota_pub_id}", headers={"Authorization": f"Bearer {jwt_dueno}"}).status_code == 403

        # 5. Filtro dinámico por rango ('todas') devuelve notas de fechas pasadas y actuales
        client.post(
            "/api/notas",
            json={"visibilidad": "personal", "titulo": "Ayer", "contenido": "Nota anterior", "fecha_nota": "2026-12-01"},
            headers={"Authorization": f"Bearer {jwt_cajero}"},
        )
        r_todas = client.get("/api/notas", params={"fecha": hoy, "rango": "todas"}, headers={"Authorization": f"Bearer {jwt_dueno}"})
        assert r_todas.status_code == 200
        assert len(r_todas.json()["notas"]) == 3

        # 6. Cajero sí puede eliminar su propia nota personal
        assert client.delete(f"/api/notas/{nota_pers_id}", headers={"Authorization": f"Bearer {jwt_cajero}"}).status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_corte_de_caja_abierto_ciego_reconteo_y_ciego_total() -> None:
    from backend.services.corte_config import CorteCajaConfigService

    fb_prev = CorteCajaConfigService._leer_fallback()
    if "org-1:suc-1" in fb_prev:
        fb_prev.pop("org-1:suc-1", None)
        CorteCajaConfigService._guardar_fallback(fb_prev)

    db = _db_base_operativo()
    db.tables.setdefault("asistencias", [])
    hoy = "2026-12-05"

    # $1,000 en efectivo + $500 tarjeta hoy
    db.tables["caja"].extend(
        [
            {"id": "m-ef", "organizacion_id": "org-1", "sucursal_id": "suc-1", "concepto": "Corte", "monto": 1000.0, "metodo_pago": "Efectivo", "estilista": "Iván", "fecha": f"{hoy}T10:00:00"},
            {"id": "m-tj", "organizacion_id": "org-1", "sucursal_id": "suc-1", "concepto": "Baño", "monto": 500.0, "metodo_pago": "Tarjeta", "estilista": "Iván", "fecha": f"{hoy}T11:00:00"},
        ]
    )
    db.tables["asistencias"].append(
        {"id": "asist-1", "organizacion_id": "org-1", "sucursal_id": "suc-1", "usuario_id": "usr-cajero", "hora_entrada": f"{hoy}T09:00:00", "hora_salida": None}
    )

    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        jwt_dueno, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1", sucursal_id="suc-1", usuario_id="usr-dueno", usuario_nombre="Paola", rol="Dueño"
        )
        jwt_cajero, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1", sucursal_id="suc-1", usuario_id="usr-cajero", usuario_nombre="Mateo", rol="Cajero"
        )

        # 0. Por defecto toda sucursal nueva arranca en 'ciego_reconteo' con tolerancia $5
        r_def = client.get(
            "/api/caja/corte-config",
            headers={"Authorization": f"Bearer {jwt_dueno}"},
        )
        assert r_def.status_code == 200
        assert r_def.json()["modo_corte_caja"] == "ciego_reconteo"
        assert r_def.json()["tolerancia_corte"] == 5.0

        # 1. Cajero NO puede cambiar la configuración de corte (HTTP 403)
        r_forb = client.put(
            "/api/caja/corte-config",
            json={"modo_corte_caja": "abierto", "tolerancia_corte": 5},
            headers={"Authorization": f"Bearer {jwt_cajero}"},
        )
        assert r_forb.status_code == 403

        # 2. Dueño configura 'ciego_reconteo' con tolerancia $5
        r_cfg = client.put(
            "/api/caja/corte-config",
            json={"modo_corte_caja": "ciego_reconteo", "tolerancia_corte": 5},
            headers={"Authorization": f"Bearer {jwt_dueno}"},
        )
        assert r_cfg.status_code == 200
        assert r_cfg.json()["config"]["modo_corte_caja"] == "ciego_reconteo"

        # 3. Al abrir modal de corte, Cajero NO recibe el efectivo esperado ($1,000 nunca viaja)
        r_res = client.get(
            "/api/caja/resumen-corte-hoy",
            params={"fecha_local": hoy},
            headers={"Authorization": f"Bearer {jwt_cajero}"},
        )
        assert r_res.status_code == 200
        assert r_res.json()["mostrar_esperados"] is False
        assert r_res.json()["efectivo_esperado"] is None
        assert "1000" not in r_res.text

        # 4. Primer intento del Cajero con $920 (faltan $80) -> pide reconteo SIN cerrar y SIN revelar $1,000
        r_try1 = client.post(
            "/api/checkout",
            json={
                "asistencia_id": "asist-1",
                "monto_corte_caja": 920.0,
                "fondo_inicial": 0.0,
                "fecha_local": hoy,
                "intento_corte": 1,
                "validar_corte": True,
            },
            headers={"Authorization": f"Bearer {jwt_cajero}"},
        )
        assert r_try1.status_code == 200
        assert r_try1.json()["cerrado"] is False
        assert r_try1.json()["requiere_reconteo"] is True
        assert "1000" not in r_try1.text

        # 5. Segundo intento del Cajero con $950 (faltan $50) -> cierra, reporta faltante de $50 y audita para el Dueño
        r_try2 = client.post(
            "/api/checkout",
            json={
                "asistencia_id": "asist-1",
                "monto_corte_caja": 950.0,
                "fondo_inicial": 0.0,
                "fecha_local": hoy,
                "intento_corte": 2,
                "nota_aclaracion": "Se dieron $50 de cambio extra",
                "validar_corte": True,
            },
            headers={"Authorization": f"Bearer {jwt_cajero}"},
        )
        assert r_try2.status_code == 200
        assert r_try2.json()["cerrado"] is True
        assert r_try2.json()["faltante_detectado"] == 50.0
        assert any("FALTANTE -$50.00" in b.get("detalle", "") for b in db.tables["bitacora_auditoria"])

        # 6. Modo 'ciego_total': nunca reporta faltante al cajero aunque falte dinero
        db.tables["asistencias"].append(
            {"id": "asist-2", "organizacion_id": "org-1", "sucursal_id": "suc-1", "usuario_id": "usr-cajero", "hora_entrada": f"{hoy}T14:00:00", "hora_salida": None}
        )
        client.put(
            "/api/caja/corte-config",
            json={"modo_corte_caja": "ciego_total", "tolerancia_corte": 5},
            headers={"Authorization": f"Bearer {jwt_dueno}"},
        )
        r_blind = client.post(
            "/api/checkout",
            json={
                "asistencia_id": "asist-2",
                "monto_corte_caja": 800.0,
                "fecha_local": hoy,
                "intento_corte": 1,
                "validar_corte": True,
            },
            headers={"Authorization": f"Bearer {jwt_cajero}"},
        )
        assert r_blind.status_code == 200
        assert r_blind.json()["cerrado"] is True
        assert r_blind.json()["faltante_detectado"] is None
    finally:
        app.dependency_overrides.clear()

