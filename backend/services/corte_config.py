"""
corte_config.py
Servicio POO de configuración del modo de Corte de Caja por sucursal:
- 'abierto': muestra efectivo esperado, tarjeta, transferencias y diferencia en vivo.
- 'ciego_reconteo' (Recomendado): oculta efectivo esperado al cajero; en 1er intento con
  diferencia pide reconteo sin revelar monto; en 2do intento muestra faltante (si falta)
  para aclaración y audita todo (incluidos sobrantes) exclusivamente para el Dueño.
- 'ciego_total': nunca muestra totales esperados ni diferencias al cajero; registra
  la comparativa completa en bitácora para auditoría del Dueño.

Persiste en `agenda_config` (si migración 004 está aplicada) con respaldo automático
en `backend/data/corte_caja_config.json`.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Dict
from fastapi import HTTPException

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "corte_caja_config.json"
_LOCK = threading.Lock()

MODOS_CORTE_VALIDOS = {
    "abierto": {
        "codigo": "abierto",
        "nombre": "Corte Abierto",
        "descripcion": "El colaborador ve el efectivo esperado, tarjeta, transferencias y diferencia antes de cerrar.",
    },
    "ciego_reconteo": {
        "codigo": "ciego_reconteo",
        "nombre": "Corte Ciego con Reconteo y Aviso (Recomendado)",
        "descripcion": "Oculta totales esperados antes de contar. Si hay diferencia pide reconteo (1 intento) y en el 2do intento avisa faltantes al cajero y audita todo al Dueño.",
    },
    "ciego_total": {
        "codigo": "ciego_total",
        "nombre": "Corte 100% Ciego",
        "descripcion": "Nunca muestra totales esperados ni diferencias al colaborador; solo el Dueño revisa faltantes/sobrantes en bitácora.",
    },
}

DEFAULT_MODO_CORTE = "ciego_reconteo"
DEFAULT_TOLERANCIA = 5.0


class CorteCajaConfigService:
    """Gestiona la configuración del tipo de corte de caja por organización y sucursal."""

    @staticmethod
    def _leer_fallback() -> Dict[str, Dict[str, Any]]:
        with _LOCK:
            if not DATA_FILE.exists():
                return {}
            try:
                raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
                return raw if isinstance(raw, dict) else {}
            except Exception:
                return {}

    @staticmethod
    def _guardar_fallback(data: Dict[str, Dict[str, Any]]) -> None:
        with _LOCK:
            DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
            DATA_FILE.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

    @staticmethod
    def _key(org_id: str, suc_id: str) -> str:
        return f"{org_id}:{suc_id}"

    @staticmethod
    def obtener_config(db: Any, org_id: str, suc_id: str) -> Dict[str, Any]:
        modo = DEFAULT_MODO_CORTE
        tolerancia = DEFAULT_TOLERANCIA
        origen = "default"

        try:
            res = (
                db.table("agenda_config")
                .select("*")
                .eq("organizacion_id", org_id)
                .eq("sucursal_id", suc_id)
                .limit(1)
                .execute()
            )
            row = (res.data or [None])[0]
            if row and row.get("modo_corte_caja") in MODOS_CORTE_VALIDOS:
                modo = str(row["modo_corte_caja"])
                tolerancia = float(row.get("tolerancia_corte") if row.get("tolerancia_corte") is not None else DEFAULT_TOLERANCIA)
                origen = "supabase"
        except Exception:
            pass

        if origen == "default":
            fb = CorteCajaConfigService._leer_fallback().get(CorteCajaConfigService._key(org_id, suc_id))
            if fb and fb.get("modo_corte_caja") in MODOS_CORTE_VALIDOS:
                modo = str(fb["modo_corte_caja"])
                tolerancia = float(fb.get("tolerancia_corte", DEFAULT_TOLERANCIA))
                origen = "local_fallback"

        meta = MODOS_CORTE_VALIDOS[modo]
        return {
            "organizacion_id": org_id,
            "sucursal_id": suc_id,
            "modo_corte_caja": modo,
            "tolerancia_corte": round(max(0.0, tolerancia), 2),
            "nombre_modo": meta["nombre"],
            "descripcion_modo": meta["descripcion"],
            "modos_disponibles": list(MODOS_CORTE_VALIDOS.values()),
            "origen": origen,
        }

    @staticmethod
    def actualizar_config(
        db: Any,
        org_id: str,
        suc_id: str,
        modo_corte_caja: str,
        tolerancia_corte: float = DEFAULT_TOLERANCIA,
    ) -> Dict[str, Any]:
        modo = str(modo_corte_caja or "").strip().lower()
        if modo not in MODOS_CORTE_VALIDOS:
            raise HTTPException(
                status_code=422,
                detail="Modo de corte inválido. Usa 'abierto', 'ciego_reconteo' o 'ciego_total'.",
            )
        tol = round(max(0.0, min(500.0, float(tolerancia_corte or 0.0))), 2)

        guardado_db = False
        try:
            exist = (
                db.table("agenda_config")
                .select("sucursal_id")
                .eq("organizacion_id", org_id)
                .eq("sucursal_id", suc_id)
                .limit(1)
                .execute()
                .data
                or []
            )
            if exist:
                db.table("agenda_config").update(
                    {"modo_corte_caja": modo, "tolerancia_corte": tol}
                ).eq("organizacion_id", org_id).eq("sucursal_id", suc_id).execute()
            else:
                db.table("agenda_config").insert(
                    {
                        "organizacion_id": org_id,
                        "sucursal_id": suc_id,
                        "modo_asignacion": "global",
                        "intervalo_minutos": 60,
                        "modo_corte_caja": modo,
                        "tolerancia_corte": tol,
                    }
                ).execute()
            guardado_db = True
        except Exception:
            guardado_db = False

        # Sincronizar respaldo local siempre para entornos sin migración 004
        fb_all = CorteCajaConfigService._leer_fallback()
        fb_all[CorteCajaConfigService._key(org_id, suc_id)] = {
            "modo_corte_caja": modo,
            "tolerancia_corte": tol,
        }
        CorteCajaConfigService._guardar_fallback(fb_all)

        meta = MODOS_CORTE_VALIDOS[modo]
        return {
            "organizacion_id": org_id,
            "sucursal_id": suc_id,
            "modo_corte_caja": modo,
            "tolerancia_corte": tol,
            "nombre_modo": meta["nombre"],
            "descripcion_modo": meta["descripcion"],
            "modos_disponibles": list(MODOS_CORTE_VALIDOS.values()),
            "origen": "supabase" if guardado_db else "local_fallback",
        }
