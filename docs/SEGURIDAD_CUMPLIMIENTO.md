# Bitácora de Ciberseguridad y Cumplimiento — furgo.mx

**Versión auditada:** `v0.6.1`
**Última actualización:** 11 de diciembre de 2026
**Estándares de referencia:** OWASP Top 10 (2021) / ASVS, NIST SP 800-63B, PCI-DSS v4.0 (SAQ-A), ISO/IEC 27001 y LFPDPPP (México).
**Suite automatizada de verificación:** `53/53` pruebas aprobadas (`pytest backend/tests/ -v`, incluyendo `test_rbac_security.py`, `test_security_hardening.py`, `test_registro_self_service.py`, `test_predicciones.py`, `test_visibilidad_ingresos_y_notas.py` y `test_seed_citas_historicas.py`).

---

## 1. Matriz de Controles por Estándar

### 1.1 OWASP Top 10 (2021)

| Categoría OWASP | Estado | Controles Implementados en `furgo.mx` | Evidencia en Código / Pruebas |
| :--- | :---: | :--- | :--- |
| **A01 — Broken Access Control** | Cumplido | RBAC *fail-closed* en servidor por actividad (incluido `caja_ver_ingresos_totales` que limita a perfiles operativos a movimientos del día); aislamiento multi-tenant (`organizacion_id` / `sucursal_id`) anti-IDOR; Kill-Switch en vivo; JWT criptográfico exclusivo `type='superadmin'` en 100% de rutas Super Admin; login neutro sin exposición de otras estéticas; visibilidad de notas personales aislada entre compañeros con supervisión en modo solo lectura exclusiva del `Dueño` (HTTP `403` en edición/borrado ajeno); enmascaramiento telefónico también aplicado en predicciones del Dashboard. | `backend/core/rbac.py`, `backend/services/perfiles_permisos.py`, `backend/services/notas.py`, `backend/services/predicciones.py`, `backend/routers/superadmin.py`, `backend/routers/auth.py`, `test_rbac_security.py`, `test_security_hardening.py`, `test_visibilidad_ingresos_y_notas.py`, `test_predicciones.py` |
| **A02 — Cryptographic Failures** | Cumplido | Contraseñas hasheadas con **PBKDF2-HMAC-SHA256 (600,000 iteraciones + salt aleatorio de 16 bytes)** en registro *self-service*, Super Admin y login, con comparación en tiempo constante (`hmac.compare_digest`); upgrade transparente desde SHA-256 heredado; exclusión estricta de `password_hash` y `pin` en respuestas API; secreto `JWT_SECRET_KEY` obligatorio desde entorno. | `backend/core/security.py`, `backend/services/registro.py`, `test_security_hardening.py`, `test_registro_self_service.py` |
| **A03 — Injection & XSS** | Cumplido | Consultas parametrizadas vía SDK Supabase (cero SQL concatenado en Python); validación estricta Pydantic en entradas (`SaasRegistroRequest`, `NotaOperativaCreate`, `CorteCajaConfigUpdate`, etc.); sanitización central `escapeHtml()` en todas las vistas HTML dinámicas (`SuperAdminApp.js`, `ClientesView.js`, `DashboardView.js`, `NotasDelDiaManager.js`, `UpgradePlanModal.js`, `landing/js/*`) + política CSP. | `frontend/js/core/sanitize.js`, `backend/schemas/*.py`, `backend/main.py` |
| **A04 — Insecure Design** | Cumplido | Separación de tokens (`org`, `session`, `impersonate` 30 min, `superadmin` 8 h); OTP de 6 dígitos de un solo uso para operaciones críticas de caja/cancelación; **Corte de Caja Ciego con Reconteo (`ciego_reconteo`) por defecto** que impide conocer el efectivo esperado antes del arqueo y resguarda sobrantes para auditoría; **inmutabilidad absoluta de Notas Públicas** (bloqueo HTTP `403` a modificación/eliminación); cuotas de negocio validadas en servidor (`QuotaService`); aprovisionamiento transaccional con rollback automático en `/api/saas/registro`. | `backend/services/autorizaciones.py`, `backend/services/corte_config.py`, `backend/services/notas.py`, `backend/services/cuotas.py`, `backend/services/registro.py`, `test_visibilidad_ingresos_y_notas.py` |
| **A05 — Security Misconfiguration** | Cumplido | CORS restringido por lista blanca (`CORS_ALLOWED_ORIGINS`, prohibiendo `*` con credenciales); cabeceras HTTP defensivas (`CSP`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `HSTS` en HTTPS); bloqueo de contraseñas default y sembrado demo en `ENVIRONMENT=production`; eliminación del botón demo en UI Super Admin. | `backend/main.py`, `backend/routers/superadmin.py`, `test_security_hardening.py`, `test_adsense_freemium.py` |
| **A06 — Vulnerable Components** | En monitoreo | Dependencias mínimas fijadas en `backend/requirements.txt` (`fastapi`, `uvicorn`, `supabase`, `pydantic`, `PyJWT`, `python-dotenv`). *Recomendación pre-producción:* activar `pip-audit` y Dependabot en GitHub Actions. | `backend/requirements.txt` |
| **A07 — Auth Failures** | Cumplido | Rate limiting en ventana deslizante (`SlidingWindowRateLimiter`, HTTP `429` + `Retry-After`) en `/api/saas/login`, `/api/auth/login-pin`, `/api/auth/login-tenant`, `/api/superadmin/login`, `/api/saas/registro` (3/min y 10/h) y `/api/saas/registro/disponibilidad` (30/min); mensajes uniformes HTTP `401` anti-enumeración de cuentas. | `backend/core/rate_limit.py`, `backend/routers/auth.py`, `backend/routers/saas.py`, `test_security_hardening.py`, `test_registro_self_service.py` |
| **A08 — Software & Data Integrity** | Parcial (pendiente `3.3`) | Firmado criptográfico HS256 de todos los tokens; integridad transaccional en citas/caja; inmutabilidad de notas públicas operativas. *En Tarea `3.3`:* verificación obligatoria de firma criptográfica en webhooks de Stripe México / Mercado Pago e idempotencia por `event_id`. | `backend/core/security.py`, `backend/services/notas.py` |
| **A09 — Logging & Monitoring** | Cumplido | Bitácora inmutable `bitacora_auditoria` registrando identidad verificada del JWT (nunca headers spoofeables), logins fallidos, aprobaciones remotas, cuotas excedidas, creación de notas públicas, cambios de configuración de corte de caja, diferencias de arqueo (faltantes/sobrantes) y acciones bajo Impersonate. | `backend/core/rbac.py`, `backend/routers/operativo.py` |
| **A10 — SSRF** | Cumplido | El backend no realiza peticiones HTTP hacia URLs proporcionadas por el usuario. | Revisión estática de routers |

---

### 1.2 NIST SP 800-63B (Identidad y Autenticación Digital)

- **Almacenamiento de secretos:** PBKDF2-HMAC-SHA256 con 600,000 iteraciones y salt criptográfico único de 128 bits (`secrets.token_hex(16)`), superando el mínimo NIST.
- **Limitación de intentos fallidos:** máximo 5 intentos por minuto por `(IP, identificador)` y 20–25 por IP con cabecera `Retry-After`.
- **Anti-enumeración:** respuestas uniformes HTTP `401` ante usuario inexistente o contraseña incorrecta y pantalla de login neutra cuando no existe subdominio.
- **Expiración acotada de sesiones:** sesión operativa 24h, Super Admin 8h, Impersonate 30 min, solicitudes OTP de supervisor 30 min (uso único).

---

### 1.3 PCI-DSS v4.0 (Alcance Mínimo SAQ-A)

- **Principio de minimización de alcance:** `furgo.mx` **nunca** solicita, procesa, transmite ni almacena números de tarjeta (PAN), CVV ni fechas de expiración en sus servidores ni en Supabase.
- **Integración obligatoria en Tarea `3.3`:** todos los cobros de suscripciones y add-ons se delegarán a **Stripe Checkout / Stripe Elements** o **Mercado Pago Checkout Pro**, recibiendo únicamente identificadores opacos (`pasarela_cliente_id`, `pasarela_suscripcion_id`) y validando la firma criptográfica del webhook antes de activar planes o add-ons.

---

### 1.4 ISO/IEC 27001 y LFPDPPP (México)

- **Control de acceso y defensa en profundidad (A.9):** RBAC en aplicación (incluyendo privacidad financiera `caja_ver_ingresos_totales`) + migraciones SQL con **Row Level Security (RLS)** en Supabase (`002_rls_multitenant_iso27001.sql` y `003_notas_operativas.sql`).
- **Prevención de fraude interno (Control Financiero):** modo `ciego_reconteo` por defecto en corte de caja con trazabilidad exacta en bitácora y separación de funciones entre cajero y Dueño/Administrador.
- **Privacidad desde el diseño (LFPDPPP):**
  - Enmascaramiento de teléfonos de clientes finales a los últimos 4 dígitos para personal operativo no administrador (tanto en buscador de clientes como en el motor predictivo del Dashboard).
  - Distinción explícita de roles **Responsable** (estéticas suscritas) y **Encargado** (dueños de mascotas) publicada en `/privacidad` (`landing/privacidad.html`).
  - Declaración transparente de cookies publicitarias de Google AdSense exclusivamente en Plan Freemium (y ausencia total en planes de pago).
  - Registro de marca de tiempo de consentimiento electrónico (`acepto_terminos_en` en `organizaciones`, conforme a NOM-151 / Código de Comercio).

---

## 2. Checklist Obligatorio antes de Salir a Producción (Fase 4)

1. Configurar en el servidor cloud (Render / Railway):
   - `ENVIRONMENT=production`
   - `JWT_SECRET_KEY` aleatorio de al menos 64 caracteres hex (`openssl rand -hex 32`)
   - `SUPERADMIN_EMAIL` y `SUPERADMIN_PASSWORD` fuerte (prohibido usar contraseñas de prueba)
   - `CORS_ALLOWED_ORIGINS=https://furgo.mx,https://www.furgo.mx,https://app.furgo.mx`
2. Ejecutar en el SQL Editor de Supabase producción (en orden):
   - `backend/scripts/migrations/001_catalogo_planes_suscripciones_addons.sql`
   - `backend/scripts/migrations/002_rls_multitenant_iso27001.sql`
   - `backend/scripts/migrations/003_notas_operativas.sql`
   - `backend/scripts/migrations/004_corte_caja_ciego.sql`
3. Retirar los valores precargados de desarrollo (`value="elgranjuy@gmail.com"`, `value="superadmin1234"` y la leyenda de credenciales por defecto) en `#form-sa-login` dentro de `frontend/superadmin.html` antes de publicar en la nube.
4. Activar respaldos diarios automáticos (PITR / Daily Backups) en Supabase y HTTPS forzado con SSL en Vercel + Render/Railway (ver `docs/GUIA_MIGRACION_NUBE.md`).
5. En Tarea `3.3`, configurar `STRIPE_WEBHOOK_SECRET` (o secreto de firma de Mercado Pago) y probar eventos en *sandbox*.

---

## 3. Historial de Auditorías de Seguridad

| Fecha | Versión | Alcance | Hallazgos Críticos/Altos | Estado |
| :--- | :---: | :--- | :---: | :---: |
| 2026-11-29 | `v0.5.1` | Auditoría RBAC, IDOR cross-tenant, escalación de privilegios e Impersonate | 4 resueltos (`test_rbac_security.py`) | Cerrada |
| 2026-12-01 | `v0.5.5` | Auditoría integral OWASP Top 10, NIST SP 800-63B, PCI-DSS e ISO 27001 (Super Admin JWT, `/contexto-inicial`, PBKDF2 600k, rate limiting, CORS/headers, XSS, RLS) | 7 resueltos (`test_security_hardening.py`) | Cerrada |
| 2026-12-04 | `v0.6.0` | Verificación de registro público *self-service* (PBKDF2 600k, rate limit anti-spam 429, cero fuga cross-tenant, consentimiento LFPDPPP y rollback transaccional) | 0 abiertos (`test_registro_self_service.py`) | Cerrada |
| 2026-12-05 | `v0.6.1` | Verificación de privacidad financiera por perfil (`caja_ver_ingresos_totales`), corte ciego con reconteo anti-fraude, inmutabilidad de notas públicas, aislamiento de notas personales con supervisión solo lectura del Dueño, privacidad telefónica en predicciones y login neutro sin fuga de tenant | 0 abiertos (`test_visibilidad_ingresos_y_notas.py`, `test_predicciones.py`, `test_security_hardening.py` — 53/53) | Cerrada |
