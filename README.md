# furgo.mx

Plataforma CRM SaaS **multi-tenant** y **multi-sucursal** para la gestión integral de peluquerías caninas y centros de estética de mascotas en México y Latinoamérica.

**Versión actual:** `v0.6.1` · **Suite automatizada:** `53/53` pruebas aprobadas (`pytest`) · **Stack:** FastAPI (Python 3.12+) + Supabase (PostgreSQL + RLS) + Frontend Modular POO (ES Modules + Tailwind CSS).

---

## Índice de Documentación (Trazabilidad, Operación y Capacitación)

| Documento | Audiencia | Propósito |
| :--- | :--- | :--- |
| **[docs/HANDOFF_CONTEXTO_AGENTE.md](./docs/HANDOFF_CONTEXTO_AGENTE.md)** | Agentes IA / Nuevos Desarrolladores | Contexto maestro consolidado (`v0.6.1`) con arquitectura, reglas de negocio, variables `.env`, migraciones, mapa documental y siguientes pasos. |
| **[docs/MANUAL_PLATAFORMA.md](./docs/MANUAL_PLATAFORMA.md)** | Dueño del SaaS, Equipo Técnico, Inversores / *Due Diligence* | Manual funcional, arquitectura multi-tenant, módulos CRM, Super Admin, referencia API completa, migraciones SQL y mapa de versiones. |
| **[docs/GUIA_CAPACITACION_CLIENTES.md](./docs/GUIA_CAPACITACION_CLIENTES.md)** | Clientes (Dueños, Administradores, Recepcionistas, Cajeros y Estilistas) | Guía práctica de capacitación paso a paso para arrancar una estética en 15 minutos, operar el día a día y capacitar al personal. |
| **[docs/SEGURIDAD_CUMPLIMIENTO.md](./docs/SEGURIDAD_CUMPLIMIENTO.md)** | Auditoría, Cumplimiento y *Due Diligence* | Matriz OWASP Top 10, NIST SP 800-63B, PCI-DSS v4.0 (SAQ-A), ISO/IEC 27001, LFPDPPP, checklist de producción e historial de auditorías. |
| **[docs/GUIA_MIGRACION_NUBE.md](./docs/GUIA_MIGRACION_NUBE.md)** | DevOps / Despliegue Fase 4 | Guía técnica actualizada a `v0.6.1` para desplegar Supabase + Render/Railway + Vercel/Cloudflare Pages, DNS y rollback. |
| **[CHANGELOG.md](./CHANGELOG.md)** | Todo el equipo | Bitácora cronológica detallada de cada versión desde `v0.1.0` hasta `v0.6.1`. |
| **[landing/README.md](./landing/README.md)** y **[landing/assets/README_DISENOS.md](./landing/assets/README_DISENOS.md)** | Diseño y Marketing | Documentación del sitio comercial Blue Heeler, `/registro`, legales y los 4 espacios reservados (`data-design-slot`) para diseños propios. |

---

## Estructura del Repositorio

```text
pet-grooming-saas/
├── backend/
│   ├── main.py                  # Aplicación FastAPI unificada (API + /landing + /)
│   ├── core/                    # Seguridad (PBKDF2 600k, JWT), RBAC fail-closed, Rate Limit
│   ├── routers/                 # auth.py, operativo.py, saas.py, superadmin.py
│   ├── schemas/                 # Modelos Pydantic de validación estricta
│   ├── services/                # Servicios POO (disponibilidad, cuotas, planes, registro,
│   │                            # predicciones, notas, corte_config, autorizaciones, permisos)
│   ├── scripts/                 # Seeds reproducibles y migraciones SQL (001 a 004)
│   └── tests/                   # 11 suites pytest (53 pruebas automatizadas)
├── frontend/
│   ├── index.html               # Panel Operativo CRM Multi-Sucursal
│   ├── superadmin.html          # Consola Maestra Super Admin
│   └── js/                      # Controlador App.js, core/ y views/ en ES Modules POO
├── landing/                     # Sitio comercial Blue Heeler, /registro, /privacidad, /terminos
├── docs/                        # Manuales funcionales, capacitación de clientes y seguridad
├── iniciar_local.sh             # Arranque unificado local en http://127.0.0.1:8001
└── CHANGELOG.md                 # Historial completo de versiones
```

---

## Arranque Local Rápido

```bash
# 1. Iniciar servidor unificado (API + CRM + Super Admin + Sitio Comercial)
./iniciar_local.sh

# Accesos locales:
# - CRM Operativo:       http://127.0.0.1:8001/
# - Consola Super Admin: http://127.0.0.1:8001/superadmin.html
# - Sitio Comercial:     http://127.0.0.1:8001/landing/
# - Registro Clientes:   http://127.0.0.1:8001/registro
# - Healthcheck API:     http://127.0.0.1:8001/api/health
```

### Migraciones SQL en Supabase (orden secuencial idempotente)
1. `backend/scripts/migrations/001_catalogo_planes_suscripciones_addons.sql`
2. `backend/scripts/migrations/002_rls_multitenant_iso27001.sql`
3. `backend/scripts/migrations/003_notas_operativas.sql`
4. `backend/scripts/migrations/004_corte_caja_ciego.sql`

### Verificación Automatizada
```bash
backend/venv/bin/python3 -m pytest backend/tests/ -v
```

---

## Resumen de la Versión Actual (`v0.6.1`)

- **Retención Predictiva en Dashboard:** motor histórico que detecta mascotas próximas a requerir cita y ofrece contacto por WhatsApp 1-Click.
- **Privacidad Financiera por Perfil:** permiso RBAC `caja_ver_ingresos_totales` (cajeros/recepcionistas/estilistas solo ven ingresos del día; acumulados reservados a Dueño/Administrador).
- **Corte de Caja Ciego con Reconteo (por defecto):** configurable en `abierto`, `ciego_reconteo` (predeterminado) o `ciego_total`; 2 intentos de conteo con aviso de faltante en el 2º intento y sobrante confidencial para auditoría del Dueño.
- **Cuaderno Flotante de Notas del Día:** botón arrastrable universal, pantalla completa, notas personales vs públicas permanentes por perfil, búsqueda y filtros dinámicos en todos los perfiles y supervisión total del Dueño en solo lectura.
- **Base SaaS completa:** registro público *self-service* transaccional (`v0.6.0`), blindaje OWASP/NIST/ISO 27001 (`v0.5.5`), sitio comercial Blue Heeler (`v0.5.4`), catálogo dinámico de planes y add-ons (`v0.5.3`), Google AdSense Freemium (`v0.5.2`), RBAC/OTP/Impersonate (`v0.5.1`) y motor de cuotas (`v0.5.0`).

Consulta [CHANGELOG.md](./CHANGELOG.md) para el detalle completo de cambios.
