import re
import time
import unicodedata
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import HTTPException
from supabase import Client
from backend.core.security import SecurityManager
from backend.schemas.saas import SaasRegistroRequest
from backend.services.perfiles_permisos import CATALOGO_PERMISOS, PerfilesPermisosService
from backend.services.planes import PlanesService


SUBDOMINIOS_RESERVADOS = {
    "www",
    "app",
    "api",
    "admin",
    "superadmin",
    "mail",
    "smtp",
    "imap",
    "ftp",
    "root",
    "furgo",
    "furgomx",
    "staging",
    "dev",
    "test",
    "demo",
    "support",
    "soporte",
    "hola",
    "landing",
    "registro",
    "login",
    "privacidad",
    "terminos",
    "billing",
    "pagos",
    "status",
    "docs",
    "cdn",
    "static",
}

DIAS_SEMANA_BASE = [
    (0, "Lunes", True),
    (1, "Martes", True),
    (2, "Miércoles", True),
    (3, "Jueves", True),
    (4, "Viernes", True),
    (5, "Sábado", True),
    (6, "Domingo", False),
]

SERVICIOS_SEMILLA = [
    {"nombre": "Baño Básico", "duracion_minutos": 60, "precio_base": 350.0, "activo": True},
    {"nombre": "Baño y Corte Completo", "duracion_minutos": 90, "precio_base": 550.0, "activo": True},
    {
        "nombre": "Corte de Uñas y Limpieza de Oídos",
        "duracion_minutos": 30,
        "precio_base": 180.0,
        "activo": True,
    },
]


def normalizar_subdominio(raw: str) -> str:
    """Convierte cualquier texto a un slug seguro de subdominio DNS (a-z, 0-9 y guiones)."""
    sin_acentos = unicodedata.normalize("NFD", str(raw or ""))
    sin_acentos = "".join(ch for ch in sin_acentos if unicodedata.category(ch) != "Mn")
    slug = re.sub(r"[^a-z0-9]+", "-", sin_acentos.lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    return slug[:42]


def _slug_compacto(raw: str) -> str:
    return re.sub(r"[^a-z0-9]", "", normalizar_subdominio(raw))


class RegistroSelfService:
    """
    Servicio POO de aprovisionamiento transaccional self-service (Tarea 3.2 / v0.6.0):
    - Valida disponibilidad de subdominio y correo sin filtrar datos de otros tenants.
    - Crea `organizaciones`, `sucursales` matriz, usuario `Dueño`, `agenda_config`,
      `agenda_plantilla_semanal` (7 días), `servicios_catalogo` (3 base), `suscripciones`
      y registro en `bitacora_auditoria` con marca de tiempo de consentimiento legal.
    - Aplica rollback automático si falla cualquier paso crítico para evitar tenants huérfanos.
    """

    @staticmethod
    def _obtener_slugs_y_correos(db: Client) -> tuple[set[str], set[str]]:
        orgs = (
            db.table("organizaciones")
            .select("id, nombre, email_propietario")
            .execute()
            .data
            or []
        )
        slugs_ocupados: set[str] = set()
        emails_ocupados: set[str] = set()
        for o in orgs:
            nom = str(o.get("nombre") or "")
            if nom:
                slugs_ocupados.add(normalizar_subdominio(nom))
                slugs_ocupados.add(_slug_compacto(nom))
            mail = str(o.get("email_propietario") or "").strip().lower()
            if mail:
                emails_ocupados.add(mail)
        return slugs_ocupados, emails_ocupados

    @staticmethod
    def _sugerir_subdominio(base_slug: str, slugs_ocupados: set[str]) -> str:
        base = normalizar_subdominio(base_slug) or "mi-estetica"
        for i in range(2, 100):
            cand = f"{base[:38]}-{i}"
            if cand not in SUBDOMINIOS_RESERVADOS and cand not in slugs_ocupados and _slug_compacto(cand) not in slugs_ocupados:
                return cand
        return f"{base[:34]}-mx"

    @staticmethod
    def verificar_disponibilidad(
        db: Client,
        subdominio: Optional[str] = None,
        email: Optional[str] = None,
    ) -> Dict[str, Any]:
        slugs_ocupados, emails_ocupados = RegistroSelfService._obtener_slugs_y_correos(db)

        sub_norm = normalizar_subdominio(subdominio or "")
        sub_disponible: Optional[bool] = None
        motivo_sub: Optional[str] = None
        sugerencia_sub: Optional[str] = None

        if subdominio is not None and str(subdominio).strip() != "":
            if len(sub_norm) < 3:
                sub_disponible = False
                motivo_sub = "El subdominio debe tener al menos 3 caracteres válidos."
            elif sub_norm in SUBDOMINIOS_RESERVADOS or _slug_compacto(sub_norm) in SUBDOMINIOS_RESERVADOS:
                sub_disponible = False
                motivo_sub = f"El subdominio '{sub_norm}' está reservado por la plataforma."
                sugerencia_sub = RegistroSelfService._sugerir_subdominio(f"{sub_norm}-spa", slugs_ocupados)
            elif sub_norm in slugs_ocupados or _slug_compacto(sub_norm) in slugs_ocupados:
                sub_disponible = False
                motivo_sub = f"El subdominio '{sub_norm}.furgo.mx' ya está registrado."
                sugerencia_sub = RegistroSelfService._sugerir_subdominio(sub_norm, slugs_ocupados)
            else:
                sub_disponible = True

        email_disponible: Optional[bool] = None
        motivo_email: Optional[str] = None
        if email is not None and str(email).strip() != "":
            email_clean = str(email).strip().lower()
            if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$", email_clean):
                email_disponible = False
                motivo_email = "Formato de correo inválido."
            elif email_clean in emails_ocupados:
                email_disponible = False
                motivo_email = "Este correo ya cuenta con una estética registrada en furgo.mx."
            else:
                email_disponible = True

        return {
            "subdominio": sub_norm,
            "subdominio_disponible": sub_disponible,
            "motivo_subdominio": motivo_sub,
            "sugerencia_subdominio": sugerencia_sub,
            "email_disponible": email_disponible,
            "motivo_email": motivo_email,
        }

    @staticmethod
    def _rollback_organizacion(db: Client, org_id: Optional[str]) -> None:
        if not org_id:
            return
        for tabla in (
            "servicios_catalogo",
            "agenda_plantilla_semanal",
            "agenda_config",
            "usuarios_crm",
            "sucursales",
            "suscripciones",
            "organizaciones",
        ):
            try:
                col = "id" if tabla == "organizaciones" else "organizacion_id"
                db.table(tabla).delete().eq(col, org_id).execute()
            except Exception:
                pass

    @staticmethod
    def registrar_organizacion(
        db: Client,
        payload: SaasRegistroRequest,
        client_ip: str = "unknown",
    ) -> Dict[str, Any]:
        t0 = time.monotonic()

        sub_norm = normalizar_subdominio(payload.subdominio)
        if len(sub_norm) < 3:
            raise HTTPException(
                status_code=400,
                detail="El subdominio debe tener al menos 3 caracteres alfanuméricos.",
            )

        disp = RegistroSelfService.verificar_disponibilidad(
            db, subdominio=sub_norm, email=payload.email_propietario
        )
        if disp["subdominio_disponible"] is False:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "SUBDOMAIN_UNAVAILABLE",
                    "message": disp["motivo_subdominio"] or "Subdominio no disponible.",
                    "sugerencia_subdominio": disp["sugerencia_subdominio"],
                },
            )
        if disp["email_disponible"] is False:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "EMAIL_ALREADY_REGISTERED",
                    "message": disp["motivo_email"] or "El correo ya está registrado.",
                },
            )

        # Resolver plan y cuotas desde el catálogo dinámico (Tarea 3.1)
        catalogo = PlanesService.obtener_catalogo(db, incluir_inactivos=False)
        codigo_buscado = (payload.plan_codigo or "freemium").strip().lower()
        plan_cfg = next(
            (p for p in catalogo["planes"] if p["codigo"] == codigo_buscado),
            None,
        )
        if not plan_cfg:
            plan_cfg = next(
                (p for p in catalogo["planes"] if p["codigo"] == "freemium"),
                catalogo["planes"][0],
            )

        ahora_iso = datetime.now(timezone.utc).isoformat()
        password_hash = SecurityManager.hash_password(payload.password)

        org_row_base: Dict[str, Any] = {
            "nombre": payload.organizacion_nombre.strip(),
            "plan": plan_cfg["nombre"],
            "estado": "Activa",
            "max_sucursales": int(plan_cfg["max_sucursales"]),
            "max_usuarios": int(plan_cfg["max_usuarios"]),
            "max_clientes": int(plan_cfg["max_clientes"]),
            "email_propietario": payload.email_propietario,
            "password_hash": password_hash,
        }
        org_row_con_legales = {
            **org_row_base,
            "acepto_terminos_en": ahora_iso,
            "version_terminos": payload.version_terminos or "1.0",
        }

        org_id: Optional[str] = None
        try:
            # 1. Crear Organización (respaldo automático si migración 002 aún no agrega columnas legales)
            try:
                org_res = db.table("organizaciones").insert(org_row_con_legales).execute()
            except Exception:
                org_res = db.table("organizaciones").insert(org_row_base).execute()

            if not org_res.data:
                raise RuntimeError("No se pudo crear la organización en base de datos.")
            nueva_org = org_res.data[0]
            org_id = str(nueva_org["id"])

            # 2. Crear Sucursal Matriz
            suc_res = (
                db.table("sucursales")
                .insert(
                    {
                        "organizacion_id": org_id,
                        "nombre": "Sucursal Matriz",
                        "direccion": "Por configurar",
                        "telefono": payload.telefono,
                        "activa": True,
                    }
                )
                .execute()
            )
            if not suc_res.data:
                raise RuntimeError("No se pudo crear la Sucursal Matriz.")
            sucursal_matriz = suc_res.data[0]
            suc_id = str(sucursal_matriz["id"])

            # 3. Crear Usuario Dueño inicial con PIN
            usr_res = (
                db.table("usuarios_crm")
                .insert(
                    {
                        "organizacion_id": org_id,
                        "sucursal_id": suc_id,
                        "nombre": payload.nombre_propietario.strip(),
                        "rol": "Dueño",
                        "pin": payload.pin_dueno.strip(),
                        "activo": True,
                    }
                )
                .execute()
            )
            if not usr_res.data:
                raise RuntimeError("No se pudo crear el usuario Dueño.")
            usuario_dueno = SecurityManager.normalizar_usuario_crm(usr_res.data[0], ocultar_pin=True)

            # 4. Aprovisionar agenda base, plantilla semanal de 7 días y 3 servicios semilla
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

            try:
                db.table("agenda_plantilla_semanal").insert(
                    [
                        {
                            "organizacion_id": org_id,
                            "sucursal_id": suc_id,
                            "dia_semana": d_num,
                            "nombre_dia": d_nom,
                            "activo": d_act,
                            "hora_apertura": "09:00:00",
                            "hora_cierre": "18:00:00",
                            "estilistas_activos": 2,
                            "comida_inicio": "14:00:00",
                            "comida_fin": "15:00:00",
                            "estilistas_en_comida": 1,
                        }
                        for d_num, d_nom, d_act in DIAS_SEMANA_BASE
                    ]
                ).execute()
            except Exception:
                pass

            try:
                db.table("servicios_catalogo").insert(
                    [
                        {
                            "organizacion_id": org_id,
                            "sucursal_id": suc_id,
                            **srv,
                        }
                        for srv in SERVICIOS_SEMILLA
                    ]
                ).execute()
            except Exception:
                pass

            # 5. Registrar suscripción inicial en `suscripciones` (si migración 001 está aplicada)
            precio_pactado = (
                float(plan_cfg["precio_anual"])
                if payload.ciclo_facturacion == "anual"
                else float(plan_cfg["precio_mensual"])
            )
            try:
                db.table("suscripciones").insert(
                    {
                        "organizacion_id": org_id,
                        "plan_codigo": plan_cfg["codigo"],
                        "plan_nombre": plan_cfg["nombre"],
                        "estado": "activa",
                        "ciclo_facturacion": payload.ciclo_facturacion,
                        "precio_pactado": precio_pactado,
                        "moneda": "MXN",
                        "sucursales_extra": 0,
                        "fecha_inicio": ahora_iso,
                        "pasarela": "manual",
                        "notas": (
                            f"Alta self-service ({sub_norm}.furgo.mx). "
                            f"Add-ons de interés: {', '.join(payload.addons_interes) if payload.addons_interes else 'ninguno'}."
                        ),
                    }
                ).execute()
            except Exception:
                pass

            # 6. Registrar trazabilidad legal y alta en bitácora de auditoría
            SecurityManager.registrar_auditoria(
                db=db,
                org_id=org_id,
                suc_id=suc_id,
                usuario=usuario_dueno["nombre"],
                rol="Dueño",
                accion="REGISTRO_SELF_SERVICE",
                detalle=(
                    f"Alta pública self-service de '{nueva_org['nombre']}' ({sub_norm}.furgo.mx) · "
                    f"Plan {plan_cfg['nombre']} ({payload.ciclo_facturacion}) · "
                    f"Consentimiento legal v{payload.version_terminos} el {ahora_iso} desde IP {client_ip}"
                ),
            )

        except HTTPException:
            RegistroSelfService._rollback_organizacion(db, org_id)
            raise
        except Exception as exc:
            RegistroSelfService._rollback_organizacion(db, org_id)
            raise HTTPException(
                status_code=500,
                detail=f"No se pudo completar el aprovisionamiento de tu estética (se aplicó rollback seguro): {exc}",
            ) from exc

        # 7. Emitir JWT de sesión operativa completa + JWT corporativo para acceso inmediato
        session_jwt, expira_en = SecurityManager.generar_jwt_sesion(
            org_id=org_id,
            sucursal_id=suc_id,
            usuario_id=str(usuario_dueno["id"]),
            usuario_nombre=str(usuario_dueno["nombre"]),
            rol="Dueño",
            plan_nombre=str(plan_cfg["nombre"]),
        )
        saas_jwt = SecurityManager.generar_jwt_organizacion(org_id, str(plan_cfg["nombre"]))
        perfiles = PerfilesPermisosService.obtener_perfiles(db, org_id)

        duracion_ms = round((time.monotonic() - t0) * 1000, 1)
        org_clean = {k: v for k, v in nueva_org.items() if k != "password_hash"}

        return {
            "status": "ok",
            "duracion_ms": duracion_ms,
            "token": session_jwt,
            "saas_token": saas_jwt,
            "expira_en": expira_en.isoformat(),
            "subdominio": sub_norm,
            "url_acceso": f"https://{sub_norm}.furgo.mx",
            "acepto_terminos_en": ahora_iso,
            "version_terminos": payload.version_terminos or "1.0",
            "organizacion": {
                **org_clean,
                "plan_nombre": plan_cfg["nombre"],
                "estado": "Activa",
                "subdominio": sub_norm,
                "sucursales": [sucursal_matriz],
            },
            "organizacion_id": org_id,
            "organizacion_nombre": org_clean.get("nombre"),
            "plan": plan_cfg["nombre"],
            "sucursal": sucursal_matriz,
            "sucursal_id": suc_id,
            "sucursal_nombre": sucursal_matriz.get("nombre") or "Sucursal Matriz",
            "sucursales": [sucursal_matriz],
            "usuario": usuario_dueno,
            "perfiles": perfiles,
            "catalogo_permisos": CATALOGO_PERMISOS,
            "mensaje": f"¡Bienvenido a furgo.mx! '{org_clean.get('nombre')}' quedó lista para operar en {duracion_ms} ms.",
        }
