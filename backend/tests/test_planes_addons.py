from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi.testclient import TestClient

from backend.core.database import get_db
from backend.core.security import SecurityManager
from backend.main import app
from backend.services.planes import DEFAULT_ADDONS_CATALOGO, DEFAULT_PLANES_CATALOGO


class _FakeResult:
    def __init__(self, data: List[Dict[str, Any]]):
        self.data = data


class _FakeTable:
    def __init__(self, store: Dict[str, List[Dict[str, Any]]], name: str):
        self.store = store
        self.name = name
        self._op = "select"
        self._filters: List[tuple[str, Any]] = []
        self._payload: Any = None
        self._order_col: Optional[str] = None
        self._order_desc = False
        self._limit: Optional[int] = None

    def select(self, *_args, **_kwargs):
        self._op = "select"
        return self

    def insert(self, payload: Any):
        self._op = "insert"
        self._payload = payload
        return self

    def update(self, payload: Dict[str, Any]):
        self._op = "update"
        self._payload = payload
        return self

    def eq(self, col: str, val: Any):
        self._filters.append((col, val))
        return self

    def order(self, col: str, desc: bool = False):
        self._order_col = col
        self._order_desc = desc
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def _matches(self, row: Dict[str, Any]) -> bool:
        return all(row.get(c) == v for c, v in self._filters)

    def execute(self) -> _FakeResult:
        if self.name not in self.store:
            raise RuntimeError(f"relation '{self.name}' does not exist")

        rows = self.store[self.name]
        if self._op == "select":
            res = [deepcopy(r) for r in rows if self._matches(r)]
            if self._order_col:
                res.sort(
                    key=lambda r: (r.get(self._order_col) is None, r.get(self._order_col)),
                    reverse=self._order_desc,
                )
            if self._limit is not None:
                res = res[: self._limit]
            return _FakeResult(res)

        if self._op == "insert":
            items = self._payload if isinstance(self._payload, list) else [self._payload]
            created = []
            for idx, item in enumerate(items, start=1):
                rec = deepcopy(item)
                rec.setdefault("id", f"{self.name}-{len(rows) + idx}")
                rows.append(rec)
                created.append(deepcopy(rec))
            return _FakeResult(created)

        if self._op == "update":
            updated = []
            for row in rows:
                if self._matches(row):
                    row.update(deepcopy(self._payload))
                    updated.append(deepcopy(row))
            return _FakeResult(updated)

        return _FakeResult([])


class _FakeDB:
    def __init__(self, tables: Dict[str, List[Dict[str, Any]]]):
        self.tables = tables

    def table(self, name: str) -> _FakeTable:
        return _FakeTable(self.tables, name)


def _crear_db_con_migracion() -> _FakeDB:
    return _FakeDB(
        {
            "organizaciones": [
                {
                    "id": "org-1",
                    "nombre": "Patitas Pro",
                    "plan_nombre": "Básico",
                    "plan": "Básico",
                    "estado_suscripcion": "activa",
                    "estado": "Activa",
                    "max_sucursales": 1,
                    "max_usuarios": 5,
                    "max_clientes": 500,
                    "created_at": "2026-12-01T10:00:00Z",
                }
            ],
            "sucursales": [
                {"id": "suc-1", "organizacion_id": "org-1", "nombre": "Matriz", "activa": True}
            ],
            "usuarios_crm": [
                {
                    "id": "usr-1",
                    "organizacion_id": "org-1",
                    "sucursal_id": "suc-1",
                    "nombre": "Ana Dueña",
                    "rol": "Dueño",
                    "pin": "1234",
                    "activo": True,
                }
            ],
            "clientes": [],
            "planes_catalogo": deepcopy(DEFAULT_PLANES_CATALOGO),
            "addons_catalogo": deepcopy(DEFAULT_ADDONS_CATALOGO),
            "suscripciones": [
                {
                    "id": "sub-1",
                    "organizacion_id": "org-1",
                    "plan_codigo": "basico",
                    "plan_nombre": "Básico",
                    "estado": "activa",
                    "ciclo_facturacion": "mensual",
                    "precio_pactado": 499.0,
                    "moneda": "MXN",
                    "sucursales_extra": 0,
                    "pasarela": "manual",
                    "created_at": "2026-12-01T10:00:00Z",
                }
            ],
            "addons_organizacion": [],
        }
    )


def _jwt_sesion() -> str:
    token, _exp = SecurityManager.generar_jwt_sesion(
        org_id="org-1",
        sucursal_id="suc-1",
        usuario_id="usr-1",
        usuario_nombre="Ana Dueña",
        rol="Dueño",
        plan_nombre="Básico",
    )
    return token


def test_saas_planes_fallback_referencial_sin_migracion() -> None:
    # Simula Supabase antes de ejecutar la migración 001 (sin tablas planes_catalogo / addons_catalogo)
    db = _FakeDB({"organizaciones": []})
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        resp = client.get("/api/saas/planes")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["moneda"] == "MXN"
        assert body["iva_pct"] == 16
        assert body["origen"] == "fallback_referencial"
        assert body["precios_provisionales"] is True
        assert [p["codigo"] for p in body["planes"]] == ["freemium", "basico", "pro", "enterprise"]
        assert len(body["addons"]) >= 5
    finally:
        app.dependency_overrides.clear()


def test_saas_planes_desde_supabase_y_edicion_dinamica_en_superadmin() -> None:
    db = _crear_db_con_migracion()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        # 1. Lectura pública inicial desde Supabase
        r0 = client.get("/api/saas/planes")
        assert r0.status_code == 200
        assert r0.json()["origen"] == "supabase"
        assert r0.json()["precios_provisionales"] is True

        # 2. Edición sin token Super Admin debe ser 401
        r_unauth = client.patch("/api/superadmin/catalogo-planes/basico", json={"precio_mensual": 449})
        assert r_unauth.status_code == 401

        # 3. Edición de plan tras estudio de costos (cambia precio y quita bandera provisional)
        sa_token, _ = SecurityManager.generar_jwt_superadmin("elgranjuy@gmail.com")
        headers = {"X-Superadmin-Token": sa_token}
        r_upd = client.patch(
            "/api/superadmin/catalogo-planes/basico",
            headers=headers,
            json={
                "precio_mensual": 449,
                "precio_anual": 4490,
                "max_clientes": 750,
                "es_precio_provisional": False,
            },
        )
        assert r_upd.status_code == 200
        assert r_upd.json()["plan"]["precio_mensual"] == 449.0
        assert r_upd.json()["plan"]["max_clientes"] == 750
        assert r_upd.json()["plan"]["es_precio_provisional"] is False

        # 4. Edición de add-on
        r_ad = client.patch(
            "/api/superadmin/catalogo-addons/whatsapp_pack_200",
            headers=headers,
            json={"precio_mensual": 129, "cantidad_incluida": 250, "es_precio_provisional": False},
        )
        assert r_ad.status_code == 200
        assert r_ad.json()["addon"]["precio_mensual"] == 129.0
        assert r_ad.json()["addon"]["cantidad_incluida"] == 250

        # 5. GET /api/saas/planes refleja cambios al instante sin reiniciar servidor
        r1 = client.get("/api/saas/planes")
        basico = next(p for p in r1.json()["planes"] if p["codigo"] == "basico")
        wa200 = next(a for a in r1.json()["addons"] if a["codigo"] == "whatsapp_pack_200")
        assert basico["precio_mensual"] == 449.0
        assert basico["es_precio_provisional"] is False
        assert wa200["precio_mensual"] == 129.0

        # 6. GET /api/cuotas también devuelve los nuevos precios y los add-ons disponibles
        r_cuotas = client.get(
            "/api/cuotas",
            headers={"Authorization": f"Bearer {_jwt_sesion()}"},
        )
        assert r_cuotas.status_code == 200
        cuotas_body = r_cuotas.json()
        basico_cuota = next(p for p in cuotas_body["planes_disponibles"] if p["nombre"] == "Básico")
        assert basico_cuota["precio_mensual"] == 449.0
        assert len(cuotas_body["addons_disponibles"]) == 5
    finally:
        app.dependency_overrides.clear()


def test_suscripcion_y_asignacion_addons_organizacion() -> None:
    db = _crear_db_con_migracion()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        # /api/saas/suscripcion requiere JWT
        r_no_jwt = client.get("/api/saas/suscripcion")
        assert r_no_jwt.status_code == 401

        # Asignar paquete WhatsApp 200 (x2 = 400 mensajes/mes) desde Super Admin
        sa_token, _ = SecurityManager.generar_jwt_superadmin("elgranjuy@gmail.com")
        r_assign = client.post(
            "/api/superadmin/organizaciones/org-1/addons",
            headers={"X-Superadmin-Token": sa_token},
            json={"addon_codigo": "whatsapp_pack_200", "cantidad_contratada": 2, "estado": "activo"},
        )
        assert r_assign.status_code == 200
        rec = r_assign.json()["addon_organizacion"]
        assert rec["cuota_incluida"] == 400
        assert rec["precio_pactado"] == 298.0

        # Consultar suscripción autenticada del tenant
        r_sub = client.get(
            "/api/saas/suscripcion",
            headers={"Authorization": f"Bearer {_jwt_sesion()}"},
        )
        assert r_sub.status_code == 200
        sub_body = r_sub.json()
        assert sub_body["origen_suscripcion"] == "suscripciones"
        assert sub_body["suscripcion"]["plan_codigo"] == "basico"
        assert len(sub_body["addons_contratados"]) == 1
        assert sub_body["addons_contratados"][0]["addon_codigo"] == "whatsapp_pack_200"
    finally:
        app.dependency_overrides.clear()


def test_migracion_sql_y_vistas_frontend_catalogo() -> None:
    root = Path(__file__).resolve().parent.parent.parent
    sql = (
        root / "backend" / "scripts" / "migrations" / "001_catalogo_planes_suscripciones_addons.sql"
    ).read_text(encoding="utf-8")
    superadmin_html = (root / "frontend" / "superadmin.html").read_text(encoding="utf-8")
    index_html = (root / "frontend" / "index.html").read_text(encoding="utf-8")

    for tabla in ("planes_catalogo", "addons_catalogo", "suscripciones", "addons_organizacion"):
        assert f"CREATE TABLE IF NOT EXISTS {tabla}" in sql
    assert "ON CONFLICT (codigo) DO NOTHING" in sql
    assert "es_precio_provisional" in sql
    assert "INSERT INTO suscripciones" in sql

    assert 'data-sa-tab="catalogo"' in superadmin_html
    assert 'id="sa-view-catalogo"' in superadmin_html
    assert 'id="upgrade-modal-addons-wrap"' in index_html
