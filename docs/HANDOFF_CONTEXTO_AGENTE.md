# Contexto Maestro de Traspaso para Agentes IA — furgo.mx

**Última actualización:** 11 de diciembre de 2026
**Versión actual en `main`:** `v0.6.1`
**Repositorio:** `https://github.com/elgranjuy-dev/pet-grooming-saas` (rama principal `main`)
**Avance global del proyecto (Proyoh):** `46%` (`11/24` tareas completadas · Presupuesto: `$20,000 MXN` · Gastado: `$0 MXN`)
**Suite de pruebas automatizadas:** `53/53` pruebas aprobadas en `11` suites `pytest` (`backend/tests/`).

> **Propósito de este documento:** Dar a cualquier nuevo agente de IA o desarrollador el contexto completo, verificado contra el código actual, para retomar el proyecto sin duplicar trabajo ni romper reglas de negocio ya aprobadas por Luis.

---

## 1. Resumen Ejecutivo del Proyecto

**furgo.mx** es una plataforma **CRM SaaS B2B multi-tenant y multi-sucursal** diseñada para peluquerías caninas y centros de estética de mascotas en México y Latinoamérica.

- **Modelo de negocio híbrido:**
  - Plan **Freemium ($0)** monetizado exclusivamente con **Google AdSense** (medidas oficiales IAB/AdSense, carga 100% condicional).
  - Planes de suscripción por cuotas (**Básico**, **Pro**, **Enterprise** — sin anuncios, tarifas provisionales editables desde BD/Super Admin).
  - **Add-ons de pago:** paquetes de WhatsApp Business (200 / 500 mensajes), Timbrado CFDI 4.0 (50 / 200 timbres) y Sucursal Adicional.
- **Horizonte:** Llevar el producto desde MVP hasta `v1.0.0` en producción bajo `furgo.mx` (Supabase + Render/Railway + Vercel/Cloudflare Pages) con formalización legal/fiscal en México (SAS/SAT, IMPI Clases 9 y 42, LFPDPPP).
- **Ejecución técnica:** 100% desarrollada por Luis con asistencia de IA; el presupuesto de `$20,000 MXN` se reserva para dominio `furgo.mx`, registro de marca ante IMPI, infraestructura cloud inicial y pauta digital de lanzamiento.

---

## 2. Stack Tecnológico y Convenciones del Repositorio

No uses frameworks frontend con bundler (no hay React, Vite ni `package.json`); el proyecto es deliberadamente ligero, modular y sin paso de compilación en frontend:

- **Backend (`backend/`):** Python 3.12+, **FastAPI** (`0.115.0`), **Uvicorn** (`0.30.6`), **Pydantic v2** (`2.9.2`), **Supabase Python SDK** (`2.9.0`), **PyJWT** (`2.9.0`), `python-dotenv`. Arquitectura POO por capas: `core/`, `repositories/`, `schemas/`, `services/`, `routers/`.
- **Frontend CRM + Super Admin (`frontend/`):** HTML5 + **Tailwind CSS CDN** + **Chart.js CDN** + **FontAwesome CDN** + **JavaScript Vanilla ES Modules POO** (`App.js`, `SuperAdminApp.js`, `core/*`, `views/*`).
- **Sitio Comercial (`landing/`):** HTML5 + Vanilla CSS + Vanilla JS (`index.html`, `registro.html`, `privacidad.html`, `terminos.html`), servido en `/landing/` (con redirecciones limpias `/registro`, `/privacidad`, `/terminos`).
- **Servidor local unificado:** `./iniciar_local.sh` arranca FastAPI en el puerto **`8001`** (`http://127.0.0.1:8001`), sirviendo `/api/*`, `/landing/`, `/registro`, `/privacidad`, `/terminos`, `/` (CRM) y `/superadmin.html`. **No usar el puerto `8000`** para evitar colisiones con otros proyectos locales de Luis.

### Estructura Clave
```text
pet-grooming-saas/
├── backend/
│   ├── main.py                      # App FastAPI v0.6.1, CORS, cabeceras OWASP, static mounts
│   ├── core/                        # database.py, security.py, rbac.py, rate_limit.py
│   ├── repositories/base.py         # OrganizationRepository y BranchRepository
│   ├── routers/                     # auth.py, operativo.py, saas.py, superadmin.py
│   ├── schemas/                     # operativo.py, saas.py, superadmin.py
│   ├── services/                    # disponibilidad, cuotas, planes, registro, predicciones,
│   │                                # notas, corte_config, autorizaciones, perfiles_permisos
│   ├── scripts/
│   │   ├── migrations/              # 001 a 004 (SQL idempotente para Supabase)
│   │   ├── seed_demo_tenants.py     # 10 empresas ficticias multi-plan (también .sql)
│   │   ├── seed_citas_historicas.py # Generador idempotente >= 1 año (8 arquetipos)
│   │   └── seed_freemium_demo.sql
│   └── tests/                       # 11 archivos pytest (53 pruebas)
├── frontend/
│   ├── index.html                   # Panel Operativo CRM Multi-Sucursal
│   ├── superadmin.html              # Consola Maestra Super Admin
│   └── js/
│       ├── App.js, SuperAdminApp.js
│       ├── core/                    # ApiClient, SessionManager, WidgetManager,
│       │                            # UpgradePlanModal, AdSenseManager, NotasDelDiaManager, sanitize
│       └── views/                   # DashboardView, AgendaView, ClientesView,
│                                    # InventarioCajaView, ConfigPersonalView
├── landing/                         # Sitio comercial Blue Heeler, /registro, legales y assets/
├── docs/                            # Toda la documentación oficial (ver Sección 7)
├── iniciar_local.sh                 # Arranque unificado en http://127.0.0.1:8001
├── README.md
└── CHANGELOG.md
```

---

## 3. Variables de Entorno (`backend/.env` / Cloud)

| Variable | Uso | Obligatoria en Prod |
| :--- | :--- | :---: |
| `SUPABASE_URL` | URL del proyecto Supabase | Sí |
| `SUPABASE_KEY` | Clave `service_role` o `sb_secret_...` (nunca en frontend) | Sí |
| `JWT_SECRET_KEY` | Secreto HS256 (mínimo 64 hex chars en prod) | Sí |
| `ENVIRONMENT` (o `APP_ENV`) | `development` o `production` (bloquea defaults y demo seed) | Sí (`production`) |
| `CORS_ALLOWED_ORIGINS` | Lista separada por comas (prohibido `*` con credenciales) | Sí |
| `SUPERADMIN_EMAIL` | Correo maestro de Super Admin | Sí |
| `SUPERADMIN_PASSWORD` | Contraseña maestra de Super Admin (no usar `superadmin1234`) | Sí |
| `ALLOW_DEMO_SEED` | Si es `true`, permite `/seed-freemium-demo` incluso en prod | No (dejar vacío/`false`) |
| `ADSENSE_CLIENT_ID` | Publisher ID `ca-pub-...` (solo servido a cuentas Freemium) | Fase 4.4 |
| `ADSENSE_SLOT_DASHBOARD` | Slot Leaderboard Dashboard (`728×90` / `320×100`) | Fase 4.4 |
| `ADSENSE_SLOT_AGENDA` | Slot Leaderboard Agenda (`728×90` / `320×100`) | Fase 4.4 |
| `ADSENSE_SLOT_SIDEBAR` | Slot Small Square Sidebar (`200×200`) | Fase 4.4 |
| `ADSENSE_TEST_MODE` | `true`/`false` para modo prueba de anuncios | No |

---

## 4. Migraciones SQL y Fallbacks Locales (`backend/scripts/migrations/`)

Todas son idempotentes y deben ejecutarse en orden en Supabase (aún **pendientes de aplicar en producción**):

1. `001_catalogo_planes_suscripciones_addons.sql` — Crea `planes_catalogo`, `addons_catalogo`, `suscripciones`, `addons_organizacion` + semilla provisional editable. *Fallback:* catálogo referencial en memoria (`PlanesService`).
2. `002_rls_multitenant_iso27001.sql` — Activa **Row Level Security (RLS)** en tablas multi-tenant y agrega `acepto_terminos_en` / `version_terminos` en `organizaciones`. *Fallback:* degradación segura en `RegistroSelfService`.
3. `003_notas_operativas.sql` — Crea `notas_operativas` con índices y RLS. *Fallback local:* `backend/data/notas_operativas.json`.
4. `004_corte_caja_ciego.sql` — Agrega `modo_corte_caja` (default `'ciego_reconteo'`) en `agenda_config` con restricción CHECK. *Fallback local:* `backend/data/corte_caja_config.json`.

---

## 5. Funcionalidades Completadas y Reglas de Negocio Inamovibles (`v0.1.0` → `v0.6.1`)

No rompas ni debilites estas decisiones ya diseñadas y validadas con pruebas:

1. **Aislamiento Multi-Tenant y Seguridad (`v0.5.1`, `v0.5.5`):**
   - RBAC **fail-closed en servidor** (`backend/core/rbac.py`), refrescando estado de suscripción (Kill-Switch), usuario activo y rol en vivo en cada petición.
   - Contraseñas en **PBKDF2-HMAC-SHA256 (600,000 iteraciones + salt aleatorio de 16 bytes)** con upgrade transparente desde SHA-256 heredado.
   - Super Admin 100% protegido con JWT exclusivo `type='superadmin'` (8h) vía `X-Superadmin-Token`.
   - Rate limiting en ventana deslizante (`HTTP 429` + `Retry-After`) en login y registro público.
   - Sanitización central `escapeHtml()` (`frontend/js/core/sanitize.js`) en todas las vistas HTML dinámicas.
   - **Login neutro en `/`:** si se entra sin subdominio, `/api/contexto-inicial` nunca expone datos ni nombres de otra estética.
   - **PCI-DSS SAQ-A:** jamás almacenar números de tarjeta, CVV ni expiración en backend ni Supabase.
2. **Aprobaciones Remotas e Impersonate (`v0.5.1`):**
   - Operaciones críticas (cancelación de citas cobradas, descuentos, ajustes negativos) devuelven `SUPERVISOR_AUTH_REQUIRED` y requieren PIN de supervisor o solicitud online con **OTP de 6 dígitos** (uso único, TTL 30 min).
   - Impersonate emite JWT temporal de 30 min con `impersonated_by` firmado y registra todo en `bitacora_auditoria`.
3. **Motor de Cuotas, Catálogo Dinámico y AdSense Freemium (`v0.5.0`, `v0.5.2`, `v0.5.3`):**
   - `QuotaService` bloquea altas excedidas (`max_sucursales`, `max_usuarios`, `max_clientes`) con HTTP `403` `QUOTA_EXCEEDED` y abre `UpgradePlanModal`.
   - Tarifas y cuotas son 100% editables en vivo desde Super Admin (`planes_catalogo` / `addons_catalogo`, marcadas como `es_precio_provisional = TRUE` hasta estudio final).
   - **Google AdSense (`AdSenseManager.js`):** script `adsbygoogle.js` cargado **solo** en `plan === 'freemium'` (`728×90`/`320×100` en encabezados de Dashboard y Agenda, `200×200` en sidebar); cero anuncios y cero credenciales expuestas en planes de pago, login o cuenta bloqueada.
4. **Sitio Comercial y Registro Self-Service Transaccional (`v0.5.4`, `v0.6.0`):**
   - `/landing/`, `/registro`, `/privacidad`, `/terminos` con estética Blue Heeler y 4 slots para diseños propios (`landing/assets/custom/`).
   - `POST /api/saas/registro` aprovisiona organización, sucursal matriz, Dueño, agenda, plantilla semanal, 3 servicios base y suscripción con rollback automático, consentimiento LFPDPPP (`acepto_terminos_en`) y auto-login 1-Click.
5. **Operación Avanzada y Control Interno (`v0.6.1`):**
   - **Retención Predictiva en Dashboard (`PredictionService`):** analiza citas históricas, clasifica urgencia (`vencida`, `esta_semana`, `proxima`, `estable`), ofrece WhatsApp 1-Click y respeta enmascaramiento telefónico RBAC.
   - **Privacidad Financiera (`caja_ver_ingresos_totales`):** Dueño/Administrador ven acumulados históricos; Recepcionista/Cajero/Estilista solo ven movimientos del día en curso (enforced en backend y UI).
   - **Corte de Caja Ciego con Reconteo (`ciego_reconteo` por defecto):** configurable (`abierto`, `ciego_reconteo`, `ciego_total`). En `ciego_reconteo`, 1er intento con diferencia pide reconteo sin revelar monto esperado; 2º intento solo notifica **faltantes** al cajero para reposición y guarda **sobrantes** de forma confidencial para auditoría del Dueño.
   - **Cuaderno Flotante de Notas del Día (`NotasDelDiaManager.js`):** botón arrastrable universal `#fab-notas-dia`, pantalla completa, Personales vs Públicas Permanentes (**inmutables**, HTTP 403 al editar/borrar), búsqueda instantánea + panel `Filtros` en todos los perfiles y **supervisión total del Dueño en modo solo lectura** (incluyendo notas personales).
   - **Consola Super Admin:** buscador dinámico permanente en Directorio de Clientes SaaS; el botón `+ Freemium Demo` fue retirado de la UI por decisión de producto.

---

## 6. Siguientes Pasos y Pendientes Exactos (Ruta Crítica)

> **REGLA DE PRECAUCIÓN — NO ACTUAR SIN CONFIRMAR CON LUIS:**
> - **Botón Impersonate de empleados desde Super Admin:** marcado explícitamente como *pendiente de revisión con Luis*. No modificar ni implementar cambios ahí sin preguntar primero.
> - **Tarea `3.1B` (Sitio Web Comercial `/landing/`):** la base técnica está completa, pero sigue abierta en espera de la **revisión visual de Luis** en computadora/móvil para decidir ajustes de diseño o insertar sus artes en `landing/assets/custom/`.

### Pendientes Técnicos Prioritarios
1. **Tarea `3.3` (`v0.7.0` — Siguiente hito de código):** Integrar pasarela de pagos recurrentes (**Stripe México** o **Mercado Pago**) con Checkout hospedado (PCI-DSS SAQ-A), webhooks firmados e idempotentes por `event_id` para actualizar automáticamente `suscripciones`, `plan`, `estado` y `addons_organizacion`.
2. **Pre-producción (`frontend/superadmin.html`):** Retirar las credenciales precargadas de desarrollo (`value="elgranjuy@gmail.com"` / `value="superadmin1234"` y leyenda) antes de publicar en la nube.
3. **Fase 4 (`v0.9.0` — Tareas `4.1`–`4.3`):** Ejecutar migraciones SQL `001`–`004` en Supabase producción, configurar DNS (`furgo.mx`, `app.furgo.mx`, `api.furgo.mx`), desplegar backend (Render/Railway) y frontends (Vercel/Cloudflare Pages) siguiendo `docs/GUIA_MIGRACION_NUBE.md`.
4. **Fase 4.4 y Fase 5 (`v1.0.0`):** Aprobación de Google AdSense (`ads.txt`), piloto beta con 5–10 estéticas reales capacitadas con `docs/GUIA_CAPACITACION_CLIENTES.md`, correos transaccionales (`hola@furgo.mx` con Resend/SendGrid + SPF/DKIM/DMARC) y campaña B2B.

### Pendientes Legales / Negocio (Liderados por Luis — Fase 1)
- **1.1:** Verificar dominio `furgo.mx` en NIC México y búsqueda fonética/figurativa de "Furgo" en MARCia (Clases 9 y 42).
- **1.2 – 1.4:** Verificar e.firma SAT, constituir SAS / régimen fiscal y tramitar CSD, registrar marca ante IMPI y abrir cuenta bancaria empresarial.

---

## 7. Mapa Completo de Documentación Sincronizada

### En el Repositorio Git (`main`)
| Archivo | Contenido |
| :--- | :--- |
| `README.md` | Portada técnica, estructura, arranque local (`8001`), migraciones y pruebas. |
| `docs/HANDOFF_CONTEXTO_AGENTE.md` | **Este documento** — contexto maestro de traspaso para agentes IA. |
| `docs/MANUAL_PLATAFORMA.md` | Manual funcional/operativo completo, arquitectura, endpoints API y mapa de versiones. |
| `docs/GUIA_CAPACITACION_CLIENTES.md` | Manual práctico no técnico por rol para capacitar estéticas clientes. |
| `docs/SEGURIDAD_CUMPLIMIENTO.md` | Matriz auditable OWASP Top 10, NIST SP 800-63B, PCI-DSS v4.0, ISO 27001 y LFPDPPP. |
| `docs/GUIA_MIGRACION_NUBE.md` | Guía paso a paso de despliegue cloud (`v0.6.1`), DNS, env vars, checklist y rollback. |
| `CHANGELOG.md` | Historial cronológico completo (`v0.1.0` → `v0.6.1`). |
| `landing/README.md` y `landing/assets/README_DISENOS.md` | Documentación del sitio comercial, registro y 4 slots de diseño propio. |

### En Google Drive (`Proyoh/furgo.mx/`)
- **`furgo-mx-avances.md`**: Seguimiento maestro formato Proyoh v2 (24 tareas por fase, presupuesto, normativas, bitácora de decisiones y siguientes pasos).
- **`Manual de la Plataforma — furgo.mx (v0.6.1)`**: Google Doc maestro en 3 pestañas (`Manual Técnico y Operativo`, `Guía de Capacitación Clientes`, `Ciberseguridad y Cumplimiento`).
- **`Análisis de Competencia/`**: `Bitácora de Inteligencia Competitiva — furgo.mx (Maestro)` y `Matriz Comparativa de Planes y Precios — furgo.mx (Maestro)` (investigación de 16 plataformas en México, 30 nov 2026).

---

## 8. Comandos Rápidos para el Agente

```bash
# Arrancar servidor unificado local (puerto 8001)
./iniciar_local.sh

# Ejecutar toda la suite de pruebas automatizadas (53 pruebas)
pytest backend/tests/ -v
# (o con venv local: backend/venv/bin/python3 -m pytest backend/tests/ -v)

# Sembrar 10 empresas demo multi-plan
python3 backend/scripts/seed_demo_tenants.py

# Generar historial de citas >= 1 año para pruebas de predicciones
python3 backend/scripts/seed_citas_historicas.py --todas --dry-run
```
