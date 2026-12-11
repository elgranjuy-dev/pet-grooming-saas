# Guía de Migración y Despliegue a la Nube — furgo.mx

**Versión de referencia:** `v0.6.1`
**Última actualización:** 11 de diciembre de 2026
**Repositorio:** `elgranjuy-dev/pet-grooming-saas` (rama `main`)
**Arquitectura:** FastAPI (Python 3.12+) + Supabase (PostgreSQL + RLS) + Frontend Modular ES6 + Sitio Comercial Estático.

> Esta guía actualiza y reemplaza el borrador inicial `documento.txt` (`v0.5.0`, PR #1), reflejando el blindaje de ciberseguridad ya implementado (`v0.5.5`–`v0.6.1`) y las 4 migraciones SQL vigentes (`001` a `004`).

---

## 1. Arquitectura Objetivo en Producción

```text
[Usuario / Estética Canina]
      │
      ├── https://furgo.mx (y www.furgo.mx → 301 a apex)
      │     Sitio comercial estático + /registro + /privacidad + /terminos (carpeta landing/)
      │     Proveedor: Vercel o Cloudflare Pages
      │
      ├── https://app.furgo.mx (y *.furgo.mx para subdominios de estéticas)
      │     Panel Operativo CRM + Consola Super Admin (carpeta frontend/)
      │     Proveedor: Vercel o Cloudflare Pages
      │     Apunta vía window.API_BASE_URL (o rewrite /api/*) a https://api.furgo.mx/api
      │
      ├── https://api.furgo.mx
      │     Backend FastAPI + Uvicorn (carpeta backend/)
      │     Proveedor: Render o Railway
      │     Healthcheck: GET /api/health → {"status":"ok","version":"0.6.1","service":"furgo-mx-backend"}
      │
      └── Supabase (PostgreSQL gestionado: pet-grooming-saas-prod)
            Base de datos multi-tenant con Row Level Security (RLS), migraciones 001–004
            y respaldos automáticos diarios (PITR / Daily Backups).
```

---

## 2. Prerrequisitos antes de Desplegar

1. **Dominio `furgo.mx`** registrado (NIC México / registrador acreditado) con gestión DNS (Cloudflare DNS recomendado para SSL automático y proxy).
2. **Proyecto Supabase de producción** (`pet-grooming-saas-prod`) separado del proyecto de pruebas.
3. **Cuenta en Render o Railway** conectada a `elgranjuy-dev/pet-grooming-saas` (rama `main`).
4. **Cuenta en Vercel o Cloudflare Pages** conectada al mismo repositorio para desplegar `frontend/` y `landing/` de forma independiente.
5. **Secretos criptográficos de producción** (nunca reutilizar claves locales):
   ```bash
   openssl rand -hex 32   # Para JWT_SECRET_KEY (mínimo 64 caracteres hex)
   ```

---

## 3. Estado de Controles de Seguridad y Ajustes Previos Pendientes

### 3.1 Controles ya implementados en código (`v0.5.5` – `v0.6.1`)
- **CORS restringido por lista blanca:** `backend/main.py` lee `CORS_ALLOWED_ORIGINS` (nunca `*` con credenciales) y soporta subdominios `https://*.furgo.mx`.
- **Cabeceras OWASP defensivas:** middleware activo con `CSP`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy` y `HSTS` automático sobre HTTPS.
- **Protección de Super Admin en modo producción:** con `ENVIRONMENT=production`, el backend rechaza contraseñas por defecto (`superadmin1234`), exige `JWT_SECRET_KEY` explícito y bloquea `/api/superadmin/seed-freemium-demo`.
- **Hashing y Anti-Fuerza Bruta:** PBKDF2-HMAC-SHA256 (600,000 iteraciones + salt aleatorio de 16 bytes) y `SlidingWindowRateLimiter` (HTTP `429` + `Retry-After`) en login y registro público.

### 3.2 Ajustes obligatorios antes de exponer públicamente
1. **Limpiar valores precargados de desarrollo en `frontend/superadmin.html`:**
   - Retirar `value="elgranjuy@gmail.com"`, `value="superadmin1234"` y el texto de ayuda `"Credenciales por defecto: ..."` del formulario `#form-sa-login` (líneas 42–54).
2. **Configurar URL de API en Frontend y Landing separados del Backend:**
   - En `frontend/index.html` y `frontend/superadmin.html` (y en `landing/js/main.js` / `landing/js/registro.js` si se sirven en dominio aparte), inyectar antes de cargar los módulos:
     ```html
     <script>window.API_BASE_URL = 'https://api.furgo.mx/api';</script>
     ```
   - Alternativa recomendada en Vercel: configurar rewrites en `vercel.json` para reenviar `/api/:path*` → `https://api.furgo.mx/api/:path*`, evitando *preflight* CORS innecesarios.
3. **Actualizar `SITE_CONFIG` en `landing/js/main.js`:**
   - Reemplazar `whatsappNumber` con el número oficial de ventas/soporte y configurar `demoWebhookUrl` si se usa webhook externo.
4. **Colocar `ads.txt` en la raíz pública** durante Fase 4.4 (aprobación de Google AdSense).

---

## 4. Paso 1 — Base de Datos y Migraciones en Supabase

1. Verificar que existan las tablas base en `pet-grooming-saas-prod`:
   `organizaciones`, `sucursales`, `usuarios_crm`, `clientes`, `mascotas`, `citas`, `caja`, `inventario`, `servicios_catalogo`, `agenda_config`, `agenda_plantilla_semanal`, `agenda_excepciones`, `asistencias`, `perfiles_permisos`, `bitacora_auditoria`.
2. Ejecutar las **4 migraciones SQL idempotentes** en orden secuencial en el SQL Editor de Supabase:
   1. `backend/scripts/migrations/001_catalogo_planes_suscripciones_addons.sql`
   2. `backend/scripts/migrations/002_rls_multitenant_iso27001.sql`
   3. `backend/scripts/migrations/003_notas_operativas.sql`
   4. `backend/scripts/migrations/004_corte_caja_ciego.sql`
3. Usar la clave `service_role` (o `sb_secret_...`) **exclusivamente en el backend** (`SUPABASE_KEY`), jamás en frontend.
4. Activar **Daily Backups / PITR** en Supabase y verificar índices en:
   - `organizaciones(email_propietario)` y `organizaciones(subdominio)`
   - `citas(organizacion_id, sucursal_id, fecha_hora)`
   - `clientes(organizacion_id, telefono)` y `mascotas(organizacion_id, cliente_id)`
   - `bitacora_auditoria(organizacion_id, created_at)`

---

## 5. Paso 2 — Despliegue del Backend FastAPI (Render o Railway)

1. Conectar el repositorio `elgranjuy-dev/pet-grooming-saas` (rama `main`):
   - **Runtime:** Python 3.12
   - **Root Directory:** `/` (raíz del repo para preservar imports `backend.*`)
   - **Build Command:** `pip install -r backend/requirements.txt`
   - **Start Command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
2. Variables de entorno en producción:

| Variable | Obligatoria | Ejemplo / Descripción |
| :--- | :---: | :--- |
| `ENVIRONMENT` | Sí | `production` (activa guardas estrictas de seguridad) |
| `SUPABASE_URL` | Sí | `https://<proyecto-prod>.supabase.co` |
| `SUPABASE_KEY` | Sí | Clave `service_role` o `sb_secret_...` de producción |
| `JWT_SECRET_KEY` | Sí | 64+ caracteres hex aleatorios (`openssl rand -hex 32`) |
| `SUPERADMIN_EMAIL` | Sí | Correo maestro de producción |
| `SUPERADMIN_PASSWORD` | Sí | Contraseña robusta de producción (no default) |
| `CORS_ALLOWED_ORIGINS` | Sí | `https://furgo.mx,https://www.furgo.mx,https://app.furgo.mx` |
| `ADSENSE_CLIENT_ID` | Fase 4.4 | `ca-pub-XXXXXXXXXXXXXXXX` (solo cuentas Freemium) |
| `ADSENSE_SLOT_DASHBOARD` | Fase 4.4 | ID de unidad Leaderboard `728×90` / `320×100` |
| `ADSENSE_SLOT_AGENDA` | Fase 4.4 | ID de unidad Leaderboard `728×90` / `320×100` |
| `ADSENSE_SLOT_SIDEBAR` | Fase 4.4 | ID de unidad Small Square `200×200` |
| `ADSENSE_TEST_MODE` | Opcional | `false` en producción |
| `STRIPE_WEBHOOK_SECRET` | Fase 3.3 | Secreto de firma de webhooks Stripe / Mercado Pago |

3. Verificar el despliegue:
   ```bash
   curl -i https://api.furgo.mx/api/health
   # Esperado HTTP 200: {"status":"ok","version":"0.6.1","service":"furgo-mx-backend"}
   ```

---

## 6. Paso 3 — Frontend CRM (`app.furgo.mx`) y Sitio Comercial (`furgo.mx`)

### 6.1 CRM Operativo + Super Admin (`app.furgo.mx`)
- **Proveedor:** Vercel o Cloudflare Pages
- **Root Directory:** `frontend` (sin paso de compilación; Output Directory `.`)
- **Dominios:** `app.furgo.mx` (y wildcard `*.furgo.mx` cuando se habiliten subdominios por estética).
- Configurar rewrites `/api/*` → `https://api.furgo.mx/api/*` (o `window.API_BASE_URL`).

### 6.2 Sitio Web Comercial (`furgo.mx` y `www.furgo.mx`)
- **Proveedor:** Vercel o Cloudflare Pages (proyecto independiente)
- **Root Directory:** `landing` (sin paso de compilación; Output Directory `.`)
- **Rutas limpias (rewrites en Vercel/Cloudflare):**
  - `/registro` → `/registro.html`
  - `/privacidad` → `/privacidad.html`
  - `/terminos` → `/terminos.html`
- Redirección `301` de `www.furgo.mx` hacia `https://furgo.mx`.

---

## 7. Paso 4 — DNS, SSL/TLS y Correo Corporativo

- **DNS:**
  - `A` / `ALIAS` `furgo.mx` → Vercel / Cloudflare Pages (Landing)
  - `CNAME` `www.furgo.mx` → destino de Landing (redirect 301 a apex)
  - `CNAME` `app.furgo.mx` → Vercel / Cloudflare Pages (CRM)
  - `CNAME` `api.furgo.mx` → Render / Railway (Backend FastAPI)
- **SSL/HTTPS:** TLS automático activo con redirección forzada HTTP → HTTPS y `HSTS`.
- **Correo transaccional (`hola@furgo.mx`, Fase 5.2):** configurar registros `SPF`, `DKIM` y `DMARC` según el proveedor (Resend o SendGrid).

---

## 8. Paso 5 — Checklist de Validación Post-Despliegue

- [ ] `GET https://api.furgo.mx/api/health` responde HTTP `200` con `"version": "0.6.1"`.
- [ ] `https://furgo.mx`, `/registro`, `/privacidad` y `/terminos` cargan con SSL válido, precios vivos desde `/api/saas/planes` y cero errores de consola.
- [ ] Registro *self-service* (`POST /api/saas/registro`) crea estética en `< 10s`, guarda `acepto_terminos_en` y realiza auto-login 1-Click.
- [ ] `https://app.furgo.mx` muestra login neutro sin exponer datos de otras estéticas y se comunica con `api.furgo.mx` sin errores CORS.
- [ ] `https://app.furgo.mx/superadmin.html` no contiene credenciales precargadas en HTML y solo acepta credenciales de producción.
- [ ] Kill-Switch (`Suspendida`) bloquea peticiones con HTTP `403` y muestra la pantalla de pago pendiente.
- [ ] Pruebas de aislamiento: tenant A no puede leer ni modificar datos del tenant B (RBAC + RLS).
- [ ] Corte de Caja `ciego_reconteo` y Notas del Día persisten en Supabase (tablas migradas `003` y `004`, no en fallback JSON local).
- [ ] Backups diarios de Supabase y monitoreo externo de `/api/health` (UptimeRobot / Better Stack) activos.

---

## 9. Plan de Rollback

1. **Backend (Render/Railway):** rollback en 1 clic al último despliegue estable desde el panel.
2. **Frontend / Landing (Vercel/Cloudflare):** promoción inmediata del deployment inmutable anterior.
3. **Base de Datos (Supabase):** snapshot manual / `pg_dump` obligatorio antes de cualquier migración destructiva y validación previa en staging.
4. **Desarrollo Local:** `./iniciar_local.sh` en puerto `8001` permanece aislado y sin afectar producción.
