from typing import Any, Callable, Dict, List, Optional
from fastapi import Depends, Header, HTTPException, Query
from supabase import Client
from backend.core.database import get_db
from backend.core.security import SecurityManager


PLANES_CUOTAS: Dict[str, Dict[str, Any]] = {
    "Freemium": {
        "nombre": "Freemium",
        "precio_mensual": 0,
        "max_sucursales": 1,
        "max_usuarios": 2,
        "max_clientes": 100,
        "descripcion": "Ideal para iniciar tu estética canina sin costo fijo (incluye anuncios).",
        "destacado": False,
    },
    "Básico": {
        "nombre": "Básico",
        "precio_mensual": 499,
        "max_sucursales": 1,
        "max_usuarios": 5,
        "max_clientes": 500,
        "descripcion": "Operación diaria sin anuncios para estéticas independientes en crecimiento.",
        "destacado": False,
    },
    "Pro": {
        "nombre": "Pro",
        "precio_mensual": 999,
        "max_sucursales": 5,
        "max_usuarios": 25,
        "max_clientes": 5000,
        "descripcion": "Gestión multi-sucursal, equipo ampliado y hasta 5,000 clientes.",
        "destacado": True,
    },
    "Enterprise": {
        "nombre": "Enterprise",
        "precio_mensual": 2499,
        "max_sucursales": 20,
        "max_usuarios": 100,
        "max_clientes": 50000,
        "descripcion": "Cadenas y franquicias con operación de alto volumen y soporte prioritario.",
        "destacado": False,
    },
}

ORDEN_PLANES: List[str] = ["Freemium", "Básico", "Pro", "Enterprise"]

RECURSOS_CUOTA: Dict[str, Dict[str, str]] = {
    "sucursales": {
        "tabla": "sucursales",
        "campo_max": "max_sucursales",
        "label": "Sucursales",
        "singular": "sucursal",
        "plural": "sucursales",
    },
    "usuarios": {
        "tabla": "usuarios_crm",
        "campo_max": "max_usuarios",
        "label": "Colaboradores / Usuarios",
        "singular": "colaborador",
        "plural": "colaboradores",
    },
    "clientes": {
        "tabla": "clientes",
        "campo_max": "max_clientes",
        "label": "Clientes",
        "singular": "cliente",
        "plural": "clientes",
    },
}


def normalizar_nombre_plan(plan: Optional[str]) -> str:
    """Normaliza variantes de nombre de plan (ej. 'basico' -> 'Básico', 'freemium' -> 'Freemium')."""
    raw = str(plan or "").strip()
    if not raw:
        return "Pro"
    limpio = (
        raw.lower()
        .replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
    )
    mapa = {
        "freemium": "Freemium",
        "gratis": "Freemium",
        "free": "Freemium",
        "basico": "Básico",
        "basic": "Básico",
        "pro": "Pro",
        "profesional": "Pro",
        "enterprise": "Enterprise",
        "empresarial": "Enterprise",
    }
    return mapa.get(limpio, raw)


class QuotaService:
    """
    Motor de cuotas por plan de furgo.mx.
    Consulta max_sucursales, max_usuarios y max_clientes en `organizaciones`,
    verifica el uso actual del tenant y bloquea altas que excedan la cuota
    vigente con un error HTTP 403 estructurado (code: QUOTA_EXCEEDED).
    """

    @staticmethod
    def obtener_organizacion(db: Client, org_id: str) -> Dict[str, Any]:
        """Obtiene la configuración de plan y límites de una organización."""
        res = (
            db.table("organizaciones")
            .select("id, nombre, plan, estado, max_sucursales, max_usuarios, max_clientes")
            .eq("id", org_id)
            .limit(1)
            .execute()
        )
        if not res.data:
            raise HTTPException(
                status_code=404,
                detail="Organización no encontrada para validar cuotas del plan.",
            )
        return res.data[0]

    @staticmethod
    def obtener_limite_recurso(org: Dict[str, Any], recurso: str) -> int:
        """Devuelve el límite numérico del recurso consultando la organización o el default del plan."""
        cfg_recurso = RECURSOS_CUOTA.get(recurso)
        if not cfg_recurso:
            raise ValueError(f"Recurso de cuota no soportado: {recurso}")

        campo_max = cfg_recurso["campo_max"]
        valor_org = org.get(campo_max)
        if valor_org is not None and str(valor_org).strip() != "":
            try:
                return max(0, int(valor_org))
            except (TypeError, ValueError):
                pass

        plan_norm = normalizar_nombre_plan(org.get("plan"))
        plan_cfg = PLANES_CUOTAS.get(plan_norm, PLANES_CUOTAS["Pro"])
        return int(plan_cfg[campo_max])

    @staticmethod
    def contar_recurso(db: Client, org_id: str, recurso: str) -> int:
        """Cuenta los registros actuales del recurso pertenecientes a la organización."""
        cfg_recurso = RECURSOS_CUOTA.get(recurso)
        if not cfg_recurso:
            raise ValueError(f"Recurso de cuota no soportado: {recurso}")

        tabla = cfg_recurso["tabla"]
        res = (
            db.table(tabla)
            .select("id")
            .eq("organizacion_id", org_id)
            .execute()
        )
        return len(res.data or [])

    @staticmethod
    def sugerir_plan_upgrade(
        plan_actual: str,
        recurso: Optional[str] = None,
        usados: int = 0,
    ) -> Optional[str]:
        """Determina el plan recomendado al cual escalar según el plan vigente y el recurso bloqueado."""
        plan_norm = normalizar_nombre_plan(plan_actual)
        try:
            idx_actual = ORDEN_PLANES.index(plan_norm)
        except ValueError:
            idx_actual = 0

        candidatos = ORDEN_PLANES[idx_actual + 1 :]
        if not candidatos:
            return None

        if recurso and recurso in RECURSOS_CUOTA:
            campo_max = RECURSOS_CUOTA[recurso]["campo_max"]
            for nombre_plan in candidatos:
                if int(PLANES_CUOTAS[nombre_plan][campo_max]) > usados:
                    return nombre_plan

        return candidatos[0]

    @staticmethod
    def construir_catalogo_planes(
        plan_actual: str,
        plan_sugerido: Optional[str] = None,
        db: Optional[Client] = None,
    ) -> List[Dict[str, Any]]:
        """Construye la lista ordenada de planes con banderas de plan actual y recomendado."""
        plan_norm = normalizar_nombre_plan(plan_actual)
        if db is not None:
            try:
                from backend.services.planes import PlanesService

                cat = PlanesService.obtener_catalogo(db, incluir_inactivos=False)
                if cat.get("planes"):
                    return [
                        {
                            "codigo": p["codigo"],
                            "nombre": p["nombre"],
                            "precio_mensual": p["precio_mensual"],
                            "precio_anual": p["precio_anual"],
                            "descuento_anual_pct": p["descuento_anual_pct"],
                            "es_precio_provisional": p["es_precio_provisional"],
                            "max_sucursales": p["max_sucursales"],
                            "max_usuarios": p["max_usuarios"],
                            "max_clientes": p["max_clientes"],
                            "descripcion": p["descripcion"],
                            "es_plan_actual": normalizar_nombre_plan(p["nombre"]) == plan_norm,
                            "es_recomendado": bool(
                                plan_sugerido and normalizar_nombre_plan(p["nombre"]) == plan_sugerido
                            ),
                        }
                        for p in cat["planes"]
                    ]
            except Exception:
                pass

        catalogo: List[Dict[str, Any]] = []
        for nombre_plan in ORDEN_PLANES:
            cfg = PLANES_CUOTAS[nombre_plan]
            catalogo.append(
                {
                    "nombre": cfg["nombre"],
                    "precio_mensual": cfg["precio_mensual"],
                    "es_precio_provisional": True,
                    "max_sucursales": cfg["max_sucursales"],
                    "max_usuarios": cfg["max_usuarios"],
                    "max_clientes": cfg["max_clientes"],
                    "descripcion": cfg["descripcion"],
                    "es_plan_actual": nombre_plan == plan_norm,
                    "es_recomendado": bool(plan_sugerido and nombre_plan == plan_sugerido),
                }
            )
        return catalogo

    @staticmethod
    def _construir_estado_recurso(
        recurso: str,
        usados: int,
        limite: int,
    ) -> Dict[str, Any]:
        cfg = RECURSOS_CUOTA[recurso]
        porcentaje = (
            min(100, round((usados / limite) * 100)) if limite > 0 else 100
        )
        return {
            "recurso": recurso,
            "label": cfg["label"],
            "usados": usados,
            "limite": limite,
            "disponibles": max(0, limite - usados),
            "porcentaje": porcentaje,
            "excedido": usados >= limite,
        }

    @staticmethod
    def obtener_resumen_cuotas(
        db: Client,
        org_id: str,
        org_precargada: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Devuelve el estado consolidado de cuotas (sucursales, usuarios y clientes) de la organización."""
        org = org_precargada or QuotaService.obtener_organizacion(db, org_id)
        plan_actual = normalizar_nombre_plan(org.get("plan"))

        cuotas: Dict[str, Dict[str, Any]] = {}
        recurso_mas_cercano: Optional[str] = None
        usados_mas_cercano = 0
        max_pct = -1

        for recurso in ("sucursales", "usuarios", "clientes"):
            usados = QuotaService.contar_recurso(db, org_id, recurso)
            limite = QuotaService.obtener_limite_recurso(org, recurso)
            estado_rec = QuotaService._construir_estado_recurso(recurso, usados, limite)
            cuotas[recurso] = estado_rec
            if estado_rec["porcentaje"] > max_pct:
                max_pct = estado_rec["porcentaje"]
                recurso_mas_cercano = recurso
                usados_mas_cercano = usados

        plan_sugerido = QuotaService.sugerir_plan_upgrade(
            plan_actual, recurso=recurso_mas_cercano, usados=usados_mas_cercano
        )
        planes_disponibles = QuotaService.construir_catalogo_planes(
            plan_actual, plan_sugerido=plan_sugerido, db=db
        )

        addons_disponibles: List[Dict[str, Any]] = []
        precios_provisionales = True
        try:
            from backend.services.planes import PlanesService

            cat = PlanesService.obtener_catalogo(db, incluir_inactivos=False)
            addons_disponibles = cat.get("addons", [])
            precios_provisionales = bool(cat.get("precios_provisionales", True))
        except Exception:
            pass

        return {
            "organizacion_id": org["id"],
            "organizacion_nombre": org.get("nombre") or "Organización",
            "estado": org.get("estado") or "Activa",
            "plan_actual": plan_actual,
            "plan_sugerido": plan_sugerido,
            "cuotas": cuotas,
            "planes_disponibles": planes_disponibles,
            "addons_disponibles": addons_disponibles,
            "precios_provisionales": precios_provisionales,
        }

    @staticmethod
    def validar_cuota(
        db: Client,
        org_id: str,
        recurso: str,
        incremento: int = 1,
        suc_id: Optional[str] = None,
        usuario_actual: Optional[str] = "Sistema",
        rol_actual: Optional[str] = "Operativo",
    ) -> Dict[str, Any]:
        """
        Verifica si la organización puede crear `incremento` elementos adicionales del `recurso`
        ('sucursales', 'usuarios' o 'clientes').

        Si excede el límite configurado en `organizaciones`, registra auditoría y lanza
        HTTPException 403 con payload JSON estructurado (`code: "QUOTA_EXCEEDED"`).
        """
        if recurso not in RECURSOS_CUOTA:
            raise ValueError(f"Recurso de cuota inválido: {recurso}")

        org = QuotaService.obtener_organizacion(db, org_id)
        plan_actual = normalizar_nombre_plan(org.get("plan"))
        org_nombre = org.get("nombre") or "tu organización"
        limite = QuotaService.obtener_limite_recurso(org, recurso)
        usados = QuotaService.contar_recurso(db, org_id, recurso)

        if usados + max(1, int(incremento)) > limite:
            cfg = RECURSOS_CUOTA[recurso]
            plan_sugerido = QuotaService.sugerir_plan_upgrade(
                plan_actual, recurso=recurso, usados=usados
            )
            resumen = QuotaService.obtener_resumen_cuotas(
                db, org_id, org_precargada=org
            )
            # Reemplazar catálogo con plan_sugerido específico para el recurso bloqueado
            planes_disponibles = QuotaService.construir_catalogo_planes(
                plan_actual, plan_sugerido=plan_sugerido
            )

            etiqueta_cantidad = cfg["singular"] if limite == 1 else cfg["plural"]
            sugerencia_txt = (
                f"Actualiza al plan {plan_sugerido} para ampliar tu capacidad."
                if plan_sugerido
                else "Contacta a soporte de furgo.mx para ampliar una cuota a la medida."
            )
            mensaje = (
                f"Has alcanzado el límite de {limite} {etiqueta_cantidad} "
                f"de tu plan {plan_actual} ({usados}/{limite}). {sugerencia_txt}"
            )

            SecurityManager.registrar_auditoria(
                db=db,
                org_id=org_id,
                suc_id=suc_id,
                usuario=usuario_actual or "Sistema",
                rol=rol_actual or "Operativo",
                accion="CUOTA_EXCEDIDA",
                detalle=f"Bloqueo por límite de {recurso} ({usados}/{limite}) en plan {plan_actual}",
            )

            raise HTTPException(
                status_code=403,
                detail={
                    "code": "QUOTA_EXCEEDED",
                    "error": "Límite de cuota del plan alcanzado",
                    "message": mensaje,
                    "recurso": recurso,
                    "recurso_label": cfg["label"],
                    "organizacion_id": org["id"],
                    "organizacion_nombre": org_nombre,
                    "plan_actual": plan_actual,
                    "plan_sugerido": plan_sugerido,
                    "usados": usados,
                    "limite": limite,
                    "porcentaje": 100,
                    "upgrade_requerido": True,
                    "cuotas_actuales": resumen["cuotas"],
                    "planes_disponibles": planes_disponibles,
                },
            )

        return {
            "permitido": True,
            "recurso": recurso,
            "plan_actual": plan_actual,
            "usados": usados,
            "limite": limite,
            "disponibles": max(0, limite - usados),
        }


def resolver_organizacion_desde_request(
    organizacion_id: Optional[str] = None,
    x_organizacion_id: Optional[str] = None,
    authorization: Optional[str] = None,
) -> Optional[str]:
    """Resuelve organizacion_id desde query/header o JWT Bearer de furgo.mx."""
    if organizacion_id:
        return organizacion_id
    if x_organizacion_id:
        return x_organizacion_id
    if authorization:
        try:
            payload = SecurityManager.verificar_jwt_organizacion(authorization)
            return payload.get("organizacion_id") or payload.get("org_id") or payload.get("sub")
        except Exception:
            return None
    return None


def require_quota(recurso: str) -> Callable[..., Optional[Dict[str, Any]]]:
    """
    Dependencia FastAPI reutilizable para validar cuotas de plan por endpoint
    ('sucursales', 'usuarios' o 'clientes') a partir de headers/query/JWT.
    """

    def _dependency(
        organizacion_id: Optional[str] = Query(default=None),
        x_organizacion_id: Optional[str] = Header(default=None),
        x_sucursal_id: Optional[str] = Header(default=None),
        authorization: Optional[str] = Header(default=None),
        db: Client = Depends(get_db),
    ) -> Optional[Dict[str, Any]]:
        org_id = resolver_organizacion_desde_request(
            organizacion_id=organizacion_id,
            x_organizacion_id=x_organizacion_id,
            authorization=authorization,
        )
        if not org_id:
            return None
        return QuotaService.validar_cuota(
            db=db,
            org_id=org_id,
            recurso=recurso,
            suc_id=x_sucursal_id,
        )

    return _dependency
