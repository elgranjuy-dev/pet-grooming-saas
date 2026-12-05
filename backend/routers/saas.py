from typing import Optional
from fastapi import APIRouter, Depends, Query, Request
from supabase import Client
from backend.core.database import get_db
from backend.core.rate_limit import auth_rate_limiter, get_client_ip
from backend.core.rbac import SessionContext, get_current_session
from backend.schemas.saas import SaasRegistroRequest
from backend.services.planes import PlanesService
from backend.services.registro import RegistroSelfService

router = APIRouter(prefix="/api/saas", tags=["SaaS Catálogo y Suscripciones"])


@router.get("/planes")
def obtener_catalogo_planes_y_addons(
    incluir_inactivos: bool = Query(default=False),
    db: Client = Depends(get_db),
):
    """
    Endpoint público (sin autenticación) que expone el catálogo vigente de planes
    de suscripción y add-ons de furgo.mx desde Supabase (con fallback referencial
    automático si la migración 001 aún no ha sido aplicada).
    """
    return PlanesService.obtener_catalogo(db, incluir_inactivos=incluir_inactivos)


@router.get("/suscripcion")
def obtener_mi_suscripcion_y_addons(
    session: SessionContext = Depends(get_current_session),
    db: Client = Depends(get_db),
):
    """
    Devuelve la suscripción vigente y los add-ons contratados de la organización
    autenticada, junto con los add-ons disponibles en catálogo.
    """
    return PlanesService.obtener_suscripcion_organizacion(db, session.organizacion_id)


@router.get("/registro/disponibilidad")
def verificar_disponibilidad_registro(
    request: Request,
    subdominio: Optional[str] = Query(default=None),
    email: Optional[str] = Query(default=None),
    db: Client = Depends(get_db),
):
    """
    Verifica en tiempo real si un subdominio (`*.furgo.mx`) y/o correo corporativo
    están disponibles para alta self-service (con rate limiting anti-enumeración).
    """
    client_ip = get_client_ip(request)
    auth_rate_limiter.check_or_raise("registro_check", client_ip, max_attempts=30, window_seconds=60)
    auth_rate_limiter.record("registro_check", client_ip, window_seconds=60)
    return RegistroSelfService.verificar_disponibilidad(db, subdominio=subdominio, email=email)


@router.post("/registro", status_code=201)
def registrar_estetica_self_service(
    payload: SaasRegistroRequest,
    request: Request,
    db: Client = Depends(get_db),
):
    """
    Flujo público self-service (Tarea 3.2 / v0.6.0):
    Aprovisiona de forma transaccional (con rollback automático) Organización,
    Sucursal Matriz, usuario Dueño con PIN, horarios de 7 días, 3 servicios base,
    suscripción inicial y consentimiento legal, devolviendo JWT listo para operar.
    """
    client_ip = get_client_ip(request)
    auth_rate_limiter.check_or_raise("saas_registro_min", client_ip, max_attempts=3, window_seconds=60)
    auth_rate_limiter.check_or_raise("saas_registro_hr", client_ip, max_attempts=10, window_seconds=3600)
    auth_rate_limiter.record("saas_registro_min", client_ip, window_seconds=60)
    auth_rate_limiter.record("saas_registro_hr", client_ip, window_seconds=3600)

    return RegistroSelfService.registrar_organizacion(db, payload, client_ip=client_ip)
