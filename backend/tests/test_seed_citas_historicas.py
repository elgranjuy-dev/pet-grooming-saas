from datetime import date
import statistics
from typing import Any, Dict, List

from backend.scripts.seed_citas_historicas import seed_citas_historicas
from backend.scripts.seed_demo_tenants import DEMO_TENANTS, seed_demo_tenants
from backend.tests.test_registro_self_service import FakeRegistroDB


def _crear_db_con_10_tenants_demo() -> FakeRegistroDB:
    db = FakeRegistroDB()
    # Garantizar tablas operativas usadas por seed_demo_tenants y seed_citas_historicas
    for tbl in (
        "clientes",
        "mascotas",
        "citas",
        "caja",
        "inventario",
    ):
        db.tables.setdefault(tbl, [])
    seed_demo_tenants(db, reset=False)
    return db


def test_seed_citas_historicas_puebla_todas_las_cuentas_ficticias_mas_de_un_ano() -> None:
    db = _crear_db_con_10_tenants_demo()

    # Agregar una cuenta real que NO debe tocarse cuando incluir_todas=False
    db.tables["organizaciones"].append(
        {
            "id": "org-real-cliente",
            "nombre": "Estética Real Producción",
            "plan": "Pro",
            "estado": "Activa",
            "email_propietario": "dueno@esteticareal.com",
        }
    )
    db.tables["sucursales"].append(
        {"id": "suc-real-1", "organizacion_id": "org-real-cliente", "nombre": "Matriz", "activa": True}
    )
    db.tables["mascotas"].append(
        {"id": "pet-real-1", "organizacion_id": "org-real-cliente", "cliente_id": "cli-real-1", "nombre": "Sol", "raza": "Mestiza"}
    )

    ref = date(2026, 12, 5)
    resumen = seed_citas_historicas(db, meses=14, incluir_todas=False, reset=False, dry_run=False, fecha_referencia=ref)

    assert resumen["organizaciones_procesadas"] == len(DEMO_TENANTS)
    assert resumen["mascotas_procesadas"] >= 20
    assert resumen["citas_generadas"] >= 200
    assert resumen["citas_completadas"] > 0
    assert resumen["movimientos_caja_generados"] == resumen["citas_completadas"]

    # La cuenta real no fue modificada
    citas_real = [c for c in db.tables["citas"] if c["organizacion_id"] == "org-real-cliente"]
    assert len(citas_real) == 0

    # Verificar rango >= 1 año (365 días), sin domingos, y perfiles estructurados + aleatorios
    fechas = sorted(c["fecha_hora"][:10] for c in db.tables["citas"])
    d_min = date.fromisoformat(fechas[0])
    d_max = date.fromisoformat(fechas[-1])
    assert (d_max - d_min).days >= 365

    for c in db.tables["citas"]:
        assert date.fromisoformat(c["fecha_hora"][:10]).weekday() != 6  # Nunca domingo

    # Deben coexistir perfiles estructurados y aleatorios
    perfiles = resumen["distribucion_perfiles"]
    assert any(k in perfiles for k in ("reloj_quincenal", "reloj_mensual", "estructurada_6_semanas", "mixta_bano_y_corte", "bimestral_estable"))
    assert any(k in perfiles for k in ("aleatoria_frecuente", "aleatoria_esporadica", "estacional_rachas"))

    # Verificar variedad real de intervalos entre visitas por mascota (algunas muy regulares, otras irregulares)
    stdevs: List[float] = []
    citas_por_mascota: Dict[str, List[Dict[str, Any]]] = {}
    for c in db.tables["citas"]:
        citas_por_mascota.setdefault(c["mascota_id"], []).append(c)

    for pet_id, lista in citas_por_mascota.items():
        dias_ord = sorted(date.fromisoformat(x["fecha_hora"][:10]) for x in lista)
        if len(dias_ord) >= 4:
            gaps = [(dias_ord[i] - dias_ord[i - 1]).days for i in range(1, len(dias_ord))]
            stdevs.append(statistics.pstdev(gaps))

    assert min(stdevs) < 5.0  # Al menos una mascota muy estructurada
    assert max(stdevs) > 10.0  # Al menos una mascota bastante aleatoria

    # Verificar sincronización exacta de visitas_acumuladas y vínculo 1-a-1 en caja
    citas_comp_por_pet: Dict[str, int] = {}
    for c in db.tables["citas"]:
        if c["estado"] == "Completada":
            citas_comp_por_pet[c["mascota_id"]] = citas_comp_por_pet.get(c["mascota_id"], 0) + 1

    for m in db.tables["mascotas"]:
        if m["organizacion_id"] == "org-real-cliente":
            continue
        assert int(m.get("visitas_acumuladas") or 0) == citas_comp_por_pet.get(m["id"], 0)

    assert len(db.tables["caja"]) == resumen["citas_completadas"]
    assert all(mov.get("cita_id") for mov in db.tables["caja"])


def test_seed_citas_historicas_es_idempotente_y_soporta_reset() -> None:
    db = _crear_db_con_10_tenants_demo()
    ref = date(2026, 12, 5)

    r1 = seed_citas_historicas(db, meses=14, fecha_referencia=ref)
    total_inicial = len(db.tables["citas"])
    assert total_inicial == r1["citas_generadas"]

    # Segunda corrida sin --reset no debe duplicar citas
    r2 = seed_citas_historicas(db, meses=14, fecha_referencia=ref)
    assert r2["citas_generadas"] == 0
    assert len(db.tables["citas"]) == total_inicial

    # Corrida con reset=True reemplaza limpiamente el historial sin dejar huérfanos
    r3 = seed_citas_historicas(db, meses=14, reset=True, fecha_referencia=ref)
    assert r3["citas_generadas"] == total_inicial
    assert len(db.tables["citas"]) == total_inicial
    assert len(db.tables["caja"]) == r3["citas_completadas"]
