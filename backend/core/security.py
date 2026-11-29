import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import jwt
from dotenv import load_dotenv

# Cargar variables de entorno desde backend/.env
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH)


class SecurityManager:
    """Utilidades de seguridad, hashing SHA-256, JWT HS256, hashes de lealtad, normalización de roles y auditoría."""

    RECEPCIONISTA_PREFIX = "REC::"
    CUSTOM_ROL_PREFIX = "ROL::"
    ROLES_DB_NATIVOS = {"Dueño", "Administrador", "Cajero", "Estilista"}
    ROLES_SUPERVISOR = {"dueño", "administrador"}
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRATION_HOURS = 24
    JWT_IMPERSONATE_EXPIRATION_MINUTES = 30

    @staticmethod
    def _get_jwt_secret() -> str:
        """Obtiene JWT_SECRET_KEY desde backend/.env o variables de entorno."""
        secret = os.getenv("JWT_SECRET_KEY", "").strip()
        if not secret:
            load_dotenv(dotenv_path=_ENV_PATH, override=False)
            secret = os.getenv("JWT_SECRET_KEY", "").strip()
        if not secret:
            raise RuntimeError(
                "Falta la variable de entorno JWT_SECRET_KEY en backend/.env"
            )
        return secret

    @staticmethod
    def hash_password(password: str) -> str:
        """Genera el hash SHA-256 hexadecimal de una contraseña."""
        return hashlib.sha256((password or "").encode("utf-8")).hexdigest()

    @staticmethod
    def generar_jwt_organizacion(org_id: str, plan_nombre: str) -> str:
        """Genera un token JWT (HS256, expiración 24 horas) para la organización autenticada."""
        ahora = datetime.now(timezone.utc)
        payload = {
            "type": "org",
            "sub": str(org_id),
            "org_id": str(org_id),
            "organizacion_id": str(org_id),
            "plan_nombre": str(plan_nombre or "Pro"),
            "iat": ahora,
            "exp": ahora + timedelta(hours=SecurityManager.JWT_EXPIRATION_HOURS),
        }
        token = jwt.encode(
            payload,
            SecurityManager._get_jwt_secret(),
            algorithm=SecurityManager.JWT_ALGORITHM,
        )
        return token if isinstance(token, str) else token.decode("utf-8")

    @staticmethod
    def generar_jwt_sesion(
        org_id: str,
        sucursal_id: str,
        usuario_id: str,
        usuario_nombre: str,
        rol: str,
        plan_nombre: str = "Pro",
        is_impersonating: bool = False,
        impersonated_by: Optional[Dict[str, Any]] = None,
        expires_minutes: Optional[int] = None,
    ) -> Tuple[str, datetime]:
        """
        Genera un token JWT HS256 firmado con identidad completa de sesión operativa.
        Cuando `is_impersonating=True`, emite un token temporal de corta duración
        (por defecto 30 minutos) que incluye la identidad verificada del administrador original.
        """
        ahora = datetime.now(timezone.utc)
        minutos = (
            int(expires_minutes)
            if expires_minutes is not None
            else (
                SecurityManager.JWT_IMPERSONATE_EXPIRATION_MINUTES
                if is_impersonating
                else SecurityManager.JWT_EXPIRATION_HOURS * 60
            )
        )
        expira_en = ahora + timedelta(minutes=max(1, minutos))

        payload: Dict[str, Any] = {
            "type": "impersonate" if is_impersonating else "session",
            "sub": str(usuario_id),
            "org_id": str(org_id),
            "organizacion_id": str(org_id),
            "sucursal_id": str(sucursal_id or ""),
            "usuario_id": str(usuario_id),
            "usuario_nombre": str(usuario_nombre or "Colaborador"),
            "rol": str(rol or "Estilista"),
            "plan_nombre": str(plan_nombre or "Pro"),
            "is_impersonating": bool(is_impersonating),
            "iat": ahora,
            "exp": expira_en,
        }
        if is_impersonating and impersonated_by:
            payload["impersonated_by"] = {
                "usuario_id": str(impersonated_by.get("usuario_id") or ""),
                "usuario_nombre": str(impersonated_by.get("usuario_nombre") or "Administrador"),
                "rol": str(impersonated_by.get("rol") or "Dueño"),
            }

        token = jwt.encode(
            payload,
            SecurityManager._get_jwt_secret(),
            algorithm=SecurityManager.JWT_ALGORITHM,
        )
        token_str = token if isinstance(token, str) else token.decode("utf-8")
        return token_str, expira_en

    @staticmethod
    def verificar_jwt_organizacion(token: str) -> Dict[str, Any]:
        """Verifica la firma HS256 y expiración de un JWT y devuelve su payload."""
        token_limpio = (token or "").strip()
        if token_limpio.lower().startswith("bearer "):
            token_limpio = token_limpio[7:].strip()
        if not token_limpio:
            raise jwt.InvalidTokenError("Token JWT ausente o vacío.")
        return jwt.decode(
            token_limpio,
            SecurityManager._get_jwt_secret(),
            algorithms=[SecurityManager.JWT_ALGORITHM],
        )

    @staticmethod
    def validar_pin_supervisor(
        db: Any,
        org_id: str,
        pin: str,
    ) -> Optional[Dict[str, Any]]:
        """
        Valida un PIN contra los usuarios activos con rol Dueño o Administrador
        de la misma organización en `usuarios_crm`.
        """
        pin_limpio = str(pin or "").strip()
        if not pin_limpio or not org_id:
            return None

        pin_sha256 = SecurityManager.hash_password(pin_limpio)
        try:
            res = (
                db.table("usuarios_crm")
                .select("*")
                .eq("organizacion_id", org_id)
                .eq("activo", True)
                .execute()
            )
            usuarios = res.data or []
        except Exception:
            return None

        for raw in usuarios:
            norm = SecurityManager.normalizar_usuario_crm(raw, ocultar_pin=False)
            rol_norm = str(norm.get("rol") or "").strip().lower()
            if rol_norm not in SecurityManager.ROLES_SUPERVISOR:
                continue
            pin_guardado = str(norm.get("pin") or "").strip()
            if not pin_guardado:
                continue
            if hmac.compare_digest(pin_guardado, pin_limpio) or hmac.compare_digest(
                pin_guardado, pin_sha256
            ):
                return {
                    "id": str(norm.get("id") or ""),
                    "nombre": str(norm.get("nombre") or "Supervisor"),
                    "rol": str(norm.get("rol") or "Administrador"),
                    "sucursal_id": norm.get("sucursal_id"),
                }
        return None

    @staticmethod
    def _limpiar_pin_codificado(raw_pin: str) -> Tuple[Optional[str], str]:
        """Extrae el rol personalizado codificado (si existe) y devuelve (rol_extraido, pin_limpio)."""
        pin_str = str(raw_pin or "").strip()
        if pin_str.startswith(SecurityManager.RECEPCIONISTA_PREFIX):
            return "Recepcionista", pin_str[len(SecurityManager.RECEPCIONISTA_PREFIX) :]
        if pin_str.startswith(SecurityManager.CUSTOM_ROL_PREFIX):
            resto = pin_str[len(SecurityManager.CUSTOM_ROL_PREFIX) :]
            if "::" in resto:
                rol_custom, pin_real = resto.split("::", 1)
                return rol_custom.strip() or "Estilista", pin_real
        return None, pin_str

    @staticmethod
    def codificar_rol_y_pin(rol: str, pin: str) -> Tuple[str, str]:
        """
        Normaliza rol y pin para compatibilidad con el constraint SQL `usuarios_crm_rol_check`
        ('Dueño', 'Administrador', 'Cajero', 'Estilista') cuando el usuario elige 'Recepcionista'
        o cualquier perfil personalizado creado en el módulo de Perfiles y Permisos.
        """
        rol_limpio = (rol or "Estilista").strip()
        _, pin_limpio = SecurityManager._limpiar_pin_codificado(pin)

        # Coincidencia insensible a mayúsculas con los 4 roles nativos del constraint SQL
        for nativo in SecurityManager.ROLES_DB_NATIVOS:
            if rol_limpio.lower() == nativo.lower():
                return nativo, pin_limpio

        if rol_limpio.lower() == "recepcionista":
            return "Cajero", f"{SecurityManager.RECEPCIONISTA_PREFIX}{pin_limpio}"

        # Cualquier otro perfil personalizado se almacena bajo 'Cajero' en DB con prefijo ROL::<Perfil>::
        rol_seguro = rol_limpio.replace("::", "-")
        return "Cajero", f"{SecurityManager.CUSTOM_ROL_PREFIX}{rol_seguro}::{pin_limpio}"

    @staticmethod
    def normalizar_usuario_crm(usuario: Dict[str, Any], ocultar_pin: bool = False) -> Dict[str, Any]:
        """
        Restaura el rol personalizado o 'Recepcionista' si el campo pin tiene prefijo codificado
        y opcionalmente elimina el campo pin antes de responder al cliente.
        """
        if not usuario:
            return {}
        copia = dict(usuario)
        raw_pin = str(copia.get("pin") or "")
        rol_extraido, pin_limpio = SecurityManager._limpiar_pin_codificado(raw_pin)
        if rol_extraido:
            copia["rol"] = rol_extraido
            copia["pin"] = pin_limpio
        if ocultar_pin:
            copia.pop("pin", None)
        return copia

    @staticmethod
    def generar_hash_lealtad(telefono: str, mascota_uuid: str) -> str:
        """
        Genera un código único de lealtad con formato PET-<12 CHARS SHA256 UPPERCASE>
        a partir del teléfono del cliente y el UUID real de la mascota.
        """
        limpio_tel = (telefono or "").strip()
        limpio_uuid = str(mascota_uuid or "").strip()
        raw = f"{limpio_tel}:{limpio_uuid}".encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()[:12].upper()
        return f"PET-{digest}"

    @staticmethod
    def registrar_auditoria(
        db: Any,
        org_id: str,
        suc_id: Optional[str],
        usuario: str,
        rol: str,
        accion: str,
        detalle: str = "",
    ) -> None:
        """Registra un evento en la tabla bitacora_auditoria."""
        try:
            payload = {
                "organizacion_id": org_id,
                "sucursal_id": suc_id,
                "usuario_nombre": usuario or "Sistema",
                "rol": rol or "Operativo",
                "accion": accion,
                "detalle": detalle or "",
            }
            db.table("bitacora_auditoria").insert(payload).execute()
        except Exception:
            # Evitar bloquear la operación principal si falla el log de auditoría
            pass
