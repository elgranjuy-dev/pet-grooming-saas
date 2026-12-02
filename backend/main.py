import os
import sys
from pathlib import Path

# Permitir ejecución tanto desde la raíz (uvicorn backend.main:app) como desde backend/ (uvicorn main:app)
_root_dir = Path(__file__).resolve().parent.parent
if str(_root_dir) not in sys.path:
    sys.path.insert(0, str(_root_dir))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from backend.routers import auth, operativo, saas, superadmin

app = FastAPI(
    title="furgo.mx API",
    description="Backend POO Multi-Tenant, Multi-Sucursal y Consola Super Admin de furgo.mx para gestión de estéticas caninas",
    version="0.5.5",
)

# CORS restringido por lista blanca (OWASP A05 — nunca wildcard '*' con allow_credentials=True)
_DEFAULT_CORS_ORIGINS = [
    "https://furgo.mx",
    "https://www.furgo.mx",
    "https://app.furgo.mx",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
_cors_env = os.getenv("CORS_ALLOWED_ORIGINS", "").strip()
_cors_origins = (
    [o.strip() for o in _cors_env.split(",") if o.strip() and o.strip() != "*"]
    if _cors_env
    else _DEFAULT_CORS_ORIGINS
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_origin_regex=r"^https://([a-z0-9-]+\.)?furgo\.mx$|^http://([a-z0-9-]+\.)?localhost(:\d+)?$",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Superadmin-Token", "X-Requested-With"],
)

_CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com https://cdn.jsdelivr.net "
    "https://cdnjs.cloudflare.com https://pagead2.googlesyndication.com https://googleads.g.doubleclick.net; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com https://cdn.tailwindcss.com; "
    "font-src 'self' data: https://fonts.gstatic.com https://cdnjs.cloudflare.com; "
    "img-src 'self' data: blob: https:; "
    "connect-src 'self' https://*.furgo.mx https://*.supabase.co https://pagead2.googlesyndication.com https://googleads.g.doubleclick.net; "
    "frame-src https://googleads.g.doubleclick.net https://tpc.googlesyndication.com https://*.google.com; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'"
)


@app.middleware("http")
async def security_and_cache_headers(request: Request, call_next):
    response = await call_next(request)
    # Cabeceras defensivas OWASP / ISO 27001
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = _CSP_POLICY
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "").lower()
    if proto == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


app.include_router(auth.router)
app.include_router(operativo.router)
app.include_router(saas.router)
app.include_router(superadmin.router)


@app.get("/api/health", tags=["Health"])
def healthcheck():
    """Endpoint de verificación de estado del servicio."""
    return {
        "status": "ok",
        "version": "0.5.5",
        "service": "furgo-mx-backend",
    }


@app.get("/registro", include_in_schema=False)
def redirect_registro(request: Request):
    """Atajo limpio hacia la pantalla de registro integrada en el sitio comercial."""
    qs = f"?{request.url.query}" if request.url.query else ""
    return RedirectResponse(url=f"/landing/registro.html{qs}", status_code=307)


@app.get("/privacidad", include_in_schema=False)
def redirect_privacidad():
    """Atajo limpio hacia el Aviso de Privacidad Integral (LFPDPPP)."""
    return RedirectResponse(url="/landing/privacidad.html", status_code=307)


@app.get("/terminos", include_in_schema=False)
def redirect_terminos():
    """Atajo limpio hacia los Términos y Condiciones SaaS."""
    return RedirectResponse(url="/landing/terminos.html", status_code=307)


# Servir landing page comercial en /landing (manteniendo la carpeta landing/ independiente)
_landing_dir = _root_dir / "landing"
if _landing_dir.is_dir():
    app.mount("/landing", StaticFiles(directory=str(_landing_dir), html=True), name="landing")

# Servir carpeta frontend/ como archivos estáticos en la raíz / al final de las rutas /api/*
_frontend_dir = _root_dir / "frontend"
if _frontend_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(_frontend_dir), html=True), name="frontend")

