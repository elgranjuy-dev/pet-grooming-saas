import os
import time
from typing import Any, Dict, List, Optional
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-furgo-registro-self-service-2026-ok")

from backend.core.database import get_db
from backend.core.rate_limit import auth_rate_limiter
from backend.main import app


class _FakeResult:
    def __init__(self, data: List[Dict[str, Any]], count: Optional[int] = None) -> None:
        self.data = data
        self.count = count if count is not None else len(data)


class _FakeTableQuery:
    def __init__(self, db: "FakeRegistroDB", table_name: str) -> None:
        self._db = db
        self._table_name = table_name
        self._op = "select"
        self._filters: List[tuple[str, Any]] = []
        self._payload: Any = None
        self._limit: Optional[int] = None
        self._count_mode: Optional[str] = None

    def select(self, *_args: Any, **kwargs: Any) -> "_FakeTableQuery":
        self._op = "select"
        self._count_mode = kwargs.get("count")
        return self

    def insert(self, payload: Any) -> "_FakeTableQuery":
        self._op = "insert"
        self._payload = payload
        return self

    def update(self, payload: Dict[str, Any]) -> "_FakeTableQuery":
        self._op = "update"
        self._payload = payload
        return self

    def delete(self) -> "_FakeTableQuery":
        self._op = "delete"
        return self

    def eq(self, col: str, val: Any) -> "_FakeTableQuery":
        self._filters.append((col, val))
        return self

    def order(self, *_args: Any, **_kwargs: Any) -> "_FakeTableQuery":
        return self

    def limit(self, n: int) -> "_FakeTableQuery":
        self._limit = n
        return self

    def _matches(self, row: Dict[str, Any]) -> bool:
        return all(str(row.get(col)) == str(val) for col, val in self._filters)

    def execute(self) -> _FakeResult:
        rows = self._db.tables.setdefault(self._table_name, [])

        if self._op == "insert":
            if self._table_name in self._db.fail_on_insert:
                raise RuntimeError(f"Simulated insert error on {self._table_name}")
            items = self._payload if isinstance(self._payload, list) else [self._payload]
            if self._db.reject_legal_cols and self._table_name == "organizaciones":
                for it in items:
                    if "acepto_terminos_en" in it or "version_terminos" in it:
                        raise RuntimeError("column acepto_terminos_en does not exist")
            inserted: List[Dict[str, Any]] = []
            for item in items:
                row = dict(item)
                if "id" not in row:
                    self._db._seq += 1
                    row["id"] = f"{self._table_name[:3]}-{self._db._seq}"
                rows.append(row)
                inserted.append(dict(row))
            return _FakeResult(inserted)

        if self._op == "update":
            updated: List[Dict[str, Any]] = []
            for row in rows:
                if self._matches(row):
                    row.update(self._payload)
                    updated.append(dict(row))
            return _FakeResult(updated)

        if self._op == "delete":
            kept: List[Dict[str, Any]] = []
            removed: List[Dict[str, Any]] = []
            for row in rows:
                if self._matches(row):
                    removed.append(dict(row))
                else:
                    kept.append(row)
            self._db.tables[self._table_name] = kept
            return _FakeResult(removed)

        # select
        matched = [dict(r) for r in rows if self._matches(r)]
        total = len(matched)
        if self._limit is not None:
            matched = matched[: self._limit]
        return _FakeResult(matched, count=total)


class FakeRegistroDB:
    def __init__(
        self,
        fail_on_insert: Optional[set[str]] = None,
        reject_legal_cols: bool = False,
    ) -> None:
        self._seq = 100
        self.fail_on_insert = fail_on_insert or set()
        self.reject_legal_cols = reject_legal_cols
        self.tables: Dict[str, List[Dict[str, Any]]] = {
            "organizaciones": [],
            "sucursales": [],
            "usuarios_crm": [],
            "clientes": [],
            "agenda_config": [],
            "agenda_plantilla_semanal": [],
            "servicios_catalogo": [],
            "suscripciones": [],
            "bitacora_auditoria": [],
            "planes_catalogo": [],
            "addons_catalogo": [],
            "perfiles_permisos": [],
        }

    def table(self, name: str) -> _FakeTableQuery:
        return _FakeTableQuery(self, name)


def _payload_base(**overrides: Any) -> Dict[str, Any]:
    data: Dict[str, Any] = {
        "organizacion_nombre": "Blue Paws Roma",
        "subdominio": "blue-paws-roma",
        "nombre_propietario": "Laura Hernández",
        "telefono": "55 1234 5678",
        "email_propietario": "laura@bluepaws.mx",
        "password": "ClaveSegura#2026",
        "pin_dueno": "4321",
        "plan_codigo": "freemium",
        "ciclo_facturacion": "mensual",
        "addons_interes": [],
        "acepta_legales": True,
        "version_terminos": "1.0",
    }
    data.update(overrides)
    return data


def test_disponibilidad_subdominio_y_correo_libre_reservado_y_ocupado() -> None:
    db = FakeRegistroDB()
    db.tables["organizaciones"].append(
        {
            "id": "org-existente",
            "nombre": "Huellitas Condesa",
            "email_propietario": "hola@huellitas.mx",
            "plan": "Pro",
            "estado": "Activa",
        }
    )
    auth_rate_limiter.clear_all()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        # 1. Subdominio y correo libres
        r_ok = client.get(
            "/api/saas/registro/disponibilidad",
            params={"subdominio": "blue-paws-roma", "email": "nuevo@bluepaws.mx"},
        )
        assert r_ok.status_code == 200
        body_ok = r_ok.json()
        assert body_ok["subdominio"] == "blue-paws-roma"
        assert body_ok["subdominio_disponible"] is True
        assert body_ok["email_disponible"] is True
        # No filtra datos de otras organizaciones
        assert "Huellitas Condesa" not in r_ok.text
        assert "hola@huellitas.mx" not in r_ok.text

        # 2. Subdominio reservado
        r_res = client.get("/api/saas/registro/disponibilidad", params={"subdominio": "admin"})
        assert r_res.status_code == 200
        body_res = r_res.json()
        assert body_res["subdominio_disponible"] is False
        assert body_res["sugerencia_subdominio"]

        # 3. Subdominio y correo ya registrados
        r_dup = client.get(
            "/api/saas/registro/disponibilidad",
            params={"subdominio": "huellitas-condesa", "email": "HOLA@huellitas.mx"},
        )
        assert r_dup.status_code == 200
        body_dup = r_dup.json()
        assert body_dup["subdominio_disponible"] is False
        assert body_dup["sugerencia_subdominio"] == "huellitas-condesa-2"
        assert body_dup["email_disponible"] is False
    finally:
        auth_rate_limiter.clear_all()
        app.dependency_overrides.clear()


def test_registro_self_service_freemium_e2e_en_menos_de_10s_con_adsense_y_cuotas() -> None:
    db = FakeRegistroDB()
    auth_rate_limiter.clear_all()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        t0 = time.monotonic()
        resp = client.post("/api/saas/registro", json=_payload_base())
        elapsed_s = time.monotonic() - t0

        assert resp.status_code == 201, resp.text
        assert elapsed_s < 10.0

        data = resp.json()
        assert data["status"] == "ok"
        assert data["duracion_ms"] < 10000
        assert data["subdominio"] == "blue-paws-roma"
        assert data["url_acceso"] == "https://blue-paws-roma.furgo.mx"
        assert data["plan"] == "Freemium"
        assert data["token"]
        assert data["saas_token"]
        assert data["acepto_terminos_en"]
        assert data["version_terminos"] == "1.0"
        assert "password_hash" not in data["organizacion"]
        assert "pin" not in data["usuario"]

        # Verifica aprovisionamiento completo en base de datos
        assert len(db.tables["organizaciones"]) == 1
        org = db.tables["organizaciones"][0]
        assert org["password_hash"].startswith("pbkdf2_sha256$600000$")
        assert org["acepto_terminos_en"] == data["acepto_terminos_en"]
        assert org["max_sucursales"] == 1
        assert org["max_usuarios"] == 2
        assert org["max_clientes"] == 100

        assert len(db.tables["sucursales"]) == 1
        assert db.tables["sucursales"][0]["nombre"] == "Sucursal Matriz"

        assert len(db.tables["usuarios_crm"]) == 1
        assert db.tables["usuarios_crm"][0]["rol"] == "Dueño"
        assert db.tables["usuarios_crm"][0]["pin"] == "4321"

        assert len(db.tables["agenda_config"]) == 1
        assert len(db.tables["agenda_plantilla_semanal"]) == 7
        assert len(db.tables["servicios_catalogo"]) == 3
        assert len(db.tables["suscripciones"]) == 1
        assert db.tables["suscripciones"][0]["plan_codigo"] == "freemium"
        assert len(db.tables["bitacora_auditoria"]) == 1
        assert db.tables["bitacora_auditoria"][0]["accion"] == "REGISTRO_SELF_SERVICE"

        # El JWT devuelto permite operar de inmediato en endpoints protegidos
        headers = {"Authorization": f"Bearer {data['token']}"}
        r_cuotas = client.get("/api/cuotas", headers=headers)
        assert r_cuotas.status_code == 200
        cuotas = r_cuotas.json()
        assert cuotas["plan_actual"] == "Freemium"
        assert cuotas["cuotas"]["sucursales"]["limite"] == 1
        assert cuotas["cuotas"]["usuarios"]["limite"] == 2
        assert cuotas["cuotas"]["clientes"]["limite"] == 100

        r_ads = client.get("/api/adsense-config", headers=headers)
        assert r_ads.status_code == 200
        assert r_ads.json()["mostrar_anuncios"] is True
    finally:
        auth_rate_limiter.clear_all()
        app.dependency_overrides.clear()


def test_registro_self_service_plan_pro_anual_sin_anuncios() -> None:
    db = FakeRegistroDB()
    auth_rate_limiter.clear_all()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        resp = client.post(
            "/api/saas/registro",
            json=_payload_base(
                organizacion_nombre="Grooming Studio Polanco",
                subdominio="grooming-polanco",
                email_propietario="admin@groomingpolanco.mx",
                plan_codigo="pro",
                ciclo_facturacion="anual",
                addons_interes=["whatsapp_extra"],
            ),
        )
        assert resp.status_code == 201, resp.text
        data = resp.json()
        assert data["plan"] == "Pro"
        assert db.tables["organizaciones"][0]["max_sucursales"] == 5
        assert db.tables["organizaciones"][0]["max_usuarios"] == 25
        assert db.tables["organizaciones"][0]["max_clientes"] == 5000
        assert db.tables["suscripciones"][0]["ciclo_facturacion"] == "anual"
        assert "whatsapp_extra" in db.tables["suscripciones"][0]["notas"]

        headers = {"Authorization": f"Bearer {data['token']}"}
        r_ads = client.get("/api/adsense-config", headers=headers)
        assert r_ads.status_code == 200
        assert r_ads.json()["mostrar_anuncios"] is False
    finally:
        auth_rate_limiter.clear_all()
        app.dependency_overrides.clear()


def test_registro_conflicto_409_subdominio_y_correo_duplicado() -> None:
    db = FakeRegistroDB()
    db.tables["organizaciones"].append(
        {
            "id": "org-1",
            "nombre": "Blue Paws Roma",
            "email_propietario": "laura@bluepaws.mx",
            "plan": "Freemium",
            "estado": "Activa",
        }
    )
    auth_rate_limiter.clear_all()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        r_sub = client.post(
            "/api/saas/registro",
            json=_payload_base(email_propietario="otra@bluepaws.mx"),
        )
        assert r_sub.status_code == 409
        detail_sub = r_sub.json()["detail"]
        assert detail_sub["code"] == "SUBDOMAIN_UNAVAILABLE"
        assert detail_sub["sugerencia_subdominio"] == "blue-paws-roma-2"

        r_mail = client.post(
            "/api/saas/registro",
            json=_payload_base(
                organizacion_nombre="Otra Estética",
                subdominio="otra-estetica",
                email_propietario="LAURA@bluepaws.mx",
            ),
        )
        assert r_mail.status_code == 409
        detail_mail = r_mail.json()["detail"]
        assert detail_mail["code"] == "EMAIL_ALREADY_REGISTERED"
    finally:
        auth_rate_limiter.clear_all()
        app.dependency_overrides.clear()


def test_registro_validaciones_422_consentimiento_password_pin() -> None:
    db = FakeRegistroDB()
    auth_rate_limiter.clear_all()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        r_legal = client.post("/api/saas/registro", json=_payload_base(acepta_legales=False))
        assert r_legal.status_code == 422

        r_pwd = client.post("/api/saas/registro", json=_payload_base(password="1234567"))
        assert r_pwd.status_code == 422

        r_pin = client.post("/api/saas/registro", json=_payload_base(pin_dueno="12ab"))
        assert r_pin.status_code == 422

        assert len(db.tables["organizaciones"]) == 0
    finally:
        auth_rate_limiter.clear_all()
        app.dependency_overrides.clear()


def test_registro_rollback_transaccional_si_falla_sucursal() -> None:
    db = FakeRegistroDB(fail_on_insert={"sucursales"})
    auth_rate_limiter.clear_all()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        resp = client.post("/api/saas/registro", json=_payload_base())
        assert resp.status_code == 500
        assert "rollback" in resp.json()["detail"].lower()
        # No queda ninguna organización ni registro huérfano
        assert len(db.tables["organizaciones"]) == 0
        assert len(db.tables["sucursales"]) == 0
        assert len(db.tables["usuarios_crm"]) == 0
    finally:
        auth_rate_limiter.clear_all()
        app.dependency_overrides.clear()


def test_registro_respaldo_si_migracion_002_no_aplicada() -> None:
    db = FakeRegistroDB(reject_legal_cols=True)
    auth_rate_limiter.clear_all()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        resp = client.post("/api/saas/registro", json=_payload_base())
        assert resp.status_code == 201, resp.text
        assert len(db.tables["organizaciones"]) == 1
        assert len(db.tables["bitacora_auditoria"]) == 1
        assert "Consentimiento legal v1.0" in db.tables["bitacora_auditoria"][0]["detalle"]
    finally:
        auth_rate_limiter.clear_all()
        app.dependency_overrides.clear()


def test_registro_rate_limit_429_antispam() -> None:
    db = FakeRegistroDB()
    db.tables["organizaciones"].append(
        {
            "id": "org-1",
            "nombre": "Blue Paws Roma",
            "email_propietario": "laura@bluepaws.mx",
            "plan": "Freemium",
            "estado": "Activa",
        }
    )
    auth_rate_limiter.clear_all()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        # 3 intentos en la ventana de 1 minuto (fallan con 409 pero consumen cuota anti-spam)
        for _ in range(3):
            r = client.post("/api/saas/registro", json=_payload_base())
            assert r.status_code == 409

        # El 4to intento es bloqueado con HTTP 429 + Retry-After
        r_blocked = client.post("/api/saas/registro", json=_payload_base())
        assert r_blocked.status_code == 429
        assert "retry-after" in {k.lower() for k in r_blocked.headers.keys()}
    finally:
        auth_rate_limiter.clear_all()
        app.dependency_overrides.clear()
