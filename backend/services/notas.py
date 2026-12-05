"""
notas.py
Servicio POO de Notas Operativas del Día para furgo.mx:
- Notas Personales (`visibilidad='personal'`): privadas para el resto de perfiles
  (solo su autor puede editarlas o eliminarlas). El perfil `Dueño` tiene visibilidad
  total de supervisión en modo solo lectura sobre todas las notas de la sucursal.
- Notas Públicas (`visibilidad='publica'`): registro permanente e inmutable
  (no editables ni eliminables una vez guardadas). Al crearse, el autor elige
  qué perfiles (`perfiles_visibles`) pueden leerla.

Persiste en Supabase (`notas_operativas`) con respaldo automático local en
`backend/data/notas_operativas.json` si la migración 003 aún no se ha aplicado.
"""

from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import HTTPException

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "notas_operativas.json"
_LOCK = threading.Lock()


def _normalizar_lista_perfiles(raw: Any) -> List[str]:
    if isinstance(raw, list):
        vistos: set[str] = set()
        limpia: List[str] = []
        for item in raw:
            txt = str(item or "").strip()
            if txt and txt.lower() not in vistos:
                vistos.add(txt.lower())
                limpia.append(txt)
        return limpia
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return _normalizar_lista_perfiles(parsed)
        except Exception:
            pass
    return []


def _enriquecer_nota(row: Dict[str, Any], usuario_id: str) -> Dict[str, Any]:
    vis = str(row.get("visibilidad") or "personal").strip().lower()
    es_publica = vis == "publica"
    es_autor = str(row.get("autor_usuario_id") or "") == str(usuario_id)
    perfiles = _normalizar_lista_perfiles(row.get("perfiles_visibles"))
    return {
        "id": str(row.get("id") or ""),
        "organizacion_id": str(row.get("organizacion_id") or ""),
        "sucursal_id": str(row.get("sucursal_id") or ""),
        "fecha_nota": str(row.get("fecha_nota") or "")[:10],
        "autor_usuario_id": str(row.get("autor_usuario_id") or ""),
        "autor_nombre": str(row.get("autor_nombre") or "Usuario"),
        "autor_rol": str(row.get("autor_rol") or ""),
        "visibilidad": "publica" if es_publica else "personal",
        "perfiles_visibles": perfiles if es_publica else [],
        "titulo": str(row.get("titulo") or ""),
        "contenido": str(row.get("contenido") or ""),
        "creado_en": str(row.get("creado_en") or ""),
        "actualizado_en": str(row.get("actualizado_en") or row.get("creado_en") or ""),
        "es_inmutable": es_publica,
        "puede_editar": (not es_publica) and es_autor,
        "puede_eliminar": (not es_publica) and es_autor,
        "es_autor": es_autor,
    }


class NotasOperativasService:
    """Gestor POO de notas personales privadas y notas públicas inmutables por perfil."""

    @staticmethod
    def _leer_fallback() -> List[Dict[str, Any]]:
        with _LOCK:
            if not DATA_FILE.exists():
                return []
            try:
                raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
                return raw if isinstance(raw, list) else []
            except Exception:
                return []

    @staticmethod
    def _guardar_fallback(rows: List[Dict[str, Any]]) -> None:
        with _LOCK:
            DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
            DATA_FILE.write_text(
                json.dumps(rows, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

    @staticmethod
    def _cargar_raw_sucursal(
        db: Any,
        org_id: str,
        suc_id: str,
        fecha_nota: Optional[str] = None,
        fecha_desde: Optional[str] = None,
    ) -> tuple[List[Dict[str, Any]], str]:
        try:
            q = (
                db.table("notas_operativas")
                .select("*")
                .eq("organizacion_id", org_id)
                .eq("sucursal_id", suc_id)
            )
            if fecha_nota:
                q = q.eq("fecha_nota", fecha_nota[:10])
            res = q.order("creado_en", desc=True).execute()
            rows = res.data or []
            if fecha_desde and not fecha_nota:
                rows = [r for r in rows if str(r.get("fecha_nota") or "")[:10] >= fecha_desde[:10]]
            return rows, "supabase"
        except Exception:
            todas = NotasOperativasService._leer_fallback()
            filtradas = [
                r
                for r in todas
                if str(r.get("organizacion_id")) == str(org_id)
                and str(r.get("sucursal_id")) == str(suc_id)
                and (not fecha_nota or str(r.get("fecha_nota") or "")[:10] == fecha_nota[:10])
                and (not fecha_desde or fecha_nota or str(r.get("fecha_nota") or "")[:10] >= fecha_desde[:10])
            ]
            filtradas.sort(key=lambda x: str(x.get("creado_en") or ""), reverse=True)
            return filtradas, "local_fallback"

    @staticmethod
    def _puede_ver_nota(nota: Dict[str, Any], usuario_id: str, rol: str) -> bool:
        rol_low = str(rol or "").strip().lower()
        # El Dueño tiene visibilidad total de auditoría sobre todas las notas (públicas y personales)
        if rol_low == "dueño":
            return True

        vis = str(nota.get("visibilidad") or "personal").strip().lower()
        es_autor = str(nota.get("autor_usuario_id") or "") == str(usuario_id)
        if vis == "personal":
            # Para el resto de perfiles, las notas personales solo las ve su autor
            return es_autor
        # Nota pública: visible para el autor o para cualquier perfil incluido en perfiles_visibles
        if es_autor:
            return True
        perfiles_low = {p.lower() for p in _normalizar_lista_perfiles(nota.get("perfiles_visibles"))}
        if "todos" in perfiles_low:
            return True
        return rol_low in perfiles_low

    @staticmethod
    def listar_notas(
        db: Any,
        org_id: str,
        suc_id: str,
        usuario_id: str,
        rol: str,
        fecha_nota: Optional[str] = None,
        visibilidad: Optional[str] = None,
        rango: Optional[str] = "dia",
    ) -> Dict[str, Any]:
        from datetime import date, timedelta

        fecha_str = (fecha_nota[:10] if fecha_nota and len(fecha_nota) >= 10 else datetime.now().strftime("%Y-%m-%d"))
        rango_norm = str(rango or "dia").strip().lower()
        if rango_norm not in ("dia", "7d", "30d", "todas"):
            rango_norm = "dia"

        filtro_fecha_exacta: Optional[str] = fecha_str if rango_norm == "dia" else None
        filtro_fecha_desde: Optional[str] = None
        if rango_norm in ("7d", "30d"):
            try:
                base_d = date.fromisoformat(fecha_str)
            except ValueError:
                base_d = datetime.now().date()
            dias = 7 if rango_norm == "7d" else 30
            filtro_fecha_desde = (base_d - timedelta(days=dias)).isoformat()

        raw_rows, origen = NotasOperativasService._cargar_raw_sucursal(
            db,
            org_id,
            suc_id,
            fecha_nota=filtro_fecha_exacta,
            fecha_desde=filtro_fecha_desde,
        )

        visibles = [
            _enriquecer_nota(r, usuario_id=usuario_id)
            for r in raw_rows
            if NotasOperativasService._puede_ver_nota(r, usuario_id=usuario_id, rol=rol)
        ]

        total_personales = sum(1 for n in visibles if n["visibilidad"] == "personal")
        total_publicas = sum(1 for n in visibles if n["visibilidad"] == "publica")

        vis_filtro = (visibilidad or "todas").strip().lower()
        if vis_filtro in ("personal", "publica"):
            items = [n for n in visibles if n["visibilidad"] == vis_filtro]
        else:
            items = visibles

        return {
            "fecha_nota": fecha_str,
            "rango": rango_norm,
            "origen": origen,
            "resumen": {
                "total": len(visibles),
                "personales": total_personales,
                "publicas": total_publicas,
            },
            "notas": items,
        }

    @staticmethod
    def crear_nota(
        db: Any,
        org_id: str,
        suc_id: str,
        usuario_id: str,
        usuario_nombre: str,
        rol: str,
        visibilidad: str,
        contenido: str,
        titulo: str = "",
        perfiles_visibles: Optional[List[str]] = None,
        fecha_nota: Optional[str] = None,
    ) -> Dict[str, Any]:
        vis = str(visibilidad or "personal").strip().lower()
        if vis not in ("personal", "publica"):
            raise HTTPException(
                status_code=422,
                detail="La visibilidad de la nota debe ser 'personal' o 'publica'.",
            )

        texto = str(contenido or "").strip()
        if not texto:
            raise HTTPException(status_code=422, detail="El contenido de la nota no puede estar vacío.")

        perfiles_limpios = _normalizar_lista_perfiles(perfiles_visibles) if vis == "publica" else []
        if vis == "publica" and not perfiles_limpios:
            raise HTTPException(
                status_code=422,
                detail="Debes seleccionar al menos un perfil que podrá ver la nota pública.",
            )

        ahora = datetime.now(timezone.utc).isoformat()
        fecha_str = (fecha_nota[:10] if fecha_nota and len(fecha_nota) >= 10 else datetime.now().strftime("%Y-%m-%d"))

        row_insert: Dict[str, Any] = {
            "organizacion_id": org_id,
            "sucursal_id": suc_id,
            "fecha_nota": fecha_str,
            "autor_usuario_id": str(usuario_id),
            "autor_nombre": str(usuario_nombre or "Usuario"),
            "autor_rol": str(rol or ""),
            "visibilidad": vis,
            "perfiles_visibles": perfiles_limpios,
            "titulo": str(titulo or "").strip()[:140],
            "contenido": texto[:4000],
            "creado_en": ahora,
            "actualizado_en": ahora,
        }

        try:
            res = db.table("notas_operativas").insert(row_insert).execute()
            creada = (res.data or [None])[0]
            if not creada:
                raise RuntimeError("Insert vacío en notas_operativas")
            return _enriquecer_nota(creada, usuario_id=usuario_id)
        except HTTPException:
            raise
        except Exception:
            local_row = {**row_insert, "id": str(uuid.uuid4())}
            todas = NotasOperativasService._leer_fallback()
            todas.append(local_row)
            NotasOperativasService._guardar_fallback(todas)
            return _enriquecer_nota(local_row, usuario_id=usuario_id)

    @staticmethod
    def _obtener_nota_por_id(
        db: Any, org_id: str, suc_id: str, nota_id: str
    ) -> tuple[Optional[Dict[str, Any]], str]:
        try:
            res = (
                db.table("notas_operativas")
                .select("*")
                .eq("id", nota_id)
                .eq("organizacion_id", org_id)
                .eq("sucursal_id", suc_id)
                .limit(1)
                .execute()
            )
            row = (res.data or [None])[0]
            return row, "supabase"
        except Exception:
            todas = NotasOperativasService._leer_fallback()
            for r in todas:
                if (
                    str(r.get("id")) == str(nota_id)
                    and str(r.get("organizacion_id")) == str(org_id)
                    and str(r.get("sucursal_id")) == str(suc_id)
                ):
                    return r, "local_fallback"
            return None, "local_fallback"

    @staticmethod
    def actualizar_nota(
        db: Any,
        org_id: str,
        suc_id: str,
        nota_id: str,
        usuario_id: str,
        contenido: str,
        titulo: Optional[str] = None,
    ) -> Dict[str, Any]:
        nota, origen = NotasOperativasService._obtener_nota_por_id(db, org_id, suc_id, nota_id)
        if not nota:
            raise HTTPException(status_code=404, detail="Nota no encontrada.")

        if str(nota.get("visibilidad") or "").lower() == "publica":
            raise HTTPException(
                status_code=403,
                detail="Las notas públicas son permanentes e inmutables y no pueden editarse.",
            )

        if str(nota.get("autor_usuario_id") or "") != str(usuario_id):
            raise HTTPException(
                status_code=403,
                detail="No tienes permiso para editar una nota personal de otro usuario.",
            )

        texto = str(contenido or "").strip()
        if not texto:
            raise HTTPException(status_code=422, detail="El contenido de la nota no puede estar vacío.")

        ahora = datetime.now(timezone.utc).isoformat()
        cambios: Dict[str, Any] = {
            "contenido": texto[:4000],
            "actualizado_en": ahora,
        }
        if titulo is not None:
            cambios["titulo"] = str(titulo).strip()[:140]

        if origen == "supabase":
            res = (
                db.table("notas_operativas")
                .update(cambios)
                .eq("id", nota_id)
                .eq("organizacion_id", org_id)
                .execute()
            )
            actualizada = (res.data or [{**nota, **cambios}])[0]
            return _enriquecer_nota(actualizada, usuario_id=usuario_id)

        todas = NotasOperativasService._leer_fallback()
        actualizada_local = {**nota, **cambios}
        for idx, r in enumerate(todas):
            if str(r.get("id")) == str(nota_id):
                todas[idx] = actualizada_local
                break
        NotasOperativasService._guardar_fallback(todas)
        return _enriquecer_nota(actualizada_local, usuario_id=usuario_id)

    @staticmethod
    def eliminar_nota(
        db: Any,
        org_id: str,
        suc_id: str,
        nota_id: str,
        usuario_id: str,
    ) -> Dict[str, Any]:
        nota, origen = NotasOperativasService._obtener_nota_por_id(db, org_id, suc_id, nota_id)
        if not nota:
            raise HTTPException(status_code=404, detail="Nota no encontrada.")

        if str(nota.get("visibilidad") or "").lower() == "publica":
            raise HTTPException(
                status_code=403,
                detail="Las notas públicas son permanentes y no pueden eliminarse.",
            )

        if str(nota.get("autor_usuario_id") or "") != str(usuario_id):
            raise HTTPException(
                status_code=403,
                detail="No tienes permiso para eliminar una nota personal de otro usuario.",
            )

        if origen == "supabase":
            db.table("notas_operativas").delete().eq("id", nota_id).eq("organizacion_id", org_id).execute()
        else:
            todas = NotasOperativasService._leer_fallback()
            todas = [r for r in todas if str(r.get("id")) != str(nota_id)]
            NotasOperativasService._guardar_fallback(todas)

        return {"status": "ok", "id": str(nota_id), "mensaje": "Nota personal eliminada."}
