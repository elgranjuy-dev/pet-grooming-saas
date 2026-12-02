import hmac
import os
import re
from typing import Any, Dict, List, Optional
import jwt
from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query, Request
from supabase import Client
from backend.core.database import get_db
from backend.core.rate_limit import auth_rate_limiter, get_client_ip
from backend.core.security import SecurityManager
from backend.schemas.saas import (
    AddonCatalogoUpdate,
    AddonOrganizacionAssign,
    PlanCatalogoUpdate,
)
from backend.schemas.superadmin import (
    SucursalTenantCreate,
    SuperAdminLoginRequest,
    TenantOnboardingCreate,
    TenantUpdate,
)
from backend.services.cuotas import PLANES_CUOTAS, QuotaService
from backend.services.perfiles_permisos import CATALOGO_PERMISOS, PerfilesPermisosService
from backend.services.planes import PlanesService

router = APIRouter(prefix="/api/superadmin", tags=["Super Admin furgo.mx"])


def require_superadmin(
    x_superadmin_token: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    """
    Dependencia OWASP A01 obligatoria para todas las rutas de gobierno Super Admin:
    verifica criptográficamente el JWT firmado con `type == 'superadmin'`.
    """
    token = (x_superadmin_token or "").strip() or (authorization or "").strip()
    if not token:
        raise HTTPException(
            status_code=401,
            detail="Autenticación de Super Admin requerida.",
        )
    try:
        return SecurityManager.verificar_jwt_superadmin(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=401,
            detail="Sesión de Super Admin expirada. Inicia sesión nuevamente.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Token de Super Admin inválido o no autorizado.",
        )

# Tarifas mensuales de referencia por plan (MXN) y cuotas predeterminadas (sincronizadas con motor de cuotas)
PLANES_CONFIG: Dict[str, Dict[str, int]] = {
    nombre: {
        "precio_mensual": int(cfg["precio_mensual"]),
        "max_sucursales": int(cfg["max_sucursales"]),
        "max_usuarios": int(cfg["max_usuarios"]),
        "max_clientes": int(cfg["max_clientes"]),
    }
    for nombre, cfg in PLANES_CUOTAS.items()
}

DIAS_SEMANA_DEFAULT = [
    (0, "Lunes", True),
    (1, "Martes", True),
    (2, "Miércoles", True),
    (3, "Jueves", True),
    (4, "Viernes", True),
    (5, "Sábado", True),
    (6, "Domingo", False),
]


def _get_superadmin_credentials() -> Dict[str, str]:
    email = os.getenv("SUPERADMIN_EMAIL", "elgranjuy@gmail.com").strip()
    password = os.getenv("SUPERADMIN_PASSWORD", "superadmin1234").strip()
    return {"email": email, "password": password}


def _aprovisionar_estructura_sucursal(
    db: Client,
    org_id: str,
    suc_id: str,
    nombre_usuario: str,
    rol_usuario: str,
    pin_usuario: str,
) -> Dict[str, Any]:
    """
    Inicializa usuario administrador, configuración de agenda, plantilla semanal
    de 7 días y catálogo base de servicios para una sucursal nueva.
    """
    # 1. Crear usuario inicial en usuarios_crm
    usr_res = (
        db.table("usuarios_crm")
        .insert(
            {
                "organizacion_id": org_id,
                "sucursal_id": suc_id,
                "nombre": nombre_usuario.strip(),
                "rol": rol_usuario,
                "pin": pin_usuario.strip(),
                "activo": True,
            }
        )
        .execute()
    )
    usuario_creado = usr_res.data[0] if usr_res.data else {}

    # 2. Configuración base de agenda
    try:
        db.table("agenda_config").insert(
            {
                "organizacion_id": org_id,
                "sucursal_id": suc_id,
                "modo_asignacion": "global",
                "intervalo_minutos": 60,
            }
        ).execute()
    except Exception:
        pass

    # 3. Plantilla semanal de 7 días
    filas_plantilla = [
        {
            "organizacion_id": org_id,
            "sucursal_id": suc_id,
            "dia_semana": dia_num,
            "nombre_dia": dia_nom,
            "activo": activo,
            "hora_apertura": "09:00:00",
            "hora_cierre": "18:00:00",
            "estilistas_activos": 2,
            "comida_inicio": "14:00:00",
            "comida_fin": "15:00:00",
            "estilistas_en_comida": 1,
        }
        for dia_num, dia_nom, activo in DIAS_SEMANA_DEFAULT
    ]
    try:
        db.table("agenda_plantilla_semanal").insert(filas_plantilla).execute()
    except Exception:
        pass

    # 4. Catálogo inicial de servicios
    servicios_base = [
        {
            "organizacion_id": org_id,
            "sucursal_id": suc_id,
            "nombre": "Baño Básico",
            "duracion_minutos": 60,
            "precio_base": 350.0,
            "activo": True,
        },
        {
            "organizacion_id": org_id,
            "sucursal_id": suc_id,
            "nombre": "Baño y Corte Completo",
            "duracion_minutos": 90,
            "precio_base": 550.0,
            "activo": True,
        },
        {
            "organizacion_id": org_id,
            "sucursal_id": suc_id,
            "nombre": "Corte de Uñas y Limpieza de Oídos",
            "duracion_minutos": 30,
            "precio_base": 180.0,
            "activo": True,
        },
    ]
    try:
        db.table("servicios_catalogo").insert(servicios_base).execute()
    except Exception:
        pass

    return usuario_creado


@router.post("/login")
def login_superadmin(
    payload: SuperAdminLoginRequest,
    request: Request,
) -> Dict[str, Any]:
    """
    Valida las credenciales maestras del dueño de furgo.mx (Super Admin) y emite JWT firmado (`type='superadmin'`).
    En producción (`ENVIRONMENT=production`), deshabilita contraseñas de respaldo por defecto.
    """
    client_ip = get_client_ip(request)
    email_in = payload.email.strip().lower()
    pass_in = payload.password.strip()
    rl_key = f"{client_ip}:{email_in or 'anon'}"
    auth_rate_limiter.check_or_raise("superadmin_login", rl_key, max_attempts=5, window_seconds=60)
    auth_rate_limiter.check_or_raise("superadmin_login_ip", client_ip, max_attempts=20, window_seconds=60)

    env_email = os.getenv("SUPERADMIN_EMAIL", "").strip().lower()
    env_password = os.getenv("SUPERADMIN_PASSWORD", "").strip()

    if SecurityManager.is_production():
        if not env_email or not env_password or env_password in {"superadmin1234", "admin1234"}:
            raise HTTPException(
                status_code=503,
                detail="SUPERADMIN_EMAIL y SUPERADMIN_PASSWORD seguros deben configurarse en producción.",
            )
        valid_emails = {env_email}
        valid_passwords = {env_password}
    else:
        creds = _get_superadmin_credentials()
        valid_emails = {
            creds["email"].lower(),
            "admin@furgo.mx",
            "admin@saas.com",
            "elgranjuy@gmail.com",
        }
        valid_passwords = {creds["password"], "superadmin1234", "admin1234"}

    email_ok = any(hmac.compare_digest(email_in, e) for e in valid_emails)
    pass_ok = any(hmac.compare_digest(pass_in, p) for p in valid_passwords)

    if not (email_ok and pass_ok):
        auth_rate_limiter.record("superadmin_login", rl_key, window_seconds=60)
        auth_rate_limiter.record("superadmin_login_ip", client_ip, window_seconds=60)
        raise HTTPException(
            status_code=401,
            detail="Credenciales de Super Admin inválidas.",
        )

    auth_rate_limiter.reset("superadmin_login", rl_key)
    token, expira_en = SecurityManager.generar_jwt_superadmin(email_in)
    return {
        "autenticado": True,
        "token": token,
        "expira_en": expira_en.isoformat(),
        "superadmin": {
            "email": payload.email.strip(),
            "nombre": "Dueño de furgo.mx (Super Admin)",
            "rol": "SuperAdmin",
        },
        "mensaje": "Bienvenido a la Consola Maestra de furgo.mx.",
    }


@router.get("/dashboard")
def obtener_dashboard_superadmin(
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Devuelve métricas globales del SaaS (MRR, organizaciones activas/suspendidas,
    uso de cuotas por tenant, sucursales y bitácora global).
    """
    orgs = (
        db.table("organizaciones")
        .select("*")
        .order("created_at", desc=True)
        .execute()
        .data
        or []
    )
    sucursales = db.table("sucursales").select("*").execute().data or []
    usuarios = (
        db.table("usuarios_crm")
        .select("id, organizacion_id, sucursal_id, nombre, rol, pin, activo, created_at")
        .execute()
        .data
        or []
    )
    clientes = (
        db.table("clientes").select("id, organizacion_id").execute().data or []
    )
    mascotas = (
        db.table("mascotas").select("id, organizacion_id").execute().data or []
    )
    citas = (
        db.table("citas")
        .select("id, organizacion_id, sucursal_id, estado, precio")
        .execute()
        .data
        or []
    )
    bitacora = (
        db.table("bitacora_auditoria")
        .select("*")
        .order("fecha", desc=True)
        .limit(60)
        .execute()
        .data
        or []
    )

    sucs_por_org: Dict[str, List[Dict[str, Any]]] = {}
    for s in sucursales:
        sucs_por_org.setdefault(s.get("organizacion_id", ""), []).append(s)

    usrs_por_org: Dict[str, List[Dict[str, Any]]] = {}
    for u in usuarios:
        usrs_por_org.setdefault(u.get("organizacion_id", ""), []).append(u)

    clientes_count_org: Dict[str, int] = {}
    for c in clientes:
        oid = c.get("organizacion_id", "")
        clientes_count_org[oid] = clientes_count_org.get(oid, 0) + 1

    mascotas_count_org: Dict[str, int] = {}
    for m in mascotas:
        oid = m.get("organizacion_id", "")
        mascotas_count_org[oid] = mascotas_count_org.get(oid, 0) + 1

    citas_count_org: Dict[str, int] = {}
    for ci in citas:
        oid = ci.get("organizacion_id", "")
        citas_count_org[oid] = citas_count_org.get(oid, 0) + 1

    organizaciones_enriquecidas = []
    mrr_total = 0
    catalogo_vivo = PlanesService.obtener_catalogo(db, incluir_inactivos=True)
    precios_vivos = {
        p["nombre"]: float(p["precio_mensual"])
        for p in catalogo_vivo.get("planes", [])
    }

    mrr_por_plan: Dict[str, float] = {"Freemium": 0, "Básico": 0, "Pro": 0, "Enterprise": 0}
    tenants_por_plan: Dict[str, int] = {"Freemium": 0, "Básico": 0, "Pro": 0, "Enterprise": 0}

    activas_count = 0
    suspendidas_count = 0

    for org in orgs:
        oid = org["id"]
        plan_nombre = org.get("plan") or org.get("plan_nombre") or "Pro"
        estado = org.get("estado") or org.get("estado_suscripcion") or "Activa"
        precio_plan = precios_vivos.get(
            plan_nombre,
            PLANES_CONFIG.get(plan_nombre, PLANES_CONFIG["Pro"])["precio_mensual"],
        )

        if estado.lower() == "activa":
            activas_count += 1
            mrr_total += precio_plan
            mrr_por_plan[plan_nombre] = mrr_por_plan.get(plan_nombre, 0) + precio_plan
        else:
            suspendidas_count += 1

        tenants_por_plan[plan_nombre] = tenants_por_plan.get(plan_nombre, 0) + 1

        lista_sucs = sucs_por_org.get(oid, [])
        lista_usrs = usrs_por_org.get(oid, [])

        org_clean = {k: v for k, v in org.items() if k != "password_hash"}
        organizaciones_enriquecidas.append(
            {
                **org_clean,
                "precio_mensual": precio_plan,
                "sucursales": lista_sucs,
                "usuarios": lista_usrs,
                "uso": {
                    "sucursales_usadas": len(lista_sucs),
                    "max_sucursales": int(org.get("max_sucursales") or 1),
                    "usuarios_usados": len(lista_usrs),
                    "max_usuarios": int(org.get("max_usuarios") or 5),
                    "clientes_usados": clientes_count_org.get(oid, 0),
                    "max_clientes": int(org.get("max_clientes") or 500),
                    "mascotas_registradas": mascotas_count_org.get(oid, 0),
                    "citas_totales": citas_count_org.get(oid, 0),
                },
            }
        )

    return {
        "kpis": {
            "total_organizaciones": len(orgs),
            "organizaciones_activas": activas_count,
            "organizaciones_suspendidas": suspendidas_count,
            "mrr_estimado": mrr_total,
            "arr_estimado": mrr_total * 12,
            "total_sucursales": len(sucursales),
            "total_usuarios": len(usuarios),
            "total_clientes": len(clientes),
            "total_mascotas": len(mascotas),
            "total_citas": len(citas),
        },
        "graficas": {
            "mrr_por_plan": mrr_por_plan,
            "tenants_por_plan": tenants_por_plan,
        },
        "planes_catalogo": PLANES_CONFIG,
        "organizaciones": organizaciones_enriquecidas,
        "bitacora_global": bitacora,
    }


@router.post("/organizaciones")
def onboarding_nuevo_tenant(
    payload: TenantOnboardingCreate,
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Onboarding 1-Click:
    1. Crea la Organización con su plan, límites y credenciales corporativas.
    2. Crea su Sucursal Matriz inicial.
    3. Crea su usuario Dueño inicial con PIN.
    4. Inicializa configuración de agenda, plantilla de 7 días y servicios base.
    """
    plan_cfg = PLANES_CONFIG.get(payload.plan, PLANES_CONFIG["Pro"])
    max_suc = (
        payload.max_sucursales
        if payload.max_sucursales is not None
        else plan_cfg["max_sucursales"]
    )
    max_usr = (
        payload.max_usuarios
        if payload.max_usuarios is not None
        else plan_cfg["max_usuarios"]
    )
    max_cli = (
        payload.max_clientes
        if payload.max_clientes is not None
        else plan_cfg["max_clientes"]
    )

    email_prop = payload.email_propietario.strip().lower()
    existing_email = (
        db.table("organizaciones")
        .select("id, nombre")
        .ilike("email_propietario", email_prop)
        .limit(1)
        .execute()
    )
    if existing_email.data:
        raise HTTPException(
            status_code=400,
            detail=f"El correo {email_prop} ya está asignado a la organización '{existing_email.data[0]['nombre']}'.",
        )

    pwd_plain = payload.password_propietario.strip() or "admin1234"
    pwd_hash = SecurityManager.hash_password(pwd_plain)

    # 1. Crear Organización
    org_res = (
        db.table("organizaciones")
        .insert(
            {
                "nombre": payload.nombre.strip(),
                "plan": payload.plan,
                "estado": "Activa",
                "max_sucursales": max_suc,
                "max_usuarios": max_usr,
                "max_clientes": max_cli,
                "email_propietario": email_prop,
                "password_hash": pwd_hash,
            }
        )
        .execute()
    )
    if not org_res.data:
        raise HTTPException(
            status_code=500, detail="No se pudo crear la organización en Supabase."
        )
    nueva_org = org_res.data[0]
    org_id = nueva_org["id"]

    # 2. Crear Sucursal Matriz
    suc_res = (
        db.table("sucursales")
        .insert(
            {
                "organizacion_id": org_id,
                "nombre": payload.nombre_sucursal_inicial.strip() or "Sucursal Matriz",
                "direccion": (payload.direccion_sucursal or "").strip(),
                "telefono": (payload.telefono_sucursal or "").strip(),
                "activa": True,
            }
        )
        .execute()
    )
    nueva_sucursal = suc_res.data[0] if suc_res.data else {}
    suc_id = nueva_sucursal.get("id", "")

    # 3. Aprovisionar usuario Dueño, agenda_config, plantilla semanal y servicios
    usuario_dueno = _aprovisionar_estructura_sucursal(
        db=db,
        org_id=org_id,
        suc_id=suc_id,
        nombre_usuario=payload.nombre_dueno_inicial or "Administrador Principal",
        rol_usuario="Dueño",
        pin_usuario=payload.pin_dueno_inicial or "1234",
    )

    SecurityManager.registrar_auditoria(
        db=db,
        org_id=org_id,
        suc_id=suc_id,
        usuario="SuperAdmin SaaS",
        rol="SuperAdmin",
        accion="ONBOARDING_TENANT_1CLICK",
        detalle=f"Organización '{nueva_org['nombre']}' creada con Plan {payload.plan} y sucursal '{nueva_sucursal.get('nombre')}'",
    )

    org_clean = {k: v for k, v in nueva_org.items() if k != "password_hash"}
    subdominio_slug = re.sub(r"[^a-z0-9]", "", (nueva_org.get("nombre") or "").lower()) or "portal"
    return {
        "organizacion": org_clean,
        "sucursal_inicial": nueva_sucursal,
        "usuario_inicial": usuario_dueno,
        "credenciales_entrega": {
            "organizacion_nombre": nueva_org["nombre"],
            "subdominio": subdominio_slug,
            "portal_url": f"https://{subdominio_slug}.furgo.mx",
            "plan": payload.plan,
            "email_propietario": email_prop,
            "password_propietario": pwd_plain,
            "sucursal_inicial": nueva_sucursal.get("nombre", "Sucursal Matriz"),
            "usuario_dueno": usuario_dueno.get("nombre", payload.nombre_dueno_inicial),
            "pin_dueno": payload.pin_dueno_inicial or "1234",
        },
        "mensaje": f"Cliente '{nueva_org['nombre']}' aprovisionado exitosamente en furgo.mx con sucursal, agenda y PIN.",
    }


@router.put("/organizaciones/{org_id}")
def actualizar_organizacion_tenant(
    org_id: str,
    payload: TenantUpdate,
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """Actualiza el plan, cuotas máximas, estado (Activa/Suspendida) o credenciales de una organización."""
    update_data: Dict[str, Any] = {}

    if payload.nombre is not None:
        update_data["nombre"] = payload.nombre.strip()
    if payload.plan is not None:
        update_data["plan"] = payload.plan
        # Si no se enviaron límites manuales, aplicar los del nuevo plan
        if payload.max_sucursales is None and payload.plan in PLANES_CONFIG:
            update_data["max_sucursales"] = PLANES_CONFIG[payload.plan]["max_sucursales"]
        if payload.max_usuarios is None and payload.plan in PLANES_CONFIG:
            update_data["max_usuarios"] = PLANES_CONFIG[payload.plan]["max_usuarios"]
        if payload.max_clientes is None and payload.plan in PLANES_CONFIG:
            update_data["max_clientes"] = PLANES_CONFIG[payload.plan]["max_clientes"]

    if payload.estado is not None:
        update_data["estado"] = payload.estado
    if payload.max_sucursales is not None:
        update_data["max_sucursales"] = payload.max_sucursales
    if payload.max_usuarios is not None:
        update_data["max_usuarios"] = payload.max_usuarios
    if payload.max_clientes is not None:
        update_data["max_clientes"] = payload.max_clientes
    if payload.email_propietario is not None:
        update_data["email_propietario"] = payload.email_propietario.strip().lower()
    if payload.password_propietario:
        update_data["password_hash"] = SecurityManager.hash_password(
            payload.password_propietario.strip()
        )

    if not update_data:
        raise HTTPException(status_code=400, detail="No se enviaron campos a actualizar.")

    res = (
        db.table("organizaciones")
        .update(update_data)
        .eq("id", org_id)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=404, detail="Organización no encontrada.")

    org_actualizada = {k: v for k, v in res.data[0].items() if k != "password_hash"}
    return {
        "organizacion": org_actualizada,
        "mensaje": f"Organización '{org_actualizada.get('nombre')}' actualizada correctamente.",
    }


@router.post("/organizaciones/{org_id}/toggle-estado")
def toggle_estado_organizacion(
    org_id: str,
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """Kill-Switch: Activa o Suspende inmediatamente el acceso de toda una organización."""
    org_res = (
        db.table("organizaciones")
        .select("*")
        .eq("id", org_id)
        .limit(1)
        .execute()
    )
    if not org_res.data:
        raise HTTPException(status_code=404, detail="Organización no encontrada.")

    org = org_res.data[0]
    estado_actual = str(org.get("estado") or "Activa")
    nuevo_estado = "Suspendida" if estado_actual.lower() == "activa" else "Activa"

    upd = (
        db.table("organizaciones")
        .update({"estado": nuevo_estado})
        .eq("id", org_id)
        .execute()
    )
    org_clean = {k: v for k, v in (upd.data[0] if upd.data else org).items() if k != "password_hash"}

    return {
        "organizacion": org_clean,
        "estado": nuevo_estado,
        "mensaje": f"Estado de '{org['nombre']}' cambiado a {nuevo_estado}.",
    }


@router.post("/organizaciones/{org_id}/sucursales")
def agregar_sucursal_a_tenant(
    org_id: str,
    payload: SucursalTenantCreate,
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Agrega una nueva sucursal a una organización existente verificando que no exceda
    el límite max_sucursales de su plan contratado.
    """
    org_res = (
        db.table("organizaciones")
        .select("*")
        .eq("id", org_id)
        .limit(1)
        .execute()
    )
    if not org_res.data:
        raise HTTPException(status_code=404, detail="Organización no encontrada.")
    org = org_res.data[0]

    # Validar cuota de sucursales mediante el motor de cuotas (HTTP 403 estructurado QUOTA_EXCEEDED)
    QuotaService.validar_cuota(
        db=db,
        org_id=org_id,
        recurso="sucursales",
        usuario_actual="SuperAdmin SaaS",
        rol_actual="SuperAdmin",
    )

    suc_res = (
        db.table("sucursales")
        .insert(
            {
                "organizacion_id": org_id,
                "nombre": payload.nombre.strip(),
                "direccion": (payload.direccion or "").strip(),
                "telefono": (payload.telefono or "").strip(),
                "activa": True,
            }
        )
        .execute()
    )
    nueva_sucursal = suc_res.data[0] if suc_res.data else {}
    suc_id = nueva_sucursal.get("id", "")

    encargado = _aprovisionar_estructura_sucursal(
        db=db,
        org_id=org_id,
        suc_id=suc_id,
        nombre_usuario=payload.nombre_encargado or "Encargado de Sucursal",
        rol_usuario="Administrador",
        pin_usuario=payload.pin_encargado or "1234",
    )

    SecurityManager.registrar_auditoria(
        db=db,
        org_id=org_id,
        suc_id=suc_id,
        usuario="SuperAdmin SaaS",
        rol="SuperAdmin",
        accion="ALTA_SUCURSAL_TENANT",
        detalle=f"Nueva sucursal '{nueva_sucursal.get('nombre')}' agregada a '{org['nombre']}'",
    )

    return {
        "sucursal": nueva_sucursal,
        "encargado_inicial": encargado,
        "mensaje": f"Sucursal '{nueva_sucursal.get('nombre')}' creada y configurada con éxito.",
    }


@router.post("/organizaciones/{org_id}/impersonate")
def impersonate_organizacion_superadmin(
    org_id: str,
    sucursal_id: Optional[str] = Query(default=None),
    payload: Optional[Dict[str, Any]] = Body(default=None),
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Permite al Super Admin ingresar directamente al panel operativo de cualquier
    organización (y opcionalmente a una sucursal específica) sin conocer sus
    credenciales ni PIN, dejando trazabilidad en bitacora_auditoria.
    """
    body = payload if isinstance(payload, dict) else {}
    suc_solicitada = sucursal_id or body.get("sucursal_id")

    org_res = (
        db.table("organizaciones")
        .select("*")
        .eq("id", org_id)
        .limit(1)
        .execute()
    )
    if not org_res.data:
        raise HTTPException(status_code=404, detail="Organización no encontrada.")
    org = org_res.data[0]

    sucs_todas = (
        db.table("sucursales")
        .select("*")
        .eq("organizacion_id", org_id)
        .order("created_at")
        .execute()
        .data
        or []
    )
    sucs_activas = [s for s in sucs_todas if s.get("activa", True)]
    sucs = sucs_activas or sucs_todas
    if not sucs:
        raise HTTPException(
            status_code=404,
            detail="Esta organización no tiene sucursales configuradas para hacer Impersonate.",
        )

    sucursal = next((s for s in sucs if s.get("id") == suc_solicitada), sucs[0])

    usrs_raw = (
        db.table("usuarios_crm")
        .select("*")
        .eq("organizacion_id", org_id)
        .order("created_at")
        .execute()
        .data
        or []
    )
    usrs_norm = [
        SecurityManager.normalizar_usuario_crm(u, ocultar_pin=True)
        for u in usrs_raw
    ]
    usrs_activos = [u for u in usrs_norm if u.get("activo", True)]
    candidatos = usrs_activos or usrs_norm

    usuario_obj = (
        next((u for u in candidatos if u.get("rol") == "Dueño"), None)
        or next((u for u in candidatos if u.get("rol") == "Administrador"), None)
        or (candidatos[0] if candidatos else None)
    )
    if not usuario_obj:
        usuario_obj = {
            "id": org["id"],
            "organizacion_id": org["id"],
            "sucursal_id": sucursal["id"],
            "nombre": f"Dueño ({org.get('nombre')})",
            "rol": "Dueño",
            "activo": True,
        }

    plan_nombre = org.get("plan_nombre") or org.get("plan") or "Pro"
    token_expires_at = None
    estado_org = str(org.get("estado_suscripcion") or org.get("estado") or "Activa").strip()
    cuenta_bloqueada = estado_org.lower() != "activa"
    motivo_bloqueo = "Falta de pago" if cuenta_bloqueada else None

    try:
        jwt_token, expira_en = SecurityManager.generar_jwt_sesion(
            org_id=str(org["id"]),
            sucursal_id=str(sucursal["id"]),
            usuario_id=str(usuario_obj.get("id") or org["id"]),
            usuario_nombre=str(usuario_obj.get("nombre") or f"Dueño ({org.get('nombre')})"),
            rol=str(usuario_obj.get("rol") or "Dueño"),
            plan_nombre=str(plan_nombre),
            is_impersonating=False,
            expires_minutes=60,
        )
        token_expires_at = expira_en.isoformat()
    except Exception:
        jwt_token = ""

    perfiles = PerfilesPermisosService.obtener_perfiles(db, org["id"])
    org_clean = {k: v for k, v in org.items() if k != "password_hash"}
    subdominio_slug = re.sub(r"[^a-z0-9]", "", (org.get("nombre") or "").lower()) or "portal"

    SecurityManager.registrar_auditoria(
        db=db,
        org_id=org["id"],
        suc_id=sucursal["id"],
        usuario="SuperAdmin SaaS",
        rol="SuperAdmin",
        accion="SUPERADMIN_IMPERSONATE_TENANT",
        detalle=f"Super Admin ingresó en modo Impersonate a '{org.get('nombre')}' ({sucursal.get('nombre')}) como {usuario_obj.get('nombre')} ({usuario_obj.get('rol')})",
    )

    return {
        "autenticado": True,
        "ok": True,
        "superadmin_impersonating": True,
        "token": jwt_token,
        "token_expires_at": token_expires_at,
        "estado": estado_org,
        "cuenta_bloqueada": cuenta_bloqueada,
        "motivo_bloqueo": motivo_bloqueo,
        "organizacion": {
            **org_clean,
            "estado": estado_org,
            "cuenta_bloqueada": cuenta_bloqueada,
            "motivo_bloqueo": motivo_bloqueo,
            "plan_nombre": plan_nombre,
            "subdominio": subdominio_slug,
            "sucursales": sucs,
        },
        "organizacion_id": org["id"],
        "organizacion_nombre": org.get("nombre") or "Organización",
        "plan": plan_nombre,
        "sucursal": sucursal,
        "sucursal_id": sucursal["id"],
        "sucursal_nombre": sucursal.get("nombre") or "Sucursal Matriz",
        "sucursales": sucs,
        "usuario": usuario_obj,
        "perfiles": perfiles,
        "catalogo_permisos": CATALOGO_PERMISOS,
        "mensaje": f"Impersonate activo en '{org.get('nombre')}' ({sucursal.get('nombre')}).",
    }


@router.post("/seed-freemium-demo")
def sembrar_freemiums_demo(
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Crea de forma idempotente las estéticas de prueba con Plan Freemium
    (2 activas y 1 suspendida). Deshabilitado automáticamente en producción.
    """
    if SecurityManager.is_production() and os.getenv("ALLOW_DEMO_SEED", "").strip().lower() != "true":
        raise HTTPException(
            status_code=403,
            detail="El sembrado de cuentas demo está deshabilitado en producción.",
        )

    from backend.scripts.seed_demo_tenants import seed_demo_tenants

    try:
        resumen = seed_demo_tenants(db, reset=False, planes_filtro=["Freemium"])
    except Exception as exc:
        err_msg = str(exc)
        if "check" in err_msg.lower() or "constraint" in err_msg.lower():
            raise HTTPException(
                status_code=400,
                detail=(
                    "Tu tabla `organizaciones` en Supabase tiene una restricción CHECK que aún no permite "
                    "el valor 'Freemium'. Ejecuta `backend/scripts/seed_freemium_demo.sql` en el SQL Editor "
                    f"de Supabase para actualizar la restricción y crear las cuentas demo. Detalle: {err_msg}"
                ),
            )
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron crear las estéticas Freemium demo: {err_msg}",
        )

    creadas = resumen.get("creadas", [])
    omitidas = resumen.get("omitidas", [])
    if creadas:
        nombres = ", ".join(c.get("nombre", "") for c in creadas)
        mensaje = f"Se crearon {len(creadas)} estéticas Freemium de prueba: {nombres}."
    else:
        mensaje = "Las estéticas Freemium de prueba ya existen en tu base de datos."

    return {
        "ok": True,
        "creadas": creadas,
        "omitidas": omitidas,
        "totales": resumen.get("totales", {}),
        "mensaje": mensaje,
    }


@router.get("/catalogo-planes")
def superadmin_obtener_catalogo_planes(
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """Devuelve el catálogo completo de planes y add-ons (activos e inactivos) para edición en Super Admin."""
    return PlanesService.obtener_catalogo(db, incluir_inactivos=True)


@router.patch("/catalogo-planes/{codigo}")
def superadmin_actualizar_plan_catalogo(
    codigo: str,
    payload: PlanCatalogoUpdate,
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """Actualiza precio, cuotas o estatus provisional de un plan en `planes_catalogo` sin tocar código."""
    plan_actualizado = PlanesService.actualizar_plan_catalogo(
        db, codigo, payload.model_dump(exclude_none=True)
    )
    return {
        "ok": True,
        "plan": plan_actualizado,
        "mensaje": f"Plan '{plan_actualizado['nombre']}' actualizado en el catálogo.",
    }


@router.patch("/catalogo-addons/{codigo}")
def superadmin_actualizar_addon_catalogo(
    codigo: str,
    payload: AddonCatalogoUpdate,
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """Actualiza precio, cuota incluida o estatus provisional de un add-on en `addons_catalogo`."""
    addon_actualizado = PlanesService.actualizar_addon_catalogo(
        db, codigo, payload.model_dump(exclude_none=True)
    )
    return {
        "ok": True,
        "addon": addon_actualizado,
        "mensaje": f"Add-on '{addon_actualizado['nombre']}' actualizado en el catálogo.",
    }


@router.get("/organizaciones/{org_id}/addons")
def superadmin_listar_addons_organizacion(
    org_id: str,
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """Consulta la suscripción vigente y add-ons contratados de una organización específica."""
    return PlanesService.obtener_suscripcion_organizacion(db, org_id)


@router.post("/organizaciones/{org_id}/addons")
def superadmin_asignar_addon_organizacion(
    org_id: str,
    payload: AddonOrganizacionAssign,
    _sa: Dict[str, Any] = Depends(require_superadmin),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """Asigna o actualiza un paquete add-on (WhatsApp, CFDI 4.0, Sucursal extra) a una organización."""
    registro = PlanesService.asignar_addon_organizacion(
        db,
        organizacion_id=org_id,
        addon_codigo=payload.addon_codigo,
        cantidad_contratada=payload.cantidad_contratada,
        estado=payload.estado,
        precio_pactado=payload.precio_pactado,
        notas=payload.notas or "",
    )
    return {
        "ok": True,
        "addon_organizacion": registro,
        "mensaje": f"Add-on '{payload.addon_codigo}' actualizado para la organización.",
    }



