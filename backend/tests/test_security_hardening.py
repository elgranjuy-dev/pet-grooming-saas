import os
from pathlib import Path
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-furgo-hardening-2026")

from backend.core.database import get_db
from backend.core.rate_limit import auth_rate_limiter
from backend.core.security import SecurityManager
from backend.main import app
from backend.tests.test_cuotas import FakeSupabaseClient


def test_owasp_a01_superadmin_rechaza_sin_token_y_con_jwt_de_tenant() -> None:
    """OWASP A01: Ningún endpoint Super Admin acepta peticiones anónimas, tokens falsos ni JWTs de tenant."""
    db = FakeSupabaseClient()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        # JWT válido de sesión operativa (NO SuperAdmin)
        tenant_jwt, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1",
            sucursal_id="suc-1",
            usuario_id="usr-1",
            usuario_nombre="Dueño",
            rol="Dueño",
        )

        rutas_protegidas = [
            ("GET", "/api/superadmin/dashboard"),
            ("GET", "/api/superadmin/catalogo-planes"),
            ("POST", "/api/superadmin/organizaciones/org-1/toggle-estado"),
            ("POST", "/api/superadmin/organizaciones/org-1/impersonate"),
            ("POST", "/api/superadmin/seed-freemium-demo"),
        ]

        for method, path in rutas_protegidas:
            r_anon = client.request(method, path)
            assert r_anon.status_code == 401, f"{method} {path} permitió acceso anónimo"

            r_fake = client.request(method, path, headers={"X-Superadmin-Token": "token-falso-hex"})
            assert r_fake.status_code == 401, f"{method} {path} aceptó token no firmado"

            r_tenant = client.request(method, path, headers={"X-Superadmin-Token": tenant_jwt})
            assert r_tenant.status_code == 401, f"{method} {path} aceptó JWT de tenant normal"

        # JWT válido de SuperAdmin SÍ autoriza
        sa_jwt, _ = SecurityManager.generar_jwt_superadmin("elgranjuy@gmail.com")
        r_ok = client.get("/api/superadmin/dashboard", headers={"X-Superadmin-Token": sa_jwt})
        assert r_ok.status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_owasp_a01_y_lfpdppp_contexto_inicial_no_filtra_directorio_ni_correos() -> None:
    """OWASP A01 / LFPDPPP: /api/contexto-inicial nunca expone email_propietario ni otras organizaciones."""
    db = FakeSupabaseClient()
    db.tables["organizaciones"].extend(
        [
            {
                "id": "org-1",
                "nombre": "Blue Paws Roma",
                "plan": "Pro",
                "estado": "Activa",
                "max_sucursales": 5,
                "max_usuarios": 25,
                "max_clientes": 5000,
                "email_propietario": "hola@bluepaws.mx",
            },
            {
                "id": "org-2",
                "nombre": "Estética Secreta Norte",
                "plan": "Enterprise",
                "estado": "Activa",
                "max_sucursales": 20,
                "max_usuarios": 100,
                "max_clientes": 50000,
                "email_propietario": "secreto@competidor.mx",
            },
        ]
    )
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        resp = client.get("/api/contexto-inicial?subdominio=bluepaws")
        assert resp.status_code == 200
        body = resp.json()

        assert len(body["organizaciones"]) == 1
        tenant = body["tenant_detectado"]
        assert tenant["nombre"] == "Blue Paws Roma"
        assert "email_propietario" not in tenant
        assert "password_hash" not in tenant
        assert "max_clientes" not in tenant
        assert "hola@bluepaws.mx" not in resp.text
        assert "secreto@competidor.mx" not in resp.text
        assert "Estética Secreta Norte" not in resp.text

        # Sin subdominio (ej. 127.0.0.1:8001, app.furgo.mx o furgo.mx) debe mostrarse login genérico sin ningún tenant
        for host_generico in ("127.0.0.1:8001", "localhost:8000", "app.furgo.mx", "furgo.mx"):
            r_gen = client.get("/api/contexto-inicial", headers={"Host": host_generico})
            assert r_gen.status_code == 200
            body_gen = r_gen.json()
            assert body_gen["tenant_detectado"] is None
            assert body_gen["organizaciones"] == []
            assert "Blue Paws Roma" not in r_gen.text
            assert "Estética Secreta Norte" not in r_gen.text
    finally:
        app.dependency_overrides.clear()


def test_nist_800_63b_pbkdf2_hashing_con_salt_y_upgrade_transparente() -> None:
    """NIST SP 800-63B / OWASP A02: Contraseñas usan PBKDF2-HMAC-SHA256 con salt único y migran SHA-256."""
    h1 = SecurityManager.hash_password("MiClaveFuerte#2026")
    h2 = SecurityManager.hash_password("MiClaveFuerte#2026")

    assert h1.startswith("pbkdf2_sha256$600000$")
    assert h1 != h2  # Salt único en cada hash

    ok, rehash = SecurityManager.verify_password("MiClaveFuerte#2026", h1)
    assert ok is True and rehash is False

    bad, _ = SecurityManager.verify_password("ClaveIncorrecta", h1)
    assert bad is False

    # Hash heredado SHA-256 se verifica y solicita rehash automático
    legacy_sha = SecurityManager.hash_legacy_sha256("ClaveLegacy2025")
    ok_legacy, rehash_legacy = SecurityManager.verify_password("ClaveLegacy2025", legacy_sha)
    assert ok_legacy is True and rehash_legacy is True

    # Upgrade transparente al iniciar sesión por /api/saas/login
    auth_rate_limiter.clear_all()
    db = FakeSupabaseClient()
    db.tables["organizaciones"].append(
        {
            "id": "org-1",
            "nombre": "Blue Paws Roma",
            "plan": "Pro",
            "estado": "Activa",
            "email_propietario": "dueno@estetica.mx",
            "password_hash": legacy_sha,
        }
    )
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        r = client.post(
            "/api/saas/login",
            json={"email": "dueno@estetica.mx", "password": "ClaveLegacy2025"},
        )
        assert r.status_code == 200
        assert db.tables["organizaciones"][0]["password_hash"].startswith("pbkdf2_sha256$600000$")
    finally:
        app.dependency_overrides.clear()
        auth_rate_limiter.clear_all()


def test_owasp_a07_rate_limiting_anti_fuerza_bruta_y_modo_produccion(monkeypatch) -> None:
    """OWASP A07: Rate limiting bloquea tras 5 intentos fallidos (HTTP 429) y producción deshabilita defaults."""
    auth_rate_limiter.clear_all()
    db = FakeSupabaseClient()
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        for _ in range(5):
            r = client.post(
                "/api/superadmin/login",
                json={"email": "elgranjuy@gmail.com", "password": "wrong-password"},
            )
            assert r.status_code == 401

        r_blocked = client.post(
            "/api/superadmin/login",
            json={"email": "elgranjuy@gmail.com", "password": "wrong-password"},
        )
        assert r_blocked.status_code == 429
        assert "Retry-After" in r_blocked.headers

        # En modo producción: bloquear seed-freemium-demo y rechazar contraseñas por defecto
        auth_rate_limiter.clear_all()
        monkeypatch.setenv("ENVIRONMENT", "production")
        monkeypatch.setenv("SUPERADMIN_EMAIL", "elgranjuy@gmail.com")
        monkeypatch.setenv("SUPERADMIN_PASSWORD", "superadmin1234")

        r_prod_weak = client.post(
            "/api/superadmin/login",
            json={"email": "elgranjuy@gmail.com", "password": "superadmin1234"},
        )
        assert r_prod_weak.status_code == 503

        sa_jwt, _ = SecurityManager.generar_jwt_superadmin("elgranjuy@gmail.com")
        r_seed_prod = client.post(
            "/api/superadmin/seed-freemium-demo",
            headers={"X-Superadmin-Token": sa_jwt},
        )
        assert r_seed_prod.status_code == 403
    finally:
        app.dependency_overrides.clear()
        auth_rate_limiter.clear_all()


def test_owasp_a05_security_headers_cors_y_migracion_rls_iso27001() -> None:
    """OWASP A05 / ISO 27001: Cabeceras de seguridad HTTP, CORS sin wildcard y script SQL de RLS."""
    client = TestClient(app)
    resp = client.get("/api/health", headers={"X-Forwarded-Proto": "https"})
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "Permissions-Policy" in resp.headers
    assert "object-src 'none'" in resp.headers.get("Content-Security-Policy", "")
    assert "Strict-Transport-Security" in resp.headers

    # CORS debe rechazar orígenes maliciosos externos
    r_evil = client.options(
        "/api/health",
        headers={
            "Origin": "https://sitio-malicioso.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert r_evil.headers.get("access-control-allow-origin") is None

    # CORS debe permitir https://furgo.mx
    r_good = client.options(
        "/api/health",
        headers={
            "Origin": "https://furgo.mx",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert r_good.headers.get("access-control-allow-origin") == "https://furgo.mx"

    # Verificar migración SQL 002 (RLS multi-tenant + acepto_terminos_en) y módulo anti-XSS
    root = Path(__file__).resolve().parent.parent.parent
    rls_sql = (
        root / "backend" / "scripts" / "migrations" / "002_rls_multitenant_iso27001.sql"
    ).read_text(encoding="utf-8")
    assert "ENABLE ROW LEVEL SECURITY" in rls_sql
    assert "furgo_jwt_org_id" in rls_sql
    assert "acepto_terminos_en" in rls_sql
    assert (root / "frontend" / "js" / "core" / "sanitize.js").is_file()
