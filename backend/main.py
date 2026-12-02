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
    version="0.5.4",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def disable_static_cache(request: Request, call_next):
    response = await call_next(request)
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
        "version": "0.5.4",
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

