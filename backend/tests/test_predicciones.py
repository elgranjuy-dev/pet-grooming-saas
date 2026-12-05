import os
from datetime import date, timedelta
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-furgo-predicciones-dashboard-2026-ok")

from backend.core.database import get_db
from backend.core.security import SecurityManager
from backend.main import app
from backend.services.predicciones import PredictionService
from backend.tests.test_registro_self_service import FakeRegistroDB


def test_predicciones_detecta_regular_alternancia_atrasada_irregular_y_omite_ya_agendada() -> None:
    hoy = date(2026, 12, 5)
    clientes = [
        {"id": "c-1", "nombre": "Mariana Vargas", "telefono": "5511223344"},
        {"id": "c-2", "nombre": "Roberto Salinas", "telefono": "5522334455"},
        {"id": "c-3", "nombre": "Claudia Ortiz", "telefono": "5533445566"},
        {"id": "c-4", "nombre": "Jorge Ramírez", "telefono": "5544556677"},
    ]
    mascotas = [
        {"id": "p-regular", "cliente_id": "c-1", "nombre": "Nala", "raza": "Shih Tzu"},
        {"id": "p-atrasada", "cliente_id": "c-2", "nombre": "Thor", "raza": "Bulldog Francés"},
        {"id": "p-irregular", "cliente_id": "c-3", "nombre": "Max", "raza": "Schnauzer"},
        {"id": "p-agendada", "cliente_id": "c-4", "nombre": "Rocky", "raza": "Mestiza"},
    ]

    citas = []
    # 1. Nala: muy regular cada 14 días, alternando Baño Básico y Baño y Corte Completo.
    # Última hace 11 días -> le toca en 3 días (esta_semana) y le toca Baño y Corte Completo!
    for i, dias_atras in enumerate([67, 53, 39, 25, 11]):
        srv = "Baño Básico" if i % 2 == 0 else "Baño y Corte Completo"
        precio = 350.0 if i % 2 == 0 else 550.0
        citas.append(
            {
                "mascota_id": "p-regular",
                "fecha_hora": f"{(hoy - timedelta(days=dias_atras)).isoformat()}T10:00:00",
                "servicio": srv,
                "precio": precio,
                "estado": "Completada",
            }
        )

    # 2. Thor: mensual (cada 28d), última hace 38 días -> atrasada 10 días (vencida)
    for dias_atras in [122, 94, 66, 38]:
        citas.append(
            {
                "mascota_id": "p-atrasada",
                "fecha_hora": f"{(hoy - timedelta(days=dias_atras)).isoformat()}T11:00:00",
                "servicio": "Baño Básico",
                "precio": 360.0,
                "estado": "Completada",
            }
        )

    # 3. Max: muy irregular (gaps 15, 75, 22, 60 -> CV alto => Baja confianza)
    for dias_atras in [207, 192, 117, 95, 35]:
        citas.append(
            {
                "mascota_id": "p-irregular",
                "fecha_hora": f"{(hoy - timedelta(days=dias_atras)).isoformat()}T16:00:00",
                "servicio": "Baño y Corte Completo",
                "precio": 550.0,
                "estado": "Completada",
            }
        )

    # 4. Rocky: ya tiene cita Programada para mañana -> debe omitirse de oportunidades
    for dias_atras in [60, 30]:
        citas.append(
            {
                "mascota_id": "p-agendada",
                "fecha_hora": f"{(hoy - timedelta(days=dias_atras)).isoformat()}T09:00:00",
                "servicio": "Baño Básico",
                "precio": 350.0,
                "estado": "Completada",
            }
        )
    citas.append(
        {
            "mascota_id": "p-agendada",
            "fecha_hora": f"{(hoy + timedelta(days=1)).isoformat()}T09:00:00",
            "servicio": "Baño Básico",
            "precio": 350.0,
            "estado": "Programada",
        }
    )

    res = PredictionService.calcular_predicciones(
        citas_org=citas,
        mascotas=mascotas,
        clientes=clientes,
        fecha_referencia=hoy.isoformat(),
        incluir_telefono_whatsapp=True,
        horizonte_dias=30,
        organizacion_nombre="Patitas Express",
    )

    assert res["resumen"]["ya_agendadas_excluidas"] == 1
    assert res["resumen"]["total_oportunidades"] == 3
    por_pet = {item["mascota_id"]: item for item in res["items"]}

    assert "p-agendada" not in por_pet

    nala = por_pet["p-regular"]
    assert nala["cadencia_dias"] == 14
    assert nala["confianza"] == "Alta"
    assert nala["patron"] == "Muy regular"
    assert nala["urgencia"] == "esta_semana"
    assert nala["dias_para_cita"] == 3
    assert nala["servicio_sugerido"] == "Baño y Corte Completo"
    assert nala["telefono_whatsapp"] == "525511223344"

    thor = por_pet["p-atrasada"]
    assert thor["urgencia"] == "vencida"
    assert thor["dias_para_cita"] == -10
    assert thor["confianza"] == "Alta"

    max_pet = por_pet["p-irregular"]
    assert max_pet["confianza"] == "Baja"
    assert "Irregular" in max_pet["patron"]


def test_dashboard_api_devuelve_predicciones_y_respeta_privacidad_rbac_telefonos() -> None:
    db = FakeRegistroDB()
    for tbl in ("mascotas", "citas", "caja", "inventario"):
        db.tables.setdefault(tbl, [])

    db.tables["organizaciones"].append(
        {"id": "org-1", "nombre": "Blue Paws Roma", "plan": "Pro", "estado": "Activa"}
    )
    db.tables["sucursales"].append(
        {"id": "suc-1", "organizacion_id": "org-1", "nombre": "Sucursal Matriz", "activa": True}
    )
    db.tables["usuarios_crm"].extend(
        [
            {"id": "usr-dueno", "organizacion_id": "org-1", "sucursal_id": "suc-1", "nombre": "Laura", "rol": "Dueño", "pin": "1234", "activo": True},
            {"id": "usr-recep", "organizacion_id": "org-1", "sucursal_id": "suc-1", "nombre": "Ana", "rol": "Recepcionista", "pin": "2222", "activo": True},
        ]
    )
    db.tables["clientes"].append(
        {"id": "cli-1", "organizacion_id": "org-1", "nombre": "Carlos Ruiz", "telefono": "5598765432"}
    )
    db.tables["mascotas"].append(
        {"id": "pet-1", "organizacion_id": "org-1", "cliente_id": "cli-1", "nombre": "Bruno", "raza": "Pug"}
    )
    hoy = date(2026, 12, 5)
    for dias_atras in [58, 44, 30, 16]:
        db.tables["citas"].append(
            {
                "id": f"c-{dias_atras}",
                "organizacion_id": "org-1",
                "sucursal_id": "suc-1",
                "mascota_id": "pet-1",
                "fecha_hora": f"{(hoy - timedelta(days=dias_atras)).isoformat()}T10:00:00",
                "servicio": "Baño Básico",
                "precio": 350.0,
                "estado": "Completada",
            }
        )

    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        # 1. Dueño recibe predicciones y teléfono para WhatsApp 1-clic
        jwt_dueno, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1", sucursal_id="suc-1", usuario_id="usr-dueno", usuario_nombre="Laura", rol="Dueño"
        )
        r_dueno = client.get(
            "/api/dashboard",
            params={"fecha_local": hoy.isoformat()},
            headers={"Authorization": f"Bearer {jwt_dueno}"},
        )
        assert r_dueno.status_code == 200, r_dueno.text
        pred = r_dueno.json()["predicciones_citas"]
        assert pred["resumen"]["total_oportunidades"] == 1
        assert pred["items"][0]["mascota_nombre"] == "Bruno"
        assert pred["items"][0]["telefono_whatsapp"] == "525598765432"
        assert pred["items"][0]["telefono_enmascarado"].endswith("5432")
        assert "Blue Paws Roma" in pred["items"][0]["mensaje_sugerido"]

        # 2. Recepcionista (sin cli_acceso_padron_completo) recibe teléfono enmascarado y SIN telefono_whatsapp
        # (otorgamos dash_acceso_modulo solo si tiene acceso; validamos comportamiento con rol que accede a dashboard sin padrón)
        db.tables["perfiles_permisos"].append(
            {
                "organizacion_id": "org-1",
                "nombre": "Recepcionista",
                "niveles": {
                    "dash_acceso_modulo": "lectura",
                    "cli_acceso_padron_completo": "sin_acceso",
                },
                "permisos": {"ver_dashboard": True},
            }
        )
        jwt_recep, _ = SecurityManager.generar_jwt_sesion(
            org_id="org-1", sucursal_id="suc-1", usuario_id="usr-recep", usuario_nombre="Ana", rol="Recepcionista"
        )
        r_recep = client.get(
            "/api/dashboard",
            params={"fecha_local": hoy.isoformat()},
            headers={"Authorization": f"Bearer {jwt_recep}"},
        )
        assert r_recep.status_code == 200, r_recep.text
        item_recep = r_recep.json()["predicciones_citas"]["items"][0]
        assert item_recep["telefono_whatsapp"] is None
        assert "5598765432" not in r_recep.text
    finally:
        app.dependency_overrides.clear()
