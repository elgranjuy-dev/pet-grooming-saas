import hashlib
import hmac
import re
from typing import Any, Dict, List, Optional
import jwt
from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query
from pydantic import BaseModel
from supabase import Client
from backend.core.database import get_db
from backend.core.rbac import SessionContext, _validar_admin_impersonate, get_current_session
from backend.core.security import SecurityManager
from backend.repositories.base import BranchRepository
from backend.schemas.operativo import PinLoginRequest
from backend.services.perfiles_permisos import CATALOGO_PERMISOS, PerfilesPermisosService

router = APIRouter(prefix="/api", tags=["Autenticación y Contexto"])


class SaasLoginRequest(BaseModel):
    email: str
    password: str


# Hashes aceptados equivalentes para compatibilidad con el script SQL manual
_LEGACY_SQL_HASHES = {
    "ac9689e2272427085e35b9d3e3e8be88cb3d895416747bc1447e5daf139b2e72",
    hashlib.sha256(b"admin1234").hexdigest(),
    hashlib.sha256(b"admin123").hexdigest(),
}


def _slugify(texto: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (texto or "").lower())


def _resolver_org_por_subdominio(
    organizaciones: List[Dict[str, Any]],
    subdominio: Optional[str] = None,
    host: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Identifica el tenant (organización) a partir del subdominio o parámetro tenant.
    Ej. 'thebluedog.furgo.mx' -> 'thebluedog' -> 'The Blue Dog'
    """
    candidato = (subdominio or "").strip().lower()
    if not candidato and host:
        host_clean = host.split(":")[0].strip().lower()
        if not re.match(r"^\d+(\.\d+){3}$", host_clean):
            partes = host_clean.split(".")
            reservados = ("www", "localhost", "127", "app", "api", "admin")
            if host_clean.endswith(".localhost") and len(partes) >= 2 and partes[0] not in reservados:
                candidato = partes[0]
            elif len(partes) >= 3 and partes[0] not in reservados:
                candidato = partes[0]

    slug_buscado = _slugify(candidato)
    if slug_buscado:
        for org in organizaciones:
            nombre_slug = _slugify(org.get("nombre", ""))
            email_prop = (org.get("email_propietario") or "").lower()
            dominio_email = _slugify(email_prop.split("@")[1].split(".")[0]) if "@" in email_prop else ""
            if (
                slug_buscado == nombre_slug
                or slug_buscado == dominio_email
                or slug_buscado in nombre_slug
                or str(org.get("id", "")).lower() == candidato
            ):
                return org

    return organizaciones[0] if organizaciones else None


@router.get("/contexto-inicial")
def obtener_contexto_inicial(
    tenant: Optional[str] = Query(default=None),
    subdominio: Optional[str] = Query(default=None),
    host: Optional[str] = Header(default=None),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Devuelve la organización detectada por subdominio y sus sucursales activas.
    """
    orgs_res = (
        db.table("organizaciones")
        .select(
            "id, nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, created_at"
        )
        .eq("estado", "Activa")
        .order("nombre")
        .execute()
    )
    organizaciones = orgs_res.data or []

    sucs_res = (
        db.table("sucursales")
        .select("*")
        .eq("activa", True)
        .order("nombre")
        .execute()
    )
    sucursales = sucs_res.data or []

    sucs_por_org: Dict[str, list] = {}
    for suc in sucursales:
        oid = suc.get("organizacion_id")
        if oid:
            sucs_por_org.setdefault(oid, []).append(suc)

    organizaciones_con_sucursales = [
        {
            **org,
            "subdominio": _slugify(org.get("nombre", "")),
            "sucursales": sucs_por_org.get(org["id"], []),
        }
        for org in organizaciones
    ]

    tenant_detectado = _resolver_org_por_subdominio(
        organizaciones_con_sucursales, tenant or subdominio, host
    )

    return {
        "tenant_detectado": tenant_detectado,
        "organizaciones": organizaciones_con_sucursales,
        "sucursales": sucursales,
    }


@router.get("/sucursales/{sucursal_id}/usuarios")
def listar_usuarios_sucursal(
    sucursal_id: str,
    organizacion_id: Optional[str] = Query(default=None),
    authorization: Optional[str] = Header(default=None),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """Lista los usuarios activos asignados a una sucursal específica (requiere JWT válido del mismo tenant)."""
    if not authorization or not authorization.strip():
        raise HTTPException(
            status_code=401,
            detail="Se requiere autorización JWT para consultar los colaboradores de la sucursal.",
        )
    try:
        token_payload = SecurityManager.verificar_jwt_organizacion(authorization)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirado. Inicia sesión nuevamente.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido.")

    org_id_token = str(
        token_payload.get("org_id") or token_payload.get("organizacion_id") or ""
    ).strip()
    if not org_id_token:
        raise HTTPException(status_code=401, detail="Token sin organización válida.")
    if organizacion_id and organizacion_id.strip() != org_id_token:
        raise HTTPException(
            status_code=403,
            detail="Acceso denegado: no puedes consultar usuarios de otra organización.",
        )

    query = (
        db.table("usuarios_crm")
        .select("*")
        .eq("sucursal_id", sucursal_id)
        .eq("organizacion_id", org_id_token)
        .eq("activo", True)
    )

    res = query.order("nombre").execute()
    usuarios = [
        SecurityManager.normalizar_usuario_crm(u, ocultar_pin=True)
        for u in (res.data or [])
    ]
    return {"usuarios": usuarios, "total": len(usuarios)}


def _construir_sesion_completa(
    db: Client,
    org: Dict[str, Any],
    usuario: Dict[str, Any],
    sucursal_preferida_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Resuelve estado de suscripción (Activa vs Suspendida por falta de pago), sucursal activa,
    registra entrada en asistencias (si la cuenta está activa) y bitácora, y devuelve el payload de sesión con JWT firmado.
    """
    usuario = SecurityManager.normalizar_usuario_crm(usuario, ocultar_pin=False)
    estado_org = str(org.get("estado_suscripcion") or org.get("estado") or "Activa").strip()
    cuenta_bloqueada = estado_org.lower() != "activa"
    motivo_bloqueo = "Falta de pago" if cuenta_bloqueada else None

    sucs = (
        db.table("sucursales")
        .select("*")
        .eq("organizacion_id", org["id"])
        .eq("activa", True)
        .order("created_at")
        .execute()
        .data
        or []
    )
    if not sucs:
        sucs = (
            db.table("sucursales")
            .select("*")
            .eq("organizacion_id", org["id"])
            .order("created_at")
            .execute()
            .data
            or []
        )
    if not sucs:
        raise HTTPException(
            status_code=404,
            detail="Esta organización no tiene sucursales activas configuradas.",
        )

    suc_id_obj = sucursal_preferida_id or usuario.get("sucursal_id")
    sucursal = next((s for s in sucs if s["id"] == suc_id_obj), sucs[0])

    asistencias_repo = BranchRepository(db, "asistencias", org["id"], sucursal["id"])
    asistencia = {}
    if not cuenta_bloqueada and usuario.get("id") and usuario.get("id") != org["id"]:
        try:
            asistencia = asistencias_repo.insert(
                {
                    "usuario_id": usuario["id"],
                    "usuario_nombre": usuario["nombre"],
                    "rol": usuario["rol"],
                }
            )
        except Exception:
            asistencia = {}

    SecurityManager.registrar_auditoria(
        db=db,
        org_id=org["id"],
        suc_id=sucursal["id"],
        usuario=usuario["nombre"],
        rol=usuario["rol"],
        accion="LOGIN_CUENTA_BLOQUEADA_PAGO" if cuenta_bloqueada else "LOGIN_EXITOSO",
        detalle=(
            f"Acceso redirigido a pantalla de bloqueo por falta de pago ({usuario['rol']})"
            if cuenta_bloqueada
            else f"Inicio de sesión ({usuario['rol']}) en {sucursal.get('nombre')}"
        ),
    )

    usuario_seguro = {k: v for k, v in usuario.items() if k != "pin"}
    org_clean = {k: v for k, v in org.items() if k != "password_hash"}
    perfiles = PerfilesPermisosService.obtener_perfiles(db, org["id"])
    plan_nombre = org.get("plan_nombre") or org.get("plan") or "Pro"
    jwt_token, expira_en = SecurityManager.generar_jwt_sesion(
        org_id=str(org["id"]),
        sucursal_id=str(sucursal["id"]),
        usuario_id=str(usuario.get("id") or org["id"]),
        usuario_nombre=str(usuario.get("nombre") or "Usuario"),
        rol=str(usuario.get("rol") or "Estilista"),
        plan_nombre=str(plan_nombre),
        is_impersonating=False,
    )

    return {
        "autenticado": True,
        "ok": True,
        "token": jwt_token,
        "token_expires_at": expira_en.isoformat(),
        "estado": estado_org,
        "cuenta_bloqueada": cuenta_bloqueada,
        "motivo_bloqueo": motivo_bloqueo,
        "organizacion": {
            **org_clean,
            "estado": estado_org,
            "cuenta_bloqueada": cuenta_bloqueada,
            "motivo_bloqueo": motivo_bloqueo,
            "plan_nombre": plan_nombre,
            "subdominio": _slugify(org.get("nombre", "")),
            "sucursales": sucs,
        },
        "organizacion_id": org["id"],
        "organizacion_nombre": org["nombre"],
        "plan": plan_nombre,
        "sucursal": sucursal,
        "sucursal_id": sucursal["id"],
        "sucursal_nombre": sucursal["nombre"],
        "sucursales": sucs,
        "usuario": usuario_seguro,
        "asistencia": asistencia,
        "perfiles": perfiles,
        "catalogo_permisos": CATALOGO_PERMISOS,
        "mensaje": (
            f"Cuenta bloqueada por falta de pago ({org.get('nombre')})."
            if cuenta_bloqueada
            else f"Bienvenido(a), {usuario['nombre']} ({usuario['rol']})"
        ),
    }


@router.post("/saas/login")
def login_saas_corporativo(
    payload: SaasLoginRequest,
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Autenticación corporativa SaaS (furgo.mx):
    - Busca la organización por `email_propietario == email.strip().lower()`.
    - Valida `password_hash` con `SecurityManager.hash_password(password)` (HTTP 401 si falla).
    - Valida que `estado_suscripcion` (o `estado`) no sea `'suspendida'` (HTTP 403 si está suspendida).
    - Consulta las sucursales activas (`activa == True`) y devuelve el JWT HS256 junto con la organización y sucursales.
    """
    email_normalizado = (payload.email or "").strip().lower()
    if not email_normalizado or not payload.password:
        raise HTTPException(
            status_code=401,
            detail="Credenciales corporativas inválidas.",
        )

    org_res = (
        db.table("organizaciones")
        .select("*")
        .eq("email_propietario", email_normalizado)
        .limit(1)
        .execute()
    )
    if not org_res.data:
        raise HTTPException(
            status_code=401,
            detail="Credenciales corporativas inválidas.",
        )

    org = org_res.data[0]
    password_hash_esperado = SecurityManager.hash_password(payload.password)
    password_hash_almacenado = str(org.get("password_hash") or "").strip()

    if not password_hash_almacenado or not hmac.compare_digest(
        password_hash_almacenado, password_hash_esperado
    ):
        raise HTTPException(
            status_code=401,
            detail="Credenciales corporativas inválidas.",
        )

    estado_org = str(
        org.get("estado_suscripcion") or org.get("estado") or "Activa"
    ).strip()
    cuenta_bloqueada = estado_org.lower() != "activa"
    motivo_bloqueo = "Falta de pago" if cuenta_bloqueada else None

    sucs_res = (
        db.table("sucursales")
        .select("*")
        .eq("organizacion_id", org["id"])
        .eq("activa", True)
        .order("nombre")
        .execute()
    )
    sucursales = sucs_res.data or []

    plan_nombre = org.get("plan_nombre") or org.get("plan") or "Pro"
    jwt_token = SecurityManager.generar_jwt_organizacion(
        str(org["id"]), str(plan_nombre)
    )

    return {
        "token": jwt_token,
        "estado": estado_org,
        "cuenta_bloqueada": cuenta_bloqueada,
        "motivo_bloqueo": motivo_bloqueo,
        "organizacion": {
            "id": org["id"],
            "nombre": org["nombre"],
            "plan_nombre": plan_nombre,
            "estado": estado_org,
            "cuenta_bloqueada": cuenta_bloqueada,
            "motivo_bloqueo": motivo_bloqueo,
        },
        "sucursales": sucursales,
    }


@router.post("/auth/login-pin")
def login_con_pin(
    payload: PinLoginRequest,
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Compatibilidad con login por PIN / usuario_id.
    """
    org_res = (
        db.table("organizaciones")
        .select("*")
        .eq("id", payload.organizacion_id)
        .limit(1)
        .execute()
    )
    if not org_res.data:
        raise HTTPException(status_code=404, detail="Organización no encontrada.")
    org = org_res.data[0]

    usuarios_repo = BranchRepository(
        db, "usuarios_crm", payload.organizacion_id, payload.sucursal_id
    )
    usuario = None
    try:
        usuario = usuarios_repo.get_by_id(payload.usuario_id)
    except Exception:
        usuario = None

    if not usuario:
        todos = (
            db.table("usuarios_crm")
            .select("*")
            .eq("organizacion_id", payload.organizacion_id)
            .eq("activo", True)
            .execute()
            .data
            or []
        )
        for u in todos:
            if (
                str(u.get("id")) == str(payload.usuario_id)
                or str(u.get("nombre", "")).lower() == str(payload.usuario_id).lower()
            ):
                usuario = u
                break

    if not usuario or not usuario.get("activo", True):
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado o inactivo.",
        )

    usuario = SecurityManager.normalizar_usuario_crm(usuario, ocultar_pin=False)
    if str(usuario.get("pin", "")).strip() != str(payload.pin).strip():
        SecurityManager.registrar_auditoria(
            db=db,
            org_id=payload.organizacion_id,
            suc_id=payload.sucursal_id,
            usuario=usuario.get("nombre", "Desconocido"),
            rol=usuario.get("rol", "Operativo"),
            accion="LOGIN_FALLIDO",
            detalle="Intento de acceso con contraseña/PIN incorrecto",
        )
        raise HTTPException(status_code=401, detail="Contraseña o PIN incorrecto.")

    return _construir_sesion_completa(db, org, usuario, payload.sucursal_id)


@router.post("/auth/login-tenant")
@router.post("/auth/organizacion")
@router.post("/auth/login-organizacion")
@router.post("/auth/conectar-organizacion")
@router.post("/auth/empresa")
@router.post("/auth/login-empresa")
@router.post("/auth/saas")
@router.post("/auth/login-saas")
@router.post("/auth/corporativo")
@router.post("/auth/login")
@router.post("/login")
def login_unificado_tenant(
    payload: Dict[str, Any] = Body(...),
    host: Optional[str] = Header(default=None),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Login Unificado por Subdominio (Usuario + Contraseña):
    - Identifica el tenant por subdominio (o busca el usuario en las organizaciones).
    - Autentica colaboradores de `usuarios_crm` (Dueño, Administrador, Cajero, Recepcionista, Estilista)
      o bien el correo corporativo `email_propietario` de `organizaciones`.
    - En función del usuario autenticado devuelve su rol para activar la vista correspondiente.
    """
    if payload.get("usuario_id") and payload.get("pin") and payload.get("sucursal_id"):
        req = PinLoginRequest(
            organizacion_id=payload["organizacion_id"],
            sucursal_id=payload["sucursal_id"],
            usuario_id=payload["usuario_id"],
            pin=str(payload["pin"]),
        )
        return login_con_pin(req, db)

    identificador = (
        payload.get("usuario")
        or payload.get("username")
        or payload.get("nombre")
        or payload.get("email")
        or payload.get("email_propietario")
        or payload.get("correo")
        or ""
    ).strip()
    secreto = str(
        payload.get("password")
        or payload.get("contrasena")
        or payload.get("pin")
        or payload.get("password_hash")
        or ""
    ).strip()

    if not identificador or not secreto:
        raise HTTPException(
            status_code=400, detail="Ingresa tu usuario y contraseña."
        )

    subdominio = payload.get("subdominio") or payload.get("tenant")
    org_id_filtro = payload.get("organizacion_id")

    todas_orgs = db.table("organizaciones").select("*").execute().data or []
    orgs_por_id = {o["id"]: o for o in todas_orgs}

    # Determinar si hay un subdominio explícito
    org_subdominio = None
    if org_id_filtro and org_id_filtro in orgs_por_id:
        org_subdominio = orgs_por_id[org_id_filtro]
    elif subdominio:
        org_subdominio = _resolver_org_por_subdominio(todas_orgs, subdominio, None)
    elif host:
        host_clean = host.split(":")[0].strip().lower()
        partes = host_clean.split(".")
        if len(partes) >= 2 and partes[0] not in ("www", "localhost", "127", "app", "api"):
            org_subdominio = _resolver_org_por_subdominio(todas_orgs, partes[0], host)

    secreto_sha256 = hashlib.sha256(secreto.encode("utf-8")).hexdigest()

    # 1. Intentar autenticar como colaborador en `usuarios_crm` (Nombre/Usuario + Contraseña/PIN)
    query_usr = db.table("usuarios_crm").select("*")
    if org_subdominio:
        query_usr = query_usr.eq("organizacion_id", org_subdominio["id"])

    usuarios_todos = [
        SecurityManager.normalizar_usuario_crm(u, ocultar_pin=False)
        for u in (query_usr.execute().data or [])
    ]
    ident_lower = identificador.lower()

    # Primero buscar coincidencia exacta de nombre/usuario, luego coincidencia parcial
    candidatos_usr = [
        u for u in usuarios_todos if str(u.get("nombre", "")).strip().lower() == ident_lower
    ]
    if not candidatos_usr:
        candidatos_usr = [
            u
            for u in usuarios_todos
            if ident_lower in str(u.get("nombre", "")).strip().lower()
        ]

    if candidatos_usr:
        for u in candidatos_usr:
            pin_guardado = str(u.get("pin") or "").strip()
            if pin_guardado in (secreto, secreto_sha256):
                if not u.get("activo", True):
                    raise HTTPException(
                        status_code=403,
                        detail=f"El usuario '{u.get('nombre')}' está desactivado. Contacta al administrador.",
                    )
                org_u = orgs_por_id.get(u["organizacion_id"])
                if not org_u:
                    raise HTTPException(status_code=404, detail="Organización no encontrada.")
                return _construir_sesion_completa(
                    db, org_u, u, payload.get("sucursal_id") or u.get("sucursal_id")
                )

        # Si el usuario existe pero la contraseña no coincidió:
        u_fallido = candidatos_usr[0]
        org_fallida = orgs_por_id.get(u_fallido["organizacion_id"])
        if org_fallida:
            SecurityManager.registrar_auditoria(
                db=db,
                org_id=org_fallida["id"],
                suc_id=u_fallido.get("sucursal_id"),
                usuario=u_fallido.get("nombre", identificador),
                rol=u_fallido.get("rol", "Operativo"),
                accion="LOGIN_FALLIDO",
                detalle="Contraseña incorrecta en inicio de sesión",
            )
        raise HTTPException(
            status_code=401,
            detail="Contraseña incorrecta para este usuario.",
        )

    # 2. Intentar autenticar por correo corporativo del Dueño (`organizaciones.email_propietario`)
    orgs_candidatas = [org_subdominio] if org_subdominio else todas_orgs
    for org in orgs_candidatas:
        if not org:
            continue
        email_prop = str(org.get("email_propietario") or "").strip().lower()
        nombre_org = str(org.get("nombre") or "").strip().lower()
        if ident_lower and ident_lower in (email_prop, nombre_org):
            stored_hash = str(org.get("password_hash") or "").strip()
            es_valido = (
                stored_hash in (secreto, secreto_sha256)
                or (
                    stored_hash in _LEGACY_SQL_HASHES
                    and secreto_sha256 in _LEGACY_SQL_HASHES
                )
            )
            if not es_valido:
                raise HTTPException(
                    status_code=401, detail="Contraseña incorrecta."
                )

            # Buscar el perfil de Dueño en usuarios_crm de esta organización
            usrs_org = (
                db.table("usuarios_crm")
                .select("*")
                .eq("organizacion_id", org["id"])
                .eq("activo", True)
                .order("created_at")
                .execute()
                .data
                or []
            )
            usuario_dueno = next(
                (u for u in usrs_org if u.get("rol") in ("Dueño", "Administrador")),
                usrs_org[0] if usrs_org else None,
            )
            if not usuario_dueno:
                usuario_dueno = {
                    "id": org["id"],
                    "organizacion_id": org["id"],
                    "sucursal_id": None,
                    "nombre": f"Dueño ({org.get('nombre')})",
                    "rol": "Dueño",
                    "activo": True,
                }
            return _construir_sesion_completa(
                db, org, usuario_dueno, payload.get("sucursal_id")
            )

    raise HTTPException(
        status_code=404,
        detail="Usuario no encontrado. Verifica tu nombre de usuario o correo.",
    )


@router.post("/auth/impersonate")
def registrar_impersonate(
    payload: Dict[str, Any] = Body(...),
    ctx: SessionContext = Depends(get_current_session),
    db: Client = Depends(get_db),
) -> Dict[str, Any]:
    """
    Permite a un Administrador o Dueño autenticado iniciar o finalizar la simulación (Impersonate)
    de otro colaborador o rol del mismo tenant, emitiendo un token JWT temporal firmado (30 min)
    y registrando el evento con identidad verificada en `bitacora_auditoria`.
    """
    accion = str(payload.get("accion") or "iniciar").strip().lower()
    org_id = ctx.organizacion_id
    suc_id = ctx.sucursal_id

    # Determinar identidad real del administrador (nunca del body del cliente)
    if ctx.is_impersonating and ctx.impersonated_by:
        admin_real = {
            "usuario_id": str(ctx.impersonated_by.get("usuario_id") or ""),
            "usuario_nombre": str(ctx.impersonated_by.get("usuario_nombre") or "Administrador"),
            "rol": str(ctx.impersonated_by.get("rol") or "Administrador"),
        }
        puede_impersonate = _validar_admin_impersonate(db, org_id, admin_real)
    else:
        admin_real = {
            "usuario_id": ctx.usuario_id,
            "usuario_nombre": ctx.usuario_nombre,
            "rol": ctx.rol,
        }
        puede_impersonate = (
            ctx.es_supervisor_real()
            or ctx.has_activity("cfg_perfiles_permisos", "edicion_total")
        )

    if not puede_impersonate:
        ctx.registrar_auditoria(
            db=db,
            accion="ACCESO_DENEGADO",
            detalle=f"Intento no autorizado de usar Impersonate por '{ctx.usuario_nombre}' ({ctx.rol})",
        )
        raise HTTPException(
            status_code=403,
            detail="Solo un Dueño, Administrador o perfil con edición total de permisos puede utilizar Impersonate.",
        )

    if accion == "salir":
        if not ctx.is_impersonating or not ctx.impersonated_by:
            raise HTTPException(
                status_code=400,
                detail="No hay una sesión de Impersonate activa para finalizar.",
            )

        # Re-emitir token normal de sesión para el administrador original verificado
        restored_token, expira_en = SecurityManager.generar_jwt_sesion(
            org_id=org_id,
            sucursal_id=suc_id,
            usuario_id=admin_real["usuario_id"],
            usuario_nombre=admin_real["usuario_nombre"],
            rol=admin_real["rol"],
            plan_nombre=ctx.plan_nombre,
            is_impersonating=False,
        )

        SecurityManager.registrar_auditoria(
            db=db,
            org_id=org_id,
            suc_id=suc_id,
            usuario=admin_real["usuario_nombre"],
            rol=admin_real["rol"],
            accion="IMPERSONATE_FIN",
            detalle=f"Finalizó simulación (Impersonate) de '{ctx.usuario_nombre}' ({ctx.rol}) y regresó a perfil {admin_real['rol']}",
        )

        return {
            "ok": True,
            "accion": "salir",
            "token": restored_token,
            "token_expires_at": expira_en.isoformat(),
            "usuario": {
                "id": admin_real["usuario_id"],
                "nombre": admin_real["usuario_nombre"],
                "rol": admin_real["rol"],
            },
            "is_impersonating": False,
        }

    # --- INICIAR IMPERSONATE (emitir token temporal de 30 minutos) ---
    target_usuario_id = str(payload.get("target_usuario_id") or "").strip()
    es_rol_virtual = bool(payload.get("es_rol_virtual"))
    target_nombre = str(payload.get("target_nombre") or "").strip()
    target_rol = str(payload.get("target_rol") or "").strip()
    target_suc_id = suc_id

    if target_usuario_id and not es_rol_virtual:
        usr_res = (
            db.table("usuarios_crm")
            .select("*")
            .eq("id", target_usuario_id)
            .eq("organizacion_id", org_id)
            .limit(1)
            .execute()
        )
        if not usr_res.data:
            raise HTTPException(
                status_code=404,
                detail="El colaborador seleccionado no existe en tu organización.",
            )
        target_norm = SecurityManager.normalizar_usuario_crm(usr_res.data[0], ocultar_pin=True)
        if not target_norm.get("activo", True):
            raise HTTPException(
                status_code=400,
                detail="No es posible simular un colaborador inactivo.",
            )
        target_nombre = str(target_norm.get("nombre") or "Colaborador")
        target_rol = str(target_norm.get("rol") or "Estilista")
        if target_norm.get("sucursal_id"):
            target_suc_id = str(target_norm["sucursal_id"])
    else:
        if not target_rol:
            raise HTTPException(
                status_code=400,
                detail="Debes especificar el perfil o colaborador a simular.",
            )
        perfiles_org = PerfilesPermisosService.obtener_perfiles(db, org_id)
        perfil_encontrado = next(
            (p for p in perfiles_org if p["nombre"].lower() == target_rol.lower()),
            None,
        )
        if not perfil_encontrado:
            raise HTTPException(
                status_code=404,
                detail=f"El perfil '{target_rol}' no existe en la matriz de tu organización.",
            )
        target_rol = perfil_encontrado["nombre"]
        target_usuario_id = admin_real["usuario_id"]
        target_nombre = target_nombre or f"Perfil {target_rol}"

    # Evitar escalación: un Administrador que no es Dueño no puede impersonar al rol Dueño
    if target_rol.strip().lower() == "dueño" and admin_real["rol"].strip().lower() != "dueño":
        raise HTTPException(
            status_code=403,
            detail="Solo el Dueño puede simular una sesión con perfil Dueño.",
        )

    minutos_ttl = SecurityManager.JWT_IMPERSONATE_EXPIRATION_MINUTES
    temp_token, expira_en = SecurityManager.generar_jwt_sesion(
        org_id=org_id,
        sucursal_id=target_suc_id,
        usuario_id=target_usuario_id,
        usuario_nombre=target_nombre,
        rol=target_rol,
        plan_nombre=ctx.plan_nombre,
        is_impersonating=True,
        impersonated_by=admin_real,
        expires_minutes=minutos_ttl,
    )

    SecurityManager.registrar_auditoria(
        db=db,
        org_id=org_id,
        suc_id=target_suc_id,
        usuario=admin_real["usuario_nombre"],
        rol=admin_real["rol"],
        accion="IMPERSONATE_INICIO",
        detalle=f"Inició modo Impersonate con token temporal ({minutos_ttl} min) viendo como '{target_nombre}' ({target_rol})",
    )

    return {
        "ok": True,
        "accion": "iniciar",
        "token": temp_token,
        "expires_in_minutes": minutos_ttl,
        "token_expires_at": expira_en.isoformat(),
        "target_usuario_id": target_usuario_id,
        "target_nombre": target_nombre,
        "target_rol": target_rol,
        "sucursal_id": target_suc_id,
        "is_impersonating": True,
        "original_admin": admin_real,
    }


