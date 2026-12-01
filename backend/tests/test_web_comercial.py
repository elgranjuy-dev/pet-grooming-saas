from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app


def test_rutas_web_comercial_y_redirecciones_limpias() -> None:
    client = TestClient(app)

    # Landing comercial
    r_home = client.get("/landing/")
    assert r_home.status_code == 200
    assert 'id="disenos"' in r_home.text
    assert 'data-design-slot="hero-showcase"' in r_home.text
    assert 'data-design-slot="crm-preview"' in r_home.text
    assert 'data-design-slot="mobile-showcase"' in r_home.text
    assert 'id="landing-addons-grid"' in r_home.text
    assert 'data-cfg-plan="freemium"' in r_home.text

    # /registro -> /landing/registro.html conservando query string
    r_reg_redir = client.get("/registro?plan=freemium", follow_redirects=False)
    assert r_reg_redir.status_code == 307
    assert r_reg_redir.headers["location"] == "/landing/registro.html?plan=freemium"

    r_reg = client.get("/registro?plan=freemium", follow_redirects=True)
    assert r_reg.status_code == 200
    assert 'id="form-registro-selfservice"' in r_reg.text
    assert 'id="reg-acepta-legales"' in r_reg.text
    assert 'data-design-slot="registro-visual"' in r_reg.text

    # /privacidad y /terminos
    r_priv = client.get("/privacidad", follow_redirects=True)
    assert r_priv.status_code == 200
    assert "LFPDPPP" in r_priv.text
    assert "Google AdSense" in r_priv.text
    assert "ARCO" in r_priv.text

    r_term = client.get("/terminos", follow_redirects=True)
    assert r_term.status_code == 200
    assert "Plan Freemium" in r_term.text
    assert "hola@furgo.mx" in r_term.text


def test_integridad_seo_y_conexion_api_planes_web_comercial() -> None:
    root = Path(__file__).resolve().parent.parent.parent
    landing = root / "landing"

    for page_name in ("index.html", "registro.html", "privacidad.html", "terminos.html"):
        html = (landing / page_name).read_text(encoding="utf-8")
        assert "<title>" in html
        assert 'name="description"' in html
        assert html.count("<h1") == 1, f"{page_name} debe tener exactamente un <h1>"

    main_js = (landing / "js" / "main.js").read_text(encoding="utf-8")
    reg_js = (landing / "js" / "registro.js").read_text(encoding="utf-8")
    assert "/api/saas/planes" in main_js
    assert "/api/saas/planes" in reg_js
    assert "/api/saas/registro" in reg_js
    assert (landing / "assets" / "README_DISENOS.md").is_file()
