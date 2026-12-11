# Changelog

Todos los cambios notables en este proyecto serán documentados en este archivo.

## [v0.6.1] - 2026-12-05 - Retención Predictiva, Privacidad Financiera, Corte Ciego con Reconteo y Notas del Día

### Added
- **Motor Predictivo de Próximas Citas y Retención Proactiva (`backend/services/predicciones.py`, `frontend/js/views/DashboardView.js`, `frontend/index.html`, `backend/tests/test_predicciones.py`):** Servicio POO `PredictionService` que analiza el historial de citas completadas por mascota para estimar cadencia personalizada, fecha probable de siguiente visita y nivel de urgencia (`vencida`, `esta_semana`, `proxima`, `estable`). Integrado en `GET /api/dashboard` (respetando enmascaramiento telefónico RBAC) y widget interactivo arrastrable/minimizable `dash-predicciones-citas` con filtros por estado, búsqueda instantánea, botón **WhatsApp 1-Click**, copia de recordatorio y acceso directo a agendar.
- **Control de Privacidad Financiera por Perfil (`caja_ver_ingresos_totales`):** Nuevo permiso RBAC en `backend/services/perfiles_permisos.py` (`Dueño` y `Administrador`: `edicion_total`; `Recepcionista`, `Cajero` y `Estilista`: `sin_acceso`). Enforced en servidor en `GET /api/dashboard` (sustituyendo acumulados históricos por métricas exclusivas de hoy) y `GET /api/caja` (restringiendo movimientos visibles al día en curso) con actualización reactiva de tarjetas en `DashboardView.js` e `InventarioCajaView.js`.
- **Corte de Caja Configurable con Modo `Ciego con Reconteo` por Defecto (`backend/services/corte_config.py`, `backend/scripts/migrations/004_corte_caja_ciego.sql`):** Tres modos configurables desde **Configuración y Personal** (`abierto`, `ciego_reconteo` como valor predeterminado en todas las capas y `ciego_total`), endpoints `GET/PUT /api/caja/corte-config` y `GET /api/caja/resumen-corte-hoy`, y lógica de 2 intentos en `POST /api/checkout`: en `ciego_reconteo`, si hay diferencia en el 1er intento solicita reconteo sin revelar el monto esperado; en el 2º intento notifica al cajero únicamente si existe **faltante** (para corrección/reposición en el momento) mientras conserva cualquier **sobrante** en auditoría confidencial para el Dueño.
- **Cuaderno Flotante Arrastrable de Notas del Día en Pantalla Completa (`backend/services/notas.py`, `backend/scripts/migrations/003_notas_operativas.sql`, `frontend/js/core/NotasDelDiaManager.js`, `frontend/index.html`):** Botón flotante arrastrable (`#fab-notas-dia`, posición persistente) accesible desde cualquier vista del CRM con modal en pantalla completa (`#modal-notas-dia`), switch entre **Notas Personales** (editables/eliminables por su autor, ocultas a compañeros) y **Notas Públicas Permanentes** (inmutables con selección de perfiles visibles), selector de fecha, **búsqueda instantánea sin acentos + botón `Filtros` dinámico** (rangos `Esta fecha`, `Últimos 7 días`, `Últimos 30 días`, `Todas`; filtro por perfil del autor y `Solo mis notas`) disponible en todos los perfiles, y **supervisión total del `Dueño` en modo solo lectura** sobre todas las notas de la sucursal (incluyendo personales).
- **Buscador Dinámico Visible de Clientes SaaS en Super Admin (`frontend/superadmin.html`, `frontend/js/SuperAdminApp.js`):** Caja de búsqueda permanente en el encabezado del Directorio de Clientes SaaS con limpieza `×` y tecla `Esc`, filtrando por nombre, correo, plan, estado y sucursales.
- **Generador Idempotente de Historial de Citas >= 1 Año (`backend/scripts/seed_citas_historicas.py`, `backend/tests/test_seed_citas_historicas.py`):** Script reproducible con 8 arquetipos de frecuencia (estructuradas y aleatorias), caja histórica sincronizada y banderas `--todas`, `--reset` y `--dry-run`.
- **Guía de Capacitación y Operación Diaria para Clientes (`docs/GUIA_CAPACITACION_CLIENTES.md`):** Manual práctico no técnico por rol (Dueño, Administrador, Recepcionista, Cajero, Estilista) para onboarding de estéticas clientes y soporte comercial.
- **Kit de Traspaso y Migración Cloud (`docs/HANDOFF_CONTEXTO_AGENTE.md`, `docs/GUIA_MIGRACION_NUBE.md`):** Documento maestro consolidado para onboarding de agentes IA/desarrolladores y guía actualizada de despliegue a producción (reemplazando el borrador `v0.5.0` de PR #1).
- **Suite Automatizada Ampliada (`53/53` pruebas):** Nuevas suites `backend/tests/test_predicciones.py`, `backend/tests/test_seed_citas_historicas.py` y `backend/tests/test_visibilidad_ingresos_y_notas.py`.

### Changed
- `frontend/superadmin.html` y `frontend/js/SuperAdminApp.js`: Eliminación del botón `+ Freemium Demo` de la interfaz visual de Super Admin (manteniendo la herramienta limpia para operación comercial).
- `backend/main.py`: Actualización de versión de la API y `/api/health` a `0.6.1`.
- `README.md`, `landing/README.md`, `docs/MANUAL_PLATAFORMA.md`, `docs/SEGURIDAD_CUMPLIMIENTO.md` y documentación maestra en Google Drive / Proyoh: Sincronización documental integral a `v0.6.1` (puerto local `8001`, 53/53 pruebas automatizadas y merge a `main`).

### Fixed
- `backend/routers/auth.py` y `frontend/js/App.js`: Eliminación del respaldo que mostraba el nombre de la primera estética registrada cuando se accede a `/` sin subdominio, garantizando pantalla de inicio neutra (`furgo.mx`).
- `backend/scripts/seed_citas_historicas.py`: Cambio a `select("*")` en consulta de `mascotas` para compatibilidad con esquemas Supabase que calculan `visitas_acumuladas` dinámicamente.

## [v0.6.0] - 2026-12-04 - Registro Público Self-Service Transaccional (Tarea 3.2)

### Added
- `backend/services/registro.py` y `backend/schemas/saas.py`: Servicio POO `RegistroSelfService` y esquema Pydantic `SaasRegistroRequest` con validación estricta de nombre, subdominio DNS reservado/único, correo, contraseña (>=8 caracteres), PIN de 4 dígitos y consentimiento legal obligatorio (`acepta_legales: true`).
- `backend/routers/saas.py`: Endpoints públicos `GET /api/saas/registro/disponibilidad` (verificación en tiempo real de subdominio y correo con sugerencia automática y rate limit de 30 req/min sin filtrar otros tenants) y `POST /api/saas/registro` (`HTTP 201 Created`, rate limit anti-spam de 3/min y 10/h por IP) que aprovisiona en una sola operación transaccional con rollback automático: organización con hash **PBKDF2-HMAC-SHA256 (600,000 iteraciones)** y `acepto_terminos_en` / `version_terminos`, `Sucursal Matriz`, usuario `Dueño` con PIN, `agenda_config`, `agenda_plantilla_semanal` (7 días), `servicios_catalogo` (3 servicios semilla), `suscripciones` y registro `REGISTRO_SELF_SERVICE` en `bitacora_auditoria`, emitiendo JWT operativo inmediato.
- `backend/tests/test_registro_self_service.py`: Suite automatizada de 8 pruebas validando disponibilidad en vivo, alta *end-to-end* (<10s) en Freemium (con AdSense activo) y Pro anual (sin anuncios), conflictos HTTP `409` (`SUBDOMAIN_UNAVAILABLE` / `EMAIL_ALREADY_REGISTERED`), validaciones HTTP `422`, rollback transaccional ante fallo en sucursal, respaldo si migración `002` aún no aplica y rate limiting anti-spam HTTP `429`.

### Changed
- `landing/js/registro.js`, `landing/registro.html` y `landing/css/styles.css`: Conexión en vivo al backend transaccional (`/api/saas/registro/disponibilidad` con verificación *debounced* y sugerencia clicable, soporte `?billing=anual|mensual`, manejo estructurado de errores `409`/`422`/`429` y *auto-login* 1-Click hacia `/` guardando sesión JWT y perfiles para operar de inmediato).
- `backend/main.py`: Actualización de versión de API y `/api/health` a `0.6.0`.
- `README.md`, `docs/MANUAL_PLATAFORMA.md` y `docs/SEGURIDAD_CUMPLIMIENTO.md`: Sincronización documental a `v0.6.0` (46/46 pruebas automatizadas).

## [v0.5.5] - 2026-12-01 - Blindaje Integral de Ciberseguridad (OWASP Top 10 / NIST SP 800-63B / ISO 27001)

### Added
- `backend/core/rate_limit.py`: Limitador de tasa en ventana deslizante (*thread-safe*) contra ataques de fuerza bruta y *credential stuffing* (HTTP 429 con `Retry-After`) aplicado en `/api/saas/login`, `/api/auth/login-pin`, `/api/auth/login-tenant` y `/api/superadmin/login`.
- `backend/scripts/migrations/002_rls_multitenant_iso27001.sql`: Migración SQL idempotente para habilitar **Row Level Security (RLS)** multi-tenant en Supabase en todas las tablas operativas y agregar la columna de consentimiento legal `acepto_terminos_en` en `organizaciones`.
- `frontend/js/core/sanitize.js`: Utilidad central `escapeHtml()` anti-XSS (OWASP A03).
- `backend/tests/test_security_hardening.py`: Suite automatizada de pruebas de ciberseguridad validando protección criptográfica Super Admin, cierre de fuga de directorio/PII, PBKDF2 con salt y upgrade transparente, rate limiting HTTP 429, modo producción, cabeceras OWASP/HSTS, CORS restringido y migración RLS.

### Security
- `backend/core/security.py`: Migración de hashing de contraseñas a **PBKDF2-HMAC-SHA256 (600,000 iteraciones + salt aleatorio de 16 bytes)** conforme a NIST SP 800-63B y OWASP, con verificación en tiempo constante y rehash automático de credenciales SHA-256 heredadas; emisión y verificación criptográfica de JWT exclusivo `type='superadmin'`.
- `backend/routers/superadmin.py`, `frontend/js/core/ApiClient.js` y `frontend/js/SuperAdminApp.js`: Dependencia obligatoria `Depends(require_superadmin)` en 100% de las rutas de gobierno Super Admin, bloqueo de contraseñas por defecto y de `/seed-freemium-demo` en `ENVIRONMENT=production`, e inyección automática de `X-Superadmin-Token` con cierre seguro ante expiración 401.
- `backend/routers/auth.py`: Eliminación de la fuga de directorio de organizaciones y correos `email_propietario` en `GET /api/contexto-inicial`, respuestas uniformes HTTP 401 anti-enumeración y deshabilitación de hashes legacy en producción.
- `backend/main.py`: Reemplazo de CORS abierto `*` por lista blanca configurable (`CORS_ALLOWED_ORIGINS`) y middleware de cabeceras defensivas (`CSP`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `HSTS`).
- `frontend/js/SuperAdminApp.js` y `frontend/js/views/ClientesView.js`: Sanitización de interpolaciones dinámicas en `innerHTML` contra XSS almacenado y reflejado.

## [v0.5.4] - 2026-12-01 - Sitio Web Comercial de furgo.mx, Espacios para Diseños, /registro y Legales (Tarea 3.1B)

### Added
- `landing/registro.html` y `landing/js/registro.js`: Pantalla de registro *self-service* integrada al sistema visual Blue Heeler × Editorial, conectada en vivo a `GET /api/saas/planes` (preselección por `?plan=...`), vista previa de subdominio, medidor de fortaleza de contraseña, selección de add-ons de interés, consentimiento legal con *timestamp* ISO-8601 y lista para conectarse al aprovisionamiento transaccional de la Tarea 3.2.
- `landing/privacidad.html` y `landing/terminos.html`: Páginas legales completas bajo el mismo diseño web (Aviso de Privacidad Integral LFPDPPP con roles Responsable/Encargado, declaración de cookies de Google AdSense en Freemium y derechos ARCO; Términos y Condiciones SaaS México).
- `landing/assets/README_DISENOS.md`: Guía de 4 espacios dedicados (`data-design-slot` + carga automática desde `landing/assets/custom/`) con proporciones exactas (`16:9`, `16:10`, `4:5`, `4:3`) para insertar diseños propios sin editar código.
- `backend/main.py`: Rutas limpias `/registro`, `/privacidad` y `/terminos` redirigiendo al sitio comercial y actualización de versión a `0.5.4`.
- `backend/tests/test_web_comercial.py`: Pruebas automatizadas verificando rutas `/landing/`, `/registro`, `/privacidad`, `/terminos`, SEO (`<h1>` único, `<title>`, meta description), slots de diseño y conexión a `/api/saas/planes`.

### Changed
- `landing/index.html`, `landing/css/styles.css` y `landing/js/main.js`: Incorporación de la galería de espacios para diseños (`#disenos`), integración del Plan **Freemium** y de los **Complementos Opcionales (Add-ons)** hidratados dinámicamente desde `GET /api/saas/planes`, botones CTA apuntando a `./registro.html` y enlaces legales en pie de página.

## [v0.5.3] - 2026-12-01 - Catálogo Dinámico de Planes, Suscripciones y Add-ons (Tarea 3.1)

### Added
- `backend/scripts/migrations/001_catalogo_planes_suscripciones_addons.sql`: Migración SQL idempotente para Supabase creando las tablas `planes_catalogo`, `addons_catalogo`, `suscripciones` y `addons_organizacion`, semilla referencial editable (`es_precio_provisional = TRUE`) y sincronización inicial de suscripciones existentes.
- `backend/services/planes.py` y `backend/schemas/saas.py`: Servicio POO `PlanesService` que lee el catálogo de planes y add-ons en vivo desde Supabase (con fallback automático transparente si la migración aún no se ha ejecutado), consulta suscripciones/add-ons por organización y permite editar precios, cuotas y paquetes desde base de datos sin tocar código.
- `backend/routers/saas.py`: Endpoints `GET /api/saas/planes` (público para sitio web, registro y modal de upgrade) y `GET /api/saas/suscripcion` (autenticado con JWT por organización).
- `backend/routers/superadmin.py`, `frontend/superadmin.html` y `frontend/js/SuperAdminApp.js`: Nueva pestaña **Catálogo Planes y Add-ons** y endpoints `GET /api/superadmin/catalogo-planes`, `PATCH /api/superadmin/catalogo-planes/{codigo}`, `PATCH /api/superadmin/catalogo-addons/{codigo}`, `GET/POST /api/superadmin/organizaciones/{org_id}/addons` para ajustar tarifas tras el estudio de costos y competencia.
- `backend/tests/test_planes_addons.py`: Suite automatizada de pruebas validando modo fallback, lectura viva desde Supabase, edición protegida en Super Admin, asignación de add-ons a organizaciones e integridad de migración SQL y vistas HTML.

### Changed
- `backend/services/cuotas.py`, `frontend/index.html` y `frontend/js/core/UpgradePlanModal.js`: Sincronización del resumen de cuotas con el catálogo vivo de planes y visualización de la sección de **Complementos Opcionales (Add-ons)** con indicador de tarifas referenciales cuando `es_precio_provisional` está activo.
- `backend/main.py`: Registro de `saas.router` y actualización de versión de API a `0.5.3`.

## [v0.5.2] - 2026-12-01 - Contenedores de Google AdSense Exclusivos para Plan Freemium (Tarea 2.4)

### Added
- `frontend/js/core/AdSenseManager.js`: Gestor POO de publicidad que condiciona la inyección dinámica del script `adsbygoogle.js` exclusivamente cuando el plan vigente es `freemium`, renderiza anuncios en medidas oficiales de Google AdSense (Leaderboard `728×90` escritorio / `320×100` móvil en encabezados de Dashboard y Agenda, y Small Square `200×200` en el menú lateral izquierdo `#sidebar`, con acceso directo al modal de upgrade *"Quitar anuncios"*) y limpia/oculta completamente contenedores y script en planes de pago (`Básico`, `Pro`, `Enterprise`), pantallas de login o cuentas bloqueadas por pago.
- `backend/routers/operativo.py`: Endpoint autenticado `GET /api/adsense-config` que valida en vivo el plan desde `organizaciones` en base de datos, lee `ADSENSE_CLIENT_ID`, `ADSENSE_SLOT_DASHBOARD`, `ADSENSE_SLOT_AGENDA`, `ADSENSE_SLOT_SIDEBAR` y `ADSENSE_TEST_MODE` desde variables de entorno, publica `tamanos_oficiales` y devuelve `mostrar_anuncios: False` sin exponer configuración en planes de pago.
- `frontend/superadmin.html`, `frontend/js/SuperAdminApp.js`, `backend/routers/superadmin.py` y `backend/scripts/seed_freemium_demo.sql`: Botón desplegable de **Filtros** (por Plan, Estado Activas/Suspendidas y búsqueda rápida con contadores) y acción 1-Click **+ Freemium Demo** (`POST /api/superadmin/seed-freemium-demo`) para sembrar tenants Freemium de prueba.
- `backend/tests/test_adsense_freemium.py`: Suite automatizada de 10 pruebas (backend FastAPI + ejecución real de `AdSenseManager.js` en Node.js) validando autenticación JWT, visibilidad exclusiva en `Freemium`, ocultamiento automático en `Básico`/`Pro`/`Enterprise`, desactivación inmediata tras upgrade en vivo, ubicación en encabezados y menú lateral, y medidas oficiales de Google AdSense.

### Changed
- `frontend/index.html` y `frontend/css/styles.css`: Incorporación de los contenedores dedicados `#adsense-slot-dashboard` (en el encabezado superior de `#view-dashboard`), `#adsense-slot-agenda` (en el encabezado superior de `#view-agenda`) y `#adsense-slot-sidebar` (en el menú lateral `#sidebar`, oculto automáticamente al colapsar el menú o en modo barra superior), con clases CSS exactas (`.furgo-adsense-leaderboard` y `.furgo-adsense-sidebar-square`) y sin script estático de AdSense.
- `frontend/js/views/DashboardView.js`, `frontend/js/views/AgendaView.js` y `frontend/js/App.js`: Integración del ciclo de vida de `AdSenseManager` en carga de vistas, cambio de pestañas, inicio de sesión, bloqueo por pago e Impersonate.
- `backend/main.py`: Actualización de versión de API a `0.5.2`.

## [v0.5.1] - 2026-11-29 - Blindaje RBAC en Backend (Tarea 2.2), Tokens Temporales de Impersonate y Aprobaciones Remotas

### Added
- `backend/core/rbac.py`: Dependencias FastAPI de autenticación JWT multi-tenant (`get_current_session`), aislamiento estricto por `organizacion_id`/`sucursal_id`, Kill-Switch por petición, refresco en vivo de estado/rol desde `usuarios_crm` y cumplimiento dinámico en servidor de la Matriz de Perfiles y Permisos del tenant (`require_activity`, `require_any_activity`, `require_supervisor`).
- `backend/services/autorizaciones.py`: Servicio de solicitudes de autorización remota en línea (`AutorizacionesService`) con TTL de 30 minutos y código OTP de 6 dígitos de un solo uso para aprobación desde celular o PC.
- `backend/routers/operativo.py`: Endpoints `POST /api/autorizaciones/solicitar`, `GET /api/autorizaciones/pendientes` y `POST /api/autorizaciones/{solicitud_id}/resolver` para aprobar/rechazar operaciones críticas con 1 toque desde cualquier dispositivo.
- `frontend/index.html`, `frontend/js/App.js` y `frontend/js/views/AgendaView.js`: Modal dual de **Autorización de Supervisor** (PIN inmediato / Código OTP de 6 dígitos o Solicitud Online en vivo) y bandeja **Autorizaciones Remotas** con badge en tiempo real para Dueño/Administrador.
- `backend/tests/test_rbac_security.py`: Suite automatizada de 9 pruebas de seguridad (401/403, IDOR cross-tenant, Kill-Switch, RBAC dinámico, anti-escalación, PIN de supervisor, aprobación remota móvil, OTP de un solo uso, Impersonate con token temporal y revocación en vivo).

### Changed
- `backend/core/security.py`: Emisión de JWT de sesión completa (`generar_jwt_sesion`) incluyendo `usuario_id`, `rol`, `sucursal_id` y soporte para tokens temporales de Impersonate (30 min) con `impersonated_by` firmado, además de `validar_pin_supervisor`.
- `backend/routers/auth.py` y `backend/routers/superadmin.py`: Protección JWT en `GET /api/sucursales/{sucursal_id}/usuarios`, endurecimiento de `POST /api/auth/impersonate` con tokens temporales de 30 min y emisión de JWT de sesión completa en SuperAdmin Impersonate.
- `backend/routers/operativo.py`: Protección integral de todos los endpoints operativos (incluidos `/api/cuotas` y `/api/sucursales`) con dependencias RBAC, bloqueo de cancelaciones/reversiones/descuentos/ajustes negativos sin autorización de Supervisor, blindaje anti-escalación en `/personal` y `/perfiles*`, y registro inmutable en `bitacora_auditoria` usando siempre la identidad verificada del JWT.
- `frontend/js/core/ApiClient.js` y `frontend/js/core/SessionManager.js`: Propagación unificada de códigos estructurados de error (`SUPERVISOR_AUTH_REQUIRED` y `QUOTA_EXCEEDED`), adopción de tokens temporales firmados en Impersonate y prioridad del JWT de sesión de usuario al iniciar sesión.

## [v0.5.0] - 2026-11-29 - Motor de Cuotas por Plan y Modal de Actualización (Upgrade) (Tarea 2.3)

### Added
- `backend/services/cuotas.py`: Servicio `QuotaService` (y dependencia reutilizable `require_quota`) que consulta `max_sucursales`, `max_usuarios` y `max_clientes` en `organizaciones` (con catálogo unificado `Freemium`, `Básico`, `Pro` y `Enterprise`), calcula consumo actual, sugiere el siguiente plan de escalamiento y bloquea altas excedidas con error HTTP 403 estructurado (`code: "QUOTA_EXCEEDED"`) más registro en `bitacora_auditoria`.
- `backend/routers/operativo.py`: Nuevos endpoints `GET /api/cuotas` (resumen en tiempo real de consumo y planes) y `POST /api/sucursales` (alta de sucursales con control de cuota `max_sucursales`), además de soporte de resolución de `organizacion_id` desde JWT `Authorization: Bearer`.
- `backend/schemas/operativo.py`: Esquema `SucursalCreate`.
- `frontend/js/core/UpgradePlanModal.js` y `frontend/index.html`: Modal de actualización de plan (`#modal-upgrade-plan`) con Tailwind CSS que muestra la alerta de límite alcanzado, barras de consumo actual (sucursales, colaboradores y clientes), comparativa de planes (`Freemium`, `Básico`, `Pro`, `Enterprise`) con recomendación automática y acceso directo desde el menú lateral y la sección de Configuración/Sucursales.
- `backend/tests/test_cuotas.py`: Suite de pruebas automatizadas con `pytest` y `TestClient` para validar cuotas de clientes, usuarios, sucursales (operativo y Super Admin), HTTP 403 estructurado y resolución por JWT.

### Changed
- `backend/routers/operativo.py`: Protección de `POST /api/clientes` (`max_clientes`) y `POST /api/personal` (`max_usuarios`) mediante `QuotaService.validar_cuota` devolviendo HTTP 403 estructurado `QUOTA_EXCEEDED`.
- `backend/routers/superadmin.py` y `frontend/superadmin.html`: Sincronización del catálogo de planes incluyendo `Freemium` y validación unificada de `max_sucursales` con HTTP 403 estructurado en `POST /api/superadmin/organizaciones/{org_id}/sucursales`.
- `frontend/js/core/ApiClient.js`, `frontend/js/App.js`, `frontend/js/views/ClientesView.js` y `frontend/js/views/ConfigPersonalView.js`: Intercepción global de errores HTTP 403 `QUOTA_EXCEEDED` para abrir automáticamente el modal de upgrade, badges de cuota en Configuración y bloque de gestión de sucursales.

## [v0.4.0] - 2026-11-29 - Autenticación Corporativa JWT `/api/saas/login`, Consola Super Admin SaaS y Rebranding a `furgo.mx`

### Added
- `backend/requirements.txt`: Dependencia `PyJWT==2.9.0` instalada en `backend/venv` y soporte de `JWT_SECRET_KEY` en `backend/.env`.
- `backend/core/security.py`: Métodos estáticos en `SecurityManager` para hashing SHA-256 (`hash_password`), emisión de JWT HS256 con expiración de 24 horas (`generar_jwt_organizacion`) y verificación de firma/expiración (`verificar_jwt_organizacion`).
- `backend/routers/auth.py`: Esquema Pydantic `SaasLoginRequest(email, password)` y endpoint `POST /api/saas/login` que valida `email_propietario`, `password_hash` (HTTP 401), estado de suscripción (`estado_suscripcion` / `estado`, HTTP 403 si está `'suspendida'`), consulta las sucursales activas (`activa == True`) y devuelve `{ token, organizacion: { id, nombre, plan_nombre }, sucursales }`.
- `backend/schemas/superadmin.py`: Esquemas Pydantic para login maestro, alta integral de cliente SaaS (`TenantOnboardingCreate`), edición de suscripción/cuotas (`TenantUpdate`) y alta de sucursales adicionales (`SucursalTenantCreate`).
- `backend/routers/superadmin.py`: Endpoints `/api/superadmin/login`, `/api/superadmin/dashboard` (métricas MRR/ARR, clientes activos/suspendidos, consumo de cuotas y bitácora global), `/api/superadmin/organizaciones` (Onboarding 1-Click que aprovisiona Organización, Sucursal Matriz, usuario Dueño con PIN, configuración de agenda, plantilla semanal de 7 días y catálogo base de servicios), `/api/superadmin/organizaciones/{org_id}`, `/api/superadmin/organizaciones/{org_id}/toggle-estado` (Kill-Switch) y `/api/superadmin/organizaciones/{org_id}/sucursales`.
- `frontend/superadmin.html` y `frontend/js/SuperAdminApp.js`: Consola Maestra del Dueño del SaaS responsiva (`100vh`) con tablero financiero MRR/ARR, wizard de Onboarding 1-Click con Kit de Bienvenida copiable, gestión de planes/cuotas/sucursales, Kill-Switch en tiempo real y auditoría global.

### Changed
- `backend/routers/auth.py`: Validación de estado de suscripción (`Activa` vs `Suspendida`) durante el inicio de turno con PIN (Kill-Switch SaaS) y emisión de JWT corporativo.
- `frontend/js/core/SessionManager.js` y `frontend/js/core/ApiClient.js`: Integración de `POST /api/saas/login` (`iniciarSesionSaas`), almacenamiento de `saas_token` JWT en `sessionStorage` e inyección automática del encabezado `Authorization: Bearer <token>` en peticiones subsecuentes.
- `frontend/index.html`, `frontend/js/App.js` y `frontend/css/styles.css`: Rebranding corporativo a `furgo.mx` en `<title>`, encabezado de login corporativo y pie de página/marca de plataforma, conservando la visualización dinámica del nombre de cada estética suscriptora al iniciar sesión y enlace rápido hacia la Consola Super Admin (`./superadmin.html`).

## [v0.3.1] - 2026-11-15 - Unificación de Servidor Local en Puerto 8000

### Changed
- `backend/main.py`: Montaje de `StaticFiles(directory="frontend", html=True)` en la raíz `/` después de las rutas `/api/*` para servir el frontend y la API desde el mismo puerto (`8000`).

## [v0.3.0] - 2026-11-15 - Frontend Modular POO Fase 1 - Panel Operativo completo

### Added
- `frontend/index.html`: Interfaz moderna con Tailwind CSS, Chart.js y FontAwesome con pantalla de Login multi-tenant (`Organización -> Sucursal -> Usuario -> PIN`), barra lateral colapsable con datos del turno activo y botón de Check-Out, y vistas de Dashboard, Agenda y Turnos, Clientes y Expedientes, Inventario, Caja y Configuración y Personal.
- `frontend/css/styles.css`: Estilos personalizados, animaciones de pestañas y estado colapsado de la barra lateral.
- `frontend/js/core/ApiClient.js`: Cliente HTTP POO configurable (`window.API_BASE_URL || 'http://localhost:8000/api'`) con inyección automática de contexto (`organizacion_id`, `sucursal_id`, `usuario_activo`, `rol_activo`).
- `frontend/js/core/SessionManager.js`: Gestión de sesión en `sessionStorage`, flujo de autenticación por PIN, cierre de turno y control de permisos visuales por rol (`Dueño`, `Administrador`, `Cajero`, `Estilista`).
- `frontend/js/views/`: Módulos de vista POO (`DashboardView.js`, `AgendaView.js`, `ClientesView.js`, `InventarioCajaView.js`, `ConfigPersonalView.js`) conectados a los endpoints de FastAPI.
- `frontend/js/App.js`: Controlador principal de la aplicación frontend.

## [v0.2.0] - 2026-11-15 - Backend POO Multi-Tenant Fase 1

### Added
- `backend/core/database.py`: Clase `SupabaseClientManager` (patrón Singleton) para conexión centralizada a Supabase desde `backend/.env`.
- `backend/core/security.py`: Clase `SecurityManager` con generación de hash de lealtad (`generar_hash_lealtad` SHA-256 truncado a 12 caracteres con prefijo `PET-`) y bitácora de auditoría (`registrar_auditoria`).
- `backend/repositories/base.py`: Repositorios base `OrganizationRepository` (aislamiento por `organizacion_id`) y `BranchRepository` (aislamiento estricto por `organizacion_id` y `sucursal_id`).
- `backend/schemas/operativo.py`: Esquemas Pydantic para login con PIN, clientes, mascotas, citas, caja, inventario, escaneo, personal, checkout de asistencias y configuración de agenda.
- `backend/services/disponibilidad.py`: Motor `AvailabilityEngine` para cálculo de horarios disponibles cruzando `agenda_plantilla_semanal`, `agenda_excepciones`, horario de comida de estilistas y traslape de `citas`.
- `backend/routers/auth.py`: Endpoints `/api/contexto-inicial`, `/api/sucursales/{sucursal_id}/usuarios` y `/api/auth/login-pin`.
- `backend/routers/operativo.py`: Endpoints operativos para `/api/dashboard`, `/api/clientes/buscar`, `/api/clientes`, `/api/mascotas`, `/api/disponibilidad`, `/api/citas`, `/api/inventario`, `/api/escanear`, `/api/caja`, `/api/agenda-config`, `/api/personal` y `/api/checkout`.
- `backend/main.py`: Aplicación FastAPI con CORS habilitado, montaje de routers y healthcheck `GET /api/health`.

## [v0.1.0] - 2026-11-15

### Added
- Estructura base del proyecto SaaS (`backend/` y `frontend/`).
- Configuración inicial de Git y `.gitignore`.
- Documentación inicial (`README.md` y `CHANGELOG.md`).
