"""
predicciones.py
Motor POO de predicción de próximas citas y retención proactiva de clientes para furgo.mx.

Analiza el historial de citas completadas de cada mascota para estimar:
- Cadencia habitual de visita (mediana combinada con media ponderada de visitas recientes)
- Nivel de regularidad y confianza (Alta / Media / Baja según coeficiente de variación)
- Fecha estimada de próxima cita y urgencia (Atrasada, Esta semana, Próximos 15 días, Próximo mes)
- Servicio sugerido (detectando alternancia Baño / Corte o servicio más frecuente)
- Horario habitual (día de la semana y hora preferida) y ticket promedio recuperable
- Excluye automáticamente mascotas que ya tienen una cita futura Programada
"""

from __future__ import annotations

import re
import statistics
from collections import Counter
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple


DIAS_SEMANA_CORTO = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


def _parse_fecha(iso_str: Optional[str]) -> Optional[date]:
    if not iso_str:
        return None
    s = str(iso_str).strip()
    if len(s) < 10:
        return None
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        return None


def _parse_hora(iso_str: Optional[str]) -> Optional[str]:
    if not iso_str:
        return None
    m = re.search(r"[T\s](\d{2}:\d{2})", str(iso_str))
    return m.group(1) if m else None


def _enmascarar_tel(telefono: Optional[str]) -> str:
    digitos = re.sub(r"\D", "", str(telefono or ""))
    if len(digitos) >= 4:
        return f"•••• ••{digitos[-4:]}"
    return f"•••• {digitos}" if digitos else "Sin teléfono"


def _telefono_whatsapp_mx(telefono: Optional[str]) -> Optional[str]:
    digitos = re.sub(r"\D", "", str(telefono or ""))
    if len(digitos) == 10:
        return f"52{digitos}"
    if len(digitos) in (12, 13) and digitos.startswith("52"):
        return digitos
    return None


def _es_servicio_corte(nombre: str) -> bool:
    low = (nombre or "").lower()
    return "corte" in low and "uña" not in low and "una" not in low


def _predecir_siguiente_servicio(servicios_cronologicos: List[str]) -> str:
    """
    Detecta alternancia (ej. Baño Básico <-> Baño y Corte Completo) en las últimas visitas;
    si no hay alternancia clara, devuelve el servicio más frecuente de la mascota.
    """
    limpios = [s.strip() for s in servicios_cronologicos if s and str(s).strip()]
    if not limpios:
        return "Baño y Corte Completo"
    if len(limpios) >= 3:
        s1, s2, s3 = limpios[-3], limpios[-2], limpios[-1]
        if s1 == s3 and s1 != s2:
            return s2
    if len(limpios) >= 4:
        s0, s1, s2, s3 = limpios[-4], limpios[-3], limpios[-2], limpios[-1]
        if s0 == s2 and s1 == s3 and s0 != s1:
            return s2
    conteo = Counter(limpios)
    return conteo.most_common(1)[0][0]


def _calcular_horario_habitual(fechas_horas: List[Tuple[date, Optional[str]]]) -> Optional[str]:
    if len(fechas_horas) < 2:
        return None
    dias = Counter(d.weekday() for d, _ in fechas_horas)
    horas = Counter(h for _, h in fechas_horas if h)
    dia_top, dia_cnt = dias.most_common(1)[0]
    hora_top = horas.most_common(1)[0][0] if horas else None

    partes: List[str] = []
    if dia_cnt >= max(2, len(fechas_horas) * 0.35):
        partes.append(DIAS_SEMANA_CORTO[dia_top])
    if hora_top:
        partes.append(f"~{hora_top}")
    return " ".join(partes) if partes else None


class PredictionService:
    """Servicio POO de analítica predictiva de recurrencia por mascota."""

    @staticmethod
    def calcular_predicciones(
        citas_org: List[Dict[str, Any]],
        mascotas: List[Dict[str, Any]],
        clientes: List[Dict[str, Any]],
        fecha_referencia: Optional[str] = None,
        incluir_telefono_whatsapp: bool = False,
        horizonte_dias: int = 30,
        organizacion_nombre: str = "furgo.mx",
    ) -> Dict[str, Any]:
        hoy = _parse_fecha(fecha_referencia) or datetime.now().date()
        clientes_por_id = {str(c["id"]): c for c in clientes if c.get("id")}

        # Agrupar citas por mascota (separando completadas pasadas vs programadas futuras)
        completadas_por_pet: Dict[str, List[Dict[str, Any]]] = {}
        mascotas_ya_agendadas: set[str] = set()

        for c in citas_org:
            mid = str(c.get("mascota_id") or "")
            if not mid:
                continue
            estado = str(c.get("estado") or "").strip().lower()
            d_cita = _parse_fecha(c.get("fecha_hora"))
            if not d_cita:
                continue

            if estado == "programada" and d_cita >= hoy:
                mascotas_ya_agendadas.add(mid)
            elif estado == "completada" and d_cita <= hoy:
                completadas_por_pet.setdefault(mid, []).append(c)

        predicciones: List[Dict[str, Any]] = []
        omisiones_ya_agendadas = 0

        for m in mascotas:
            mid = str(m.get("id") or "")
            if not mid:
                continue
            if mid in mascotas_ya_agendadas:
                omisiones_ya_agendadas += 1
                continue

            hist = completadas_por_pet.get(mid, [])
            if not hist:
                continue

            # Ordenar cronológicamente y deduplicar visitas del mismo día
            hist_ordenado: List[Tuple[date, Dict[str, Any]]] = []
            vistos_dias: set[date] = set()
            for row in sorted(hist, key=lambda x: str(x.get("fecha_hora") or "")):
                d = _parse_fecha(row.get("fecha_hora"))
                if d and d not in vistos_dias:
                    vistos_dias.add(d)
                    hist_ordenado.append((d, row))

            if not hist_ordenado:
                continue

            fechas = [d for d, _ in hist_ordenado]
            filas = [r for _, r in hist_ordenado]
            ultima_fecha = fechas[-1]
            dias_desde_ultima = (hoy - ultima_fecha).days
            total_visitas = len(fechas)

            # Cálculo de cadencia y regularidad
            if total_visitas >= 3:
                gaps = [(fechas[i] - fechas[i - 1]).days for i in range(1, total_visitas)]
                gaps_validos = [g for g in gaps if g > 0]
                if not gaps_validos:
                    gaps_validos = [30]

                mediana = float(statistics.median(gaps_validos))
                recientes = gaps_validos[-4:]
                pesos = list(range(1, len(recientes) + 1))
                media_reciente = sum(g * w for g, w in zip(recientes, pesos)) / sum(pesos)
                cadencia_est = max(7.0, min(120.0, 0.5 * mediana + 0.5 * media_reciente))

                mean_all = sum(gaps_validos) / len(gaps_validos)
                stdev_all = statistics.pstdev(gaps_validos) if len(gaps_validos) >= 2 else 0.0
                cv = (stdev_all / mean_all) if mean_all > 0 else 1.0

                if cv <= 0.18:
                    confianza = "Alta"
                    patron = "Muy regular"
                elif cv <= 0.38:
                    confianza = "Media"
                    patron = "Semi-regular"
                else:
                    confianza = "Baja"
                    patron = "Irregular / Estacional"
            elif total_visitas == 2:
                gap = max(14, min(90, (fechas[1] - fechas[0]).days))
                cadencia_est = float(gap)
                confianza = "Media" if gap <= 60 else "Baja"
                patron = "Historial corto"
            else:
                ultimo_srv = str(filas[-1].get("servicio") or "")
                cadencia_est = 30.0 if _es_servicio_corte(ultimo_srv) else 45.0
                confianza = "Baja"
                patron = "1ra visita"

            cadencia_dias = max(7, int(round(cadencia_est)))
            fecha_estimada = ultima_fecha + timedelta(days=cadencia_dias)
            dias_para_cita = (fecha_estimada - hoy).days

            # Solo incluir en el tablero proactivo las que vencieron o caen dentro del horizonte (ej. 30 días)
            if dias_para_cita > horizonte_dias:
                continue

            if dias_para_cita < -3:
                urgencia = "vencida"
                urgencia_label = f"Atrasada {abs(dias_para_cita)} días"
            elif dias_para_cita <= 7:
                urgencia = "esta_semana"
                if dias_para_cita < 0:
                    urgencia_label = f"Tocaba hace {abs(dias_para_cita)}d"
                elif dias_para_cita == 0:
                    urgencia_label = "Toca hoy"
                elif dias_para_cita == 1:
                    urgencia_label = "Toca mañana"
                else:
                    urgencia_label = f"En {dias_para_cita} días"
            elif dias_para_cita <= 15:
                urgencia = "proximos_15"
                urgencia_label = f"En {dias_para_cita} días"
            else:
                urgencia = "proximo_mes"
                urgencia_label = f"En {dias_para_cita} días"

            servicios_hist = [str(r.get("servicio") or "") for r in filas]
            servicio_sugerido = _predecir_siguiente_servicio(servicios_hist)
            precios_hist = [float(r.get("precio") or 0.0) for r in filas if float(r.get("precio") or 0.0) > 0]
            precio_estimado = round(sum(precios_hist) / len(precios_hist), 2) if precios_hist else 350.0
            horario_habitual = _calcular_horario_habitual(
                [(d, _parse_hora(r.get("fecha_hora"))) for d, r in hist_ordenado]
            )

            cliente = clientes_por_id.get(str(m.get("cliente_id") or ""), {})
            cliente_nombre = str(cliente.get("nombre") or "Cliente")
            raw_tel = cliente.get("telefono")
            tel_enmascarado = _enmascarar_tel(raw_tel)
            tel_wa = _telefono_whatsapp_mx(raw_tel) if incluir_telefono_whatsapp else None

            fecha_est_fmt = fecha_estimada.strftime("%d/%m/%Y")
            primer_nombre = cliente_nombre.split()[0] if cliente_nombre.strip() else "Hola"
            mensaje_sugerido = (
                f"¡Hola {primer_nombre}! Te saludamos de {organizacion_nombre} 🐾 "
                f"Notamos que a {m.get('nombre') or 'tu mascota'} ya le toca pronto su "
                f"{servicio_sugerido} (aprox. {fecha_est_fmt}). ¿Te apartamos un lugar?"
            )

            predicciones.append(
                {
                    "mascota_id": mid,
                    "mascota_nombre": str(m.get("nombre") or "Mascota"),
                    "mascota_raza": str(m.get("raza") or ""),
                    "cliente_id": str(cliente.get("id") or m.get("cliente_id") or ""),
                    "cliente_nombre": cliente_nombre,
                    "telefono_enmascarado": tel_enmascarado,
                    "telefono_whatsapp": tel_wa,
                    "total_visitas": total_visitas,
                    "cadencia_dias": cadencia_dias,
                    "patron": patron,
                    "confianza": confianza,
                    "ultima_visita": ultima_fecha.isoformat(),
                    "dias_desde_ultima": dias_desde_ultima,
                    "fecha_estimada": fecha_estimada.isoformat(),
                    "dias_para_cita": dias_para_cita,
                    "urgencia": urgencia,
                    "urgencia_label": urgencia_label,
                    "servicio_sugerido": servicio_sugerido,
                    "precio_estimado": precio_estimado,
                    "horario_habitual": horario_habitual,
                    "mensaje_sugerido": mensaje_sugerido,
                }
            )

        # Priorizar: primero las de esta semana y atrasadas recientes (más recuperables),
        # ordenando por urgencia y cercanía a hoy + confianza
        prioridad_urgencia = {
            "esta_semana": 0,
            "vencida": 1,
            "proximos_15": 2,
            "proximo_mes": 3,
        }
        prioridad_confianza = {"Alta": 0, "Media": 1, "Baja": 2}
        predicciones.sort(
            key=lambda p: (
                prioridad_urgencia.get(p["urgencia"], 9),
                abs(p["dias_para_cita"]) if p["urgencia"] == "vencida" else p["dias_para_cita"],
                prioridad_confianza.get(p["confianza"], 9),
            )
        )

        conteo_vencidas = sum(1 for p in predicciones if p["urgencia"] == "vencida")
        conteo_semana = sum(1 for p in predicciones if p["urgencia"] == "esta_semana")
        conteo_15 = sum(1 for p in predicciones if p["urgencia"] == "proximos_15")
        conteo_mes = sum(1 for p in predicciones if p["urgencia"] == "proximo_mes")
        conteo_regulares = sum(1 for p in predicciones if p["confianza"] == "Alta")
        ingreso_estimado = round(sum(float(p["precio_estimado"]) for p in predicciones), 2)

        return {
            "fecha_referencia": hoy.isoformat(),
            "horizonte_dias": horizonte_dias,
            "resumen": {
                "total_oportunidades": len(predicciones),
                "vencidas": conteo_vencidas,
                "esta_semana": conteo_semana,
                "proximos_15": conteo_15,
                "proximo_mes": conteo_mes,
                "regulares_alta_confianza": conteo_regulares,
                "ya_agendadas_excluidas": omisiones_ya_agendadas,
                "ingreso_estimado_mxn": ingreso_estimado,
            },
            "items": predicciones,
        }
