import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "autorizaciones_remotas.json"

ACCIONES_SOPORTADAS = {
    "cancelar_cita",
    "revertir_cobro_cita",
    "editar_precio_cita",
    "ajuste_caja",
}


class AutorizacionesService:
    """
    Servicio de Solicitudes de Autorización Remota (Aprobación Online / Celular + OTP).
    Permite que un operador (Cajero, Recepcionista, etc.) solicite aprobación a un
    Dueño o Administrador para acciones sensibles (cancelar cita, revertir cobro, etc.),
    y que el supervisor apruebe o rechace desde su celular o PC con trazabilidad completa.
    """

    DEFAULT_TTL_MINUTES = 30
    SNAPSHOT_ACTION = "AUTORIZACION_SNAPSHOT"

    @staticmethod
    def _leer_archivo() -> Dict[str, List[Dict[str, Any]]]:
        try:
            if DATA_FILE.exists():
                data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
        return {}

    @staticmethod
    def _escribir_archivo(data: Dict[str, List[Dict[str, Any]]]) -> None:
        try:
            DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
            DATA_FILE.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    @classmethod
    def _cargar_org(cls, db: Any, org_id: str) -> List[Dict[str, Any]]:
        store = cls._leer_archivo()
        lista = store.get(org_id)

        if lista is None and db is not None:
            try:
                res = (
                    db.table("bitacora_auditoria")
                    .select("detalle")
                    .eq("organizacion_id", org_id)
                    .eq("accion", cls.SNAPSHOT_ACTION)
                    .order("fecha", desc=True)
                    .limit(1)
                    .execute()
                )
                if res.data and res.data[0].get("detalle"):
                    parsed = json.loads(res.data[0]["detalle"])
                    if isinstance(parsed, list):
                        lista = parsed
                        store[org_id] = lista
                        cls._escribir_archivo(store)
            except Exception:
                pass

        solicitudes = list(lista or [])
        cls._marcar_expiradas(solicitudes)
        return solicitudes

    @classmethod
    def _guardar_org(
        cls,
        db: Any,
        org_id: str,
        sucursal_id: Optional[str],
        solicitudes: List[Dict[str, Any]],
    ) -> None:
        # Conservar las últimas 100 solicitudes por organización para mantener el snapshot compacto
        recortadas = solicitudes[-100:]
        store = cls._leer_archivo()
        store[org_id] = recortadas
        cls._escribir_archivo(store)

        if db is not None:
            try:
                db.table("bitacora_auditoria").insert(
                    {
                        "organizacion_id": org_id,
                        "sucursal_id": sucursal_id,
                        "usuario_nombre": "Sistema",
                        "rol": "Dueño",
                        "accion": cls.SNAPSHOT_ACTION,
                        "detalle": json.dumps(recortadas, ensure_ascii=False),
                    }
                ).execute()
            except Exception:
                pass

    @staticmethod
    def _marcar_expiradas(solicitudes: List[Dict[str, Any]]) -> bool:
        ahora = datetime.now(timezone.utc)
        cambio = False
        for s in solicitudes:
            if s.get("estado") in ("pendiente", "aprobada") and s.get("expira_en"):
                try:
                    exp_dt = datetime.fromisoformat(str(s["expira_en"]).replace("Z", "+00:00"))
                    if exp_dt.tzinfo is None:
                        exp_dt = exp_dt.replace(tzinfo=timezone.utc)
                    if ahora > exp_dt:
                        s["estado"] = "expirada"
                        cambio = True
                except Exception:
                    pass
        return cambio

    @classmethod
    def crear_solicitud(
        cls,
        db: Any,
        org_id: str,
        sucursal_id: str,
        solicitante_id: str,
        solicitante_nombre: str,
        solicitante_rol: str,
        accion: str,
        recurso_id: str,
        motivo: str = "",
        resumen: str = "",
        payload_accion: Optional[Dict[str, Any]] = None,
        ttl_minutes: int = DEFAULT_TTL_MINUTES,
    ) -> Dict[str, Any]:
        accion_limpia = (accion or "cancelar_cita").strip().lower()
        if accion_limpia not in ACCIONES_SOPORTADAS:
            accion_limpia = "cancelar_cita"

        solicitudes = cls._cargar_org(db, org_id)
        ahora = datetime.now(timezone.utc)
        expira_en = ahora + timedelta(minutes=max(5, int(ttl_minutes or cls.DEFAULT_TTL_MINUTES)))

        # Reutilizar si ya hay una solicitud pendiente idéntica para el mismo recurso/acción
        for existente in solicitudes:
            if (
                existente.get("estado") == "pendiente"
                and existente.get("accion") == accion_limpia
                and str(existente.get("recurso_id")) == str(recurso_id)
                and str(existente.get("sucursal_id")) == str(sucursal_id)
            ):
                if motivo:
                    existente["motivo"] = motivo.strip()
                existente["expira_en"] = expira_en.isoformat()
                cls._guardar_org(db, org_id, sucursal_id, solicitudes)
                return existente

        codigo_otp = f"{secrets.randbelow(1000000):06d}"
        nueva: Dict[str, Any] = {
            "id": str(uuid.uuid4()),
            "organizacion_id": org_id,
            "sucursal_id": sucursal_id,
            "accion": accion_limpia,
            "recurso_id": str(recurso_id),
            "motivo": (motivo or "").strip() or "Solicitud de autorización de supervisor",
            "resumen": (resumen or "").strip(),
            "payload_accion": dict(payload_accion or {}),
            "codigo_aprobacion": codigo_otp,
            "estado": "pendiente",  # pendiente | aprobada | rechazada | consumida | expirada
            "solicitante_id": str(solicitante_id),
            "solicitante_nombre": str(solicitante_nombre),
            "solicitante_rol": str(solicitante_rol),
            "creada_en": ahora.isoformat(),
            "expira_en": expira_en.isoformat(),
            "resuelta_en": None,
            "supervisor_id": None,
            "supervisor_nombre": None,
            "supervisor_rol": None,
            "nota_supervisor": "",
        }
        solicitudes.append(nueva)
        cls._guardar_org(db, org_id, sucursal_id, solicitudes)
        return nueva

    @classmethod
    def listar_solicitudes(
        cls,
        db: Any,
        org_id: str,
        solicitante_id: Optional[str] = None,
        solo_pendientes: bool = False,
    ) -> List[Dict[str, Any]]:
        solicitudes = cls._cargar_org(db, org_id)
        resultado = []
        for s in reversed(solicitudes):
            if solicitante_id and str(s.get("solicitante_id")) != str(solicitante_id):
                continue
            if solo_pendientes and s.get("estado") != "pendiente":
                continue
            resultado.append(s)
        return resultado

    @classmethod
    def obtener_por_id(
        cls,
        db: Any,
        org_id: str,
        solicitud_id: str,
    ) -> Optional[Dict[str, Any]]:
        solicitudes = cls._cargar_org(db, org_id)
        return next((s for s in solicitudes if s.get("id") == solicitud_id), None)

    @classmethod
    def resolver_solicitud(
        cls,
        db: Any,
        org_id: str,
        solicitud_id: str,
        decision: str,
        supervisor_id: str,
        supervisor_nombre: str,
        supervisor_rol: str,
        nota_supervisor: str = "",
        marcar_consumida: bool = False,
    ) -> Optional[Dict[str, Any]]:
        solicitudes = cls._cargar_org(db, org_id)
        objetivo = next((s for s in solicitudes if s.get("id") == solicitud_id), None)
        if not objetivo:
            return None

        if objetivo.get("estado") != "pendiente":
            return objetivo

        ahora_iso = datetime.now(timezone.utc).isoformat()
        dec = (decision or "").strip().lower()
        if dec in ("aprobar", "aprobada", "approve"):
            objetivo["estado"] = "consumida" if marcar_consumida else "aprobada"
        else:
            objetivo["estado"] = "rechazada"

        objetivo["resuelta_en"] = ahora_iso
        objetivo["supervisor_id"] = str(supervisor_id)
        objetivo["supervisor_nombre"] = str(supervisor_nombre)
        objetivo["supervisor_rol"] = str(supervisor_rol)
        objetivo["nota_supervisor"] = (nota_supervisor or "").strip()

        cls._guardar_org(db, org_id, objetivo.get("sucursal_id"), solicitudes)
        return objetivo

    @classmethod
    def consumir_autorizacion_aprobada(
        cls,
        db: Any,
        org_id: str,
        recurso_id: str,
        accion: str,
        autorizacion_id: Optional[str] = None,
        codigo_aprobacion: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Valida y consume (single-use) una solicitud previamente aprobada por un supervisor
        para el recurso y acción especificados.
        """
        solicitudes = cls._cargar_org(db, org_id)
        match = None
        for s in reversed(solicitudes):
            if s.get("estado") != "aprobada":
                continue
            if str(s.get("recurso_id")) != str(recurso_id):
                continue
            if accion and s.get("accion") != accion:
                continue
            if autorizacion_id and s.get("id") == str(autorizacion_id).strip():
                match = s
                break
            if codigo_aprobacion and str(s.get("codigo_aprobacion")) == str(codigo_aprobacion).strip():
                match = s
                break

        if not match:
            return None

        match["estado"] = "consumida"
        match["consumida_en"] = datetime.now(timezone.utc).isoformat()
        cls._guardar_org(db, org_id, match.get("sucursal_id"), solicitudes)
        return match
