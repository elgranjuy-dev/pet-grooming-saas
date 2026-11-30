import copy
import os
import time
import uuid
from typing import Any, Dict, List, Optional

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-furgo-self-service-registro-2026-32bytes")

from backend.core.database import get_db
from backend.core.security import SecurityManager
from backend.main import app


class _FakeResult:
    def __init__(self, data: List[Dict[str, Any]]) -> None:
        self.data = data


class _FakeQuery:
    def __init__(self, db: "FakeSupabaseRegistro", table_name: str) -> None:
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
        self._payload = copy.deepcopy(payload)
        return self

    def update(self, payload: Dict[str, Any]) -> "_FakeQuery":
        self._op = "update"
        self._payload = copy.deepcopy(payload)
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
        self._filters.append(lambda row: str(row.get(col) or "").lower() == needle)
        return self

    def in_(self, col: str, vals: List[Any]) -> "_FakeQuery":
        val_set = set(vals or [])
        self._filters.append(lambda row: row.get(col) in val_set)
        return self

    def is_(self, col: str, val: Any) -> "_FakeQuery":
        if str(val).lower() == "null":
            self._filters.append(lambda row: row.get(col) is None)
        return self

    def gte(self, col: str, val: Any) -> "_FakeQuery":
        self._filters.append(lambda row: str(row.get(col) or "") >= str(val))
        return self

    def lte(self, col: str, val: Any) -> "_FakeQuery":
        self._filters.append(lambda row: str(row.get(col) or "") <= str(val))
        return self

    def order(self, _col: str, desc: bool = False) -> "_FakeQuery":
        return self

    def limit(self, n: int) -> "_FakeQuery":
        self._limit = n
        return self

    def execute(self) -> _FakeResult:
        rows = self._db.tables.setdefault(self._table, [])

        if self._op == "insert":
            if self._table in self._db.fail_insert_tables:
                raise RuntimeError(f"Fallo simulado al insertar en {self._table}")
            items = self._payload if isinstance(self._payload, list) else [self._payload]
            inserted = []
            for item in items:
                record = copy.deepcopy(item)
                record.setdefault("id", str(uuid.uuid4()))
                rows.append(record)
                inserted.append(copy.deepcopy(record))
            return _FakeResult(inserted)

        matched = [r for r in rows if all(fn(r) for fn in self._filters)]

        if self._op == "select":
            if self._limit is not None:
                matched = matched[: self._limit]
            return _FakeResult([copy.deepcopy(r) for r in matched])

        if self._op == "update":
            updated = []
            for r in matched:
                r.update(self._payload)
                updated.append(copy.deepcopy(r))
            return _FakeResult(updated)

        if self._op == "delete":
            self._db.tables[self._table] = [r for r in rows if r not in matched]
            return _FakeResult([copy.deepcopy(r) for r in matched])

        return _FakeResult([])


class FakeSupabaseRegistro:
    def __init__(self, fail_insert_tables: Optional[set] = None) -> None:
        self.fail_insert_tables = set(fail_insert_tables or set())
        self.tables: Dict[str, List[Dict[str, Any]]] = {
            "organizaciones": [],
            "sucursales": [],
            "usuarios_crm": [],
            "clientes": [],
            "mascotas": [],
            "citas": [],
            "caja": [],
            "inventario": [],
            "asistencias": [],
            "agenda_config": [],
            "agenda_plantilla_semanal": [],
            "agenda_excepciones": [],
            "servicios_catalogo": [],
            "bitacora_auditoria": [],
        }

    def table(self, name: str) -> _FakeQuery:
        return _FakeQuery(self, name)


@pytest.fixture()
def fake_db() -> FakeSupabaseRegistro:
    return FakeSupabaseRegistro()


@pytest.fixture()
def client(fake_db: FakeSupabaseRegistro):
    app.dependency_overrides[get_db] = lambda: fake_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def _valid_payload(**overrides: Any) -> Dict[str, Any]:
    base = {
        "nombre_estetica": "Huellitas Spa Roma",
        "nombre_dueno": "Laura Hernández",
        "email_propietario": "laura@huellitasspa.mx",
        "password": "MiPasswordSeguro2026",
        "confirmar_password": "MiPasswordSeguro2026",
        "pin_dueno": "4829",
        "plan": "Freemium",
        "nombre_sucursal": "Sucursal Roma Norte",
        "direccion_sucursal": "Orizaba 120, Roma Norte, CDMX",
        "telefono_sucursal": "5512345678",
        "estilistas_iniciales": 3,
        "hora_apertura": "08:30",
        "hora_cierre": "19:00",
        "acepta_terminos": True,
    }
    base.update(overrides)
    return base


def test_catalogo_planes_publico(client: TestClient) -> None:
    res = client.get("/api/saas/planes")
    assert res.status_code == 200
    body = res.json()
    assert body["moneda"] == "MXN"
    assert body["plan_default"] == "Freemium"
    nombres = [p["nombre"] for p in body["planes"]]
    assert nombres == ["Freemium", "Básico", "Pro", "Enterprise"]
    freemium = body["planes"][0]
    assert freemium["precio_mensual"] == 0
    assert freemium["max_sucursales"] == 1
    assert freemium["max_usuarios"] == 2
    assert freemium["max_clientes"] == 100


def test_disponibilidad_email_y_subdominio(client: TestClient, fake_db: FakeSupabaseRegistro) -> None:
    res1 = client.get(
        "/api/saas/registro/disponibilidad",
        params={"email": "hola@peluditos.mx", "nombre": "Peluquería Cañón Azul"},
    )
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["email_disponible"] is True
    assert d1["subdominio_sugerido"] == "peluqueriacanonazul"
    assert d1["portal_url_sugerido"] == "https://peluqueriacanonazul.furgo.mx"
    assert d1["subdominio_disponible"] is True

    fake_db.tables["organizaciones"].append(
        {
            "id": "org-existente",
            "nombre": "Peluquería Cañón Azul",
            "email_propietario": "hola@peluditos.mx",
        }
    )

    res2 = client.get(
        "/api/saas/registro/disponibilidad",
        params={"email": "HOLA@PELUDITOS.MX", "nombre": "Peluquería Cañón Azul"},
    )
    assert res2.status_code == 200
    d2 = res2.json()
    assert d2["email_disponible"] is False
    assert d2["subdominio_disponible"] is False


def test_registro_self_service_aprovisiona_tenant_completo_en_menos_de_10s(
    client: TestClient,
    fake_db: FakeSupabaseRegistro,
) -> None:
    t0 = time.perf_counter()
    res = client.post("/api/saas/registro", json=_valid_payload(plan="Pro"))
    elapsed_wall = time.perf_counter() - t0

    assert res.status_code == 201
    assert elapsed_wall < 10.0

    body = res.json()
    assert body["registrado"] is True
    assert body["autenticado"] is True
    assert body["token"]
    assert body["cumple_sla_10s"] is True
    assert body["tiempo_aprovisionamiento_ms"] < 10000
    assert body["subdominio"] == "huellitassparoma"
    assert body["portal_url"] == "https://huellitassparoma.furgo.mx"
    assert body["acepta_terminos_at"] is not None

    # Verificar que no se filtre password_hash ni PIN en la respuesta
    assert "password_hash" not in body["organizacion"]
    assert "pin" not in body["usuario"]

    # Verificar checklist de aprovisionamiento
    aprov = body["aprovisionamiento"]
    assert aprov == {
        "organizacion_creada": True,
        "sucursal_creada": True,
        "usuario_dueno_creado": True,
        "agenda_config_creada": True,
        "dias_horario_creados": 7,
        "servicios_base_creados": 3,
    }

    # Verificar persistencia real en todas las tablas semilla
    assert len(fake_db.tables["organizaciones"]) == 1
    org_db = fake_db.tables["organizaciones"][0]
    assert org_db["plan"] == "Pro"
    assert org_db["estado"] == "Activa"
    assert org_db["max_sucursales"] == 5
    assert org_db["max_usuarios"] == 25
    assert org_db["max_clientes"] == 5000
    assert org_db["password_hash"] == SecurityManager.hash_password("MiPasswordSeguro2026")

    assert len(fake_db.tables["sucursales"]) == 1
    assert fake_db.tables["sucursales"][0]["nombre"] == "Sucursal Roma Norte"

    assert len(fake_db.tables["usuarios_crm"]) == 1
    dueno_db = fake_db.tables["usuarios_crm"][0]
    assert dueno_db["rol"] == "Dueño"
    assert dueno_db["nombre"] == "Laura Hernández"
    assert dueno_db["pin"] == "4829"

    assert len(fake_db.tables["agenda_config"]) == 1
    assert len(fake_db.tables["agenda_plantilla_semanal"]) == 7
    lunes = next(d for d in fake_db.tables["agenda_plantilla_semanal"] if d["dia_semana"] == 0)
    assert lunes["hora_apertura"] == "08:30:00"
    assert lunes["hora_cierre"] == "19:00:00"
    assert lunes["estilistas_activos"] == 3
    domingo = next(d for d in fake_db.tables["agenda_plantilla_semanal"] if d["dia_semana"] == 6)
    assert domingo["activo"] is False

    assert len(fake_db.tables["servicios_catalogo"]) == 3

    acciones = [a["accion"] for a in fake_db.tables["bitacora_auditoria"]]
    assert "REGISTRO_SELF_SERVICE" in acciones
    assert "LOGIN_EXITOSO" in acciones


def test_tenant_recien_registrado_opera_inmediatamente_con_jwt_y_puede_reingresar(
    client: TestClient,
) -> None:
    reg = client.post("/api/saas/registro", json=_valid_payload(plan="Básico"))
    assert reg.status_code == 201
    data = reg.json()
    headers = {"Authorization": f"Bearer {data['token']}"}

    # 1. Consultar cuotas del plan recién aprovisionado
    cuotas_res = client.get("/api/cuotas", headers=headers)
    assert cuotas_res.status_code == 200
    cuotas = cuotas_res.json()
    assert cuotas["plan_actual"] == "Básico"
    assert cuotas["cuotas"]["sucursales"]["usados"] == 1
    assert cuotas["cuotas"]["sucursales"]["limite"] == 1
    assert cuotas["cuotas"]["usuarios"]["usados"] == 1
    assert cuotas["cuotas"]["usuarios"]["limite"] == 5

    # 2. Consultar configuración de agenda (7 días + 3 servicios listos)
    agenda_cfg = client.get("/api/agenda-config", headers=headers)
    assert agenda_cfg.status_code == 200
    cfg_data = agenda_cfg.json()
    assert len(cfg_data["plantilla_semanal"]) == 7
    assert len(cfg_data["servicios_catalogo"]) == 3

    # 3. Dar de alta un primer cliente real en el tenant recién creado
    cli_res = client.post(
        "/api/clientes",
        headers=headers,
        json={"nombre": "Carlos Gómez", "telefono": "5588990011"},
    )
    assert cli_res.status_code == 200

    # 4. Re-login corporativo vía /api/saas/login
    saas_login = client.post(
        "/api/saas/login",
        json={"email": "laura@huellitasspa.mx", "password": "MiPasswordSeguro2026"},
    )
    assert saas_login.status_code == 200
    assert saas_login.json()["organizacion"]["nombre"] == "Huellitas Spa Roma"

    # 5. Re-login operativo vía /api/auth/login-tenant con usuario Dueño + PIN
    pin_login = client.post(
        "/api/auth/login-tenant",
        json={"usuario": "Laura Hernández", "password": "4829"},
    )
    assert pin_login.status_code == 200
    assert pin_login.json()["usuario"]["rol"] == "Dueño"


def test_registro_rechaza_correo_duplicado_con_409(
    client: TestClient,
    fake_db: FakeSupabaseRegistro,
) -> None:
    r1 = client.post("/api/saas/registro", json=_valid_payload())
    assert r1.status_code == 201

    r2 = client.post(
        "/api/saas/registro",
        json=_valid_payload(
            nombre_estetica="Otra Estética",
            email_propietario="LAURA@HUELLITASSPA.MX",
        ),
    )
    assert r2.status_code == 409
    detail = r2.json()["detail"]
    assert detail["code"] == "EMAIL_ALREADY_REGISTERED"
    assert detail["field"] == "email_propietario"
    assert len(fake_db.tables["organizaciones"]) == 1
    assert len(fake_db.tables["sucursales"]) == 1


@pytest.mark.parametrize(
    "bad_override",
    [
        {"email_propietario": "correo-invalido"},
        {"password": "1234567", "confirmar_password": "1234567"},
        {"password": "Password123", "confirmar_password": "OtraPassword123"},
        {"pin_dueno": "abcd"},
        {"pin_dueno": "12"},
        {"acepta_terminos": False},
        {"hora_apertura": "18:00", "hora_cierre": "09:00"},
        {"plan": "PlanInexistente"},
    ],
)
def test_registro_validaciones_pydantic_422(
    client: TestClient,
    bad_override: Dict[str, Any],
) -> None:
    res = client.post("/api/saas/registro", json=_valid_payload(**bad_override))
    assert res.status_code == 422


@pytest.mark.parametrize(
    "failing_table",
    ["usuarios_crm", "agenda_plantilla_semanal", "servicios_catalogo"],
)
def test_rollback_transaccional_no_deja_huerfanos_ante_fallo(
    failing_table: str,
) -> None:
    db_fallo = FakeSupabaseRegistro(fail_insert_tables={failing_table})
    app.dependency_overrides[get_db] = lambda: db_fallo
    try:
        with TestClient(app) as tc:
            res = tc.post("/api/saas/registro", json=_valid_payload())
            assert res.status_code == 500
    finally:
        app.dependency_overrides.clear()

    # Verificar limpieza total por rollback compensatorio
    assert db_fallo.tables["organizaciones"] == []
    assert db_fallo.tables["sucursales"] == []
    assert db_fallo.tables["usuarios_crm"] == []
    assert db_fallo.tables["agenda_config"] == []
    assert db_fallo.tables["agenda_plantilla_semanal"] == []
    assert db_fallo.tables["servicios_catalogo"] == []


def test_vista_publica_registro_y_enlaces_servidos_correctamente(client: TestClient) -> None:
    html_res = client.get("/registro.html")
    assert html_res.status_code == 200
    assert "form-registro-self-service" in html_res.text
    assert "RegistroApp.js" in html_res.text

    js_res = client.get("/js/RegistroApp.js")
    assert js_res.status_code == 200
    assert "/saas/registro" in js_res.text

    login_res = client.get("/")
    assert login_res.status_code == 200
    assert "./registro.html" in login_res.text
