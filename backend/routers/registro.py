from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from supabase import Client

from backend.core.database import get_db
from backend.routers.auth import _construir_sesion_completa
from backend.schemas.registro import PublicRegistrationRequest
from backend.services.provisioning import TenantProvisioningService

router = APIRouter(prefix="/api/saas", tags=["Registro Público Self-Service"])


@router.get("/planes")
def obtener_catalogo_planes_publico() -> Dict[str, Any]:
    """
    Devuelve el catálogo público de planes de furgo.mx (Freemium, Básico, Pro y Enterprise)
    con precios MXN, cuotas y beneficios para el flujo self-service.
    """
    planes = TenantProvisioningService.construir_catalogo_planes_publico()
    return {
        "planes": planes,
        "moneda": "MXN",
        "plan_default": "Freemium",
    }


@router.get("/registro/disponibilidad")
def verificar_disponibilidad_registro(
    email: Optional[str] = Query(default=None, description="Correo electrónico a verificar"),
    nombre: Optional[str] = Query(default=None, description="Nombre comercial de la estética"),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Verifica disponibilidad del correo corporativo y calcula una vista previa del subdominio
    antes de enviar el formulario de registro self-service.
    """
    return TenantProvisioningService.verificar_disponibilidad(
        db=db,
        email=email,
        nombre_estetica=nombre,
    )


@router.post("/registro", status_code=201)
def registrar_estetica_self_service(
    payload: PublicRegistrationRequest,
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Flujo público self-service de alta de nueva estética canina (Tarea 3.2):
    1. Valida datos con Pydantic (correo, contraseña >= 8, PIN 4-6 dígitos, horarios y términos).
    2. Aprovisiona de forma transaccional (con rollback ante error):
       `organizaciones`, `sucursales` matriz, usuario `Dueño`, `agenda_config`,
       `agenda_plantilla_semanal` (7 días) y `servicios_catalogo` (3 servicios base).
    3. Emite inmediatamente una sesión JWT lista para operar sin intervención manual.
    """
    resultado = TenantProvisioningService.aprovisionar_nuevo_tenant(
        db=db,
        nombre_estetica=payload.nombre_estetica,
        email_propietario=payload.email_propietario,
        password_plano=payload.password,
        plan=payload.plan,
        nombre_sucursal=payload.nombre_sucursal,
        direccion_sucursal=payload.direccion_sucursal or "",
        telefono_sucursal=payload.telefono_sucursal or "",
        nombre_dueno=payload.nombre_dueno,
        pin_dueno=payload.pin_dueno,
        hora_apertura=payload.hora_apertura,
        hora_cierre=payload.hora_cierre,
        estilistas_iniciales=payload.estilistas_iniciales,
        origen="self_service",
        acepta_terminos=payload.acepta_terminos,
        duplicate_status_code=409,
    )

    sesion = _construir_sesion_completa(
        db=db,
        org=resultado["organizacion_raw"],
        usuario=resultado["usuario_dueno_raw"],
        sucursal_preferida_id=str(resultado["sucursal_inicial"]["id"]),
    )

    return {
        **sesion,
        "registrado": True,
        "subdominio": resultado["subdominio"],
        "portal_url": resultado["portal_url"],
        "acepta_terminos_at": resultado["acepta_terminos_at"],
        "tiempo_aprovisionamiento_ms": resultado["tiempo_aprovisionamiento_ms"],
        "cumple_sla_10s": resultado["cumple_sla_10s"],
        "aprovisionamiento": resultado["aprovisionamiento"],
        "credenciales_entrega": {
            "organizacion_nombre": resultado["organizacion"]["nombre"],
            "subdominio": resultado["subdominio"],
            "portal_url": resultado["portal_url"],
            "plan": resultado["plan"],
            "email_propietario": payload.email_propietario,
            "sucursal_inicial": resultado["sucursal_inicial"].get("nombre", "Sucursal Matriz"),
            "usuario_dueno": resultado["usuario_inicial"].get("nombre", payload.nombre_dueno),
        },
        "mensaje": (
            f"¡Bienvenido a furgo.mx! '{resultado['organizacion']['nombre']}' quedó lista "
            f"para operar en {resultado['tiempo_aprovisionamiento_ms']} ms."
        ),
    }
