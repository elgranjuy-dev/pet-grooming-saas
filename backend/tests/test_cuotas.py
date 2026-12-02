import os
import uuid
from typing import Any, Dict, List, Optional

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-furgo-cuotas-2026")

from backend.core.database import get_db
from backend.core.security import SecurityManager
from backend.main import app


class _FakeResult:
    def __init__(self, data: List[Dict[str, Any]]) -> None:
        self.data = data


class _FakeQuery:
    def __init__(self, db: "FakeSupabaseClient", table_name: str) -> None:
        self._db = db
        self._table = table_name
        self._op = "select"
        self._payload: Any = None
        self._filters: List[Any] = []
        self._limit: Optional[int] = None

    def select(self, _columns: str = "*") -> "_FakeQuery":
        self._op = "select"
        return self

    def insert(self, payload: Any) -> "_FakeQuery":
        self._op = "insert"
        self._payload = payload
        return self

    def update(self, payload: Dict[str, Any]) -> "_FakeQuery":
        self._op = "update"
        self._payload = payload
        return self

    def delete(self) -> "_FakeQuery":
        self._op = "delete"
        return self

    def eq(self, col: str, val: Any) -> "_FakeQuery":
        self._filters.append(lambda row: row.get(col) == val)
        return self

    def neq(self, col: str, val: Any) -> "_FakeQuery":
        self._filters.append(lambda row: row.get(col) != val)
        return self

    def ilike(self, col: str, pattern: str) -> "_FakeQuery":
        needle = str(pattern or "").strip("%").lower()
        self._filters.append(lambda row: needle in str(row.get(col) or "").lower())
        return self

    def order(self, _col: str, desc: bool = False) -> "_FakeQuery":
        return self

    def limit(self, n: int) -> "_FakeQuery":
        self._limit = n
        return self

    def execute(self) -> _FakeResult:
        rows = self._db.tables.setdefault(self._table, [])

        if self._op == "insert":
            items = self._payload if isinstance(self._payload, list) else [self._payload]
            inserted = []
            for item in items:
                record = dict(item)
                record.setdefault("id", str(uuid.uuid4()))
                rows.append(record)
                inserted.append(record)
            return _FakeResult(inserted)

        matched = [r for r in rows if all(fn(r) for fn in self._filters)]

        if self._op == "select":
            if self._limit is not None:
                matched = matched[: self._limit]
            return _FakeResult([dict(r) for r in matched])

        if self._op == "update":
            updated = []
            for r in matched:
                r.update(self._payload)
                updated.append(dict(r))
            return _FakeResult(updated)

        if self._op == "delete":
            self._db.tables[self._table] = [r for r in rows if r not in matched]
            return _FakeResult([dict(r) for r in matched])

        return _FakeResult([])


class FakeSupabaseClient:
    def __init__(self, initial_tables: Optional[Dict[str, List[Dict[str, Any]]]] = None) -> None:
        self.tables: Dict[str, List[Dict[str, Any]]] = {
            "organizaciones": [],
            "sucursales": [],
            "usuarios_crm": [],
            "clientes": [],
            "agenda_config": [],
            "agenda_plantilla_semanal": [],
            "servicios_catalogo": [],
            "bitacora_auditoria": [],
        }
        if initial_tables:
            for k, v in initial_tables.items():
                self.tables[k] = [dict(item) for item in v]

    def table(self, name: str) -> _FakeQuery:
        return _FakeQuery(self, name)


@pytest.fixture()
def fake_db() -> FakeSupabaseClient:
    db = FakeSupabaseClient(
        {
            "organizaciones": [
                {
                    "id": "org-1",
                    "nombre": "Estética Canina Furgo Demo",
                    "plan": "Freemium",
                    "estado": "Activa",
                    "max_sucursales": 1,
                    "max_usuarios": 2,
                    "max_clientes": 2,
                }
            ],
            "sucursales": [
                {
                    "id": "suc-1",
                    "organizacion_id": "org-1",
                    "nombre": "Sucursal Matriz",
                    "activa": True,
                }
            ],
            "usuarios_crm": [
                {
                    "id": "usr-1",
                    "organizacion_id": "org-1",
                    "sucursal_id": "suc-1",
                    "nombre": "Dueño Demo",
                    "rol": "Dueño",
                    "pin": "1234",
                    "activo": True,
                }
            ],
            "clientes": [
                {
                    "id": "cli-1",
                    "organizacion_id": "org-1",
                    "nombre": "Ana López",
                    "telefono": "5512345678",
                }
            ],
        }
    )
    app.dependency_overrides[get_db] = lambda: db
    yield db
    app.dependency_overrides.clear()


@pytest.fixture()
def client(fake_db: FakeSupabaseClient) -> TestClient:
    return TestClient(app)


def _auth_headers(org_id: str = "org-1", suc_id: str = "suc-1", plan: str = "Freemium") -> Dict[str, str]:
    token, _ = SecurityManager.generar_jwt_sesion(
        org_id=org_id,
        sucursal_id=suc_id,
        usuario_id="usr-1",
        usuario_nombre="Dueño Demo",
        rol="Dueño",
        plan_nombre=plan,
    )
    return {"Authorization": f"Bearer {token}"}


def test_resumen_cuotas_por_plan(client: TestClient):
    res = client.get("/api/cuotas", headers=_auth_headers())
    assert res.status_code == 200
    body = res.json()
    assert body["plan_actual"] == "Freemium"
    # Sucursales está al 100% (1/1) y Básico también tiene límite de 1 sucursal -> sugiere Pro (5 sucursales)
    assert body["plan_sugerido"] == "Pro"
    assert body["cuotas"]["sucursales"] == {
        "recurso": "sucursales",
        "label": "Sucursales",
        "usados": 1,
        "limite": 1,
        "disponibles": 0,
        "porcentaje": 100,
        "excedido": True,
    }
    assert body["cuotas"]["usuarios"]["usados"] == 1
    assert body["cuotas"]["usuarios"]["limite"] == 2
    assert body["cuotas"]["clientes"]["usados"] == 1
    assert body["cuotas"]["clientes"]["limite"] == 2
    assert len(body["planes_disponibles"]) == 4


def test_cuota_clientes_permite_hasta_limite_y_bloquea_con_403_estructurado(
    client: TestClient, fake_db: FakeSupabaseClient
):
    headers = _auth_headers()

    # 2do cliente: permitido (1 -> 2, límite 2)
    r_ok = client.post(
        "/api/clientes",
        headers=headers,
        json={"nombre": "Carlos Ruiz", "telefono": "5598765432"},
    )
    assert r_ok.status_code == 200

    # 3er cliente: bloqueado con HTTP 403 estructurado QUOTA_EXCEEDED
    r_blocked = client.post(
        "/api/clientes",
        headers=headers,
        json={"nombre": "Elena Torres", "telefono": "5511112222"},
    )
    assert r_blocked.status_code == 403
    detail = r_blocked.json()["detail"]
    assert detail["code"] == "QUOTA_EXCEEDED"
    assert detail["recurso"] == "clientes"
    assert detail["usados"] == 2
    assert detail["limite"] == 2
    assert detail["plan_actual"] == "Freemium"
    assert detail["plan_sugerido"] == "Básico"
    assert detail["upgrade_requerido"] is True
    assert "cuotas_actuales" in detail
    assert "planes_disponibles" in detail

    # Verificar registro en bitácora de auditoría
    auditorias = [
        ev for ev in fake_db.tables["bitacora_auditoria"] if ev.get("accion") == "CUOTA_EXCEDIDA"
    ]
    assert len(auditorias) == 1


def test_cuota_usuarios_permite_hasta_limite_y_bloquea_con_403_estructurado(client: TestClient):
    headers = _auth_headers()

    # 2do colaborador: permitido (1 -> 2, límite 2)
    r_ok = client.post(
        "/api/personal",
        headers=headers,
        json={"nombre": "Estilista Sofía", "rol": "Estilista", "pin": "4321"},
    )
    assert r_ok.status_code == 200

    # 3er colaborador: bloqueado con HTTP 403 estructurado
    r_blocked = client.post(
        "/api/personal",
        headers=headers,
        json={"nombre": "Cajero Luis", "rol": "Cajero", "pin": "5678"},
    )
    assert r_blocked.status_code == 403
    detail = r_blocked.json()["detail"]
    assert detail["code"] == "QUOTA_EXCEEDED"
    assert detail["recurso"] == "usuarios"
    assert detail["usados"] == 2
    assert detail["limite"] == 2
    assert detail["plan_sugerido"] == "Básico"


def test_cuota_sucursales_bloquea_en_operativo_y_superadmin_con_403(
    client: TestClient, fake_db: FakeSupabaseClient
):
    headers = _auth_headers()

    # Ya existe 1 sucursal y max_sucursales == 1 -> bloqueado en /api/sucursales
    r_op = client.post(
        "/api/sucursales",
        headers=headers,
        json={"nombre": "Sucursal Roma", "direccion": "CDMX"},
    )
    assert r_op.status_code == 403
    detail_op = r_op.json()["detail"]
    assert detail_op["code"] == "QUOTA_EXCEEDED"
    assert detail_op["recurso"] == "sucursales"
    # En Freemium y Básico max_sucursales == 1, así que el plan sugerido debe ser Pro (5 sucursales)
    assert detail_op["plan_sugerido"] == "Pro"

    # También bloqueado con HTTP 403 estructurado en SuperAdmin
    sa_token, _ = SecurityManager.generar_jwt_superadmin("elgranjuy@gmail.com")
    r_sa = client.post(
        "/api/superadmin/organizaciones/org-1/sucursales",
        headers={"X-Superadmin-Token": sa_token},
        json={"nombre": "Sucursal Condesa", "direccion": "CDMX"},
    )
    assert r_sa.status_code == 403
    assert r_sa.json()["detail"]["code"] == "QUOTA_EXCEEDED"

    # Al subir a plan Pro (max_sucursales=5), ahora sí permite crear la 2da sucursal
    fake_db.tables["organizaciones"][0]["plan"] = "Pro"
    fake_db.tables["organizaciones"][0]["max_sucursales"] = 5

    r_ok = client.post(
        "/api/sucursales",
        headers=headers,
        json={"nombre": "Sucursal Roma", "direccion": "CDMX"},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["sucursal"]["nombre"] == "Sucursal Roma"


def test_resolucion_organizacion_desde_jwt_y_fallback_limites_default(
    client: TestClient, fake_db: FakeSupabaseClient
):
    # Quitar max_* explícitos para validar fallback a los límites default del plan
    fake_db.tables["organizaciones"][0]["plan"] = "Básico"
    fake_db.tables["organizaciones"][0]["max_sucursales"] = None
    fake_db.tables["organizaciones"][0]["max_usuarios"] = None
    fake_db.tables["organizaciones"][0]["max_clientes"] = None

    res = client.get("/api/cuotas", headers=_auth_headers(plan="Básico"))
    assert res.status_code == 200
    body = res.json()
    assert body["organizacion_id"] == "org-1"
    assert body["plan_actual"] == "Básico"
    assert body["cuotas"]["sucursales"]["limite"] == 1
    assert body["cuotas"]["usuarios"]["limite"] == 5
    assert body["cuotas"]["clientes"]["limite"] == 500
