from fastapi import APIRouter, Depends, Query
from supabase import Client
from backend.core.database import get_db
from backend.core.rbac import SessionContext, get_current_session
from backend.services.planes import PlanesService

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
