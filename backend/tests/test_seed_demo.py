import os

from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-furgo-seed-2026")

from backend.core.database import get_db
from backend.core.security import SecurityManager
from backend.main import app
from backend.scripts.seed_demo_tenants import DEMO_TENANTS, generar_sql_seed, seed_demo_tenants
from backend.tests.test_cuotas import FakeSupabaseClient


def _headers_dueno(db: FakeSupabaseClient, org: dict) -> dict:
    suc = next(s for s in db.tables["sucursales"] if s["organizacion_id"] == org["id"])
    usr = next(
        (u for u in db.tables["usuarios_crm"] if u["organizacion_id"] == org["id"] and u.get("rol") == "Dueño"),
        {"id": org["id"], "nombre": f"Dueño ({org['nombre']})", "rol": "Dueño"},
    )
    token, _ = SecurityManager.generar_jwt_sesion(
        org_id=org["id"],
        sucursal_id=suc["id"],
        usuario_id=usr["id"],
        usuario_nombre=usr["nombre"],
        rol="Dueño",
        plan_nombre=org.get("plan", "Pro"),
    )
    return {"Authorization": f"Bearer {token}"}


def test_seed_crea_10_empresas_multi_plan_idempotente_y_valida_cuotas():
    db = FakeSupabaseClient()
    app.dependency_overrides[get_db] = lambda: db

    try:
        res1 = seed_demo_tenants(db)
        assert len(res1["creadas"]) == 10
        assert res1["omitidas"] == []
        assert res1["totales"]["organizaciones"] == 10
        assert res1["totales"]["sucursales"] == 20
        assert res1["totales"]["usuarios"] == 44
        assert res1["totales"]["clientes"] == 47
        assert res1["totales"]["mascotas"] == 54

        # Verificar cobertura de los 4 planes y ambos estados
        planes = {o["plan"] for o in db.tables["organizaciones"]}
        estados = {o["estado"] for o in db.tables["organizaciones"]}
        assert planes == {"Freemium", "Básico", "Pro", "Enterprise"}
        assert estados == {"Activa", "Suspendida"}

        # Idempotencia: segunda corrida no duplica nada
        res2 = seed_demo_tenants(db)
        assert len(res2["creadas"]) == 0
        assert len(res2["omitidas"]) == 10
        assert len(db.tables["organizaciones"]) == 10

        client = TestClient(app)

        # Escenario 1: Huellitas del Barrio (Freemium 5/5 clientes) -> 403 QUOTA_EXCEEDED -> recomienda Básico
        huellitas = next(o for o in db.tables["organizaciones"] if o["nombre"] == "Huellitas del Barrio")
        r_cli = client.post(
            "/api/clientes",
            headers=_headers_dueno(db, huellitas),
            json={"nombre": "Cliente Extra", "telefono": "5500009999"},
        )
        assert r_cli.status_code == 403
        assert r_cli.json()["detail"]["code"] == "QUOTA_EXCEEDED"
        assert r_cli.json()["detail"]["recurso"] == "clientes"
        assert r_cli.json()["detail"]["plan_sugerido"] == "Básico"

        # Escenario 2: Patitas Express CDMX (Freemium 2/2 usuarios) -> 403 QUOTA_EXCEEDED -> recomienda Básico
        patitas = next(o for o in db.tables["organizaciones"] if o["nombre"] == "Patitas Express CDMX")
        r_usr = client.post(
            "/api/personal",
            headers=_headers_dueno(db, patitas),
            json={"nombre": "Extra Estilista", "rol": "Estilista", "pin": "9999"},
        )
        assert r_usr.status_code == 403
        assert r_usr.json()["detail"]["code"] == "QUOTA_EXCEEDED"
        assert r_usr.json()["detail"]["recurso"] == "usuarios"
        assert r_usr.json()["detail"]["plan_sugerido"] == "Básico"

        # Escenario 3: Peludos Royal Mérida (Pro 5/5 sucursales) -> 403 QUOTA_EXCEEDED -> recomienda Enterprise
        peludos = next(o for o in db.tables["organizaciones"] if o["nombre"] == "Peludos Royal Mérida")
        r_suc = client.post(
            "/api/sucursales",
            headers=_headers_dueno(db, peludos),
            json={"nombre": "Sucursal 6 Norte", "direccion": "Mérida"},
        )
        assert r_suc.status_code == 403
        assert r_suc.json()["detail"]["code"] == "QUOTA_EXCEEDED"
        assert r_suc.json()["detail"]["recurso"] == "sucursales"
        assert r_suc.json()["detail"]["plan_sugerido"] == "Enterprise"

        # Escenario 4: Guau & Espuma Boutique (Suspendida) -> permite entrar pero devuelve cuenta_bloqueada=True por falta de pago
        r_login = client.post(
            "/api/saas/login",
            json={"email": "guau.espuma@demo.furgo.mx", "password": "furgo2026"},
        )
        assert r_login.status_code == 200
        assert r_login.json()["cuenta_bloqueada"] is True
        assert r_login.json()["motivo_bloqueo"] == "Falta de pago"

        r_tenant_login = client.post(
            "/api/auth/login-tenant",
            json={"usuario": "guau.espuma@demo.furgo.mx", "password": "furgo2026"},
        )
        assert r_tenant_login.status_code == 200
        assert r_tenant_login.json()["cuenta_bloqueada"] is True
        assert r_tenant_login.json()["motivo_bloqueo"] == "Falta de pago"

        guau = next(o for o in db.tables["organizaciones"] if o["nombre"] == "Guau & Espuma Boutique")
        sa_token, _ = SecurityManager.generar_jwt_superadmin("elgranjuy@gmail.com")
        r_imp_susp = client.post(
            f"/api/superadmin/organizaciones/{guau['id']}/impersonate",
            headers={"X-Superadmin-Token": sa_token},
        )
        assert r_imp_susp.status_code == 200
        assert r_imp_susp.json()["cuenta_bloqueada"] is True
        assert r_imp_susp.json()["motivo_bloqueo"] == "Falta de pago"
    finally:
        app.dependency_overrides.clear()


def test_generar_sql_seed_incluye_las_10_empresas():
    sql = generar_sql_seed()
    assert "BEGIN;" in sql and "COMMIT;" in sql
    for tenant in DEMO_TENANTS:
        assert tenant["email_propietario"] in sql
        assert tenant["nombre"] in sql


def test_superadmin_impersonate_organizacion_y_sucursal():
    db = FakeSupabaseClient()
    app.dependency_overrides[get_db] = lambda: db
    try:
        seed_demo_tenants(db)
        client = TestClient(app)

        club = next(o for o in db.tables["organizaciones"] if o["nombre"] == "El Grooming Club MX")
        sucs_club = [s for s in db.tables["sucursales"] if s["organizacion_id"] == club["id"]]
        suc_polanco = next(s for s in sucs_club if "Polanco" in s["nombre"])

        # Impersonate directo a una sucursal específica (Polanco) con JWT firmado de Super Admin
        sa_token, _ = SecurityManager.generar_jwt_superadmin("elgranjuy@gmail.com")
        res = client.post(
            f"/api/superadmin/organizaciones/{club['id']}/impersonate",
            headers={"X-Superadmin-Token": sa_token},
            json={"sucursal_id": suc_polanco["id"]},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["superadmin_impersonating"] is True
        assert body["organizacion_id"] == club["id"]
        assert body["sucursal_id"] == suc_polanco["id"]
        assert body["usuario"]["rol"] == "Dueño"
        assert "pin" not in body["usuario"]
        assert body["token"]

        # Verificar que el JWT emitido por SuperAdmin Impersonate funciona contra endpoints RBAC
        res_cuotas = client.get("/api/cuotas", headers={"Authorization": f"Bearer {body['token']}"})
        assert res_cuotas.status_code == 200
        assert res_cuotas.json()["organizacion_id"] == club["id"]

        # Verificar registro en auditoría
        aud = [
            e for e in db.tables["bitacora_auditoria"]
            if e.get("accion") == "SUPERADMIN_IMPERSONATE_TENANT"
        ]
        assert len(aud) == 1
    finally:
        app.dependency_overrides.clear()

