import re
import time
import unicodedata
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException
from supabase import Client

from backend.core.security import SecurityManager
from backend.services.cuotas import ORDEN_PLANES, PLANES_CUOTAS, normalizar_nombre_plan


DIAS_SEMANA_DEFAULT: List[Tuple[int, str, bool]] = [
    (0, "Lunes", True),
    (1, "Martes", True),
    (2, "Miércoles", True),
    (3, "Jueves", True),
    (4, "Viernes", True),
    (5, "Sábado", True),
    (6, "Domingo", False),
]

SERVICIOS_BASE_DEFAULT: List[Dict[str, Any]] = [
    {
        "nombre": "Baño Básico",
        "duracion_minutos": 60,
        "precio_base": 350.0,
    },
    {
        "nombre": "Baño y Corte Completo",
        "duracion_minutos": 90,
        "precio_base": 550.0,
    },
    {
        "nombre": "Corte de Uñas y Limpieza de Oídos",
        "duracion_minutos": 30,
        "precio_base": 180.0,
    },
]

PLANES_DESTACADOS_FEATURES: Dict[str, List[str]] = {
    "Freemium": [
        "1 sucursal matriz",
        "Hasta 2 colaboradores con PIN",
        "Hasta 100 clientes y expedientes",
        "Agenda inteligente + Lealtad QR PET-",
        "Incluye anuncios no intrusivos",
    ],
    "Básico": [
        "1 sucursal sin anuncios",
        "Hasta 5 colaboradores con matriz RBAC",
        "Hasta 500 clientes y expedientes",
        "Inventario con escáner y corte de caja",
        "Soporte en español vía correo",
    ],
    "Pro": [
        "Hasta 5 sucursales conectadas",
        "Hasta 25 colaboradores y roles personalizados",
        "Hasta 5,000 clientes y mascotas",
        "Aprobaciones remotas de supervisor e Impersonate",
        "Dashboard ejecutivo consolidado",
    ],
    "Enterprise": [
        "Hasta 20 sucursales / franquicias",
        "Hasta 100 colaboradores",
        "Hasta 50,000 clientes y expedientes",
        "Auditoría completa y soporte prioritario",
        "Acompañamiento de migración dedicado",
    ],
}


def _normalizar_hora_sql(hora: str, fallback: str) -> str:
    """Convierte HH:MM a HH:MM:SS para almacenamiento consistente en PostgreSQL."""
    clean = (hora or "").strip()
    if re.match(r"^([01]\d|2[0-3]):[0-5]\d$", clean):
        return f"{clean}:00"
    if re.match(r"^([01]\d|2[0-3]):[0-5]\d:[0-5]\d$", clean):
        return clean
    return fallback


def _calcular_comida(hora_apertura: str, hora_cierre: str) -> Tuple[str, str]:
    """
    Calcula un bloque de comida seguro dentro de la ventana de operación.
    Por defecto 14:00-15:00; si el negocio cierra antes o abre después, usa el punto medio.
    """
    ap_h, ap_m = map(int, hora_apertura[:5].split(":"))
    ci_h, ci_m = map(int, hora_cierre[:5].split(":"))
    ap_min = ap_h * 60 + ap_m
    ci_min = ci_h * 60 + ci_m

    # 14:00 (840) a 15:00 (900) si cabe holgadamente
    if ap_min <= 780 and ci_min >= 960:
        return "14:00:00", "15:00:00"

    if ci_min - ap_min >= 180:
        mid = ((ap_min + ci_min) // 2 // 60) * 60
        inicio = max(ap_min + 60, min(mid, ci_min - 120))
        fin = inicio + 60
        return f"{inicio // 60:02d}:{inicio % 60:02d}:00", f"{fin // 60:02d}:{fin % 60:02d}:00"

    return f"{ap_h:02d}:{ap_m:02d}:00", f"{ap_h:02d}:{ap_m:02d}:00"


class TenantProvisioningService:
    """
    Motor unificado de aprovisionamiento transaccional de tenants de furgo.mx.
    Se encarga de crear de forma atómica (con rollback compensatorio ante fallo):
      1. `organizaciones`
      2. `sucursales` (Sucursal Matriz)
      3. `usuarios_crm` (Usuario Dueño con PIN)
      4. `agenda_config`
      5. `agenda_plantilla_semanal` (7 días)
      6. `servicios_catalogo` (servicios base)
      7. `bitacora_auditoria`
    """

    SLA_MAX_MS = 10_000.0

    @staticmethod
    def generar_subdominio(nombre: str) -> str:
        """Genera un slug de subdominio limpio sin acentos ni caracteres especiales."""
        sin_acentos = "".join(
            ch
            for ch in unicodedata.normalize("NFD", str(nombre or ""))
            if unicodedata.category(ch) != "Mn"
        )
        slug = re.sub(r"[^a-z0-9]", "", sin_acentos.lower())
        return slug or "portal"

    @staticmethod
    def construir_catalogo_planes_publico() -> List[Dict[str, Any]]:
        """Devuelve el catálogo público ordenado de planes para registro self-service."""
        planes: List[Dict[str, Any]] = []
        for nombre in ORDEN_PLANES:
            cfg = PLANES_CUOTAS[nombre]
            precio_mensual = int(cfg["precio_mensual"])
            precio_anual = round(precio_mensual * 0.8) if precio_mensual > 0 else 0
            planes.append(
                {
                    "id": TenantProvisioningService.generar_subdominio(nombre),
                    "nombre": cfg["nombre"],
                    "precio_mensual": precio_mensual,
                    "precio_anual_mensual": precio_anual,
                    "moneda": "MXN",
                    "max_sucursales": int(cfg["max_sucursales"]),
                    "max_usuarios": int(cfg["max_usuarios"]),
                    "max_clientes": int(cfg["max_clientes"]),
                    "descripcion": cfg["descripcion"],
                    "destacado": bool(cfg.get("destacado", False)),
                    "es_gratis": precio_mensual == 0,
                    "incluye_anuncios": nombre == "Freemium",
                    "caracteristicas": PLANES_DESTACADOS_FEATURES.get(nombre, []),
                }
            )
        return planes

    @staticmethod
    def verificar_disponibilidad(
        db: Client,
        email: Optional[str] = None,
        nombre_estetica: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Verifica en tiempo real si el correo está disponible y calcula el subdominio sugerido."""
        email_clean = (email or "").strip().lower()
        email_disponible: Optional[bool] = None

        if email_clean:
            existing = (
                db.table("organizaciones")
                .select("id")
                .ilike("email_propietario", email_clean)
                .limit(1)
                .execute()
            )
            email_disponible = not bool(existing.data)

        subdominio_sugerido: Optional[str] = None
        subdominio_disponible: Optional[bool] = None
        if nombre_estetica and nombre_estetica.strip():
            subdominio_sugerido = TenantProvisioningService.generar_subdominio(nombre_estetica)
            orgs_existentes = (
                db.table("organizaciones")
                .select("id, nombre")
                .execute()
                .data
                or []
            )
            slugs_usados = {
                TenantProvisioningService.generar_subdominio(o.get("nombre", ""))
                for o in orgs_existentes
            }
            subdominio_disponible = subdominio_sugerido not in slugs_usados

        return {
            "email": email_clean or None,
            "email_disponible": email_disponible,
            "subdominio_sugerido": subdominio_sugerido,
            "portal_url_sugerido": (
                f"https://{subdominio_sugerido}.furgo.mx" if subdominio_sugerido else None
            ),
            "subdominio_disponible": subdominio_disponible,
        }

    @staticmethod
    def rollback_tenant(db: Client, org_id: str) -> None:
        """
        Rollback compensatorio en orden inverso de dependencias foráneas si falla cualquier paso
        del aprovisionamiento multi-tabla, garantizando que no queden registros huérfanos.
        """
        if not org_id:
            return
        tablas_hijas = (
            "bitacora_auditoria",
            "servicios_catalogo",
            "agenda_plantilla_semanal",
            "agenda_config",
            "usuarios_crm",
            "sucursales",
        )
        for tabla in tablas_hijas:
            try:
                db.table(tabla).delete().eq("organizacion_id", org_id).execute()
            except Exception:
                pass
        try:
            db.table("organizaciones").delete().eq("id", org_id).execute()
        except Exception:
            pass

    @staticmethod
    def aprovisionar_estructura_sucursal(
        db: Client,
        org_id: str,
        suc_id: str,
        nombre_usuario: str,
        rol_usuario: str,
        pin_usuario: str,
        hora_apertura: str = "09:00",
        hora_cierre: str = "18:00",
        estilistas_activos: int = 2,
        strict: bool = False,
    ) -> Dict[str, Any]:
        """
        Inicializa usuario administrador/dueño, configuración de agenda, plantilla semanal
        de 7 días y catálogo base de servicios para una sucursal nueva.

        Cuando `strict=True`, cualquier fallo lanza excepción para activar rollback transaccional.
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
        if not usr_res.data:
            if strict:
                raise RuntimeError("No se pudo crear el usuario Dueño inicial.")
            usuario_creado: Dict[str, Any] = {}
        else:
            usuario_creado = usr_res.data[0]

        # 2. Configuración base de agenda
        agenda_config_creada = False
        try:
            cfg_res = (
                db.table("agenda_config")
                .insert(
                    {
                        "organizacion_id": org_id,
                        "sucursal_id": suc_id,
                        "modo_asignacion": "global",
                        "intervalo_minutos": 60,
                    }
                )
                .execute()
            )
            agenda_config_creada = bool(cfg_res.data)
            if strict and not agenda_config_creada:
                raise RuntimeError("No se pudo inicializar la configuración de agenda.")
        except Exception:
            if strict:
                raise

        # 3. Plantilla semanal de 7 días
        ap_sql = _normalizar_hora_sql(hora_apertura, "09:00:00")
        ci_sql = _normalizar_hora_sql(hora_cierre, "18:00:00")
        comida_ini, comida_fin = _calcular_comida(ap_sql, ci_sql)
        estilistas_n = max(1, min(20, int(estilistas_activos or 2)))
        en_comida = 1 if estilistas_n >= 2 else 0

        filas_plantilla = [
            {
                "organizacion_id": org_id,
                "sucursal_id": suc_id,
                "dia_semana": dia_num,
                "nombre_dia": dia_nom,
                "activo": activo,
                "hora_apertura": ap_sql,
                "hora_cierre": ci_sql,
                "estilistas_activos": estilistas_n,
                "comida_inicio": comida_ini,
                "comida_fin": comida_fin,
                "estilistas_en_comida": en_comida,
            }
            for dia_num, dia_nom, activo in DIAS_SEMANA_DEFAULT
        ]
        dias_creados = 0
        try:
            plantilla_res = (
                db.table("agenda_plantilla_semanal").insert(filas_plantilla).execute()
            )
            dias_creados = len(plantilla_res.data or [])
            if strict and dias_creados < 7:
                raise RuntimeError("No se pudo crear la plantilla semanal completa de 7 días.")
        except Exception:
            if strict:
                raise

        # 4. Catálogo inicial de servicios base
        servicios_base = [
            {
                "organizacion_id": org_id,
                "sucursal_id": suc_id,
                "nombre": srv["nombre"],
                "duracion_minutos": srv["duracion_minutos"],
                "precio_base": srv["precio_base"],
                "activo": True,
            }
            for srv in SERVICIOS_BASE_DEFAULT
        ]
        servicios_creados = 0
        try:
            srv_res = db.table("servicios_catalogo").insert(servicios_base).execute()
            servicios_creados = len(srv_res.data or [])
            if strict and servicios_creados < len(SERVICIOS_BASE_DEFAULT):
                raise RuntimeError("No se pudo crear el catálogo inicial de servicios.")
        except Exception:
            if strict:
                raise

        return {
            "usuario": usuario_creado,
            "agenda_config_creada": agenda_config_creada,
            "dias_horario_creados": dias_creados,
            "servicios_base_creados": servicios_creados,
        }

    @staticmethod
    def aprovisionar_nuevo_tenant(
        db: Client,
        *,
        nombre_estetica: str,
        email_propietario: str,
        password_plano: str,
        plan: str = "Freemium",
        nombre_sucursal: str = "Sucursal Matriz",
        direccion_sucursal: str = "",
        telefono_sucursal: str = "",
        nombre_dueno: str = "Administrador Principal",
        pin_dueno: str = "1234",
        hora_apertura: str = "09:00",
        hora_cierre: str = "18:00",
        estilistas_iniciales: int = 2,
        max_sucursales_override: Optional[int] = None,
        max_usuarios_override: Optional[int] = None,
        max_clientes_override: Optional[int] = None,
        origen: str = "self_service",
        acepta_terminos: bool = True,
        duplicate_status_code: int = 409,
    ) -> Dict[str, Any]:
        """
        Aprovisiona un tenant completo en furgo.mx dentro de un flujo atómico con rollback:
        `organizaciones` -> `sucursales` -> `usuarios_crm` (Dueño) -> `agenda_config`
        -> `agenda_plantilla_semanal` (7 días) -> `servicios_catalogo` (3 servicios) -> auditoría.
        """
        inicio_perf = time.perf_counter()

        plan_norm = normalizar_nombre_plan(plan or "Freemium")
        if plan_norm not in PLANES_CUOTAS:
            raise HTTPException(
                status_code=400,
                detail=f"Plan '{plan}' no reconocido en el catálogo de furgo.mx.",
            )
        plan_cfg = PLANES_CUOTAS[plan_norm]

        max_suc = (
            int(max_sucursales_override)
            if max_sucursales_override is not None
            else int(plan_cfg["max_sucursales"])
        )
        max_usr = (
            int(max_usuarios_override)
            if max_usuarios_override is not None
            else int(plan_cfg["max_usuarios"])
        )
        max_cli = (
            int(max_clientes_override)
            if max_clientes_override is not None
            else int(plan_cfg["max_clientes"])
        )

        email_prop = email_propietario.strip().lower()
        existing_email = (
            db.table("organizaciones")
            .select("id, nombre")
            .ilike("email_propietario", email_prop)
            .limit(1)
            .execute()
        )
        if existing_email.data:
            if duplicate_status_code == 409:
                raise HTTPException(
                    status_code=409,
                    detail={
                        "code": "EMAIL_ALREADY_REGISTERED",
                        "field": "email_propietario",
                        "message": (
                            f"El correo {email_prop} ya está registrado en furgo.mx. "
                            "Inicia sesión o utiliza otro correo corporativo."
                        ),
                    },
                )
            raise HTTPException(
                status_code=duplicate_status_code,
                detail=(
                    f"El correo {email_prop} ya está asignado a la organización "
                    f"'{existing_email.data[0]['nombre']}'."
                ),
            )

        pwd_hash = SecurityManager.hash_password(password_plano)
        acepta_terminos_at = (
            datetime.now(timezone.utc).isoformat() if acepta_terminos else None
        )

        org_id = ""
        try:
            # 1. Crear Organización
            org_res = (
                db.table("organizaciones")
                .insert(
                    {
                        "nombre": nombre_estetica.strip(),
                        "plan": plan_norm,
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
                raise RuntimeError("No se pudo crear la organización en la base de datos.")
            nueva_org = org_res.data[0]
            org_id = str(nueva_org["id"])

            # 2. Crear Sucursal Matriz
            suc_res = (
                db.table("sucursales")
                .insert(
                    {
                        "organizacion_id": org_id,
                        "nombre": (nombre_sucursal or "Sucursal Matriz").strip(),
                        "direccion": (direccion_sucursal or "").strip(),
                        "telefono": (telefono_sucursal or "").strip(),
                        "activa": True,
                    }
                )
                .execute()
            )
            if not suc_res.data:
                raise RuntimeError("No se pudo crear la Sucursal Matriz inicial.")
            nueva_sucursal = suc_res.data[0]
            suc_id = str(nueva_sucursal["id"])

            # 3-6. Aprovisionar Dueño, agenda_config, plantilla 7 días y servicios base
            semilla = TenantProvisioningService.aprovisionar_estructura_sucursal(
                db=db,
                org_id=org_id,
                suc_id=suc_id,
                nombre_usuario=nombre_dueno,
                rol_usuario="Dueño",
                pin_usuario=pin_dueno,
                hora_apertura=hora_apertura,
                hora_cierre=hora_cierre,
                estilistas_activos=estilistas_iniciales,
                strict=True,
            )
            usuario_dueno = semilla["usuario"]
        except HTTPException:
            raise
        except Exception as exc:
            if org_id:
                TenantProvisioningService.rollback_tenant(db, org_id)
            raise HTTPException(
                status_code=500,
                detail=(
                    "Error al aprovisionar tu estética canina; se revirtieron todos los cambios "
                    f"para mantener integridad: {exc}"
                ),
            )

        elapsed_ms = round((time.perf_counter() - inicio_perf) * 1000, 2)
        subdominio_slug = TenantProvisioningService.generar_subdominio(nueva_org.get("nombre", ""))

        # 7. Registrar evento de auditoría
        if origen == "self_service":
            accion_audit = "REGISTRO_SELF_SERVICE"
            usuario_audit = usuario_dueno.get("nombre") or nombre_dueno
            rol_audit = "Dueño"
            detalle_audit = (
                f"Alta pública self-service de '{nueva_org['nombre']}' (Plan {plan_norm}) "
                f"con sucursal '{nueva_sucursal.get('nombre')}' en {elapsed_ms} ms "
                f"(términos aceptados: {acepta_terminos_at})"
            )
        else:
            accion_audit = "ONBOARDING_TENANT_1CLICK"
            usuario_audit = "SuperAdmin SaaS"
            rol_audit = "SuperAdmin"
            detalle_audit = (
                f"Organización '{nueva_org['nombre']}' creada con Plan {plan_norm} "
                f"y sucursal '{nueva_sucursal.get('nombre')}' en {elapsed_ms} ms"
            )

        SecurityManager.registrar_auditoria(
            db=db,
            org_id=org_id,
            suc_id=suc_id,
            usuario=usuario_audit,
            rol=rol_audit,
            accion=accion_audit,
            detalle=detalle_audit,
        )

        return {
            "organizacion_raw": nueva_org,
            "organizacion": {k: v for k, v in nueva_org.items() if k != "password_hash"},
            "sucursal_inicial": nueva_sucursal,
            "usuario_dueno_raw": usuario_dueno,
            "usuario_inicial": {k: v for k, v in usuario_dueno.items() if k != "pin"},
            "subdominio": subdominio_slug,
            "portal_url": f"https://{subdominio_slug}.furgo.mx",
            "plan": plan_norm,
            "acepta_terminos_at": acepta_terminos_at,
            "tiempo_aprovisionamiento_ms": elapsed_ms,
            "cumple_sla_10s": elapsed_ms < TenantProvisioningService.SLA_MAX_MS,
            "aprovisionamiento": {
                "organizacion_creada": True,
                "sucursal_creada": True,
                "usuario_dueno_creado": bool(usuario_dueno),
                "agenda_config_creada": bool(semilla["agenda_config_creada"]),
                "dias_horario_creados": int(semilla["dias_horario_creados"]),
                "servicios_base_creados": int(semilla["servicios_base_creados"]),
            },
        }
