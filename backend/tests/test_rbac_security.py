import copy
import os
import uuid
from typing import Any, Dict, List

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-furgo-rbac-2026-super-seguro-32chars")

from backend.core.database import get_db
from backend.core.security import SecurityManager
from backend.main import app
from backend.services import autorizaciones as autorizaciones_mod
from backend.services import perfiles_permisos as perfiles_mod


class _FakeResult:
    def __init__(self, data: List[Dict[str, Any]]):
        self.data = data


class _FakeQuery:
    def __init__(self, db: "FakeSupabase", table_name: str):
        self.db = db
        self.table_name = table_name
        self._op = "select"
        self._payload = None
        self._filters: List[Any] = []
        self._limit = None
        self._order_by = None
        self._desc = False

    def select(self, *_args, **_kwargs):
        self._op = "select"
        return self

    def insert(self, payload: Dict[str, Any]):
        self._op = "insert"
        self._payload = copy.deepcopy(payload)
        return self

    def update(self, payload: Dict[str, Any]):
        self._op = "update"
        self._payload = copy.deepcopy(payload)
        return self

    def delete(self):
        self._op = "delete"
        return self

    def eq(self, col: str, val: Any):
        self._filters.append(lambda row: row.get(col) == val)
        return self

    def neq(self, col: str, val: Any):
        self._filters.append(lambda row: row.get(col) != val)
        return self

    def ilike(self, col: str, pattern: str):
        needle = str(pattern or "").strip("%").lower()
        self._filters.append(lambda row: needle in str(row.get(col) or "").lower())
        return self

    def in_(self, col: str, vals: List[Any]):
        val_set = set(vals or [])
        self._filters.append(lambda row: row.get(col) in val_set)
        return self

    def is_(self, col: str, val: Any):
        if str(val).lower() == "null":
            self._filters.append(lambda row: row.get(col) is None)
        return self

    def gte(self, col: str, val: Any):
        self._filters.append(lambda row: str(row.get(col) or "") >= str(val))
        return self

    def lte(self, col: str, val: Any):
        self._filters.append(lambda row: str(row.get(col) or "") <= str(val))
        return self

    def order(self, col: str, desc: bool = False):
        self._order_by = col
        self._desc = desc
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def _matches(self, row: Dict[str, Any]) -> bool:
        return all(fn(row) for fn in self._filters)

    def execute(self) -> _FakeResult:
        rows = self.db.tables.setdefault(self.table_name, [])

        if self._op == "insert":
            item = copy.deepcopy(self._payload)
            item.setdefault("id", str(uuid.uuid4()))
            rows.append(item)
            return _FakeResult([copy.deepcopy(item)])

        if self._op == "update":
            updated = []
            for row in rows:
                if self._matches(row):
                    row.update(copy.deepcopy(self._payload))
                    updated.append(copy.deepcopy(row))
            return _FakeResult(updated)

        if self._op == "delete":
            kept = []
            deleted = []
            for row in rows:
                if self._matches(row):
                    deleted.append(copy.deepcopy(row))
                else:
                    kept.append(row)
            self.db.tables[self.table_name] = kept
            return _FakeResult(deleted)

        matched = [copy.deepcopy(r) for r in rows if self._matches(r)]
        if self._order_by:
            matched.sort(key=lambda r: str(r.get(self._order_by) or ""), reverse=self._desc)
        if self._limit is not None:
            matched = matched[: self._limit]
        return _FakeResult(matched)


class FakeSupabase:
    def __init__(self):
        self.tables: Dict[str, List[Dict[str, Any]]] = {
            "organizaciones": [
                {
                    "id": "org-1",
                    "nombre": "The Blue Dog",
                    "plan": "Pro",
                    "estado": "Activa",
                    "max_sucursales": 5,
                    "max_usuarios": 10,
                    "max_clientes": 1000,
                    "email_propietario": "dueno@bluedog.mx",
                    "password_hash": SecurityManager.hash_password("admin1234"),
                },
                {
                    "id": "org-2",
                    "nombre": "Otra Estética",
                    "plan": "Pro",
                    "estado": "Activa",
                    "max_sucursales": 2,
                    "max_usuarios": 5,
                    "max_clientes": 500,
                    "email_propietario": "dueno@otra.mx",
                    "password_hash": SecurityManager.hash_password("otra1234"),
                },
            ],
            "sucursales": [
                {"id": "suc-1", "organizacion_id": "org-1", "nombre": "Matriz", "activa": True},
                {"id": "suc-2", "organizacion_id": "org-2", "nombre": "Sucursal Org 2", "activa": True},
            ],
            "usuarios_crm": [
                {
                    "id": "u-dueno",
                    "organizacion_id": "org-1",
                    "sucursal_id": "suc-1",
                    "nombre": "Luis Dueño",
                    "rol": "Dueño",
                    "pin": "9999",
                    "activo": True,
                },
                {
                    "id": "u-admin",
                    "organizacion_id": "org-1",
                    "sucursal_id": "suc-1",
                    "nombre": "Ana Admin",
                    "rol": "Administrador",
                    "pin": "8888",
                    "activo": True,
                },
                {
                    "id": "u-cajero",
                    "organizacion_id": "org-1",
                    "sucursal_id": "suc-1",
                    "nombre": "Carlos Cajero",
                    "rol": "Cajero",
                    "pin": "2222",
                    "activo": True,
                },
                {
                    "id": "u-estilista",
                    "organizacion_id": "org-1",
                    "sucursal_id": "suc-1",
                    "nombre": "Sofía Estilista",
                    "rol": "Estilista",
                    "pin": "3333",
                    "activo": True,
                },
            ],
            "clientes": [
                {
                    "id": "cli-1",
                    "organizacion_id": "org-1",
                    "nombre": "María Pérez",
                    "telefono": "5512345678",
                    "email": "maria@test.com",
                }
            ],
            "mascotas": [
                {
                    "id": "pet-1",
                    "organizacion_id": "org-1",
                    "cliente_id": "cli-1",
                    "nombre": "Max",
                    "raza": "Poodle",
                    "codigo_barras": "PET-123456789ABC",
                    "visitas_acumuladas": 1,
                }
            ],
            "citas": [
                {
                    "id": "cita-1",
                    "organizacion_id": "org-1",
                    "sucursal_id": "suc-1",
                    "mascota_id": "pet-1",
                    "fecha_hora": "2026-12-10T10:00:00",
                    "servicio": "Baño y Corte",
                    "duracion_minutos": 60,
                    "estilista": "Sofía Estilista",
                    "precio": 500.0,
                    "estado": "Programada",
                    "notas_servicio": "[ESTANCIA:Por llegar]",
                },
                {
                    "id": "cita-cobrada",
                    "organizacion_id": "org-1",
                    "sucursal_id": "suc-1",
                    "mascota_id": "pet-1",
                    "fecha_hora": "2026-12-10T12:00:00",
                    "servicio": "Spa Completo",
                    "duracion_minutos": 60,
                    "estilista": "Sofía Estilista",
                    "precio": 650.0,
                    "estado": "Completada",
                    "notas_servicio": "[ESTANCIA:Entregada]",
                },
            ],
            "caja": [
                {
                    "id": "caja-1",
                    "organizacion_id": "org-1",
                    "sucursal_id": "suc-1",
                    "cita_id": "cita-cobrada",
                    "concepto": "Servicio cita: Spa Completo",
                    "monto": 650.0,
                    "metodo_pago": "Efectivo",
                    "estilista": "Sofía Estilista",
                    "fecha": "2026-12-10T12:30:00",
                }
            ],
            "inventario": [
                {
                    "id": "prod-1",
                    "organizacion_id": "org-1",
                    "sucursal_id": "suc-1",
                    "nombre": "Shampoo Avena",
                    "categoria": "Insumo",
                    "stock": 10,
                    "stock_minimo": 2,
                    "precio_venta": 250.0,
                }
            ],
            "asistencias": [],
            "bitacora_auditoria": [],
            "agenda_config": [],
            "agenda_plantilla_semanal": [],
            "servicios_catalogo": [],
            "agenda_excepciones": [],
        }

    def table(self, name: str) -> _FakeQuery:
        return _FakeQuery(self, name)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    fake_db = FakeSupabase()
    monkeypatch.setattr(perfiles_mod, "DATA_FILE", tmp_path / "perfiles.json")
    monkeypatch.setattr(autorizaciones_mod, "DATA_FILE", tmp_path / "autorizaciones.json")
    app.dependency_overrides[get_db] = lambda: fake_db
    client = TestClient(app)
    yield client, fake_db
    app.dependency_overrides.clear()


def _login(client: TestClient, usuario: str, password: str) -> str:
    res = client.post("/api/auth/login-tenant", json={"usuario": usuario, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["token"]


def _headers(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_unauthenticated_and_org_only_token_blocked(env):
    client, _ = env
    assert client.get("/api/dashboard").status_code == 401
    assert client.get("/api/caja").status_code == 401
    assert client.put("/api/perfiles-matriz", json={"perfiles": []}).status_code == 401
    assert client.post("/api/auth/impersonate", json={"accion": "iniciar", "admin_rol": "Dueño"}).status_code == 401

    # Org-only token from /api/saas/login must NOT grant direct access to operational endpoints
    org_token = SecurityManager.generar_jwt_organizacion("org-1", "Pro")
    assert client.get("/api/caja", headers=_headers(org_token)).status_code == 401


def test_cross_tenant_idor_and_kill_switch_blocked(env):
    client, db = env
    token_dueno = _login(client, "Luis Dueño", "9999")

    # Attempt to query another org or branch from another org
    assert client.get("/api/caja?organizacion_id=org-2", headers=_headers(token_dueno)).status_code == 403
    assert client.get("/api/caja?sucursal_id=suc-2", headers=_headers(token_dueno)).status_code == 403

    # Kill-switch suspends tenant -> existing valid JWT immediately blocked with 403
    db.tables["organizaciones"][0]["estado"] = "Suspendida"
    assert client.get("/api/caja", headers=_headers(token_dueno)).status_code == 403


def test_rbac_matrix_enforced_server_side_for_cajero_and_estilista(env):
    client, db = env
    token_dueno = _login(client, "Luis Dueño", "9999")
    token_cajero = _login(client, "Carlos Cajero", "2222")
    token_estilista = _login(client, "Sofía Estilista", "3333")

    # Cajero allowed in caja/citas, blocked in padron, perfiles-matriz, personal CRUD, bitacora
    assert client.get("/api/caja", headers=_headers(token_cajero)).status_code == 200
    assert client.get("/api/clientes-mascotas/padron", headers=_headers(token_cajero)).status_code == 403
    assert client.put("/api/perfiles-matriz", json={"perfiles": []}, headers=_headers(token_cajero)).status_code == 403
    assert client.get("/api/bitacora", headers=_headers(token_cajero)).status_code == 403
    assert (
        client.post(
            "/api/personal",
            json={"nombre": "Hacker", "rol": "Dueño", "pin": "1111"},
            headers=_headers(token_cajero),
        ).status_code
        == 403
    )

    # Estilista blocked in dashboard, caja, scanner venta, crear cita
    assert client.get("/api/dashboard", headers=_headers(token_estilista)).status_code == 403
    assert client.get("/api/caja", headers=_headers(token_estilista)).status_code == 403
    assert (
        client.post(
            "/api/escanear",
            json={"codigo": "prod-1", "accion": "vender_producto", "cantidad": 1},
            headers=_headers(token_estilista),
        ).status_code
        == 403
    )
    # Estilista allowed in scanner insumo descuento & GET /citas (financial summary zeroed)
    assert (
        client.post(
            "/api/escanear",
            json={"codigo": "prod-1", "accion": "descontar_insumo", "cantidad": 1},
            headers=_headers(token_estilista),
        ).status_code
        == 200
    )
    res_citas = client.get("/api/citas", headers=_headers(token_estilista))
    assert res_citas.status_code == 200
    assert res_citas.json()["resumen_financiero"]["cobrado_real"] == 0.0

    # Estilista calling GET /personal does NOT leak bitacora or asistencias
    res_pers = client.get("/api/personal", headers=_headers(token_estilista))
    assert res_pers.status_code == 200
    assert res_pers.json()["bitacora"] == []

    # Dynamic matrix update by Dueño takes effect immediately on backend!
    perfiles = client.get("/api/perfiles", headers=_headers(token_dueno)).json()["perfiles"]
    for p in perfiles:
        if p["nombre"] == "Estilista":
            p["niveles"]["dash_acceso_modulo"] = "lectura"
    res_save = client.put("/api/perfiles-matriz", json={"perfiles": perfiles}, headers=_headers(token_dueno))
    assert res_save.status_code == 200
    assert client.get("/api/dashboard", headers=_headers(token_estilista)).status_code == 200


def test_anti_privilege_escalation_for_admin(env):
    client, _ = env
    token_admin = _login(client, "Ana Admin", "8888")

    # Admin cannot create a Dueño, edit a Dueño, or impersonate a Dueño
    assert (
        client.post(
            "/api/personal",
            json={"nombre": "FakeOwner", "rol": "Dueño", "pin": "1234"},
            headers=_headers(token_admin),
        ).status_code
        == 403
    )
    assert (
        client.put(
            "/api/personal/u-dueno",
            json={"pin": "0000"},
            headers=_headers(token_admin),
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/auth/impersonate",
            json={"accion": "iniciar", "target_rol": "Dueño", "es_rol_virtual": True},
            headers=_headers(token_admin),
        ).status_code
        == 403
    )


def test_cajero_cancel_requires_supervisor_pin_and_audits_verified_identity(env):
    client, db = env
    token_cajero = _login(client, "Carlos Cajero", "2222")

    # 1. Without supervisor PIN -> 403 SUPERVISOR_AUTH_REQUIRED
    res_block = client.put(
        "/api/citas/cita-1",
        json={"estado": "Cancelada", "etapa_estancia": "Cancelada"},
        headers=_headers(token_cajero),
    )
    assert res_block.status_code == 403
    assert res_block.json()["detail"]["code"] == "SUPERVISOR_AUTH_REQUIRED"

    # 2. With invalid PIN (Cajero's own PIN or wrong PIN) -> 403 INVALID_SUPERVISOR_PIN
    res_bad_pin = client.put(
        "/api/citas/cita-1",
        json={"estado": "Cancelada", "supervisor_pin": "2222"},
        headers=_headers(token_cajero),
    )
    assert res_bad_pin.status_code == 403
    assert res_bad_pin.json()["detail"]["code"] == "INVALID_SUPERVISOR_PIN"

    # 3. With valid Administrador PIN (8888) and spoofed body usuario_actual -> succeeds & logs REAL identity!
    res_ok = client.put(
        "/api/citas/cita-1",
        json={
            "estado": "Cancelada",
            "supervisor_pin": "8888",
            "usuario_actual": "Luis Dueño FALSO",
            "rol_actual": "Dueño",
        },
        headers=_headers(token_cajero),
    )
    assert res_ok.status_code == 200
    assert "Ana Admin" in res_ok.json()["autorizado_por"]

    # Audit log must record Carlos Cajero (from JWT), NEVER "Luis Dueño FALSO"
    audit_cancel = [a for a in db.tables["bitacora_auditoria"] if a["accion"] == "CANCELAR_CITA"][-1]
    assert audit_cancel["usuario_nombre"] == "Carlos Cajero"
    assert audit_cancel["rol"] == "Cajero"
    assert "Ana Admin" in audit_cancel["detalle"]


def test_remote_mobile_approval_workflow_end_to_end(env):
    client, db = env
    token_cajero = _login(client, "Carlos Cajero", "2222")
    token_dueno = _login(client, "Luis Dueño", "9999")

    # Cajero requests remote approval to cancel paid appointment cita-cobrada
    res_req = client.post(
        "/api/autorizaciones/solicitar",
        json={
            "accion": "cancelar_cita",
            "recurso_id": "cita-cobrada",
            "motivo": "Cliente canceló de último momento",
        },
        headers=_headers(token_cajero),
    )
    assert res_req.status_code == 200
    sol = res_req.json()["solicitud"]
    assert "codigo_aprobacion" not in sol  # OTP hidden from requester until approved

    # Cajero cannot approve their own request
    assert (
        client.post(
            f"/api/autorizaciones/{sol['id']}/resolver",
            json={"decision": "aprobar"},
            headers=_headers(token_cajero),
        ).status_code
        == 403
    )

    # Dueño views pending approvals on their phone and sees the request + OTP
    res_inbox = client.get("/api/autorizaciones/pendientes", headers=_headers(token_dueno))
    assert res_inbox.status_code == 200
    assert res_inbox.json()["pendientes_count"] == 1
    assert len(res_inbox.json()["solicitudes"][0]["codigo_aprobacion"]) == 6

    # Dueño approves with 1 tap (ejecutar_accion=True) -> cancels cita and removes caja charge!
    res_approve = client.post(
        f"/api/autorizaciones/{sol['id']}/resolver",
        json={"decision": "aprobar", "ejecutar_accion": True, "nota_supervisor": "Aprobado desde celular"},
        headers=_headers(token_dueno),
    )
    assert res_approve.status_code == 200
    assert res_approve.json()["accion_ejecutada"] is True
    assert res_approve.json()["solicitud"]["estado"] == "consumida"

    cita_db = next(c for c in db.tables["citas"] if c["id"] == "cita-cobrada")
    assert cita_db["estado"] == "Cancelada"
    assert len(db.tables["caja"]) == 0  # Reversed from caja


def test_impersonate_issues_temporary_token_and_enforces_simulated_rbac(env):
    client, db = env
    token_dueno = _login(client, "Luis Dueño", "9999")
    token_cajero = _login(client, "Carlos Cajero", "2222")

    # Cajero cannot call impersonate even if spoofing admin_rol="Dueño"
    assert (
        client.post(
            "/api/auth/impersonate",
            json={"accion": "iniciar", "admin_rol": "Dueño", "target_rol": "Estilista"},
            headers=_headers(token_cajero),
        ).status_code
        == 403
    )

    # Dueño starts impersonating Estilista -> receives short-lived temporary JWT (30 min)
    res_imp = client.post(
        "/api/auth/impersonate",
        json={"accion": "iniciar", "target_usuario_id": "u-estilista"},
        headers=_headers(token_dueno),
    )
    assert res_imp.status_code == 200
    body = res_imp.json()
    temp_token = body["token"]
    assert body["expires_in_minutes"] == 30
    assert body["is_impersonating"] is True

    decoded = SecurityManager.verificar_jwt_organizacion(temp_token)
    assert decoded["type"] == "impersonate"
    assert decoded["rol"] == "Estilista"
    assert decoded["impersonated_by"]["usuario_nombre"] == "Luis Dueño"

    # Using the temporary token enforces Estilista RBAC (403 on /caja)
    assert client.get("/api/caja", headers=_headers(temp_token)).status_code == 403

    # Allowed Estilista action logs [Impersonate por Luis Dueño (Dueño)] in bitacora_auditoria
    res_scan = client.post(
        "/api/escanear",
        json={"codigo": "prod-1", "accion": "descontar_insumo", "cantidad": 1},
        headers=_headers(temp_token),
    )
    assert res_scan.status_code == 200
    scan_audit = [a for a in db.tables["bitacora_auditoria"] if a["accion"] == "ESCANEO_INVENTARIO"][-1]
    assert "[Impersonate por Luis Dueño (Dueño)]" in scan_audit["detalle"]

    # Exiting impersonate restores a full Dueño session JWT
    res_exit = client.post(
        "/api/auth/impersonate",
        json={"accion": "salir"},
        headers=_headers(temp_token),
    )
    assert res_exit.status_code == 200
    restored_token = res_exit.json()["token"]
    assert client.get("/api/caja", headers=_headers(restored_token)).status_code == 200


def test_discount_negative_caja_and_single_use_otp(env):
    client, _ = env
    token_cajero = _login(client, "Carlos Cajero", "2222")
    token_dueno = _login(client, "Luis Dueño", "9999")

    # 1. Discount below agreed price (500 -> 300) requires supervisor authorization
    res_disc = client.post(
        "/api/citas/cita-1/completar",
        json={"metodo_pago": "Efectivo", "monto": 300.0},
        headers=_headers(token_cajero),
    )
    assert res_disc.status_code == 403
    assert res_disc.json()["detail"]["code"] == "SUPERVISOR_AUTH_REQUIRED"

    # Remote approval with ejecutar_accion=False -> generates single-use OTP code
    sol_id = client.post(
        "/api/autorizaciones/solicitar",
        json={"accion": "editar_precio_cita", "recurso_id": "cita-1", "motivo": "Cliente frecuente"},
        headers=_headers(token_cajero),
    ).json()["solicitud"]["id"]

    res_aprob = client.post(
        f"/api/autorizaciones/{sol_id}/resolver",
        json={"decision": "aprobar", "ejecutar_accion": False},
        headers=_headers(token_dueno),
    )
    assert res_aprob.status_code == 200
    otp = res_aprob.json()["solicitud"]["codigo_aprobacion"]

    # First use of OTP succeeds
    res_ok = client.post(
        "/api/citas/cita-1/completar",
        json={"metodo_pago": "Efectivo", "monto": 300.0, "supervisor_pin": otp},
        headers=_headers(token_cajero),
    )
    assert res_ok.status_code == 200

    # Reusing the same OTP must fail (single-use)
    res_reuse = client.post(
        "/api/citas/cita-1/completar",
        json={"metodo_pago": "Efectivo", "monto": 200.0, "supervisor_pin": otp},
        headers=_headers(token_cajero),
    )
    assert res_reuse.status_code == 403

    # 2. Negative caja adjustment requires supervisor PIN, positive works directly
    assert (
        client.post(
            "/api/caja",
            json={"concepto": "Propina", "monto": 50.0, "metodo_pago": "Efectivo"},
            headers=_headers(token_cajero),
        ).status_code
        == 200
    )
    res_neg = client.post(
        "/api/caja",
        json={"concepto": "Devolución", "monto": -100.0, "metodo_pago": "Efectivo"},
        headers=_headers(token_cajero),
    )
    assert res_neg.status_code == 403
    assert res_neg.json()["detail"]["code"] == "SUPERVISOR_AUTH_REQUIRED"
    assert (
        client.post(
            "/api/caja",
            json={
                "concepto": "Devolución",
                "monto": -100.0,
                "metodo_pago": "Efectivo",
                "supervisor_pin": "9999",
            },
            headers=_headers(token_cajero),
        ).status_code
        == 200
    )


def test_live_user_deactivation_and_role_downgrade(env):
    client, db = env
    token_cajero = _login(client, "Carlos Cajero", "2222")
    assert client.get("/api/caja", headers=_headers(token_cajero)).status_code == 200

    # Downgrade Cajero to Estilista in DB -> existing JWT immediately loses /caja access!
    cajero_row = next(u for u in db.tables["usuarios_crm"] if u["id"] == "u-cajero")
    cajero_row["rol"] = "Estilista"
    assert client.get("/api/caja", headers=_headers(token_cajero)).status_code == 403

    # Deactivate user in DB -> existing JWT immediately rejected everywhere
    cajero_row["activo"] = False
    assert client.get("/api/citas", headers=_headers(token_cajero)).status_code == 403

