from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import HTTPException
from supabase import Client
from backend.services.cuotas import normalizar_nombre_plan


IVA_MX_PCT = 16

PLAN_NOMBRE_A_CODIGO: Dict[str, str] = {
    "Freemium": "freemium",
    "Básico": "basico",
    "Pro": "pro",
    "Enterprise": "enterprise",
}

DEFAULT_PLANES_CATALOGO: List[Dict[str, Any]] = [
    {
        "codigo": "freemium",
        "nombre": "Freemium",
        "descripcion": "Ideal para iniciar tu estética canina sin costo fijo (incluye espacios publicitarios).",
        "moneda": "MXN",
        "precio_mensual": 0.0,
        "precio_anual": 0.0,
        "descuento_anual_pct": 0,
        "precio_sucursal_extra": 0.0,
        "incluye_iva": False,
        "es_precio_provisional": True,
        "max_sucursales": 1,
        "max_usuarios": 2,
        "max_clientes": 100,
        "tiene_anuncios": True,
        "destacado": False,
        "caracteristicas": [
            "1 sucursal operativa",
            "Hasta 2 usuarios con PIN",
            "Hasta 100 clientes y expedientes caninos",
            "Agenda, caja e inventario base",
            "Incluye anuncios de Google AdSense",
        ],
        "orden": 1,
        "activo": True,
    },
    {
        "codigo": "basico",
        "nombre": "Básico",
        "descripcion": "Operación diaria sin anuncios para estéticas independientes en crecimiento.",
        "moneda": "MXN",
        "precio_mensual": 499.0,
        "precio_anual": 4990.0,
        "descuento_anual_pct": 16,
        "precio_sucursal_extra": 299.0,
        "incluye_iva": False,
        "es_precio_provisional": True,
        "max_sucursales": 1,
        "max_usuarios": 5,
        "max_clientes": 500,
        "tiene_anuncios": False,
        "destacado": False,
        "caracteristicas": [
            "Sin anuncios publicitarios",
            "1 sucursal operativa",
            "Hasta 5 colaboradores con roles RBAC",
            "Hasta 500 clientes y expedientes técnicos",
            "Compatible con add-ons WhatsApp y CFDI 4.0",
        ],
        "orden": 2,
        "activo": True,
    },
    {
        "codigo": "pro",
        "nombre": "Pro",
        "descripcion": "Gestión multi-sucursal, equipo ampliado y hasta 5,000 clientes.",
        "moneda": "MXN",
        "precio_mensual": 999.0,
        "precio_anual": 9990.0,
        "descuento_anual_pct": 16,
        "precio_sucursal_extra": 299.0,
        "incluye_iva": False,
        "es_precio_provisional": True,
        "max_sucursales": 5,
        "max_usuarios": 25,
        "max_clientes": 5000,
        "tiene_anuncios": False,
        "destacado": True,
        "caracteristicas": [
            "Sin anuncios publicitarios",
            "Hasta 5 sucursales aisladas",
            "Hasta 25 colaboradores con permisos y autorizaciones remotas",
            "Hasta 5,000 clientes y control de comisiones",
            "Compatible con todos los add-ons",
        ],
        "orden": 3,
        "activo": True,
    },
    {
        "codigo": "enterprise",
        "nombre": "Enterprise",
        "descripcion": "Cadenas y franquicias con operación de alto volumen y soporte prioritario.",
        "moneda": "MXN",
        "precio_mensual": 2499.0,
        "precio_anual": 24990.0,
        "descuento_anual_pct": 16,
        "precio_sucursal_extra": 249.0,
        "incluye_iva": False,
        "es_precio_provisional": True,
        "max_sucursales": 20,
        "max_usuarios": 100,
        "max_clientes": 50000,
        "tiene_anuncios": False,
        "destacado": False,
        "caracteristicas": [
            "Sin anuncios publicitarios",
            "Hasta 20 sucursales",
            "Hasta 100 colaboradores",
            "Hasta 50,000 clientes",
            "Soporte prioritario y onboarding asistido",
        ],
        "orden": 4,
        "activo": True,
    },
]

DEFAULT_ADDONS_CATALOGO: List[Dict[str, Any]] = [
    {
        "codigo": "whatsapp_pack_200",
        "nombre": "WhatsApp Business 200",
        "categoria": "mensajeria",
        "descripcion": "Paquete mensual de recordatorios automáticos de cita y avisos de mascota lista por WhatsApp.",
        "moneda": "MXN",
        "precio_mensual": 149.0,
        "unidad_medida": "mensajes/mes",
        "cantidad_incluida": 200,
        "incluye_iva": False,
        "es_precio_provisional": True,
        "compatible_con_planes": ["Freemium", "Básico", "Pro", "Enterprise"],
        "orden": 1,
        "activo": True,
    },
    {
        "codigo": "whatsapp_pack_500",
        "nombre": "WhatsApp Business 500",
        "categoria": "mensajeria",
        "descripcion": "Paquete de mayor volumen para recordatorios, confirmaciones y campañas de reactivación.",
        "moneda": "MXN",
        "precio_mensual": 299.0,
        "unidad_medida": "mensajes/mes",
        "cantidad_incluida": 500,
        "incluye_iva": False,
        "es_precio_provisional": True,
        "compatible_con_planes": ["Básico", "Pro", "Enterprise"],
        "orden": 2,
        "activo": True,
    },
    {
        "codigo": "cfdi_pack_50",
        "nombre": "Timbrado CFDI 4.0 (50 timbres)",
        "categoria": "facturacion",
        "descripcion": "Emisión de facturas CFDI 4.0 ante el SAT sin amarre a terminal bancaria (efectivo, SPEI o tarjeta).",
        "moneda": "MXN",
        "precio_mensual": 149.0,
        "unidad_medida": "timbres/mes",
        "cantidad_incluida": 50,
        "incluye_iva": False,
        "es_precio_provisional": True,
        "compatible_con_planes": ["Básico", "Pro", "Enterprise"],
        "orden": 3,
        "activo": True,
    },
    {
        "codigo": "cfdi_pack_200",
        "nombre": "Timbrado CFDI 4.0 (200 timbres)",
        "categoria": "facturacion",
        "descripcion": "Paquete ampliado de timbrado electrónico CFDI 4.0 para estéticas con alta facturación.",
        "moneda": "MXN",
        "precio_mensual": 399.0,
        "unidad_medida": "timbres/mes",
        "cantidad_incluida": 200,
        "incluye_iva": False,
        "es_precio_provisional": True,
        "compatible_con_planes": ["Básico", "Pro", "Enterprise"],
        "orden": 4,
        "activo": True,
    },
    {
        "codigo": "sucursal_extra",
        "nombre": "Sucursal Adicional",
        "categoria": "capacidad",
        "descripcion": "Expande tu operación agregando una sucursal adicional independiente sin cambiar de plan.",
        "moneda": "MXN",
        "precio_mensual": 299.0,
        "unidad_medida": "sucursal/mes",
        "cantidad_incluida": 1,
        "incluye_iva": False,
        "es_precio_provisional": True,
        "compatible_con_planes": ["Básico", "Pro", "Enterprise"],
        "orden": 5,
        "activo": True,
    },
]


def _normalizar_plan_row(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "codigo": str(row.get("codigo") or "").strip().lower(),
        "nombre": str(row.get("nombre") or "").strip(),
        "descripcion": str(row.get("descripcion") or ""),
        "moneda": str(row.get("moneda") or "MXN"),
        "precio_mensual": float(row.get("precio_mensual") or 0),
        "precio_anual": float(row.get("precio_anual") or 0),
        "descuento_anual_pct": int(row.get("descuento_anual_pct") or 0),
        "precio_sucursal_extra": float(row.get("precio_sucursal_extra") or 0),
        "incluye_iva": bool(row.get("incluye_iva", False)),
        "es_precio_provisional": bool(row.get("es_precio_provisional", True)),
        "max_sucursales": int(row.get("max_sucursales") or 1),
        "max_usuarios": int(row.get("max_usuarios") or 1),
        "max_clientes": int(row.get("max_clientes") or 1),
        "tiene_anuncios": bool(row.get("tiene_anuncios", False)),
        "destacado": bool(row.get("destacado", False)),
        "caracteristicas": list(row.get("caracteristicas") or []),
        "orden": int(row.get("orden") or 0),
        "activo": bool(row.get("activo", True)),
    }


def _normalizar_addon_row(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "codigo": str(row.get("codigo") or "").strip().lower(),
        "nombre": str(row.get("nombre") or "").strip(),
        "categoria": str(row.get("categoria") or "otro").strip().lower(),
        "descripcion": str(row.get("descripcion") or ""),
        "moneda": str(row.get("moneda") or "MXN"),
        "precio_mensual": float(row.get("precio_mensual") or 0),
        "unidad_medida": str(row.get("unidad_medida") or "paquete/mes"),
        "cantidad_incluida": int(row.get("cantidad_incluida") or 0),
        "incluye_iva": bool(row.get("incluye_iva", False)),
        "es_precio_provisional": bool(row.get("es_precio_provisional", True)),
        "compatible_con_planes": list(row.get("compatible_con_planes") or []),
        "orden": int(row.get("orden") or 0),
        "activo": bool(row.get("activo", True)),
    }


class PlanesService:
    """
    Servicio POO del catálogo dinámico de planes, add-ons y suscripciones de furgo.mx.
    Lee en vivo desde Supabase (`planes_catalogo`, `addons_catalogo`, `suscripciones`,
    `addons_organizacion`) y cae en modo `fallback_referencial` si la migración SQL 001
    aún no ha sido aplicada en la base de datos.
    """

    @staticmethod
    def _consultar_planes(db: Optional[Client], incluir_inactivos: bool = False) -> tuple[List[Dict[str, Any]], str]:
        if db is not None:
            try:
                query = db.table("planes_catalogo").select("*").order("orden")
                if not incluir_inactivos:
                    query = query.eq("activo", True)
                rows = query.execute().data or []
                if rows:
                    return [_normalizar_plan_row(r) for r in rows], "supabase"
            except Exception:
                pass
        defaults = deepcopy(DEFAULT_PLANES_CATALOGO)
        if not incluir_inactivos:
            defaults = [p for p in defaults if p.get("activo", True)]
        defaults.sort(key=lambda item: int(item.get("orden", 0)))
        return [_normalizar_plan_row(p) for p in defaults], "fallback_referencial"

    @staticmethod
    def _consultar_addons(db: Optional[Client], incluir_inactivos: bool = False) -> tuple[List[Dict[str, Any]], str]:
        if db is not None:
            try:
                query = db.table("addons_catalogo").select("*").order("orden")
                if not incluir_inactivos:
                    query = query.eq("activo", True)
                rows = query.execute().data or []
                if rows:
                    return [_normalizar_addon_row(r) for r in rows], "supabase"
            except Exception:
                pass
        defaults = deepcopy(DEFAULT_ADDONS_CATALOGO)
        if not incluir_inactivos:
            defaults = [a for a in defaults if a.get("activo", True)]
        defaults.sort(key=lambda item: int(item.get("orden", 0)))
        return [_normalizar_addon_row(a) for a in defaults], "fallback_referencial"

    @staticmethod
    def obtener_catalogo(
        db: Optional[Client],
        incluir_inactivos: bool = False,
    ) -> Dict[str, Any]:
        planes, origen_planes = PlanesService._consultar_planes(db, incluir_inactivos=incluir_inactivos)
        addons, origen_addons = PlanesService._consultar_addons(db, incluir_inactivos=incluir_inactivos)
        origen = "supabase" if (origen_planes == "supabase" and origen_addons == "supabase") else "fallback_referencial"
        precios_provisionales = any(p.get("es_precio_provisional") for p in planes) or any(
            a.get("es_precio_provisional") for a in addons
        )
        return {
            "status": "ok",
            "moneda": "MXN",
            "iva_pct": IVA_MX_PCT,
            "precios_provisionales": precios_provisionales,
            "origen": origen,
            "planes": planes,
            "addons": addons,
        }

    @staticmethod
    def obtener_suscripcion_organizacion(
        db: Client,
        organizacion_id: str,
    ) -> Dict[str, Any]:
        org_res = db.table("organizaciones").select("*").eq("id", organizacion_id).limit(1).execute()
        if not org_res.data:
            raise HTTPException(status_code=404, detail="Organización no encontrada")
        org = org_res.data[0]
        plan_norm = normalizar_nombre_plan(org.get("plan_nombre"))
        plan_codigo = PLAN_NOMBRE_A_CODIGO.get(plan_norm, "pro")

        suscripcion = None
        origen_suscripcion = "organizaciones"
        try:
            sub_res = (
                db.table("suscripciones")
                .select("*")
                .eq("organizacion_id", organizacion_id)
                .order("created_at", desc=True)
                .limit(1)
                .execute()
            )
            if sub_res.data:
                suscripcion = sub_res.data[0]
                origen_suscripcion = "suscripciones"
        except Exception:
            suscripcion = None

        catalogo = PlanesService.obtener_catalogo(db, incluir_inactivos=False)
        plan_info = next((p for p in catalogo["planes"] if p["codigo"] == plan_codigo), None)

        if not suscripcion:
            estado_org = str(org.get("estado_suscripcion") or org.get("estado") or "activa").strip().lower()
            suscripcion = {
                "id": None,
                "organizacion_id": organizacion_id,
                "plan_codigo": plan_codigo,
                "plan_nombre": plan_norm,
                "estado": "suspendida" if estado_org == "suspendida" else "activa",
                "ciclo_facturacion": "mensual",
                "precio_pactado": float(plan_info["precio_mensual"]) if plan_info else 0.0,
                "moneda": "MXN",
                "sucursales_extra": 0,
                "pasarela": "manual",
                "fecha_inicio": org.get("created_at"),
                "fecha_renovacion": None,
            }

        addons_contratados: List[Dict[str, Any]] = []
        try:
            add_res = (
                db.table("addons_organizacion")
                .select("*")
                .eq("organizacion_id", organizacion_id)
                .order("created_at", desc=True)
                .execute()
            )
            addons_contratados = add_res.data or []
        except Exception:
            addons_contratados = []

        return {
            "status": "ok",
            "organizacion_id": organizacion_id,
            "organizacion_nombre": org.get("nombre") or "Estética Canina",
            "origen_suscripcion": origen_suscripcion,
            "suscripcion": suscripcion,
            "addons_contratados": addons_contratados,
            "catalogo_addons": catalogo["addons"],
            "precios_provisionales": catalogo["precios_provisionales"],
        }

    @staticmethod
    def actualizar_plan_catalogo(
        db: Client,
        codigo: str,
        updates: Dict[str, Any],
    ) -> Dict[str, Any]:
        codigo_norm = str(codigo or "").strip().lower()
        clean_updates = {k: v for k, v in updates.items() if v is not None}
        if not clean_updates:
            raise HTTPException(status_code=400, detail="No se enviaron campos para actualizar")
        clean_updates["updated_at"] = datetime.now(timezone.utc).isoformat()

        try:
            res = db.table("planes_catalogo").update(clean_updates).eq("codigo", codigo_norm).execute()
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=(
                    "La tabla planes_catalogo aún no existe en Supabase. "
                    "Ejecuta backend/scripts/migrations/001_catalogo_planes_suscripciones_addons.sql primero."
                ),
            ) from exc

        if not res.data:
            raise HTTPException(status_code=404, detail=f"Plan '{codigo_norm}' no encontrado en planes_catalogo")
        return _normalizar_plan_row(res.data[0])

    @staticmethod
    def actualizar_addon_catalogo(
        db: Client,
        codigo: str,
        updates: Dict[str, Any],
    ) -> Dict[str, Any]:
        codigo_norm = str(codigo or "").strip().lower()
        clean_updates = {k: v for k, v in updates.items() if v is not None}
        if not clean_updates:
            raise HTTPException(status_code=400, detail="No se enviaron campos para actualizar")
        clean_updates["updated_at"] = datetime.now(timezone.utc).isoformat()

        try:
            res = db.table("addons_catalogo").update(clean_updates).eq("codigo", codigo_norm).execute()
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=(
                    "La tabla addons_catalogo aún no existe en Supabase. "
                    "Ejecuta backend/scripts/migrations/001_catalogo_planes_suscripciones_addons.sql primero."
                ),
            ) from exc

        if not res.data:
            raise HTTPException(status_code=404, detail=f"Add-on '{codigo_norm}' no encontrado en addons_catalogo")
        return _normalizar_addon_row(res.data[0])

    @staticmethod
    def asignar_addon_organizacion(
        db: Client,
        organizacion_id: str,
        addon_codigo: str,
        cantidad_contratada: int = 1,
        estado: str = "activo",
        precio_pactado: Optional[float] = None,
        notas: str = "",
    ) -> Dict[str, Any]:
        org_res = db.table("organizaciones").select("id, nombre").eq("id", organizacion_id).limit(1).execute()
        if not org_res.data:
            raise HTTPException(status_code=404, detail="Organización no encontrada")

        codigo_norm = str(addon_codigo or "").strip().lower()
        catalogo = PlanesService.obtener_catalogo(db, incluir_inactivos=True)
        addon_info = next((a for a in catalogo["addons"] if a["codigo"] == codigo_norm), None)
        if not addon_info:
            raise HTTPException(status_code=404, detail=f"Add-on '{codigo_norm}' no encontrado en catálogo")

        now_iso = datetime.now(timezone.utc).isoformat()
        precio_final = (
            float(precio_pactado)
            if precio_pactado is not None
            else float(addon_info["precio_mensual"]) * int(cantidad_contratada)
        )
        cuota_total = int(addon_info["cantidad_incluida"]) * int(cantidad_contratada)

        payload = {
            "organizacion_id": organizacion_id,
            "addon_codigo": codigo_norm,
            "addon_nombre": addon_info["nombre"],
            "categoria": addon_info["categoria"],
            "estado": estado,
            "cantidad_contratada": int(cantidad_contratada),
            "cuota_incluida": cuota_total,
            "precio_pactado": precio_final,
            "moneda": addon_info.get("moneda", "MXN"),
            "notas": notas or "",
            "updated_at": now_iso,
        }

        try:
            existente = (
                db.table("addons_organizacion")
                .select("id")
                .eq("organizacion_id", organizacion_id)
                .eq("addon_codigo", codigo_norm)
                .limit(1)
                .execute()
            )
            if existente.data:
                addon_id = existente.data[0]["id"]
                res = db.table("addons_organizacion").update(payload).eq("id", addon_id).execute()
            else:
                payload["consumo_periodo"] = 0
                payload["fecha_inicio"] = now_iso
                payload["pasarela"] = "manual"
                res = db.table("addons_organizacion").insert(payload).execute()
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=(
                    "La tabla addons_organizacion aún no existe en Supabase. "
                    "Ejecuta backend/scripts/migrations/001_catalogo_planes_suscripciones_addons.sql primero."
                ),
            ) from exc

        return res.data[0] if res.data else payload
