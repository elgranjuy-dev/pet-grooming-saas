"""
seed_citas_historicas.py
Genera un historial realista de citas (>= 1 año hacia atrás, por defecto 14 meses)
para TODAS las mascotas de TODOS los clientes de las cuentas ficticias de furgo.mx.

Cada mascota recibe un perfil de frecuencia de visitas distinto (desde muy
estructuradas cada 14/28/42 días hasta muy aleatorias, esporádicas o por rachas
estacionales), combinando baños, cortes completos, cortes de uñas y spa deslanado,
con sus movimientos correspondientes en `caja` y sincronización de `visitas_acumuladas`.

Uso:
  # Poblar cuentas ficticias (@demo.furgo.mx, etc.) en Supabase (idempotente)
  python3 backend/scripts/seed_citas_historicas.py

  # Incluir TODAS las organizaciones existentes en la base de datos local/dev
  python3 backend/scripts/seed_citas_historicas.py --todas

  # Ver simulación sin escribir en Supabase
  python3 backend/scripts/seed_citas_historicas.py --dry-run

  # Borrar citas pasadas previas de las cuentas objetivo y regenerar desde cero
  python3 backend/scripts/seed_citas_historicas.py --reset
"""

from __future__ import annotations

import argparse
import hashlib
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_ROOT_DIR))

from backend.scripts.seed_demo_tenants import DEMO_TENANTS, SERVICIOS_BASE

DOMINIOS_FICTICIOS = (
    "@demo.furgo.mx",
    "@ejemplo.mx",
    "@test.furgo.mx",
    "@example.com",
)
NOMBRES_DEMO = {str(t["nombre"]).strip().lower() for t in DEMO_TENANTS}

HORAS_OPERATIVAS = [9, 10, 11, 12, 13, 15, 16, 17]
METODOS_PAGO = ["Efectivo", "Tarjeta", "Transferencia"]
PESOS_METODO_PAGO = [0.44, 0.36, 0.20]

# 8 perfiles distintos de frecuencia: mezcla equilibrada de estructurados y aleatorios
PERFILES_FRECUENCIA: List[Dict[str, Any]] = [
    {
        "codigo": "reloj_quincenal",
        "grupo": "estructurada",
        "etiqueta": "Muy estructurada (quincenal · 14 días)",
        "cancel_prob": 0.03,
        "noshow_prob": 0.01,
    },
    {
        "codigo": "reloj_mensual",
        "grupo": "estructurada",
        "etiqueta": "Muy estructurada (mensual · 28–30 días)",
        "cancel_prob": 0.04,
        "noshow_prob": 0.01,
    },
    {
        "codigo": "estructurada_6_semanas",
        "grupo": "estructurada",
        "etiqueta": "Estructurada (cada 6 semanas · 42 días)",
        "cancel_prob": 0.05,
        "noshow_prob": 0.02,
    },
    {
        "codigo": "mixta_bano_y_corte",
        "grupo": "estructurada",
        "etiqueta": "Estructurada mixta (baño c/21d, corte c/42d)",
        "cancel_prob": 0.05,
        "noshow_prob": 0.02,
    },
    {
        "codigo": "bimestral_estable",
        "grupo": "estructurada",
        "etiqueta": "Estructurada bimestral (cada 56–63 días)",
        "cancel_prob": 0.05,
        "noshow_prob": 0.02,
    },
    {
        "codigo": "aleatoria_frecuente",
        "grupo": "aleatoria",
        "etiqueta": "Aleatoria frecuente (12–48 días sin patrón fijo)",
        "cancel_prob": 0.09,
        "noshow_prob": 0.05,
    },
    {
        "codigo": "aleatoria_esporadica",
        "grupo": "aleatoria",
        "etiqueta": "Muy aleatoria / esporádica (35–115 días)",
        "cancel_prob": 0.11,
        "noshow_prob": 0.07,
    },
    {
        "codigo": "estacional_rachas",
        "grupo": "aleatoria",
        "etiqueta": "Aleatoria por rachas y temporadas",
        "cancel_prob": 0.08,
        "noshow_prob": 0.05,
    },
]

NOTAS_POR_TIPO: Dict[str, List[str]] = {
    "bano": [
        "Baño completo con secado tibio y cepillado profundo.",
        "Piel en buen estado; se aplicó shampoo suave y limpieza de oídos.",
        "Baño de mantenimiento sin nudos, muy buen comportamiento.",
        "Se reforzó limpieza de patitas y perfume ligero.",
        "Baño rápido y desenredado de orejas y cola.",
    ],
    "corte": [
        "Baño y corte completo conforme a ficha técnica, acabado parejo.",
        "Se rebajó ligeramente el manto y se perfiló carita redonda.",
        "Llegó con algunos nudos en axilas; se desenredó con acondicionador.",
        "Corte higiénico, rebaje general y recorte de uñas incluido.",
        "Excelente comportamiento en mesa; corte limpio y simétrico.",
    ],
    "unas": [
        "Corte de uñas con lima suave y limpieza auricular.",
        "Mantenimiento rápido de uñas, almohadillas y lagrimales.",
        "Uñas recortadas al ras seguro sin molestias.",
    ],
    "spa": [
        "Spa deslanado profundo; se retiró abundante subpelo muerto.",
        "Tratamiento hidratante de manto, deslanado y masaje relajante.",
        "Deslanado de cambio de temporada con mascarilla nutritiva.",
    ],
}

NOTAS_CANCELACION = [
    "Cliente avisó con anticipación por cambio de horario.",
    "Reagendada por lluvia / tráfico.",
    "Dueño pospuso la visita por viaje familiar.",
]


def es_organizacion_ficticia(org: Dict[str, Any]) -> bool:
    """Detecta si una organización pertenece a las cuentas ficticias/demo."""
    email = str(org.get("email_propietario") or "").strip().lower()
    nombre = str(org.get("nombre") or "").strip().lower()
    if any(email.endswith(dom) for dom in DOMINIOS_FICTICIOS):
        return True
    if nombre in NOMBRES_DEMO:
        return True
    return False


def _seed_int(text: str) -> int:
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


def _ajustar_dia_habil(d: date, rng: random.Random) -> date:
    """Evita domingos (weekday == 6) moviendo a sábado o lunes."""
    if d.weekday() == 6:
        return d - timedelta(days=1) if rng.random() < 0.55 else d + timedelta(days=1)
    return d


def _clasificar_servicio(nombre: str) -> str:
    low = nombre.lower()
    if "uña" in low or "una" in low or "oído" in low or "oido" in low:
        return "unas"
    if "spa" in low or "deslan" in low:
        return "spa"
    if "corte" in low:
        return "corte"
    return "bano"


def _catalogo_por_tipo(servicios: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    base = servicios if servicios else list(SERVICIOS_BASE)
    mapa: Dict[str, Dict[str, Any]] = {}
    for s in base:
        tipo = _clasificar_servicio(str(s.get("nombre") or ""))
        if tipo not in mapa:
            mapa[tipo] = {
                "nombre": str(s.get("nombre") or "Baño Básico"),
                "duracion_minutos": int(s.get("duracion_minutos") or 60),
                "precio_base": float(s.get("precio_base") or 350.0),
            }
    # Garantizar las 4 categorías con respaldo limpio
    defaults = {
        "bano": SERVICIOS_BASE[0],
        "corte": SERVICIOS_BASE[1],
        "unas": SERVICIOS_BASE[2],
        "spa": SERVICIOS_BASE[3],
    }
    for k, v in defaults.items():
        mapa.setdefault(k, dict(v))
    return mapa


def _mascota_requiere_corte(mascota: Dict[str, Any]) -> bool:
    raza = str(mascota.get("raza") or "").lower()
    navaja = str(mascota.get("numero_navaja") or "").strip().lower()
    estilo = str(mascota.get("estilo_corte") or "").lower()
    if navaja and navaja not in ("n/a", "na", "ninguna", "-"):
        return True
    palabras_corte = (
        "poodle", "schnauzer", "shih", "malt", "york", "bich", "pomeran",
        "cocker", "west", "terrier", "caniche", "tijera", "osito", "corte",
    )
    return any(p in raza or p in estilo for p in palabras_corte)


def _elegir_perfil_mascota(mascota: Dict[str, Any], pet_index: int) -> Dict[str, Any]:
    """Asigna de forma determinista y balanceada uno de los 8 perfiles de frecuencia."""
    key = f"{mascota.get('id', '')}:{mascota.get('nombre', '')}:{pet_index}"
    rng = random.Random(_seed_int(key))
    # Balancear entre perfiles estructurados y aleatorios usando el índice + hash
    idx = (pet_index + rng.randint(0, len(PERFILES_FRECUENCIA) - 1)) % len(PERFILES_FRECUENCIA)
    return PERFILES_FRECUENCIA[idx]


def _generar_fechas_por_perfil(
    perfil_codigo: str,
    fecha_inicio: date,
    fecha_fin: date,
    rng: random.Random,
) -> List[Tuple[date, int, str]]:
    """
    Devuelve una lista ordenada de tuplas (fecha, hora, tipo_servicio_sugerido)
    dentro de [fecha_inicio, fecha_fin].
    """
    eventos: List[Tuple[date, int, str]] = []
    dia_preferido = rng.choice([0, 1, 2, 3, 4, 5])  # Lun-Sáb
    hora_preferida = rng.choice([9, 10, 11, 12, 15, 16])

    if perfil_codigo == "reloj_quincenal":
        cursor = fecha_inicio + timedelta(days=rng.randint(0, 10))
        # Alinear al día de la semana preferido
        delta_wd = (dia_preferido - cursor.weekday()) % 7
        cursor += timedelta(days=delta_wd)
        visita_num = 0
        while cursor <= fecha_fin:
            jitter = rng.choice([-1, 0, 0, 0, 1])
            d = _ajustar_dia_habil(cursor + timedelta(days=jitter), rng)
            if fecha_inicio <= d <= fecha_fin:
                hora = hora_preferida if rng.random() < 0.8 else rng.choice(HORAS_OPERATIVAS)
                tipo = "corte" if visita_num % 2 == 1 else "bano"
                eventos.append((d, hora, tipo))
                visita_num += 1
            cursor += timedelta(days=14)

    elif perfil_codigo == "reloj_mensual":
        cursor = fecha_inicio + timedelta(days=rng.randint(0, 18))
        delta_wd = (dia_preferido - cursor.weekday()) % 7
        cursor += timedelta(days=delta_wd)
        while cursor <= fecha_fin:
            jitter = rng.choice([-2, -1, 0, 0, 1, 2])
            d = _ajustar_dia_habil(cursor + timedelta(days=jitter), rng)
            if fecha_inicio <= d <= fecha_fin:
                hora = hora_preferida if rng.random() < 0.82 else rng.choice(HORAS_OPERATIVAS)
                tipo = "spa" if d.month in (4, 10) and rng.random() < 0.45 else "corte"
                eventos.append((d, hora, tipo))
            cursor += timedelta(days=28)

    elif perfil_codigo == "estructurada_6_semanas":
        cursor = fecha_inicio + timedelta(days=rng.randint(2, 24))
        while cursor <= fecha_fin:
            jitter = rng.randint(-3, 3)
            d = _ajustar_dia_habil(cursor + timedelta(days=jitter), rng)
            if fecha_inicio <= d <= fecha_fin:
                hora = hora_preferida if rng.random() < 0.72 else rng.choice(HORAS_OPERATIVAS)
                tipo = "spa" if d.month in (3, 4, 9, 10) and rng.random() < 0.5 else "corte"
                eventos.append((d, hora, tipo))
            cursor += timedelta(days=42)

    elif perfil_codigo == "mixta_bano_y_corte":
        cursor = fecha_inicio + timedelta(days=rng.randint(0, 14))
        visita_num = 0
        while cursor <= fecha_fin:
            jitter = rng.randint(-2, 3)
            d = _ajustar_dia_habil(cursor + timedelta(days=jitter), rng)
            if fecha_inicio <= d <= fecha_fin:
                hora = hora_preferida if rng.random() < 0.65 else rng.choice(HORAS_OPERATIVAS)
                if visita_num % 2 == 0:
                    tipo = "corte"
                elif rng.random() < 0.25:
                    tipo = "unas"
                else:
                    tipo = "bano"
                eventos.append((d, hora, tipo))
                visita_num += 1
            cursor += timedelta(days=21)

    elif perfil_codigo == "bimestral_estable":
        cursor = fecha_inicio + timedelta(days=rng.randint(5, 35))
        while cursor <= fecha_fin:
            jitter = rng.randint(-4, 5)
            d = _ajustar_dia_habil(cursor + timedelta(days=jitter), rng)
            if fecha_inicio <= d <= fecha_fin:
                hora = hora_preferida if rng.random() < 0.6 else rng.choice(HORAS_OPERATIVAS)
                tipo = rng.choices(["corte", "bano", "spa"], weights=[0.5, 0.35, 0.15])[0]
                eventos.append((d, hora, tipo))
            cursor += timedelta(days=60)

    elif perfil_codigo == "aleatoria_frecuente":
        cursor = fecha_inicio + timedelta(days=rng.randint(3, 25))
        while cursor <= fecha_fin:
            d = _ajustar_dia_habil(cursor, rng)
            if fecha_inicio <= d <= fecha_fin:
                hora = rng.choice(HORAS_OPERATIVAS)
                tipo = rng.choices(
                    ["bano", "corte", "unas", "spa"],
                    weights=[0.38, 0.36, 0.16, 0.10],
                )[0]
                eventos.append((d, hora, tipo))
            cursor += timedelta(days=rng.randint(12, 48))

    elif perfil_codigo == "aleatoria_esporadica":
        cursor = fecha_inicio + timedelta(days=rng.randint(10, 60))
        while cursor <= fecha_fin:
            d = _ajustar_dia_habil(cursor, rng)
            if fecha_inicio <= d <= fecha_fin:
                hora = rng.choice(HORAS_OPERATIVAS)
                tipo = rng.choices(
                    ["bano", "corte", "spa", "unas"],
                    weights=[0.35, 0.40, 0.15, 0.10],
                )[0]
                eventos.append((d, hora, tipo))
            cursor += timedelta(days=rng.randint(35, 115))

    else:  # estacional_rachas
        cursor = fecha_inicio + timedelta(days=rng.randint(5, 30))
        en_racha = 0
        while cursor <= fecha_fin:
            d = _ajustar_dia_habil(cursor, rng)
            if fecha_inicio <= d <= fecha_fin:
                hora = rng.choice(HORAS_OPERATIVAS)
                # En meses cálidos o decembrinos suele pedir corte/spa
                if d.month in (4, 5, 6, 7, 8, 12):
                    tipo = rng.choices(["corte", "spa", "bano"], weights=[0.5, 0.25, 0.25])[0]
                else:
                    tipo = rng.choices(["bano", "corte", "unas"], weights=[0.5, 0.35, 0.15])[0]
                eventos.append((d, hora, tipo))
            if en_racha > 0:
                en_racha -= 1
                cursor += timedelta(days=rng.randint(16, 26))
            else:
                if rng.random() < 0.55:
                    en_racha = rng.randint(1, 2)
                    cursor += timedelta(days=rng.randint(18, 28))
                else:
                    cursor += timedelta(days=rng.randint(65, 105))

    # Deduplicar por fecha para evitar 2 citas de la misma mascota el mismo día
    vistos: set[date] = set()
    unicos: List[Tuple[date, int, str]] = []
    for d, h, t in sorted(eventos, key=lambda x: (x[0], x[1])):
        if d not in vistos:
            vistos.add(d)
            unicos.append((d, h, t))
    return unicos


def construir_citas_historicas_mascota(
    org_id: str,
    sucursales: List[Dict[str, Any]],
    estilistas_por_sucursal: Dict[str, List[str]],
    servicios_por_sucursal: Dict[str, Dict[str, Dict[str, Any]]],
    mascota: Dict[str, Any],
    pet_index: int,
    fecha_inicio: date,
    fecha_fin: date,
    fechas_existentes: Optional[set[str]] = None,
    ocupacion_slots: Optional[Dict[Tuple[str, str, int], int]] = None,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Construye listas de filas listas para insertar en `citas` y `caja` para una mascota.
    Devuelve (perfil, citas_rows, caja_rows_sin_cita_id_aun_o_enlazadas_por_indice).
    """
    perfil = _elegir_perfil_mascota(mascota, pet_index)
    rng = random.Random(_seed_int(f"hist:{org_id}:{mascota.get('id')}:{perfil['codigo']}"))
    fechas_ya = fechas_existentes or set()
    slots = ocupacion_slots if ocupacion_slots is not None else {}

    suc_primaria = sucursales[pet_index % len(sucursales)]
    requiere_corte = _mascota_requiere_corte(mascota)
    eventos = _generar_fechas_por_perfil(perfil["codigo"], fecha_inicio, fecha_fin, rng)

    citas_rows: List[Dict[str, Any]] = []
    caja_meta: List[Optional[Dict[str, Any]]] = []

    for fecha_d, hora_pref, tipo_sug in eventos:
        fecha_iso_dia = fecha_d.isoformat()
        if fecha_iso_dia in fechas_ya:
            continue

        # 85% en su sucursal habitual, 15% en otra sucursal si la organización es multi-sucursal
        if len(sucursales) > 1 and rng.random() < 0.15:
            suc = rng.choice(sucursales)
        else:
            suc = suc_primaria
        suc_id = str(suc["id"])

        # Buscar un horario sin saturar el mismo bloque en la sucursal
        hora_final = hora_pref
        if slots.get((suc_id, fecha_iso_dia, hora_final), 0) >= 2:
            for cand_h in HORAS_OPERATIVAS:
                if slots.get((suc_id, fecha_iso_dia, cand_h), 0) < 2:
                    hora_final = cand_h
                    break
        slots[(suc_id, fecha_iso_dia, hora_final)] = slots.get((suc_id, fecha_iso_dia, hora_final), 0) + 1

        # Ajustar servicio según características de la mascota (ej. perro de pelo corto pide más baño/spa)
        tipo_final = tipo_sug
        if tipo_final == "corte" and not requiere_corte and rng.random() < 0.65:
            tipo_final = "spa" if rng.random() < 0.35 else "bano"

        cat_suc = servicios_por_sucursal.get(suc_id) or _catalogo_por_tipo([])
        srv = cat_suc.get(tipo_final) or cat_suc["bano"]
        servicio_nombre = str(srv["nombre"])
        duracion = int(srv.get("duracion_minutos") or 60)
        precio_base = float(srv.get("precio_base") or 350.0)
        # Variación sutil realista por tamaño/nudos (-$20 a +$60 redondeado a múltiplos de 10)
        peso = float(mascota.get("peso_kg") or 8.0)
        ajuste_talla = 50.0 if peso >= 18 else (20.0 if peso >= 10 else 0.0)
        variacion = rng.choice([0.0, 0.0, 0.0, 20.0, 30.0, -20.0])
        precio = max(120.0, round(precio_base + ajuste_talla + variacion, 2))

        estilistas = estilistas_por_sucursal.get(suc_id) or ["Estilista Principal"]
        estilista = rng.choice(estilistas)

        fecha_hora = f"{fecha_iso_dia}T{hora_final:02d}:00:00"

        roll = rng.random()
        if roll < perfil["noshow_prob"]:
            estado = "Cancelada"
            notas = "[NO_ASISTIO] [ESTANCIA:No asistió] No se presentó a la cita programada."
            es_completada = False
        elif roll < perfil["noshow_prob"] + perfil["cancel_prob"]:
            estado = "Cancelada"
            notas = f"[ESTANCIA:Cancelada] {rng.choice(NOTAS_CANCELACION)}"
            es_completada = False
        else:
            estado = "Completada"
            nota_txt = rng.choice(NOTAS_POR_TIPO.get(tipo_final, NOTAS_POR_TIPO["bano"]))
            notas = f"[ESTANCIA:Entregada] {nota_txt}"
            es_completada = True

        citas_rows.append(
            {
                "organizacion_id": org_id,
                "sucursal_id": suc_id,
                "mascota_id": str(mascota["id"]),
                "fecha_hora": fecha_hora,
                "servicio": servicio_nombre,
                "duracion_minutos": duracion,
                "estilista": estilista,
                "precio": precio,
                "estado": estado,
                "notas_servicio": notas,
            }
        )

        if es_completada:
            metodo = rng.choices(METODOS_PAGO, weights=PESOS_METODO_PAGO, k=1)[0]
            caja_meta.append(
                {
                    "organizacion_id": org_id,
                    "sucursal_id": suc_id,
                    "concepto": f"Servicio cita: {servicio_nombre}",
                    "monto": precio,
                    "metodo_pago": metodo,
                    "estilista": estilista,
                    "fecha": fecha_hora,
                }
            )
        else:
            caja_meta.append(None)

    return perfil, citas_rows, caja_meta


def _insertar_lotes(db: Any, tabla: str, filas: List[Dict[str, Any]], batch_size: int = 80) -> List[Dict[str, Any]]:
    insertadas: List[Dict[str, Any]] = []
    for i in range(0, len(filas), batch_size):
        chunk = filas[i : i + batch_size]
        res = db.table(tabla).insert(chunk).execute()
        insertadas.extend(res.data or [])
    return insertadas


def seed_citas_historicas(
    db: Any,
    meses: int = 14,
    incluir_todas: bool = False,
    reset: bool = False,
    dry_run: bool = False,
    fecha_referencia: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Genera e inserta citas históricas para todas las mascotas de las cuentas ficticias.
    """
    hoy = fecha_referencia or datetime.now().date()
    fecha_fin = hoy - timedelta(days=2)
    dias_atras = max(365, int(meses * 30.5))
    fecha_inicio = hoy - timedelta(days=dias_atras)

    orgs_all = db.table("organizaciones").select("id, nombre, plan, estado, email_propietario").order("nombre").execute().data or []
    orgs_objetivo = orgs_all if incluir_todas else [o for o in orgs_all if es_organizacion_ficticia(o)]

    resumen: Dict[str, Any] = {
        "fecha_inicio": fecha_inicio.isoformat(),
        "fecha_fin": fecha_fin.isoformat(),
        "organizaciones_procesadas": 0,
        "mascotas_procesadas": 0,
        "mascotas_omitidas_por_idempotencia": 0,
        "citas_generadas": 0,
        "citas_completadas": 0,
        "citas_canceladas_o_noshow": 0,
        "movimientos_caja_generados": 0,
        "ingresos_historicos_mxn": 0.0,
        "distribucion_perfiles": {},
        "detalle_organizaciones": [],
    }

    for org in orgs_objetivo:
        org_id = str(org["id"])
        sucursales = (
            db.table("sucursales")
            .select("id, nombre, activa")
            .eq("organizacion_id", org_id)
            .execute()
            .data
            or []
        )
        if not sucursales:
            continue

        usuarios = (
            db.table("usuarios_crm")
            .select("id, sucursal_id, nombre, rol, activo")
            .eq("organizacion_id", org_id)
            .execute()
            .data
            or []
        )
        servicios_raw = (
            db.table("servicios_catalogo")
            .select("sucursal_id, nombre, duracion_minutos, precio_base, activo")
            .eq("organizacion_id", org_id)
            .execute()
            .data
            or []
        )
        mascotas = (
            db.table("mascotas")
            .select("id, cliente_id, nombre, raza, peso_kg, numero_navaja, estilo_corte, visitas_acumuladas")
            .eq("organizacion_id", org_id)
            .order("nombre")
            .execute()
            .data
            or []
        )
        if not mascotas:
            continue

        # Preparar mapas por sucursal
        estilistas_por_suc: Dict[str, List[str]] = {}
        todos_nombres_staff = [str(u.get("nombre") or "Estilista") for u in usuarios if u.get("activo", True)]
        for s in sucursales:
            sid = str(s["id"])
            est_suc = [
                str(u["nombre"])
                for u in usuarios
                if str(u.get("sucursal_id")) == sid
                and u.get("activo", True)
                and str(u.get("rol") or "").lower() in ("estilista", "dueño", "administrador")
            ]
            if not est_suc:
                est_suc = [
                    str(u["nombre"])
                    for u in usuarios
                    if str(u.get("sucursal_id")) == sid and u.get("activo", True)
                ]
            estilistas_por_suc[sid] = est_suc or todos_nombres_staff or ["Estilista Principal"]

        servicios_por_suc: Dict[str, Dict[str, Dict[str, Any]]] = {}
        for s in sucursales:
            sid = str(s["id"])
            srvs_s = [sv for sv in servicios_raw if str(sv.get("sucursal_id")) == sid and sv.get("activo", True)]
            servicios_por_suc[sid] = _catalogo_por_tipo(srvs_s)

        # Revisar citas existentes de la organización
        citas_existentes = (
            db.table("citas")
            .select("id, mascota_id, fecha_hora, estado")
            .eq("organizacion_id", org_id)
            .execute()
            .data
            or []
        )

        if reset and not dry_run:
            citas_pasadas_ids = [
                str(c["id"])
                for c in citas_existentes
                if str(c.get("fecha_hora") or "")[:10] < hoy.isoformat()
            ]
            for cid in citas_pasadas_ids:
                try:
                    db.table("caja").delete().eq("organizacion_id", org_id).eq("cita_id", cid).execute()
                except Exception:
                    pass
                try:
                    db.table("citas").delete().eq("organizacion_id", org_id).eq("id", cid).execute()
                except Exception:
                    pass
            citas_existentes = [
                c for c in citas_existentes if str(c.get("fecha_hora") or "")[:10] >= hoy.isoformat()
            ]

        citas_por_mascota: Dict[str, List[Dict[str, Any]]] = {}
        for c in citas_existentes:
            mid = str(c.get("mascota_id") or "")
            if mid:
                citas_por_mascota.setdefault(mid, []).append(c)

        hace_30d = (hoy - timedelta(days=30)).isoformat()
        ocupacion_slots: Dict[Tuple[str, str, int], int] = {}

        org_citas_nuevas: List[Dict[str, Any]] = []
        org_caja_meta: List[Optional[Dict[str, Any]]] = []
        mascotas_procesadas_org = 0
        mascotas_omitidas_org = 0
        perfiles_org: List[str] = []

        for idx_m, mascota in enumerate(mascotas):
            mid = str(mascota["id"])
            previas = citas_por_mascota.get(mid, [])
            previas_antiguas = [c for c in previas if str(c.get("fecha_hora") or "")[:10] < hace_30d]

            if not reset and len(previas_antiguas) >= 3:
                mascotas_omitidas_org += 1
                resumen["mascotas_omitidas_por_idempotencia"] += 1
                continue

            fechas_ya = {str(c.get("fecha_hora") or "")[:10] for c in previas}
            perfil, filas_citas, filas_caja_meta = construir_citas_historicas_mascota(
                org_id=org_id,
                sucursales=sucursales,
                estilistas_por_sucursal=estilistas_por_suc,
                servicios_por_sucursal=servicios_por_suc,
                mascota=mascota,
                pet_index=idx_m,
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
                fechas_existentes=fechas_ya,
                ocupacion_slots=ocupacion_slots,
            )

            mascotas_procesadas_org += 1
            resumen["mascotas_procesadas"] += 1
            cod = perfil["codigo"]
            resumen["distribucion_perfiles"][cod] = resumen["distribucion_perfiles"].get(cod, 0) + 1
            perfiles_org.append(f"{mascota.get('nombre')}: {cod} ({len(filas_citas)} citas)")

            org_citas_nuevas.extend(filas_citas)
            org_caja_meta.extend(filas_caja_meta)

        completadas_org = sum(1 for c in org_citas_nuevas if c["estado"] == "Completada")
        canceladas_org = len(org_citas_nuevas) - completadas_org
        ingresos_org = sum(float(m["monto"]) for m in org_caja_meta if m is not None)

        if not dry_run and org_citas_nuevas:
            citas_insertadas = _insertar_lotes(db, "citas", org_citas_nuevas, batch_size=80)
            # Emparejar cita_id insertado con su movimiento de caja
            caja_para_insertar: List[Dict[str, Any]] = []
            for cita_ins, meta in zip(citas_insertadas, org_caja_meta):
                if meta is not None and cita_ins.get("id"):
                    caja_para_insertar.append({**meta, "cita_id": str(cita_ins["id"])})

            if caja_para_insertar:
                try:
                    _insertar_lotes(db, "caja", caja_para_insertar, batch_size=80)
                except Exception:
                    # Respaldo si algún entorno no permite setear `fecha` explícitamente en `caja`
                    sin_fecha = [{k: v for k, v in row.items() if k != "fecha"} for row in caja_para_insertar]
                    _insertar_lotes(db, "caja", sin_fecha, batch_size=80)

            # Sincronizar `visitas_acumuladas` real por mascota
            conteo_por_mascota: Dict[str, int] = {}
            for c in citas_existentes:
                if str(c.get("estado") or "").lower() == "completada":
                    mid = str(c.get("mascota_id") or "")
                    conteo_por_mascota[mid] = conteo_por_mascota.get(mid, 0) + 1
            for c in org_citas_nuevas:
                if c["estado"] == "Completada":
                    mid = str(c["mascota_id"])
                    conteo_por_mascota[mid] = conteo_por_mascota.get(mid, 0) + 1

            for mid, total_vis in conteo_por_mascota.items():
                try:
                    db.table("mascotas").update({"visitas_acumuladas": total_vis}).eq("id", mid).eq("organizacion_id", org_id).execute()
                except Exception:
                    pass

        resumen["organizaciones_procesadas"] += 1
        resumen["citas_generadas"] += len(org_citas_nuevas)
        resumen["citas_completadas"] += completadas_org
        resumen["citas_canceladas_o_noshow"] += canceladas_org
        resumen["movimientos_caja_generados"] += completadas_org
        resumen["ingresos_historicos_mxn"] = round(resumen["ingresos_historicos_mxn"] + ingresos_org, 2)
        resumen["detalle_organizaciones"].append(
            {
                "organizacion": org.get("nombre"),
                "plan": org.get("plan"),
                "mascotas_procesadas": mascotas_procesadas_org,
                "mascotas_omitidas": mascotas_omitidas_org,
                "citas_nuevas": len(org_citas_nuevas),
                "completadas": completadas_org,
                "ingresos_mxn": round(ingresos_org, 2),
                "muestra_perfiles": perfiles_org[:4],
            }
        )

    return resumen


def _imprimir_resumen(resumen: Dict[str, Any], dry_run: bool) -> None:
    modo = "SIMULACIÓN (--dry-run)" if dry_run else "EJECUTADO EN SUPABASE"
    print(f"\n=== Seed Citas Históricas furgo.mx [{modo}] ===")
    print(f"Rango histórico : {resumen['fecha_inicio']} → {resumen['fecha_fin']}")
    print(f"Organizaciones  : {resumen['organizaciones_procesadas']}")
    print(f"Mascotas        : {resumen['mascotas_procesadas']} procesadas ({resumen['mascotas_omitidas_por_idempotencia']} omitidas por ya tener historial)")
    print(
        f"Citas creadas   : {resumen['citas_generadas']} "
        f"(Completadas: {resumen['citas_completadas']} · Canceladas/No Asistió: {resumen['citas_canceladas_o_noshow']})"
    )
    print(f"Caja histórica  : {resumen['movimientos_caja_generados']} movimientos · ${resumen['ingresos_historicos_mxn']:,.2f} MXN")

    if resumen["distribucion_perfiles"]:
        print("\nDistribución de frecuencias por mascota:")
        for cod, cnt in sorted(resumen["distribucion_perfiles"].items()):
            print(f"  - {cod:24s}: {cnt} mascotas")

    print("\nDetalle por estética:")
    for d in resumen["detalle_organizaciones"]:
        print(
            f"  • {d['organizacion']} ({d['plan']}): "
            f"{d['mascotas_procesadas']} mascotas -> {d['citas_nuevas']} citas "
            f"(${d['ingresos_mxn']:,.2f} MXN)"
        )
        for sample in d["muestra_perfiles"]:
            print(f"      · {sample}")
    print()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Genera citas históricas (>= 1 año) con frecuencias variadas para cuentas ficticias de furgo.mx"
    )
    parser.add_argument("--meses", type=int, default=14, help="Meses hacia atrás a poblar (mínimo 12, default 14)")
    parser.add_argument("--todas", action="store_true", help="Incluir TODAS las organizaciones en la BD, no solo @demo.furgo.mx")
    parser.add_argument("--reset", action="store_true", help="Eliminar citas pasadas previas de las cuentas objetivo antes de regenerar")
    parser.add_argument("--dry-run", action="store_true", help="Simular sin escribir en Supabase")
    args = parser.parse_args(argv)

    from backend.core.database import get_db

    db = get_db()
    resumen = seed_citas_historicas(
        db=db,
        meses=max(12, args.meses),
        incluir_todas=args.todas,
        reset=args.reset,
        dry_run=args.dry_run,
    )
    _imprimir_resumen(resumen, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
