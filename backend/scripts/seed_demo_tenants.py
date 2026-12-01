"""
seed_demo_tenants.py
Crea 10 empresas (organizaciones) ficticias de ejemplo para furgo.mx en Supabase
cubriendo los 4 planes (Freemium, Básico, Pro y Enterprise), estados Activa/Suspendida,
múltiples sucursales, colaboradores con todos los roles (Dueño, Administrador,
Recepcionista, Cajero, Estilista), clientes, mascotas, agenda y servicios base.

Uso:
  # Insertar en Supabase (usa backend/.env -> SUPABASE_URL y SUPABASE_KEY)
  python3 backend/scripts/seed_demo_tenants.py

  # Ver resumen sin escribir en la base de datos
  python3 backend/scripts/seed_demo_tenants.py --dry-run

  # Eliminar los tenants @demo.furgo.mx existentes y volver a crearlos
  python3 backend/scripts/seed_demo_tenants.py --reset

  # Generar script SQL equivalente listo para Supabase SQL Editor
  python3 backend/scripts/seed_demo_tenants.py --export-sql backend/scripts/seed_demo_tenants.sql
"""

import argparse
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_ROOT_DIR))

from backend.core.security import SecurityManager
from backend.services.cuotas import PLANES_CUOTAS

DEMO_PASSWORD_PLAIN = "furgo2026"
DEMO_PASSWORD_HASH = SecurityManager.hash_password(DEMO_PASSWORD_PLAIN)

DIAS_SEMANA_DEFAULT = [
    (0, "Lunes", True),
    (1, "Martes", True),
    (2, "Miércoles", True),
    (3, "Jueves", True),
    (4, "Viernes", True),
    (5, "Sábado", True),
    (6, "Domingo", False),
]

SERVICIOS_BASE = [
    {"nombre": "Baño Básico", "duracion_minutos": 60, "precio_base": 350.0, "activo": True},
    {"nombre": "Baño y Corte Completo", "duracion_minutos": 90, "precio_base": 550.0, "activo": True},
    {"nombre": "Corte de Uñas y Limpieza de Oídos", "duracion_minutos": 30, "precio_base": 180.0, "activo": True},
    {"nombre": "Spa Deslanado Profundo", "duracion_minutos": 90, "precio_base": 620.0, "activo": True},
]


DEMO_TENANTS: List[Dict[str, Any]] = [
    # ------------------------------------------------------------------
    # 1. FREEMIUM — Activa (Tope de colaboradores 2/2 y sucursales 1/1)
    # ------------------------------------------------------------------
    {
        "nombre": "Patitas Express CDMX",
        "plan": "Freemium",
        "estado": "Activa",
        "max_sucursales": 1,
        "max_usuarios": 2,
        "max_clientes": 100,
        "email_propietario": "patitas.express@demo.furgo.mx",
        "escenario": "Freemium al tope de colaboradores (2/2) y sucursales (1/1)",
        "sucursales": [
            {
                "nombre": "Sucursal Narvarte",
                "direccion": "Av. Universidad 412, Narvarte Poniente, CDMX",
                "telefono": "5510203040",
            }
        ],
        "usuarios": [
            {"sucursal_idx": 0, "nombre": "Sofía Méndez", "rol": "Dueño", "pin": "1234", "activo": True},
            {"sucursal_idx": 0, "nombre": "Diego Paredes", "rol": "Estilista", "pin": "2222", "activo": True},
        ],
        "clientes": [
            {
                "nombre": "Mariana Vargas",
                "telefono": "5511223344",
                "email": "mariana.vargas@ejemplo.mx",
                "notas": "Prefiere citas por la mañana",
                "mascotas": [
                    {"nombre": "Max", "raza": "Schnauzer", "peso_kg": 8.5, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "7F", "tipo_shampoo": "Hipoalergénico", "estilo_corte": "Schnauzer clásico"},
                    {"nombre": "Lola", "raza": "French Poodle", "peso_kg": 5.2, "edad": "2 años", "alergias_medicas": "Perfumes fuertes", "temperamento": "Juguetón", "numero_navaja": "5F", "tipo_shampoo": "Avena", "estilo_corte": "Osito"},
                ],
            },
            {
                "nombre": "Roberto Salinas",
                "telefono": "5522334455",
                "email": "roberto.salinas@ejemplo.mx",
                "notas": "Cliente frecuente quincenal",
                "mascotas": [
                    {"nombre": "Thor", "raza": "Bulldog Francés", "peso_kg": 11.4, "edad": "3 años", "alergias_medicas": "Piel sensible", "temperamento": "Tranquilo", "numero_navaja": "N/A", "tipo_shampoo": "Clorhexidina", "estilo_corte": "Solo baño y pliegues"},
                ],
            },
            {
                "nombre": "Claudia Ortiz",
                "telefono": "5533445566",
                "email": "claudia.ortiz@ejemplo.mx",
                "notas": "Paga con transferencia",
                "mascotas": [
                    {"nombre": "Nala", "raza": "Shih Tzu", "peso_kg": 6.1, "edad": "5 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "4F", "tipo_shampoo": "Sedoso", "estilo_corte": "Cachorro"},
                ],
            },
        ],
    },
    # ------------------------------------------------------------------
    # 2. FREEMIUM — Activa (Tope de clientes 5/5 para probar Modal Upgrade)
    # ------------------------------------------------------------------
    {
        "nombre": "Huellitas del Barrio",
        "plan": "Freemium",
        "estado": "Activa",
        "max_sucursales": 1,
        "max_usuarios": 2,
        "max_clientes": 5,  # Límite demo reducido para disparar 403 QUOTA_EXCEEDED en el alta #6
        "email_propietario": "huellitas.barrio@demo.furgo.mx",
        "escenario": "Freemium al 100% de clientes (5/5) — dispara Modal Upgrade al crear 6to cliente",
        "sucursales": [
            {
                "nombre": "Sucursal Coyoacán",
                "direccion": "Miguel Ángel de Quevedo 680, Coyoacán, CDMX",
                "telefono": "5544556677",
            }
        ],
        "usuarios": [
            {"sucursal_idx": 0, "nombre": "Andrea Lozano", "rol": "Dueño", "pin": "1234", "activo": True},
        ],
        "clientes": [
            {
                "nombre": "Jorge Ramírez",
                "telefono": "5541001101",
                "email": "jorge.ramirez@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Rocky", "raza": "Mestiza", "peso_kg": 14.0, "edad": "6 años", "alergias_medicas": "Ninguna", "temperamento": "Amigable", "numero_navaja": "N/A", "tipo_shampoo": "Antipulgas", "estilo_corte": "Baño y cepillado"},
                ],
            },
            {
                "nombre": "Valeria Campos",
                "telefono": "5541001102",
                "email": "valeria.campos@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Kira", "raza": "Pomerania", "peso_kg": 3.4, "edad": "2 años", "alergias_medicas": "Ninguna", "temperamento": "Nervioso", "numero_navaja": "Tijera", "tipo_shampoo": "Volumen", "estilo_corte": "Boo a tijera"},
                ],
            },
            {
                "nombre": "Héctor Morales",
                "telefono": "5541001103",
                "email": "hector.morales@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Bruno", "raza": "Pug", "peso_kg": 9.2, "edad": "4 años", "alergias_medicas": "Pliegues sensibles", "temperamento": "Dócil", "numero_navaja": "N/A", "tipo_shampoo": "Avena", "estilo_corte": "Deslanado suave"},
                ],
            },
            {
                "nombre": "Patricia Núñez",
                "telefono": "5541001104",
                "email": "patricia.nunez@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Milo", "raza": "Chihuahua", "peso_kg": 2.8, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Tímido", "numero_navaja": "N/A", "tipo_shampoo": "Suave", "estilo_corte": "Baño exprés"},
                    {"nombre": "Coco", "raza": "Chihuahua", "peso_kg": 3.1, "edad": "5 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "N/A", "tipo_shampoo": "Suave", "estilo_corte": "Baño exprés"},
                ],
            },
            {
                "nombre": "Eduardo Vega",
                "telefono": "5541001105",
                "email": "eduardo.vega@ejemplo.mx",
                "notas": "Último cliente dentro de la cuota demo",
                "mascotas": [
                    {"nombre": "Toby", "raza": "Beagle", "peso_kg": 12.5, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Enérgico", "numero_navaja": "N/A", "tipo_shampoo": "Neutro", "estilo_corte": "Baño + uñas"},
                ],
            },
        ],
    },
    # ------------------------------------------------------------------
    # 3. FREEMIUM — Suspendida (Escenario Kill-Switch SaaS)
    # ------------------------------------------------------------------
    {
        "nombre": "Guau & Espuma Boutique",
        "plan": "Freemium",
        "estado": "Suspendida",
        "max_sucursales": 1,
        "max_usuarios": 2,
        "max_clientes": 100,
        "email_propietario": "guau.espuma@demo.furgo.mx",
        "escenario": "Cuenta Suspendida (Kill-Switch activo en login)",
        "sucursales": [
            {
                "nombre": "Sucursal Cholula",
                "direccion": "Av. Morelos 215, San Pedro Cholula, Puebla",
                "telefono": "2223004050",
            }
        ],
        "usuarios": [
            {"sucursal_idx": 0, "nombre": "Fernando Luna", "rol": "Dueño", "pin": "1234", "activo": True},
            {"sucursal_idx": 0, "nombre": "Karla Ríos", "rol": "Estilista", "pin": "3333", "activo": True},
        ],
        "clientes": [
            {
                "nombre": "Lucía Herrera",
                "telefono": "2221112233",
                "email": "lucia.herrera@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Bimba", "raza": "Maltés", "peso_kg": 4.0, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "5F", "tipo_shampoo": "Blanqueador", "estilo_corte": "Redondo"},
                ],
            },
            {
                "nombre": "Óscar Beltrán",
                "telefono": "2224445566",
                "email": "oscar.beltran@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Zeus", "raza": "Husky Siberiano", "peso_kg": 24.5, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Vocal", "numero_navaja": "N/A", "tipo_shampoo": "Deslanador", "estilo_corte": "Deslanado profundo"},
                ],
            },
        ],
    },
    # ------------------------------------------------------------------
    # 4. BÁSICO — Activa (Operación completa con 4 roles distintos)
    # ------------------------------------------------------------------
    {
        "nombre": "Lomitos Felices GDL",
        "plan": "Básico",
        "estado": "Activa",
        "max_sucursales": 1,
        "max_usuarios": 5,
        "max_clientes": 500,
        "email_propietario": "lomitos.gdl@demo.furgo.mx",
        "escenario": "Plan Básico con 4 roles (Dueño, Recepcionista, Cajero, Estilista) y sucursales 1/1",
        "sucursales": [
            {
                "nombre": "Sucursal Providencia",
                "direccion": "Av. Rubén Darío 910, Providencia, Guadalajara, Jal.",
                "telefono": "3336102030",
            }
        ],
        "usuarios": [
            {"sucursal_idx": 0, "nombre": "Paola Castellanos", "rol": "Dueño", "pin": "1234", "activo": True},
            {"sucursal_idx": 0, "nombre": "Daniela Flores", "rol": "Recepcionista", "pin": "2020", "activo": True},
            {"sucursal_idx": 0, "nombre": "Mateo Guzmán", "rol": "Cajero", "pin": "3030", "activo": True},
            {"sucursal_idx": 0, "nombre": "Iván Navarro", "rol": "Estilista", "pin": "4040", "activo": True},
        ],
        "clientes": [
            {
                "nombre": "Gabriela Soto",
                "telefono": "3312001001",
                "email": "gabriela.soto@ejemplo.mx",
                "notas": "Solicita moño rosa",
                "mascotas": [
                    {"nombre": "Frida", "raza": "Yorkshire Terrier", "peso_kg": 3.2, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "7F", "tipo_shampoo": "Sedoso", "estilo_corte": "Cachorro largo"},
                    {"nombre": "Simba", "raza": "Golden Retriever", "peso_kg": 29.0, "edad": "5 años", "alergias_medicas": "Ninguna", "temperamento": "Muy dócil", "numero_navaja": "Tijera", "tipo_shampoo": "Avena", "estilo_corte": "Perfilado de faldón"},
                ],
            },
            {
                "nombre": "Alejandro Meza",
                "telefono": "3312001002",
                "email": "alejandro.meza@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Duke", "raza": "Cocker Spaniel", "peso_kg": 13.5, "edad": "6 años", "alergias_medicas": "Otitis crónica", "temperamento": "Tranquilo", "numero_navaja": "7F", "tipo_shampoo": "Medicado", "estilo_corte": "Cocker higiénico"},
                ],
            },
            {
                "nombre": "Renata Aguilar",
                "telefono": "3312001003",
                "email": "renata.aguilar@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Bowie", "raza": "Border Collie", "peso_kg": 18.2, "edad": "2 años", "alergias_medicas": "Ninguna", "temperamento": "Enérgico", "numero_navaja": "N/A", "tipo_shampoo": "Deslanador", "estilo_corte": "Baño y perfilado"},
                ],
            },
            {
                "nombre": "Sergio Delgado",
                "telefono": "3312001004",
                "email": "sergio.delgado@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Chispita", "raza": "Bichón Frisé", "peso_kg": 5.8, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "Tijera", "tipo_shampoo": "Blanqueador", "estilo_corte": "Nube"},
                ],
            },
            {
                "nombre": "Mónica Padilla",
                "telefono": "3312001005",
                "email": "monica.padilla@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Oreo", "raza": "Dachshund (Salchicha)", "peso_kg": 7.4, "edad": "5 años", "alergias_medicas": "Ninguna", "temperamento": "Curioso", "numero_navaja": "N/A", "tipo_shampoo": "Suave", "estilo_corte": "Baño básico"},
                ],
            },
        ],
    },
    # ------------------------------------------------------------------
    # 5. BÁSICO — Activa (Tope de usuarios 5/5)
    # ------------------------------------------------------------------
    {
        "nombre": "Canino Chic Monterrey",
        "plan": "Básico",
        "estado": "Activa",
        "max_sucursales": 1,
        "max_usuarios": 5,
        "max_clientes": 500,
        "email_propietario": "canino.chic@demo.furgo.mx",
        "escenario": "Plan Básico al tope de colaboradores (5/5) — dispara Modal Upgrade a Pro",
        "sucursales": [
            {
                "nombre": "Sucursal San Pedro",
                "direccion": "Calzada del Valle 305, San Pedro Garza García, NL",
                "telefono": "8183102030",
            }
        ],
        "usuarios": [
            {"sucursal_idx": 0, "nombre": "Ricardo Garza", "rol": "Dueño", "pin": "1234", "activo": True},
            {"sucursal_idx": 0, "nombre": "Fernanda Treviño", "rol": "Administrador", "pin": "1111", "activo": True},
            {"sucursal_idx": 0, "nombre": "Luis Cantú", "rol": "Cajero", "pin": "2222", "activo": True},
            {"sucursal_idx": 0, "nombre": "Giselle Lozano", "rol": "Estilista", "pin": "3333", "activo": True},
            {"sucursal_idx": 0, "nombre": "Emilio Villarreal", "rol": "Estilista", "pin": "4444", "activo": True},
        ],
        "clientes": [
            {
                "nombre": "Alejandra Sada",
                "telefono": "8110002001",
                "email": "alejandra.sada@ejemplo.mx",
                "notas": "Requiere factura CFDI",
                "mascotas": [
                    {"nombre": "Gucci", "raza": "Poodle / Caniche", "peso_kg": 4.9, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "4F", "tipo_shampoo": "Premium Keratina", "estilo_corte": "Asiático"},
                ],
            },
            {
                "nombre": "Mauricio Elizondo",
                "telefono": "8110002002",
                "email": "mauricio.elizondo@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Apolo", "raza": "Labrador Retriever", "peso_kg": 31.0, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Muy amigable", "numero_navaja": "N/A", "tipo_shampoo": "Deslanador", "estilo_corte": "Deslanado"},
                ],
            },
            {
                "nombre": "Regina Zambrano",
                "telefono": "8110002003",
                "email": "regina.zambrano@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Mía", "raza": "West Highland Terrier (Westie)", "peso_kg": 7.6, "edad": "5 años", "alergias_medicas": "Dermatitis atópica", "temperamento": "Tranquilo", "numero_navaja": "7F", "tipo_shampoo": "Hipoalergénico", "estilo_corte": "Westie clásico"},
                ],
            },
            {
                "nombre": "David Marcos",
                "telefono": "8110002004",
                "email": "david.marcos@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Rocco", "raza": "Bulldog Inglés", "peso_kg": 22.0, "edad": "4 años", "alergias_medicas": "Sensible al calor", "temperamento": "Tranquilo", "numero_navaja": "N/A", "tipo_shampoo": "Clorhexidina", "estilo_corte": "Baño tibio y pliegues"},
                    {"nombre": "Kobe", "raza": "Bulldog Francés", "peso_kg": 12.1, "edad": "2 años", "alergias_medicas": "Ninguna", "temperamento": "Juguetón", "numero_navaja": "N/A", "tipo_shampoo": "Avena", "estilo_corte": "Baño básico"},
                ],
            },
        ],
    },
    # ------------------------------------------------------------------
    # 6. BÁSICO — Activa (Con margen en usuarios y clientes)
    # ------------------------------------------------------------------
    {
        "nombre": "Spa Perruno Querétaro",
        "plan": "Básico",
        "estado": "Activa",
        "max_sucursales": 1,
        "max_usuarios": 5,
        "max_clientes": 500,
        "email_propietario": "spa.perruno@demo.furgo.mx",
        "escenario": "Plan Básico en crecimiento saludable (3/5 usuarios)",
        "sucursales": [
            {
                "nombre": "Sucursal Juriquilla",
                "direccion": "Blvd. Universitario 540, Juriquilla, Querétaro",
                "telefono": "4422103040",
            }
        ],
        "usuarios": [
            {"sucursal_idx": 0, "nombre": "Beatriz Morales", "rol": "Dueño", "pin": "1234", "activo": True},
            {"sucursal_idx": 0, "nombre": "Camila Reyes", "rol": "Recepcionista", "pin": "2121", "activo": True},
            {"sucursal_idx": 0, "nombre": "Andrés Peña", "rol": "Estilista", "pin": "3131", "activo": True},
        ],
        "clientes": [
            {
                "nombre": "Arturo Domínguez",
                "telefono": "4421003001",
                "email": "arturo.dominguez@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Canela", "raza": "Cocker Spaniel", "peso_kg": 11.8, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "5F", "tipo_shampoo": "Avena", "estilo_corte": "Corto verano"},
                ],
            },
            {
                "nombre": "Ximena Acosta",
                "telefono": "4421003002",
                "email": "ximena.acosta@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Mochi", "raza": "Shiba Inu", "peso_kg": 9.5, "edad": "2 años", "alergias_medicas": "Ninguna", "temperamento": "Independiente", "numero_navaja": "N/A", "tipo_shampoo": "Deslanador", "estilo_corte": "Deslanado completo"},
                ],
            },
            {
                "nombre": "Gustavo Ibarra",
                "telefono": "4421003003",
                "email": "gustavo.ibarra@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Luna", "raza": "Samoyedo", "peso_kg": 21.0, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Muy dócil", "numero_navaja": "N/A", "tipo_shampoo": "Blanqueador", "estilo_corte": "Spa deslanado"},
                ],
            },
            {
                "nombre": "Silvia Méndez",
                "telefono": "4421003004",
                "email": "silvia.mendez@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Pelusa", "raza": "Gato Persa", "peso_kg": 4.2, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Tranquilo", "numero_navaja": "10", "tipo_shampoo": "Felino suave", "estilo_corte": "Desenredado e higiénico"},
                ],
            },
        ],
    },
    # ------------------------------------------------------------------
    # 7. PRO — Activa (Multi-sucursal: 3/5 sucursales en CDMX/Edomex)
    # ------------------------------------------------------------------
    {
        "nombre": "El Grooming Club MX",
        "plan": "Pro",
        "estado": "Activa",
        "max_sucursales": 5,
        "max_usuarios": 25,
        "max_clientes": 5000,
        "email_propietario": "grooming.club@demo.furgo.mx",
        "escenario": "Plan Pro multi-sucursal (3/5 sucursales, 7/25 colaboradores)",
        "sucursales": [
            {"nombre": "Sucursal Roma Norte", "direccion": "Calle Orizaba 142, Roma Norte, CDMX", "telefono": "5552001010"},
            {"nombre": "Sucursal Polanco", "direccion": "Av. Homero 520, Polanco, CDMX", "telefono": "5552002020"},
            {"nombre": "Sucursal Satélite", "direccion": "Circuito Centro Comercial 88, Cd. Satélite, Edomex", "telefono": "5552003030"},
        ],
        "usuarios": [
            {"sucursal_idx": 0, "nombre": "Rodrigo Fuentes", "rol": "Dueño", "pin": "1234", "activo": True},
            {"sucursal_idx": 0, "nombre": "Natalia Esquivel", "rol": "Recepcionista", "pin": "2201", "activo": True},
            {"sucursal_idx": 0, "nombre": "Kevin Estrada", "rol": "Estilista", "pin": "3301", "activo": True},
            {"sucursal_idx": 1, "nombre": "Brenda Ochoa", "rol": "Administrador", "pin": "1102", "activo": True},
            {"sucursal_idx": 1, "nombre": "Hugo Tapia", "rol": "Estilista", "pin": "3302", "activo": True},
            {"sucursal_idx": 2, "nombre": "Tania Cabrera", "rol": "Cajero", "pin": "2203", "activo": True},
            {"sucursal_idx": 2, "nombre": "Sebastián Cruz", "rol": "Estilista", "pin": "3303", "activo": True},
        ],
        "clientes": [
            {
                "nombre": "Camila Serrano",
                "telefono": "5551007001",
                "email": "camila.serrano@ejemplo.mx",
                "notas": "Asiste a Roma Norte y Polanco",
                "mascotas": [
                    {"nombre": "Pipa", "raza": "French Poodle", "peso_kg": 6.4, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "5F", "tipo_shampoo": "Sedoso", "estilo_corte": "Teddy Bear"},
                    {"nombre": "Baco", "raza": "Schnauzer", "peso_kg": 9.1, "edad": "5 años", "alergias_medicas": "Ninguna", "temperamento": "Tranquilo", "numero_navaja": "7F", "tipo_shampoo": "Neutro", "estilo_corte": "Clásico"},
                ],
            },
            {
                "nombre": "Esteban Robles",
                "telefono": "5551007002",
                "email": "esteban.robles@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Athena", "raza": "Pastor Alemán", "peso_kg": 28.5, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Obediente", "numero_navaja": "N/A", "tipo_shampoo": "Deslanador", "estilo_corte": "Deslanado profundo"},
                ],
            },
            {
                "nombre": "Paulina Cortés",
                "telefono": "5551007003",
                "email": "paulina.cortes@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Waffle", "raza": "Pomerania", "peso_kg": 3.8, "edad": "2 años", "alergias_medicas": "Ninguna", "temperamento": "Juguetón", "numero_navaja": "Tijera", "tipo_shampoo": "Volumen", "estilo_corte": "Redondo"},
                ],
            },
            {
                "nombre": "Ignacio León",
                "telefono": "5551007004",
                "email": "ignacio.leon@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Luka", "raza": "Golden Retriever", "peso_kg": 30.2, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Muy dócil", "numero_navaja": "Tijera", "tipo_shampoo": "Avena", "estilo_corte": "Perfilado"},
                ],
            },
            {
                "nombre": "Jimena Miranda",
                "telefono": "5551007005",
                "email": "jimena.miranda@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Nube", "raza": "Maltés", "peso_kg": 4.3, "edad": "6 años", "alergias_medicas": "Piel seca", "temperamento": "Dócil", "numero_navaja": "4F", "tipo_shampoo": "Hidratante", "estilo_corte": "Cachorro"},
                ],
            },
            {
                "nombre": "Fabián Márquez",
                "telefono": "5551007006",
                "email": "fabian.marquez@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Dante", "raza": "Boxer", "peso_kg": 27.0, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Juguetón", "numero_navaja": "N/A", "tipo_shampoo": "Suave", "estilo_corte": "Baño y uñas"},
                ],
            },
        ],
    },
    # ------------------------------------------------------------------
    # 8. PRO — Activa (Multi-sucursal Bajío: 2/5 sucursales)
    # ------------------------------------------------------------------
    {
        "nombre": "Bark & Shine Bajío",
        "plan": "Pro",
        "estado": "Activa",
        "max_sucursales": 5,
        "max_usuarios": 25,
        "max_clientes": 5000,
        "email_propietario": "bark.shine@demo.furgo.mx",
        "escenario": "Plan Pro regional Bajío (2/5 sucursales, 5/25 colaboradores)",
        "sucursales": [
            {"nombre": "Sucursal León Norte", "direccion": "Blvd. Manuel J. Clouthier 310, León, Gto.", "telefono": "4777101010"},
            {"nombre": "Sucursal Irapuato Centro", "direccion": "Av. Guerrero 450, Irapuato, Gto.", "telefono": "4626202020"},
        ],
        "usuarios": [
            {"sucursal_idx": 0, "nombre": "Adriana Padilla", "rol": "Dueño", "pin": "1234", "activo": True},
            {"sucursal_idx": 0, "nombre": "Marco Antúnez", "rol": "Cajero", "pin": "2345", "activo": True},
            {"sucursal_idx": 0, "nombre": "Yuliana Ponce", "rol": "Estilista", "pin": "3456", "activo": True},
            {"sucursal_idx": 1, "nombre": "César Villalobos", "rol": "Administrador", "pin": "1456", "activo": True},
            {"sucursal_idx": 1, "nombre": "Nadia Romero", "rol": "Estilista", "pin": "4567", "activo": True},
        ],
        "clientes": [
            {
                "nombre": "Lorena Gallardo",
                "telefono": "4771008001",
                "email": "lorena.gallardo@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Boby", "raza": "Jack Russell Terrier", "peso_kg": 7.1, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Activo", "numero_navaja": "N/A", "tipo_shampoo": "Neutro", "estilo_corte": "Baño básico"},
                ],
            },
            {
                "nombre": "Raúl Esquivel",
                "telefono": "4771008002",
                "email": "raul.esquivel@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Kala", "raza": "Pastor Belga Malinois", "peso_kg": 25.0, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Obediente", "numero_navaja": "N/A", "tipo_shampoo": "Antipulgas", "estilo_corte": "Baño y cepillado"},
                ],
            },
            {
                "nombre": "Verónica Salas",
                "telefono": "4621008003",
                "email": "veronica.salas@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Peluche", "raza": "Shih Tzu", "peso_kg": 5.9, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "5F", "tipo_shampoo": "Avena", "estilo_corte": "Verano"},
                    {"nombre": "Chispa", "raza": "Yorkshire Terrier", "peso_kg": 3.5, "edad": "2 años", "alergias_medicas": "Ninguna", "temperamento": "Juguetón", "numero_navaja": "7F", "tipo_shampoo": "Sedoso", "estilo_corte": "Corto"},
                ],
            },
            {
                "nombre": "Óscar Medina",
                "telefono": "4621008004",
                "email": "oscar.medina@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Tyson", "raza": "Pitbull", "peso_kg": 26.0, "edad": "5 años", "alergias_medicas": "Piel sensible", "temperamento": "Dócil", "numero_navaja": "N/A", "tipo_shampoo": "Hipoalergénico", "estilo_corte": "Baño hidratante"},
                ],
            },
            {
                "nombre": "Elena Zúñiga",
                "telefono": "4771008005",
                "email": "elena.zuniga@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Michi", "raza": "Gato Siamés", "peso_kg": 3.9, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Curioso", "numero_navaja": "N/A", "tipo_shampoo": "Felino", "estilo_corte": "Baño en seco y uñas"},
                ],
            },
        ],
    },
    # ------------------------------------------------------------------
    # 9. PRO — Activa (Tope de sucursales 5/5 -> recomienda Enterprise)
    # ------------------------------------------------------------------
    {
        "nombre": "Peludos Royal Mérida",
        "plan": "Pro",
        "estado": "Activa",
        "max_sucursales": 5,
        "max_usuarios": 25,
        "max_clientes": 5000,
        "email_propietario": "peludos.royal@demo.furgo.mx",
        "escenario": "Plan Pro al tope de sucursales (5/5) — dispara Modal Upgrade a Enterprise",
        "sucursales": [
            {"nombre": "Sucursal Altabrisa", "direccion": "Calle 7 #450, Altabrisa, Mérida, Yuc.", "telefono": "9991100001"},
            {"nombre": "Sucursal Montebello", "direccion": "Av. Cámara de Comercio 220, Montebello, Mérida", "telefono": "9991100002"},
            {"nombre": "Sucursal Francisco de Montejo", "direccion": "Calle 50 #310, Fco. de Montejo, Mérida", "telefono": "9991100003"},
            {"nombre": "Sucursal Pensiones", "direccion": "Calle 11 #180, Pensiones, Mérida", "telefono": "9991100004"},
            {"nombre": "Sucursal Centro", "direccion": "Calle 60 #495, Centro, Mérida", "telefono": "9991100005"},
        ],
        "usuarios": [
            {"sucursal_idx": 0, "nombre": "Alejandra Peón", "rol": "Dueño", "pin": "1234", "activo": True},
            {"sucursal_idx": 1, "nombre": "José Patrón", "rol": "Administrador", "pin": "1112", "activo": True},
            {"sucursal_idx": 2, "nombre": "Marisol Chan", "rol": "Recepcionista", "pin": "2223", "activo": True},
            {"sucursal_idx": 3, "nombre": "Erick Balam", "rol": "Cajero", "pin": "3334", "activo": True},
            {"sucursal_idx": 4, "nombre": "Gaby Uc", "rol": "Estilista", "pin": "4445", "activo": True},
            {"sucursal_idx": 0, "nombre": "Miguel Dzib", "rol": "Estilista", "pin": "5556", "activo": True},
        ],
        "clientes": [
            {
                "nombre": "Isabel Cámara",
                "telefono": "9992009001",
                "email": "isabel.camara@ejemplo.mx",
                "notas": "Corte fresco por calor",
                "mascotas": [
                    {"nombre": "Koko", "raza": "Poodle / Caniche", "peso_kg": 6.0, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "7F", "tipo_shampoo": "Refrescante", "estilo_corte": "Verano corto"},
                ],
            },
            {
                "nombre": "Javier Solís",
                "telefono": "9992009002",
                "email": "javier.solis@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Hachi", "raza": "Akita", "peso_kg": 33.0, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Serio", "numero_navaja": "N/A", "tipo_shampoo": "Deslanador", "estilo_corte": "Deslanado intensivo"},
                ],
            },
            {
                "nombre": "Karla Briceño",
                "telefono": "9992009003",
                "email": "karla.briceno@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Dobby", "raza": "Chihuahua", "peso_kg": 2.9, "edad": "5 años", "alergias_medicas": "Ninguna", "temperamento": "Tímido", "numero_navaja": "N/A", "tipo_shampoo": "Suave", "estilo_corte": "Baño y uñas"},
                ],
            },
            {
                "nombre": "Manuel Cetina",
                "telefono": "9992009004",
                "email": "manuel.cetina@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Simona", "raza": "Bulldog Francés", "peso_kg": 10.8, "edad": "2 años", "alergias_medicas": "Ninguna", "temperamento": "Juguetón", "numero_navaja": "N/A", "tipo_shampoo": "Avena", "estilo_corte": "Baño refrescante"},
                ],
            },
            {
                "nombre": "Rosa María Aguilar",
                "telefono": "9992009005",
                "email": "rosa.aguilar@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Tommy", "raza": "Schnauzer", "peso_kg": 8.2, "edad": "6 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "7F", "tipo_shampoo": "Hipoalergénico", "estilo_corte": "Schnauzer fresco"},
                ],
            },
        ],
    },
    # ------------------------------------------------------------------
    # 10. ENTERPRISE — Activa (Cadena nacional multi-ciudad)
    # ------------------------------------------------------------------
    {
        "nombre": "Grupo VetGroom Nacional",
        "plan": "Enterprise",
        "estado": "Activa",
        "max_sucursales": 20,
        "max_usuarios": 100,
        "max_clientes": 50000,
        "email_propietario": "grupo.vetgroom@demo.furgo.mx",
        "escenario": "Plan Enterprise cadena nacional (4/20 sucursales, 9/100 colaboradores)",
        "sucursales": [
            {"nombre": "CDMX Santa Fe", "direccion": "Av. Vasco de Quiroga 3800, Santa Fe, CDMX", "telefono": "5580001001"},
            {"nombre": "Guadalajara Andares", "direccion": "Blvd. Puerta de Hierro 4965, Zapopan, Jal.", "telefono": "3380001002"},
            {"nombre": "Monterrey Valle Oriente", "direccion": "Av. Lázaro Cárdenas 2400, San Pedro, NL", "telefono": "8180001003"},
            {"nombre": "Cancún Zona Hotelera", "direccion": "Blvd. Kukulcán Km 12.5, Cancún, Q. Roo", "telefono": "9988001004"},
        ],
        "usuarios": [
            {"sucursal_idx": 0, "nombre": "Lic. Alejandro Herrera", "rol": "Dueño", "pin": "1234", "activo": True},
            {"sucursal_idx": 0, "nombre": "Valeria Montoya", "rol": "Administrador", "pin": "1001", "activo": True},
            {"sucursal_idx": 0, "nombre": "Sofía Pacheco", "rol": "Recepcionista", "pin": "2001", "activo": True},
            {"sucursal_idx": 0, "nombre": "Bruno Lozano", "rol": "Estilista", "pin": "3001", "activo": True},
            {"sucursal_idx": 1, "nombre": "Gabriel Orozco", "rol": "Administrador", "pin": "1002", "activo": True},
            {"sucursal_idx": 1, "nombre": "Diana Cárdenas", "rol": "Estilista", "pin": "3002", "activo": True},
            {"sucursal_idx": 2, "nombre": "Héctor Montemayor", "rol": "Cajero", "pin": "2003", "activo": True},
            {"sucursal_idx": 2, "nombre": "Renata Leal", "rol": "Estilista", "pin": "3003", "activo": True},
            {"sucursal_idx": 3, "nombre": "Paola Quintana", "rol": "Recepcionista", "pin": "2004", "activo": True},
        ],
        "clientes": [
            {
                "nombre": "Andrea Villaseñor",
                "telefono": "5590010001",
                "email": "andrea.villasenor@ejemplo.mx",
                "notas": "Membresía VIP",
                "mascotas": [
                    {"nombre": "Dior", "raza": "Pomerania", "peso_kg": 3.1, "edad": "2 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "Tijera", "tipo_shampoo": "Premium", "estilo_corte": "Show cut"},
                    {"nombre": "Chanel", "raza": "Maltés", "peso_kg": 3.7, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "Tijera", "tipo_shampoo": "Blanqueador", "estilo_corte": "Largo sedoso"},
                ],
            },
            {
                "nombre": "Carlos Alberto Rangel",
                "telefono": "3390010002",
                "email": "carlos.rangel@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Balto", "raza": "Husky Siberiano", "peso_kg": 26.0, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Amigable", "numero_navaja": "N/A", "tipo_shampoo": "Deslanador", "estilo_corte": "Spa deslanado"},
                ],
            },
            {
                "nombre": "Marcela Quiroga",
                "telefono": "8190010003",
                "email": "marcela.quiroga@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Bethoven", "raza": "San Bernardo", "peso_kg": 58.0, "edad": "5 años", "alergias_medicas": "Ninguna", "temperamento": "Muy tranquilo", "numero_navaja": "N/A", "tipo_shampoo": "Hidratante", "estilo_corte": "Baño gigante y deslanado"},
                ],
            },
            {
                "nombre": "Luis Fernando Pineda",
                "telefono": "9989010004",
                "email": "luis.pineda@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Maya", "raza": "Golden Retriever", "peso_kg": 27.5, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Dócil", "numero_navaja": "Tijera", "tipo_shampoo": "Avena", "estilo_corte": "Fresco playa"},
                ],
            },
            {
                "nombre": "Sofía Santamaría",
                "telefono": "5590010005",
                "email": "sofia.santamaria@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Odin", "raza": "Gran Danés", "peso_kg": 54.0, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Tranquilo", "numero_navaja": "N/A", "tipo_shampoo": "Suave", "estilo_corte": "Baño y uñas"},
                ],
            },
            {
                "nombre": "Miguel Ángel Lozano",
                "telefono": "3390010006",
                "email": "miguel.lozano@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Nino", "raza": "Basset Hound", "peso_kg": 23.0, "edad": "6 años", "alergias_medicas": "Oídos sensibles", "temperamento": "Dócil", "numero_navaja": "N/A", "tipo_shampoo": "Medicado", "estilo_corte": "Baño + limpieza ótica"},
                ],
            },
            {
                "nombre": "Daniela Bustamante",
                "telefono": "8190010007",
                "email": "daniela.bustamante@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Koda", "raza": "Chow Chow", "peso_kg": 24.0, "edad": "3 años", "alergias_medicas": "Ninguna", "temperamento": "Reservado", "numero_navaja": "N/A", "tipo_shampoo": "Deslanador", "estilo_corte": "Cepillado profundo"},
                ],
            },
            {
                "nombre": "Alfonso Echeverría",
                "telefono": "9989010008",
                "email": "alfonso.echeverria@ejemplo.mx",
                "notas": "",
                "mascotas": [
                    {"nombre": "Garfield", "raza": "Gato Maine Coon", "peso_kg": 7.8, "edad": "4 años", "alergias_medicas": "Ninguna", "temperamento": "Tranquilo", "numero_navaja": "N/A", "tipo_shampoo": "Felino volumen", "estilo_corte": "Baño y desenredado"},
                ],
            },
        ],
    },
]


def _sql_str(val: Any) -> str:
    if val is None:
        return "NULL"
    s = str(val).replace("'", "''")
    return f"'{s}'"


def _sql_bool(val: bool) -> str:
    return "TRUE" if val else "FALSE"


def _eliminar_tenants_demo(db: Any) -> int:
    emails = [t["email_propietario"].strip().lower() for t in DEMO_TENANTS]
    existentes = db.table("organizaciones").select("id, email_propietario").execute().data or []
    ids_demo = [
        o["id"]
        for o in existentes
        if str(o.get("email_propietario") or "").strip().lower() in emails
    ]
    if not ids_demo:
        return 0

    tablas_hijas = [
        "bitacora_auditoria",
        "asistencias",
        "citas",
        "caja",
        "inventario",
        "mascotas",
        "clientes",
        "servicios_catalogo",
        "agenda_plantilla_semanal",
        "agenda_excepciones",
        "agenda_config",
        "usuarios_crm",
        "sucursales",
    ]
    for org_id in ids_demo:
        for tabla in tablas_hijas:
            try:
                db.table(tabla).delete().eq("organizacion_id", org_id).execute()
            except Exception:
                pass
        db.table("organizaciones").delete().eq("id", org_id).execute()
    return len(ids_demo)


def seed_demo_tenants(
    db: Any,
    reset: bool = False,
    planes_filtro: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Inserta las organizaciones ficticias en `db` (Supabase Client o FakeSupabaseClient).
    Si `planes_filtro` se especifica (ej. ["Freemium"]), solo procesa esos planes.
    Es idempotente por `email_propietario`: si ya existe una organización demo, la omite
    (a menos que `reset=True`).
    """
    eliminadas = _eliminar_tenants_demo(db) if reset else 0
    planes_norm = (
        {str(p).strip().lower() for p in planes_filtro if str(p).strip()}
        if planes_filtro
        else None
    )

    creadas: List[Dict[str, Any]] = []
    omitidas: List[str] = []
    totales = {
        "organizaciones": 0,
        "sucursales": 0,
        "usuarios": 0,
        "clientes": 0,
        "mascotas": 0,
    }

    for tenant in DEMO_TENANTS:
        if planes_norm and str(tenant.get("plan") or "").strip().lower() not in planes_norm:
            continue
        email = tenant["email_propietario"].strip().lower()
        existing = (
            db.table("organizaciones")
            .select("id, nombre")
            .eq("email_propietario", email)
            .limit(1)
            .execute()
            .data
            or []
        )
        if existing:
            omitidas.append(tenant["nombre"])
            continue

        plan_cfg = PLANES_CUOTAS.get(tenant["plan"], PLANES_CUOTAS["Pro"])
        org_res = (
            db.table("organizaciones")
            .insert(
                {
                    "nombre": tenant["nombre"],
                    "plan": tenant["plan"],
                    "estado": tenant["estado"],
                    "max_sucursales": tenant.get("max_sucursales", plan_cfg["max_sucursales"]),
                    "max_usuarios": tenant.get("max_usuarios", plan_cfg["max_usuarios"]),
                    "max_clientes": tenant.get("max_clientes", plan_cfg["max_clientes"]),
                    "email_propietario": email,
                    "password_hash": DEMO_PASSWORD_HASH,
                }
            )
            .execute()
        )
        org_row = org_res.data[0]
        org_id = org_row["id"]
        totales["organizaciones"] += 1

        # 1. Sucursales + agenda_config + plantilla + servicios
        suc_ids: List[str] = []
        for suc in tenant["sucursales"]:
            suc_res = (
                db.table("sucursales")
                .insert(
                    {
                        "organizacion_id": org_id,
                        "nombre": suc["nombre"],
                        "direccion": suc.get("direccion", ""),
                        "telefono": suc.get("telefono", ""),
                        "activa": True,
                    }
                )
                .execute()
            )
            suc_id = suc_res.data[0]["id"]
            suc_ids.append(suc_id)
            totales["sucursales"] += 1

            try:
                db.table("agenda_config").insert(
                    {
                        "organizacion_id": org_id,
                        "sucursal_id": suc_id,
                        "modo_asignacion": "global",
                        "intervalo_minutos": 60,
                    }
                ).execute()
            except Exception:
                pass

            try:
                filas_plantilla = [
                    {
                        "organizacion_id": org_id,
                        "sucursal_id": suc_id,
                        "dia_semana": dia_num,
                        "nombre_dia": dia_nom,
                        "activo": activo,
                        "hora_apertura": "09:00:00",
                        "hora_cierre": "18:00:00",
                        "estilistas_activos": 2,
                        "comida_inicio": "14:00:00",
                        "comida_fin": "15:00:00",
                        "estilistas_en_comida": 1,
                    }
                    for dia_num, dia_nom, activo in DIAS_SEMANA_DEFAULT
                ]
                db.table("agenda_plantilla_semanal").insert(filas_plantilla).execute()
            except Exception:
                pass

            try:
                servicios = [
                    {**srv, "organizacion_id": org_id, "sucursal_id": suc_id}
                    for srv in SERVICIOS_BASE
                ]
                db.table("servicios_catalogo").insert(servicios).execute()
            except Exception:
                pass

        # 2. Usuarios CRM (respetando codificación de Recepcionista / roles personalizados)
        for usr in tenant["usuarios"]:
            suc_id = suc_ids[usr["sucursal_idx"]]
            rol_db, pin_db = SecurityManager.codificar_rol_y_pin(usr["rol"], usr["pin"])
            db.table("usuarios_crm").insert(
                {
                    "organizacion_id": org_id,
                    "sucursal_id": suc_id,
                    "nombre": usr["nombre"],
                    "rol": rol_db,
                    "pin": pin_db,
                    "activo": usr.get("activo", True),
                }
            ).execute()
            totales["usuarios"] += 1

        # 3. Clientes y Mascotas con hash PET-...
        for cli in tenant["clientes"]:
            cli_res = (
                db.table("clientes")
                .insert(
                    {
                        "organizacion_id": org_id,
                        "nombre": cli["nombre"],
                        "telefono": cli["telefono"],
                        "email": cli.get("email", ""),
                        "notas": cli.get("notas", ""),
                    }
                )
                .execute()
            )
            cli_id = cli_res.data[0]["id"]
            totales["clientes"] += 1

            for pet in cli.get("mascotas", []):
                pet_res = (
                    db.table("mascotas")
                    .insert(
                        {
                            "organizacion_id": org_id,
                            "cliente_id": cli_id,
                            "nombre": pet["nombre"],
                            "raza": pet["raza"],
                            "peso_kg": pet.get("peso_kg", 0.0),
                            "edad": pet.get("edad", ""),
                            "alergias_medicas": pet.get("alergias_medicas", "Ninguna"),
                            "temperamento": pet.get("temperamento", "Dócil"),
                            "numero_navaja": pet.get("numero_navaja", ""),
                            "tipo_shampoo": pet.get("tipo_shampoo", ""),
                            "estilo_corte": pet.get("estilo_corte", ""),
                        }
                    )
                    .execute()
                )
                pet_id = pet_res.data[0]["id"]
                codigo = SecurityManager.generar_hash_lealtad(cli["telefono"], str(pet_id))
                db.table("mascotas").update({"codigo_barras": codigo}).eq("id", pet_id).eq(
                    "organizacion_id", org_id
                ).execute()
                totales["mascotas"] += 1

        SecurityManager.registrar_auditoria(
            db=db,
            org_id=org_id,
            suc_id=suc_ids[0] if suc_ids else None,
            usuario="Seed Demo furgo.mx",
            rol="SuperAdmin",
            accion="SEED_TENANT_DEMO",
            detalle=f"Organización demo '{tenant['nombre']}' creada ({tenant['plan']} · {tenant['estado']})",
        )

        creadas.append(
            {
                "id": org_id,
                "nombre": tenant["nombre"],
                "plan": tenant["plan"],
                "estado": tenant["estado"],
                "email_propietario": email,
                "password": DEMO_PASSWORD_PLAIN,
                "sucursales": len(suc_ids),
                "usuarios": len(tenant["usuarios"]),
                "clientes": len(tenant["clientes"]),
                "escenario": tenant["escenario"],
            }
        )

    return {
        "eliminadas": eliminadas,
        "creadas": creadas,
        "omitidas": omitidas,
        "totales": totales,
    }


def generar_sql_seed() -> str:
    """Genera un script SQL idempotente listo para pegarse y ejecutarse en Supabase SQL Editor."""
    lines: List[str] = [
        "-- =============================================================================",
        "-- furgo.mx — Seed de 10 Empresas Ficticias Multi-Plan (Idempotente)",
        "-- Contraseña corporativa para todas las cuentas demo: furgo2026",
        f"-- SHA-256: {DEMO_PASSWORD_HASH}",
        "-- Ejecutable directamente en Supabase SQL Editor (no duplica si ya existen).",
        "-- =============================================================================",
        "BEGIN;",
        "",
    ]

    for idx, tenant in enumerate(DEMO_TENANTS, start=1):
        email = tenant["email_propietario"].strip().lower()
        lines.append(f"-- {idx}. {tenant['nombre']} ({tenant['plan']} · {tenant['estado']})")
        lines.append(f"--    Escenario: {tenant['escenario']}")
        lines.append("DO $$")
        lines.append("DECLARE")
        lines.append("  v_org_id UUID;")
        for s_idx in range(len(tenant["sucursales"])):
            lines.append(f"  v_suc_{s_idx} UUID;")
        lines.append("  v_cli_id UUID;")
        lines.append("BEGIN")
        lines.append(
            f"  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = {_sql_str(email)}) THEN"
        )
        lines.append(
            "    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)"
        )
        lines.append(
            f"    VALUES ({_sql_str(tenant['nombre'])}, {_sql_str(tenant['plan'])}, {_sql_str(tenant['estado'])}, "
            f"{int(tenant['max_sucursales'])}, {int(tenant['max_usuarios'])}, {int(tenant['max_clientes'])}, "
            f"{_sql_str(email)}, {_sql_str(DEMO_PASSWORD_HASH)})"
        )
        lines.append("    RETURNING id INTO v_org_id;")
        lines.append("")

        for s_idx, suc in enumerate(tenant["sucursales"]):
            lines.append(
                "    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)"
            )
            lines.append(
                f"    VALUES (v_org_id, {_sql_str(suc['nombre'])}, {_sql_str(suc.get('direccion', ''))}, "
                f"{_sql_str(suc.get('telefono', ''))}, TRUE) RETURNING id INTO v_suc_{s_idx};"
            )
            lines.append(
                "    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) "
                f"VALUES (v_org_id, v_suc_{s_idx}, 'global', 60);"
            )
            for dia_num, dia_nom, activo in DIAS_SEMANA_DEFAULT:
                lines.append(
                    "    INSERT INTO agenda_plantilla_semanal "
                    "(organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) "
                    f"VALUES (v_org_id, v_suc_{s_idx}, {dia_num}, {_sql_str(dia_nom)}, {_sql_bool(activo)}, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);"
                )
            for srv in SERVICIOS_BASE:
                lines.append(
                    "    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) "
                    f"VALUES (v_org_id, v_suc_{s_idx}, {_sql_str(srv['nombre'])}, {srv['duracion_minutos']}, {srv['precio_base']}, TRUE);"
                )
        lines.append("")

        for usr in tenant["usuarios"]:
            rol_db, pin_db = SecurityManager.codificar_rol_y_pin(usr["rol"], usr["pin"])
            lines.append(
                "    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) "
                f"VALUES (v_org_id, v_suc_{usr['sucursal_idx']}, {_sql_str(usr['nombre'])}, {_sql_str(rol_db)}, {_sql_str(pin_db)}, {_sql_bool(usr.get('activo', True))});"
            )
        lines.append("")

        for cli in tenant["clientes"]:
            lines.append(
                "    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) "
                f"VALUES (v_org_id, {_sql_str(cli['nombre'])}, {_sql_str(cli['telefono'])}, {_sql_str(cli.get('email', ''))}, {_sql_str(cli.get('notas', ''))}) "
                "RETURNING id INTO v_cli_id;"
            )
            for pet in cli.get("mascotas", []):
                pet_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{email}:{cli['telefono']}:{pet['nombre']}"))
                codigo = SecurityManager.generar_hash_lealtad(cli["telefono"], pet_uuid)
                lines.append(
                    "    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) "
                    f"VALUES ({_sql_str(pet_uuid)}::uuid, v_org_id, v_cli_id, {_sql_str(pet['nombre'])}, {_sql_str(pet['raza'])}, "
                    f"{float(pet.get('peso_kg', 0.0))}, {_sql_str(pet.get('edad', ''))}, {_sql_str(pet.get('alergias_medicas', 'Ninguna'))}, "
                    f"{_sql_str(pet.get('temperamento', 'Dócil'))}, {_sql_str(pet.get('numero_navaja', ''))}, {_sql_str(pet.get('tipo_shampoo', ''))}, "
                    f"{_sql_str(pet.get('estilo_corte', ''))}, {_sql_str(codigo)});"
                )

        lines.append("  END IF;")
        lines.append("END $$;")
        lines.append("")

    lines.append("COMMIT;")
    lines.append("")
    return "\n".join(lines)


def _imprimir_resumen_dry_run() -> None:
    print(f"=== furgo.mx — Catálogo de {len(DEMO_TENANTS)} Empresas Ficticias Demo ===")
    print(f"Contraseña corporativa de propietario para todas: {DEMO_PASSWORD_PLAIN}\n")
    tot_suc = tot_usr = tot_cli = tot_pet = 0
    for i, t in enumerate(DEMO_TENANTS, start=1):
        n_suc = len(t["sucursales"])
        n_usr = len(t["usuarios"])
        n_cli = len(t["clientes"])
        n_pet = sum(len(c.get("mascotas", [])) for c in t["clientes"])
        tot_suc += n_suc
        tot_usr += n_usr
        tot_cli += n_cli
        tot_pet += n_pet
        print(
            f"{i:2d}. {t['nombre']} | Plan: {t['plan']} ({t['estado']}) | "
            f"Suc: {n_suc}/{t['max_sucursales']} | Usr: {n_usr}/{t['max_usuarios']} | "
            f"Cli: {n_cli}/{t['max_clientes']} | Mascotas: {n_pet}"
        )
        print(f"    Login: {t['email_propietario']} / {DEMO_PASSWORD_PLAIN}")
        print(f"    Escenario: {t['escenario']}")
    print(
        f"\nTotales: {len(DEMO_TENANTS)} empresas · {tot_suc} sucursales · "
        f"{tot_usr} colaboradores · {tot_cli} clientes · {tot_pet} mascotas"
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Seed de 10 empresas ficticias demo para furgo.mx")
    parser.add_argument("--dry-run", action="store_true", help="Muestra el resumen sin conectar a Supabase")
    parser.add_argument("--reset", action="store_true", help="Elimina primero los tenants @demo.furgo.mx y los vuelve a crear")
    parser.add_argument("--export-sql", metavar="PATH", help="Exporta el seed equivalente en SQL para Supabase SQL Editor")
    args = parser.parse_args(argv)

    if args.export_sql:
        sql_content = generar_sql_seed()
        out_path = Path(args.export_sql)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(sql_content, encoding="utf-8")
        print(f"SQL generado exitosamente en: {out_path} ({len(sql_content)} bytes)")
        return 0

    if args.dry_run:
        _imprimir_resumen_dry_run()
        return 0

    from backend.core.database import get_db

    db = get_db()
    resultado = seed_demo_tenants(db, reset=args.reset)
    print("Seed completado en Supabase:")
    if resultado["eliminadas"]:
        print(f"  - Organizaciones demo previas eliminadas: {resultado['eliminadas']}")
    print(f"  - Organizaciones creadas: {len(resultado['creadas'])}")
    if resultado["omitidas"]:
        print(f"  - Organizaciones ya existentes (omitidas): {', '.join(resultado['omitidas'])}")
    t = resultado["totales"]
    print(
        f"  - Registros nuevos -> Sucursales: {t['sucursales']}, "
        f"Usuarios: {t['usuarios']}, Clientes: {t['clientes']}, Mascotas: {t['mascotas']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
