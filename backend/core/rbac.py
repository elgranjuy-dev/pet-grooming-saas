from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import jwt
from fastapi import Depends, Header, HTTPException, Query
from supabase import Client

from backend.core.database import get_db
from backend.core.security import SecurityManager
from backend.services.perfiles_permisos import PerfilesPermisosService

NIVEL_ORDEN: Dict[str, int] = {
    "sin_acceso": 0,
    "lectura": 1,
    "operacion": 2,
    "edicion_total": 3,
}

NIVEL_ETIQUETA: Dict[str, str] = {
    "sin_acceso": "Sin Acceso",
    "lectura": "Lectura",
    "operacion": "Operación",
    "edicion_total": "Edición Total",
}


@dataclass
class SessionContext:
    """Contexto de sesión autenticado y verificado criptográficamente desde el JWT."""

    organizacion_id: str
    sucursal_id: str
    usuario_id: str
    usuario_nombre: str
    rol: str
    plan_nombre: str = "Pro"
    is_impersonating: bool = False
    impersonated_by: Optional[Dict[str, str]] = None
    niveles: Dict[str, str] = field(default_factory=dict)
    permisos: Dict[str, bool] = field(default_factory=dict)
    token_exp: Optional[int] = None

    def es_dueno_efectivo(self) -> bool:
        return self.rol.strip().lower() == "dueño"

    def es_dueno_real(self) -> bool:
        return self.es_dueno_efectivo() and not self.is_impersonating

    def es_supervisor_efectivo(self) -> bool:
        return self.rol.strip().lower() in SecurityManager.ROLES_SUPERVISOR

    def es_supervisor_real(self) -> bool:
        return self.es_supervisor_efectivo() and not self.is_impersonating

    def nivel_de(self, activity_key: str) -> str:
        if self.es_dueno_efectivo():
            return "edicion_total"
        return str(self.niveles.get(activity_key, "sin_acceso") or "sin_acceso")

    def has_activity(self, activity_key: str, min_level: str = "lectura") -> bool:
        if self.es_dueno_efectivo():
            return True
        actual = self.nivel_de(activity_key)
        return NIVEL_ORDEN.get(actual, 0) >= NIVEL_ORDEN.get(min_level, 1)

    def format_audit_detail(self, detalle: str) -> str:
        texto = (detalle or "").strip()
        if self.is_impersonating and self.impersonated_by:
            admin_nom = self.impersonated_by.get("usuario_nombre", "Administrador")
            admin_rol = self.impersonated_by.get("rol", "Administrador")
            tag = f"[Impersonate por {admin_nom} ({admin_rol})]"
            return f"{texto} {tag}".strip()
        return texto

    def registrar_auditoria(
        self,
        db: Any,
        accion: str,
        detalle: str = "",
        sucursal_id: Optional[str] = None,
    ) -> None:
        SecurityManager.registrar_auditoria(
            db=db,
            org_id=self.organizacion_id,
            suc_id=sucursal_id if sucursal_id is not None else self.sucursal_id,
            usuario=self.usuario_nombre,
            rol=self.rol,
            accion=accion,
            detalle=self.format_audit_detail(detalle),
        )


def _resolver_perfil_matriz(
    db: Client,
    org_id: str,
    rol: str,
) -> Tuple[Dict[str, str], Dict[str, bool]]:
    """Obtiene los niveles y permisos configurados en la matriz del tenant para un rol (fail-closed)."""
    perfiles = PerfilesPermisosService.obtener_perfiles(db, org_id)
    rol_low = (rol or "").strip().lower()
    perfil = next(
        (p for p in perfiles if str(p.get("nombre") or "").strip().lower() == rol_low),
        None,
    )
    if not perfil:
        # Fail-closed: si el rol no existe en la matriz, no tiene permisos.
        return {}, {}
    return dict(perfil.get("niveles") or {}), dict(perfil.get("permisos") or {})


def _validar_admin_impersonate(
    db: Client,
    org_id: str,
    admin_info: Dict[str, Any],
) -> bool:
    """Verifica en servidor que el administrador original de un token Impersonate siga activo y autorizado."""
    admin_id = str(admin_info.get("usuario_id") or "").strip()
    admin_rol = str(admin_info.get("rol") or "").strip()
    if not admin_id:
        return False

    # Caso especial: Dueño logueado por correo corporativo sin registro separado en usuarios_crm
    if admin_id == org_id:
        return admin_rol.lower() == "dueño"

    res = (
        db.table("usuarios_crm")
        .select("*")
        .eq("id", admin_id)
        .eq("organizacion_id", org_id)
        .limit(1)
        .execute()
    )
    if not res.data:
        return False

    usr = SecurityManager.normalizar_usuario_crm(res.data[0], ocultar_pin=True)
    if not usr.get("activo", True):
        return False

    rol_actual = str(usr.get("rol") or "").strip()
    if rol_actual.lower() in SecurityManager.ROLES_SUPERVISOR:
        return True

    niveles_admin, _ = _resolver_perfil_matriz(db, org_id, rol_actual)
    return NIVEL_ORDEN.get(niveles_admin.get("cfg_perfiles_permisos", "sin_acceso"), 0) >= NIVEL_ORDEN["edicion_total"]


def _validar_sucursal_de_org(
    db: Client,
    org_id: str,
    sucursal_solicitada: Optional[str],
    sucursal_token: str,
) -> str:
    """Garantiza que la sucursal activa pertenezca estrictamente a la organización del JWT."""
    candidata = (sucursal_solicitada or "").strip()
    if candidata and candidata != sucursal_token:
        res = (
            db.table("sucursales")
            .select("id, activa")
            .eq("id", candidata)
            .eq("organizacion_id", org_id)
            .limit(1)
            .execute()
        )
        if not res.data:
            raise HTTPException(
                status_code=403,
                detail="Acceso denegado: la sucursal indicada no pertenece a tu organización.",
            )
        if not res.data[0].get("activa", True):
            raise HTTPException(
                status_code=403,
                detail="La sucursal seleccionada se encuentra inactiva.",
            )
        return candidata

    if sucursal_token:
        return sucursal_token

    res = (
        db.table("sucursales")
        .select("id")
        .eq("organizacion_id", org_id)
        .eq("activa", True)
        .limit(1)
        .execute()
    )
    if res.data:
        return str(res.data[0]["id"])
    return ""


def get_current_session(
    authorization: Optional[str] = Header(default=None),
    organizacion_id: Optional[str] = Query(default=None),
    sucursal_id: Optional[str] = Query(default=None),
    x_organizacion_id: Optional[str] = Header(default=None),
    x_sucursal_id: Optional[str] = Header(default=None),
    db: Client = Depends(get_db),
) -> SessionContext:
    """
    Dependencia central de autenticación multi-tenant y carga de matriz RBAC.
    - Exige JWT HS256 firmado y vigente (`Authorization: Bearer <token>`).
    - Deriva `organizacion_id` únicamente del JWT y bloquea cruces entre tenants.
    - Verifica Kill-Switch (`estado != Suspendida`).
    - Refresca estado activo y rol del usuario real desde `usuarios_crm` (o valida
      el administrador real en caso de token temporal de Impersonate).
    - Carga los niveles efectivos desde la matriz de permisos del tenant en servidor.
    """
    if not authorization or not authorization.strip():
        raise HTTPException(
            status_code=401,
            detail="Sesión requerida. Inicia sesión para continuar.",
        )

    try:
        payload = SecurityManager.verificar_jwt_organizacion(authorization)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=401,
            detail="Tu sesión (o token temporal de Impersonate) ha expirado. Vuelve a iniciar sesión.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Token de sesión inválido o alterado.",
        )

    token_type = str(payload.get("type") or "").strip().lower()
    org_id = str(payload.get("org_id") or payload.get("organizacion_id") or "").strip()
    usuario_id = str(payload.get("usuario_id") or "").strip()
    rol_token = str(payload.get("rol") or "").strip()

    if token_type not in ("session", "impersonate") or not org_id or not usuario_id or not rol_token:
        raise HTTPException(
            status_code=401,
            detail="Token sin contexto de usuario operativo. Inicia sesión con tu usuario.",
        )

    # Bloquear intento de cruzar hacia otra organización
    org_solicitada = (organizacion_id or x_organizacion_id or "").strip()
    if org_solicitada and org_solicitada != org_id:
        raise HTTPException(
            status_code=403,
            detail="Acceso denegado: no puedes operar recursos de otra organización.",
        )

    # Kill-Switch SaaS en cada petición
    org_res = (
        db.table("organizaciones")
        .select("id, nombre, estado, plan")
        .eq("id", org_id)
        .limit(1)
        .execute()
    )
    if not org_res.data:
        raise HTTPException(status_code=401, detail="Organización no válida o inexistente.")

    org = org_res.data[0]
    estado_org = str(org.get("estado") or "Activa").strip().lower()
    if estado_org != "activa":
        raise HTTPException(
            status_code=403,
            detail=f"La cuenta de '{org.get('nombre', 'esta organización')}' está suspendida.",
        )

    is_impersonating = bool(payload.get("is_impersonating")) or token_type == "impersonate"
    impersonated_by = payload.get("impersonated_by") if is_impersonating else None
    usuario_nombre = str(payload.get("usuario_nombre") or "Colaborador").strip()
    rol_efectivo = rol_token

    if is_impersonating:
        if not isinstance(impersonated_by, dict) or not _validar_admin_impersonate(
            db, org_id, impersonated_by
        ):
            raise HTTPException(
                status_code=401,
                detail="Token temporal de Impersonate revocado o sin administrador válido.",
            )
    else:
        # Refrescar usuario desde DB para que revocaciones o cambios de rol apliquen al instante
        if usuario_id != org_id:
            usr_res = (
                db.table("usuarios_crm")
                .select("*")
                .eq("id", usuario_id)
                .eq("organizacion_id", org_id)
                .limit(1)
                .execute()
            )
            if not usr_res.data:
                raise HTTPException(
                    status_code=401,
                    detail="Tu usuario ya no existe en esta organización. Inicia sesión nuevamente.",
                )
            usr_norm = SecurityManager.normalizar_usuario_crm(usr_res.data[0], ocultar_pin=True)
            if not usr_norm.get("activo", True):
                raise HTTPException(
                    status_code=403,
                    detail="Tu usuario ha sido desactivado por un administrador.",
                )
            rol_efectivo = str(usr_norm.get("rol") or rol_token).strip()
            usuario_nombre = str(usr_norm.get("nombre") or usuario_nombre).strip()

    suc_token = str(payload.get("sucursal_id") or "").strip()
    suc_solicitada = (sucursal_id or x_sucursal_id or "").strip()
    suc_efectiva = _validar_sucursal_de_org(db, org_id, suc_solicitada, suc_token)

    niveles, permisos = _resolver_perfil_matriz(db, org_id, rol_efectivo)

    return SessionContext(
        organizacion_id=org_id,
        sucursal_id=suc_efectiva,
        usuario_id=usuario_id,
        usuario_nombre=usuario_nombre,
        rol=rol_efectivo,
        plan_nombre=str(org.get("plan") or payload.get("plan_nombre") or "Pro"),
        is_impersonating=is_impersonating,
        impersonated_by=impersonated_by,
        niveles=niveles,
        permisos=permisos,
        token_exp=payload.get("exp"),
    )


def validar_contexto_payload(ctx: SessionContext, payload_org_id: Optional[str], payload_suc_id: Optional[str], db: Client) -> str:
    """
    Valida que el cuerpo de la petición no intente cambiar de organización y devuelve
    la sucursal verificada perteneciente al tenant del JWT.
    """
    if payload_org_id and str(payload_org_id).strip() != ctx.organizacion_id:
        raise HTTPException(
            status_code=403,
            detail="Acceso denegado: organizacion_id del cuerpo no coincide con tu sesión.",
        )
    if payload_suc_id and str(payload_suc_id).strip() != ctx.sucursal_id:
        return _validar_sucursal_de_org(
            db, ctx.organizacion_id, str(payload_suc_id).strip(), ctx.sucursal_id
        )
    return ctx.sucursal_id


def require_activity(activity_key: str, min_level: str = "lectura") -> Callable[..., SessionContext]:
    """Dependencia FastAPI que exige un nivel mínimo en una actividad de la matriz del tenant."""

    def _checker(
        ctx: SessionContext = Depends(get_current_session),
        db: Client = Depends(get_db),
    ) -> SessionContext:
        if not ctx.has_activity(activity_key, min_level):
            etiqueta = NIVEL_ETIQUETA.get(min_level, min_level)
            ctx.registrar_auditoria(
                db=db,
                accion="ACCESO_DENEGADO",
                detalle=f"Permiso insuficiente ({activity_key} >= {min_level}) para perfil '{ctx.rol}'",
            )
            raise HTTPException(
                status_code=403,
                detail=f"Tu perfil '{ctx.rol}' no tiene permiso suficiente para esta acción (requiere '{activity_key}' en nivel {etiqueta}).",
            )
        return ctx

    return _checker


def require_any_activity(
    requirements: Sequence[Tuple[str, str]],
) -> Callable[..., SessionContext]:
    """Dependencia FastAPI que autoriza si se cumple al menos una de las actividades/niveles indicados."""

    def _checker(
        ctx: SessionContext = Depends(get_current_session),
        db: Client = Depends(get_db),
    ) -> SessionContext:
        if any(ctx.has_activity(key, level) for key, level in requirements):
            return ctx
        desc = " o ".join(f"{k}>={lvl}" for k, lvl in requirements)
        ctx.registrar_auditoria(
            db=db,
            accion="ACCESO_DENEGADO",
            detalle=f"Permiso insuficiente ({desc}) para perfil '{ctx.rol}'",
        )
        raise HTTPException(
            status_code=403,
            detail=f"Tu perfil '{ctx.rol}' no cuenta con permisos para acceder a este recurso.",
        )

    return _checker


def require_supervisor(allow_impersonated: bool = False) -> Callable[..., SessionContext]:
    """Dependencia FastAPI que exige perfil Dueño o Administrador."""

    def _checker(
        ctx: SessionContext = Depends(get_current_session),
        db: Client = Depends(get_db),
    ) -> SessionContext:
        ok = ctx.es_supervisor_efectivo() if allow_impersonated else ctx.es_supervisor_real()
        if not ok:
            ctx.registrar_auditoria(
                db=db,
                accion="ACCESO_DENEGADO",
                detalle=f"Acción exclusiva de Supervisor (Dueño/Administrador) bloqueada para '{ctx.rol}'",
            )
            raise HTTPException(
                status_code=403,
                detail="Esta acción requiere una sesión activa de Dueño o Administrador (sin modo Impersonate).",
            )
        return ctx

    return _checker
