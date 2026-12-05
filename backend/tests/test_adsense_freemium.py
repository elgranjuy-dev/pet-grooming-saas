import copy
import json
import os
import subprocess
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-furgo-adsense-freemium-2026-32bytes")

from backend.core.database import get_db
from backend.core.security import SecurityManager
from backend.main import app


class _FakeResult:
    def __init__(self, data: List[Dict[str, Any]]) -> None:
        self.data = data


class _FakeQuery:
    def __init__(self, db: "FakeSupabaseAds", table_name: str) -> None:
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

    def eq(self, col: str, val: Any) -> "_FakeQuery":
        self._filters.append(lambda row: row.get(col) == val)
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
                rec = copy.deepcopy(item)
                rec.setdefault("id", str(uuid.uuid4()))
                rows.append(rec)
                inserted.append(copy.deepcopy(rec))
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
        return _FakeResult([])


class FakeSupabaseAds:
    def __init__(self, plan_inicial: str = "Freemium") -> None:
        self.tables: Dict[str, List[Dict[str, Any]]] = {
            "organizaciones": [
                {
                    "id": "org-ads-1",
                    "nombre": "Estética Ads Test",
                    "plan": plan_inicial,
                    "estado": "Activa",
                    "max_sucursales": 1,
                    "max_usuarios": 2,
                    "max_clientes": 100,
                }
            ],
            "sucursales": [
                {
                    "id": "suc-ads-1",
                    "organizacion_id": "org-ads-1",
                    "nombre": "Sucursal Matriz",
                    "activa": True,
                }
            ],
            "usuarios_crm": [
                {
                    "id": "usr-ads-1",
                    "organizacion_id": "org-ads-1",
                    "sucursal_id": "suc-ads-1",
                    "nombre": "Dueño Ads",
                    "rol": "Dueño",
                    "pin": "1234",
                    "activo": True,
                }
            ],
            "bitacora_auditoria": [],
        }

    def table(self, name: str) -> _FakeQuery:
        return _FakeQuery(self, name)


def _auth_header(plan: str = "Freemium") -> Dict[str, str]:
    token, _ = SecurityManager.generar_jwt_sesion(
        org_id="org-ads-1",
        sucursal_id="suc-ads-1",
        usuario_id="usr-ads-1",
        usuario_nombre="Dueño Ads",
        rol="Dueño",
        plan_nombre=plan,
    )
    return {"Authorization": f"Bearer {token}"}


def test_adsense_config_requiere_jwt() -> None:
    db = FakeSupabaseAds("Freemium")
    app.dependency_overrides[get_db] = lambda: db
    try:
        with TestClient(app) as client:
            res = client.get("/api/adsense-config")
            assert res.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_adsense_config_habilitado_en_freemium_con_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADSENSE_CLIENT_ID", "ca-pub-1234567890123456")
    monkeypatch.setenv("ADSENSE_SLOT_DASHBOARD", "1111222233")
    monkeypatch.setenv("ADSENSE_SLOT_AGENDA", "4444555566")
    monkeypatch.setenv("ADSENSE_SLOT_SIDEBAR", "7777888899")
    monkeypatch.setenv("ADSENSE_TEST_MODE", "true")

    db = FakeSupabaseAds("Freemium")
    app.dependency_overrides[get_db] = lambda: db
    try:
        with TestClient(app) as client:
            res = client.get("/api/adsense-config", headers=_auth_header("Freemium"))
            assert res.status_code == 200
            body = res.json()
            assert body["mostrar_anuncios"] is True
            assert body["plan"] == "Freemium"
            assert body["client_id"] == "ca-pub-1234567890123456"
            assert body["test_mode"] is True
            assert body["slots"] == {
                "dashboard": "1111222233",
                "agenda": "4444555566",
                "sidebar": "7777888899",
            }
            assert body["tamanos_oficiales"]["dashboard"]["desktop"] == "728x90"
            assert body["tamanos_oficiales"]["agenda"]["desktop"] == "728x90"
            assert body["tamanos_oficiales"]["sidebar"]["desktop"] == "200x200"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("plan_pago", ["Básico", "Pro", "Enterprise"])
def test_adsense_config_oculto_en_planes_de_pago(
    monkeypatch: pytest.MonkeyPatch,
    plan_pago: str,
) -> None:
    monkeypatch.setenv("ADSENSE_CLIENT_ID", "ca-pub-1234567890123456")
    monkeypatch.setenv("ADSENSE_SLOT_DASHBOARD", "1111222233")
    monkeypatch.setenv("ADSENSE_SLOT_AGENDA", "4444555566")
    monkeypatch.setenv("ADSENSE_SLOT_SIDEBAR", "7777888899")

    db = FakeSupabaseAds(plan_pago)
    app.dependency_overrides[get_db] = lambda: db
    try:
        with TestClient(app) as client:
            res = client.get("/api/adsense-config", headers=_auth_header(plan_pago))
            assert res.status_code == 200
            body = res.json()
            assert body["mostrar_anuncios"] is False
            assert body["plan"] == plan_pago
            assert body["client_id"] is None
            assert body["slots"] == {}
    finally:
        app.dependency_overrides.clear()


def test_adsense_desaparece_al_hacer_upgrade_en_vivo_sin_relogin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ADSENSE_CLIENT_ID", "ca-pub-9876543210987654")
    db = FakeSupabaseAds("Freemium")
    app.dependency_overrides[get_db] = lambda: db
    headers = _auth_header("Freemium")
    try:
        with TestClient(app) as client:
            r1 = client.get("/api/adsense-config", headers=headers)
            assert r1.status_code == 200
            assert r1.json()["mostrar_anuncios"] is True

            # Simular upgrade inmediato en BD de Freemium -> Básico
            db.tables["organizaciones"][0]["plan"] = "Básico"

            r2 = client.get("/api/adsense-config", headers=headers)
            assert r2.status_code == 200
            assert r2.json()["mostrar_anuncios"] is False
            assert r2.json()["plan"] == "Básico"
            assert r2.json()["client_id"] is None
    finally:
        app.dependency_overrides.clear()


def test_html_contiene_contenedores_no_intrusivos_sin_script_estatico() -> None:
    root = Path(__file__).resolve().parent.parent.parent
    html = (root / "frontend" / "index.html").read_text(encoding="utf-8")
    css = (root / "frontend" / "css" / "styles.css").read_text(encoding="utf-8")

    # Nunca debe cargarse adsbygoogle.js de forma estática en index.html
    assert "pagead2.googlesyndication.com/pagead/js/adsbygoogle.js" not in html

    # Existen los 3 contenedores oficiales (menú lateral 200x200 + encabezados 728x90)
    assert html.count('id="adsense-slot-sidebar"') == 1
    assert html.count('id="adsense-slot-dashboard"') == 1
    assert html.count('id="adsense-slot-agenda"') == 1

    # Menú lateral: dentro de #sidebar, debajo de la navegación y antes de .sidebar-footer
    pos_sidebar_nav = html.index('class="sidebar-nav')
    pos_sidebar_ad = html.index('id="adsense-slot-sidebar"')
    pos_sidebar_footer = html.index('class="sidebar-footer')
    assert pos_sidebar_nav < pos_sidebar_ad < pos_sidebar_footer

    # Encabezado superior Dashboard: al inicio de #view-dashboard, antes del grid de widgets
    pos_dash_start = html.index('id="view-dashboard"')
    pos_dash_ad = html.index('id="adsense-slot-dashboard"')
    pos_dash_grid = html.index('data-grid-id="dashboard"')
    assert pos_dash_start < pos_dash_ad < pos_dash_grid

    # Encabezado superior Agenda: al inicio de #view-agenda, antes del botón agendar/calendario
    pos_agenda_start = html.index('id="view-agenda"')
    pos_agenda_ad = html.index('id="adsense-slot-agenda"')
    pos_agenda_cal = html.index('id="agenda-calendar-container"')
    assert pos_agenda_start < pos_agenda_ad < pos_agenda_cal

    # CSS incluye medidas exactas oficiales de Google AdSense (728x90, 320x100 y 200x200)
    assert "width: 728px;" in css
    assert "height: 90px;" in css
    assert "width: 320px;" in css
    assert "height: 100px;" in css
    assert "width: 200px;" in css
    assert "height: 200px;" in css


def test_adsense_manager_js_condicional_freemium_vs_pago_en_node() -> None:
    root = Path(__file__).resolve().parent.parent.parent
    ad_manager_uri = (root / "frontend" / "js" / "core" / "AdSenseManager.js").as_uri()

    node_script = f"""
import {{ AdSenseManager }} from '{ad_manager_uri}';

function makeEl(id) {{
  const classes = new Set(['hidden']);
  const attrs = new Map();
  let html = '';
  const el = {{
    id,
    dataset: {{}},
    classList: {{
      add: (c) => classes.add(c),
      remove: (c) => classes.delete(c),
      contains: (c) => classes.has(c),
    }},
    setAttribute: (k, v) => attrs.set(k, String(v)),
    getAttribute: (k) => attrs.get(k) || null,
    querySelectorAll: () => [],
    remove: () => {{
      if (globalThis.document._elements.get(el.id) === el) {{
        globalThis.document._elements.delete(el.id);
      }}
    }},
    get innerHTML() {{ return html; }},
    set innerHTML(v) {{ html = String(v); }},
  }};
  return el;
}}

const dashEl = makeEl('adsense-slot-dashboard');
const agendaEl = makeEl('adsense-slot-agenda');
const sidebarEl = makeEl('adsense-slot-sidebar');
const elements = new Map([
  ['adsense-slot-dashboard', dashEl],
  ['adsense-slot-agenda', agendaEl],
  ['adsense-slot-sidebar', sidebarEl],
]);

globalThis.window = {{ adsbygoogle: [] }};
globalThis.document = {{
  _elements: elements,
  head: {{
    appendChild(node) {{
      if (node.id) elements.set(node.id, node);
    }},
  }},
  getElementById: (id) => elements.get(id) || null,
  createElement: (tag) => {{
    const el = makeEl('');
    el.tagName = tag.toUpperCase();
    Object.defineProperty(el, 'src', {{
      get() {{ return el.getAttribute('src') || ''; }},
      set(v) {{ el.setAttribute('src', v); }},
    }});
    return el;
  }},
}};

let activeSession = {{ organizacion_id: 'org-1', organizacion_plan: 'Freemium' }};
let serverPayload = {{
  mostrar_anuncios: true,
  plan: 'Freemium',
  client_id: 'ca-pub-1234567890123456',
  test_mode: true,
  slots: {{ dashboard: '1111222233', agenda: '4444555566', sidebar: '7777888899' }},
}};

const api = {{ async get() {{ return serverPayload; }} }};
const session = {{
  getSession: () => activeSession,
  isCuentaBloqueada: () => false,
  saveSession: (next) => {{ activeSession = next; }},
}};

const mgr = new AdSenseManager(api, session);

// 1. Sesión Freemium: debe cargar script y renderizar Dashboard (728x90), Agenda (728x90) y Sidebar (200x200)
await mgr.syncWithSession({{ forceRefresh: true }});
const freemiumState = {{
  scriptLoaded: Boolean(elements.get('furgo-adsense-script')),
  scriptSrc: elements.get('furgo-adsense-script')?.getAttribute('src') || null,
  dashVisible: !dashEl.classList.contains('hidden'),
  agendaVisible: !agendaEl.classList.contains('hidden'),
  sidebarVisible: !sidebarEl.classList.contains('hidden'),
  dashState: dashEl.dataset.adState,
  agendaState: agendaEl.dataset.adState,
  sidebarState: sidebarEl.dataset.adState,
  dashSize: dashEl.dataset.adSize,
  sidebarSize: sidebarEl.dataset.adSize,
  pushes: globalThis.window.adsbygoogle.length,
}};

// 2. Cambio a Plan Pro: debe ocultar los 3 banners, vaciar HTML y eliminar script publicitario
activeSession = {{ organizacion_id: 'org-2', organizacion_plan: 'Pro' }};
serverPayload = {{ mostrar_anuncios: false, plan: 'Pro', client_id: null, slots: {{}} }};
await mgr.syncWithSession({{ forceRefresh: true }});
const proState = {{
  scriptLoaded: Boolean(elements.get('furgo-adsense-script')),
  dashHidden: dashEl.classList.contains('hidden'),
  agendaHidden: agendaEl.classList.contains('hidden'),
  sidebarHidden: sidebarEl.classList.contains('hidden'),
  dashEmpty: dashEl.innerHTML === '',
  agendaEmpty: agendaEl.innerHTML === '',
  sidebarEmpty: sidebarEl.innerHTML === '',
}};

console.log(JSON.stringify({{ freemiumState, proState }}));
"""
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", node_script],
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(proc.stdout.strip())

    assert out["freemiumState"]["scriptLoaded"] is True
    assert "ca-pub-1234567890123456" in out["freemiumState"]["scriptSrc"]
    assert out["freemiumState"]["dashVisible"] is True
    assert out["freemiumState"]["agendaVisible"] is True
    assert out["freemiumState"]["sidebarVisible"] is True
    assert out["freemiumState"]["dashState"] == "live"
    assert out["freemiumState"]["agendaState"] == "live"
    assert out["freemiumState"]["sidebarState"] == "live"
    assert out["freemiumState"]["dashSize"] == "728×90"
    assert out["freemiumState"]["sidebarSize"] == "200×200"
    assert out["freemiumState"]["pushes"] == 3

    assert out["proState"]["scriptLoaded"] is False
    assert out["proState"]["dashHidden"] is True
    assert out["proState"]["agendaHidden"] is True
    assert out["proState"]["sidebarHidden"] is True
    assert out["proState"]["dashEmpty"] is True
    assert out["proState"]["agendaEmpty"] is True
    assert out["proState"]["sidebarEmpty"] is True


def test_superadmin_seed_freemium_demo_idempotente() -> None:
    db = FakeSupabaseAds("Pro")
    # Agregar tablas requeridas por seed_demo_tenants
    for extra in ("clientes", "mascotas", "agenda_config", "agenda_plantilla_semanal", "servicios_catalogo"):
        db.tables.setdefault(extra, [])

    app.dependency_overrides[get_db] = lambda: db
    sa_token, _ = SecurityManager.generar_jwt_superadmin("elgranjuy@gmail.com")
    sa_headers = {"X-Superadmin-Token": sa_token}
    try:
        with TestClient(app) as client:
            r1 = client.post("/api/superadmin/seed-freemium-demo", headers=sa_headers)
            assert r1.status_code == 200
            b1 = r1.json()
            assert b1["ok"] is True
            assert len(b1["creadas"]) == 3
            assert all(c["plan"] == "Freemium" for c in b1["creadas"])
            assert sum(1 for c in b1["creadas"] if c["estado"] == "Activa") == 2
            assert sum(1 for c in b1["creadas"] if c["estado"] == "Suspendida") == 1

            # Segunda llamada debe ser idempotente (0 nuevas, 3 omitidas)
            r2 = client.post("/api/superadmin/seed-freemium-demo", headers=sa_headers)
            assert r2.status_code == 200
            b2 = r2.json()
            assert b2["ok"] is True
            assert len(b2["creadas"]) == 0
            assert len(b2["omitidas"]) == 3
    finally:
        app.dependency_overrides.clear()


def test_superadmin_contiene_boton_filtros_plan_y_estado() -> None:
    root = Path(__file__).resolve().parent.parent.parent
    html = (root / "frontend" / "superadmin.html").read_text(encoding="utf-8")

    assert 'id="btn-sa-toggle-filtros"' in html
    assert 'id="sa-filtros-panel"' in html
    assert 'id="btn-sa-seed-freemium"' not in html
    for plan in ("Freemium", "Básico", "Pro", "Enterprise"):
        assert f'data-sa-filter-plan="{plan}"' in html
    assert 'data-sa-filter-estado="Activa"' in html
    assert 'data-sa-filter-estado="Suspendida"' in html

