# Manual Funcional, Operativo y de Seguridad — furgo.mx

**Versión de la plataforma:** `v0.6.0`
**Fecha de actualización:** 4 de diciembre de 2026
**Alcance:** Panel Operativo CRM Multi-Sucursal, Consola Maestra Super Admin, Motor de Cuotas y Catálogo Dinámico de Planes/Add-ons, Google AdSense Freemium, Sitio Web Comercial (`/landing`, `/registro`, `/privacidad`, `/terminos`), Registro Público *Self-Service* Transaccional (`POST /api/saas/registro`) y Blindaje de Ciberseguridad (OWASP / NIST / ISO 27001 / PCI-DSS).

---

## 1. Visión General de furgo.mx

**furgo.mx** es una plataforma CRM SaaS **multi-tenant** y **multi-sucursal** diseñada específicamente para la operación integral de peluquerías caninas y centros de estética de mascotas en México y Latinoamérica. Permite gestionar citas con cálculo automático de capacidad, expedientes clínicos y técnicos de mascotas con tarjetas de lealtad QR, control de caja e inventario con lector de códigos de barras, asistencia, autorizaciones remotas de supervisor y permisos granulares RBAC, además de un sitio web comercial con registro *self-service* y una Consola Super Admin para el gobierno global del negocio.

### Componentes de la Plataforma

| Componente | Ruta / Acceso | Público Objetivo | Propósito Principal |
| :--- | :--- | :--- | :--- |
| **Panel Operativo CRM** | `/` (`frontend/index.html`) | Dueños, Administradores, Recepcionistas, Cajeros y Estilistas | Operación diaria de la estética y sus sucursales: agenda, expedientes, inventario, caja, personal, aprobaciones remotas, cuotas y anuncios Freemium. |
| **Consola Super Admin** | `/superadmin.html` | Dueño del SaaS (Super Admin) | Monitoreo financiero (MRR/ARR), filtros por plan/estado, Onboarding 1-Click, edición en vivo del catálogo de planes y add-ons, Impersonate, Kill-Switch y auditoría global. |
| **Sitio Web Comercial** | `/landing/` (`landing/index.html`) | Prospectos (dueños de estéticas caninas) | Sitio comercial Blue Heeler × Editorial con Test Drive interactivo, calculadora ROI, galería con 4 espacios reservados para diseños propios, planes y add-ons en vivo desde API. |
| **Registro y Legales** | `/registro`, `/privacidad`, `/terminos` | Nuevas estéticas y cumplimiento LFPDPPP | Alta *self-service* integrada, Aviso de Privacidad Integral (LFPDPPP + cookies Google AdSense) y Términos y Condiciones SaaS México. |
| **API Backend (FastAPI)** | `/api/*` (`backend/main.py`) | Clientes web e integraciones | Lógica de negocio, autenticación JWT HS256 / PBKDF2-HMAC-SHA256, rate limiting, RBAC en servidor, motor de disponibilidad, cuotas, catálogo dinámico y persistencia en Supabase. |

### Arquitectura Multi-Tenant y Multi-Sucursal

Toda la información de cada estética suscriptora está aislada en tres capas de defensa:

- **Nivel Organización (`organizacion_id`):** datos compartidos entre las sucursales de una misma marca (padrón de clientes, expedientes de mascotas, códigos de lealtad `PET-...`, perfiles RBAC, suscripciones, add-ons y cuotas).
- **Nivel Sucursal (`organizacion_id` + `sucursal_id`):** datos operativos aislados por ubicación física (agenda y citas, horarios semanales, excepciones, servicios, inventario, caja, asistencias y bitácora operativa).
- **Defensa en Profundidad en PostgreSQL (RLS):** migración SQL `backend/scripts/migrations/002_rls_multitenant_iso27001.sql` que habilita **Row Level Security (RLS)** en Supabase en todas las tablas operativas y agrega `acepto_terminos_en` en `organizaciones`.

---

## 2. Acceso, Autenticación Segura y Espacio de Trabajo

### 2.1 Identificación por Subdominio y Modos de Acceso

Al ingresar a la pantalla de inicio de sesión, **furgo.mx** detecta la organización correspondiente al subdominio mediante `GET /api/contexto-inicial`, devolviendo **únicamente** branding mínimo del tenant consultado (`id`, `nombre`, `subdominio` y nombres de sucursales activas), sin exponer correos de propietarios ni el directorio de otras estéticas.

La plataforma soporta tres flujos de autenticación protegidos contra fuerza bruta (**HTTP 429** tras 5 intentos fallidos en 60 segundos):

1. **Login Unificado de Colaboradores (`POST /api/auth/login-tenant` / `/api/login`):** cada colaborador inicia sesión con su usuario y contraseña/PIN. Emite un **JWT de sesión completa** con identidad verificada (`organizacion_id`, `sucursal_id`, `usuario_id`, `rol`).
2. **Login Corporativo SaaS (`POST /api/saas/login`):** autenticación del propietario mediante correo y contraseña verificada con **PBKDF2-HMAC-SHA256 (600,000 iteraciones + salt aleatorio de 16 bytes)** conforme a NIST SP 800-63B (con migración automática transparente desde hashes SHA-256 heredados). Emite JWT HS256 de 24 horas almacenado en `sessionStorage`.
3. **Login por PIN de Mostrador (`POST /api/auth/login-pin`):** compatible con estaciones compartidas de recepción/caja seleccionando organización, sucursal, colaborador y PIN.

**Protección Kill-Switch y Cuentas Bloqueadas:** si el Super Admin suspende una organización, el backend bloquea las peticiones operativas (HTTP `403`) y el frontend presenta una pantalla dedicada de cuenta bloqueada por falta de pago, ocultando el panel operativo y cualquier anuncio.

### 2.2 Control de Turno (Check-In y Check-Out con Corte de Caja)

- **Check-In automático:** registra la entrada del colaborador en `asistencias` y guarda `LOGIN_EXITOSO` en bitácora.
- **Check-Out con Corte de Caja (`POST /api/checkout`):** solicita declarar el monto final contado, registra `hora_salida` y `monto_corte_caja`, audita `CHECKOUT_ASISTENCIA` y cierra la sesión.

### 2.3 Espacio de Trabajo Modular (`WidgetManager`)

Todos los módulos permiten arrastrar y reordenar bloques (*Drag & Drop*), minimizar/expandir y maximizar a pantalla completa con persistencia en `localStorage`.

---

## 3. Blindaje RBAC, Aprobaciones Remotas y Modo Impersonate (`v0.5.1`)

### 3.1 Cumplimiento RBAC en Servidor (`backend/core/rbac.py`)

El control de acceso se aplica **en el servidor** en cada endpoint operativo mediante dependencias FastAPI (`get_current_session`, `require_activity`, `require_any_activity`, `require_supervisor`):

- **Fail-closed:** si un rol no existe en la matriz del tenant, no recibe permisos.
- **Refresco en vivo:** cada petición verifica estado de suscripción (Kill-Switch), estado activo del colaborador y rol actual en `usuarios_crm`, previniendo uso de tokens tras desactivaciones o degradaciones de rol.
- **Anti-escalación:** un Administrador no puede otorgarse privilegios de Dueño ni modificar o eliminar al último Dueño activo.
- **Protección de operaciones críticas:** cancelaciones de citas cobradas, reversiones, descuentos y ajustes negativos de caja requieren autorización de supervisor.

### 3.2 Niveles Jerárquicos de Acceso

| Nivel | Etiqueta | Alcance Funcional |
| :--- | :--- | :--- |
| `sin_acceso` | **Sin Acceso** | Actividad bloqueada y oculta en interfaz y backend. |
| `lectura` | **Visibilidad** | Solo consulta; sin creación, edición ni cobros. |
| `operacion` | **Operación** | Ver, crear registros y ejecutar operaciones diarias. |
| `edicion_total` | **Edición Total** | Control completo, correcciones, cancelaciones y administración. |

### 3.3 Autorizaciones Remotas de Supervisor (PIN u OTP Móvil)

Cuando un Cajero o Recepcionista intenta ejecutar una operación restringida (código `SUPERVISOR_AUTH_REQUIRED`), el sistema abre un modal dual:

1. **PIN inmediato de Supervisor:** un Dueño o Administrador presente ingresa su PIN.
2. **Solicitud Online / OTP de 6 dígitos (`POST /api/autorizaciones/solicitar`):** envía una solicitud en vivo a la bandeja **Autorizaciones Remotas** del Dueño/Administrador (con badge en tiempo real), quien puede aprobarla o rechazarla desde su celular o PC (`POST /api/autorizaciones/{solicitud_id}/resolver`), emitiendo un código OTP de un solo uso con TTL de 30 minutos.

### 3.4 Modo Impersonate con Tokens Temporales (30 min)

Exclusivo para perfiles con permiso `cfg_perfiles_permisos` (**Dueño** y **Administrador**):

1. Al activar **Impersonate** (`POST /api/auth/impersonate`), el backend emite un **token JWT temporal de 30 minutos** (`type: "impersonate"`) con el claim firmado `impersonated_by`.
2. Durante la simulación, el backend aplica los permisos reales del rol simulado (evitando escalaciones) y etiqueta cada acción en bitácora con `[Impersonate por <Admin>]`.
3. Al salir, se restaura el JWT original y se audita `IMPERSONATE_FIN`.

---

## 4. Módulos del Panel Operativo CRM

### 4.1 Dashboard e Indicadores (`DashboardView`)

Fotografía operativa y financiera en tiempo real (`GET /api/dashboard`): KPIs de ingresos, ticket promedio, citas pendientes/completadas, clientes/mascotas, alertas de stock crítico, gráficas por método de pago/servicio/estilista y actividad reciente. En cuentas **Freemium**, muestra el banner oficial de Google AdSense en el encabezado superior.

### 4.2 Agenda, Turnos y Motor de Disponibilidad (`AgendaView`)

Respaldado por **`AvailabilityEngine`**:

- Vistas **Día** y **Semana** con resumen financiero diario (*Por cobrar*, *Pendiente*, *Cobrado* y desglose por método de pago).
- Cálculo exacto de cupos cruzando plantilla semanal, horarios de comida, excepciones y citas activas (bloquea pasado con HTTP `400` y sobrecupo con HTTP `409`).
- Seguimiento de estancia en 5 etapas (`Por llegar`, `Recibida`, `En servicio`, `Lista para recoger`, `Entregada`).
- Acciones de ciclo de vida: agendar/reagendar, **Asistió y Cobrar** (registra ingreso en Caja + suma sello de lealtad), **No Asistió** y **Cancelar** (con autorización de supervisor si ya tenía cobro).

### 4.3 Clientes, Mascotas, Expedientes y Lealtad (`ClientesView`)

- **Buscador lateral privado (`GET /api/clientes/buscar`):** muestra coincidencias puntuales con teléfono enmascarado (`•••• ••1234`) y sanitización anti-XSS.
- **Padrón completo (`GET /api/clientes-mascotas/padron`):** reservado a Dueño/Administrador con filtros combinables por columna.
- **Expediente integral y ficha técnica canina:** raza, peso, edad, alergias médicas, temperamento, número de navaja, tipo de shampoo, estilo de corte y hash de lealtad único `PET-...`.

### 4.4 Inventario, Escáner y Caja (`InventarioCajaView`)

- Gestión de existencias y alertas de `stock <= stock_minimo`.
- **Terminal de Escáner (`POST /api/escanear`):** lectura de tarjetas `PET-...`, consulta de producto, consumo de insumo (`descontar_insumo`) y venta en mostrador (`vender_producto` con abono automático en Caja).
- **Caja (`GET/POST /api/caja`):** consolidación de ingresos de citas, mostrador y movimientos manuales ligados al corte de turno.

### 4.5 Configuración, Personal, Sucursales y Bitácora (`ConfigPersonalView`)

Administra reglas de agenda, plantilla semanal de 7 días, catálogo de servicios, excepciones de calendario, matriz RBAC personalizable, plantilla de colaboradores (con cuota `max_usuarios`), alta de sucursales (con cuota `max_sucursales`) y bitácora de auditoría (`GET /api/bitacora`).

---

## 5. Monetización Freemium con Google AdSense (`v0.5.2` / Tarea 2.4)

Para ofrecer el **Plan Freemium** sin costo fijo manteniendo una interfaz limpia y conforme a políticas de Google AdSense:

- **Carga 100% condicional (`AdSenseManager.js` + `GET /api/adsense-config`):** el script `adsbygoogle.js` **nunca** está presente de forma estática en `index.html`. Solo se inyecta dinámicamente cuando el backend valida en vivo contra `organizaciones` que el plan es `Freemium` y existen credenciales en `backend/.env` (`ADSENSE_CLIENT_ID`, `ADSENSE_SLOT_DASHBOARD`, `ADSENSE_SLOT_AGENDA`, `ADSENSE_SLOT_SIDEBAR`, `ADSENSE_TEST_MODE`).
- **Medidas oficiales estándar de Google AdSense:**
  - **Encabezado superior de Dashboard (`#adsense-slot-dashboard`) y Agenda (`#adsense-slot-agenda`):** `728 × 90 px` (*Leaderboard* en escritorio `>= 1080px`) y `320 × 100 px` (*Large Mobile Banner* en móvil/pantallas compactas `< 1080px`).
  - **Menú lateral izquierdo (`#adsense-slot-sidebar`):** `200 × 200 px` (*Small Square*, ajustado al ancho de `248px` del `#sidebar`; se oculta automáticamente al colapsar el menú o activar modo barra superior).
- **Cero anuncios en planes de pago:** en `Básico`, `Pro` y `Enterprise` (así como en login o cuenta bloqueada por pago), el endpoint responde `mostrar_anuncios: false` sin exponer credenciales, el script se remueve y los 3 contenedores quedan ocultos y vacíos de inmediato, incluso tras un *upgrade* en vivo sin volver a iniciar sesión.

---

## 6. Catálogo Dinámico de Planes, Cuotas y Add-ons (`v0.5.3` / Tarea 3.1)

### 6.1 Arquitectura 100% Editable desde Base de Datos

Para permitir ajustar tarifas y cuotas tras el estudio de costos y competencia sin modificar código, la migración SQL `backend/scripts/migrations/001_catalogo_planes_suscripciones_addons.sql` crea cuatro tablas en Supabase:

- `planes_catalogo`: precios mensual/anual, descuento anual, tarifa de sucursal extra, cuotas (`max_sucursales`, `max_usuarios`, `max_clientes`), características y bandera `es_precio_provisional`.
- `addons_catalogo`: paquetes de **WhatsApp Business** (200 y 500 mensajes/mes), **Timbrado CFDI 4.0** (50 y 200 timbres/mes) y **Sucursal Adicional**.
- `suscripciones`: historial y suscripción activa por organización (lista para webhooks de Stripe México / Mercado Pago en Fase 3).
- `addons_organizacion`: complementos contratados y consumo mensual por organización.

### 6.2 Tarifas Referenciales Iniciales (Editables en Super Admin)

| Plan | Mensual Referencial (MXN + IVA) | Máx. Sucursales | Máx. Usuarios | Máx. Clientes | Publicidad |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Freemium** | Gratis ($0) | 1 | 2 | 100 | Sí (Google AdSense) |
| **Básico** | $499 *(provisional)* | 1 | 5 | 500 | Sin anuncios |
| **Pro** *(Destacado)* | $999 *(provisional)* | 5 | 25 | 5,000 | Sin anuncios |
| **Enterprise** | $2,499 *(provisional)* | 20 | 100 | 50,000 | Sin anuncios |

**Motor de Cuotas y Modal de Upgrade (`QuotaService` + `UpgradePlanModal`):** cualquier alta que alcance el 100% de cuota devuelve HTTP `403` estructurado (`QUOTA_EXCEEDED`), audita `CUOTA_EXCEDIDA` y despliega el modal mostrando el consumo, planes disponibles, plan recomendado y la tira dinámica de **Complementos Opcionales (Add-ons)**.

---

## 7. Consola Maestra Super Admin (`/superadmin.html`)

Protegida al 100% mediante **JWT criptográfico exclusivo (`type: "superadmin"`, expiración 8h)** validado por `Depends(require_superadmin)` y enviada automáticamente en `X-Superadmin-Token`:

- **MRR & Clientes SaaS:** KPIs financieros globales (alimentados en vivo por el catálogo de planes), gráfica MRR por plan, botón desplegable de **Filtros** (por Plan, Estado Activas/Suspendidas y búsqueda rápida con contadores en vivo), botón **+ Freemium Demo** (deshabilitado automáticamente en `ENVIRONMENT=production`), Kill-Switch 1-Click e **Impersonate** por organización y sucursal.
- **Alta Cliente 1-Click:** aprovisiona Organización (con contraseña hasheada en PBKDF2-HMAC-SHA256), Sucursal Matriz, usuario Dueño con PIN, agenda, plantilla semanal, servicios base y Kit de Bienvenida copiable.
- **Planes y Sucursales:** edición de cuotas/suscripciones y expansión de sucursales por tenant.
- **Catálogo Planes y Add-ons (`v0.5.3`):** pestaña dedicada para editar precios, cuotas, cantidades incluidas y cambiar de `Provisional` a `Precio Definitivo` en tiempo real sin tocar código.
- **Auditoría Global:** bitácora transversal multi-tenant con sanitización anti-XSS.

---

## 8. Sitio Web Comercial, Registro Self-Service Transaccional y Legales (`v0.5.4` – `v0.6.0`)

Servido en `/landing/` (y con atajos limpios `/registro`, `/privacidad` y `/terminos`):

- **Diseño Blue Heeler × Editorial (`landing/index.html`, base de Tarea `3.1B`, pendiente revisión visual final):** Test Drive interactivo con nombre de estética personalizado, calculadora ROI, configurador de **4 planes** (`Freemium`, `Básico`, `Pro`, `Enterprise`) y bloque de **Add-ons** hidratados en vivo desde `GET /api/saas/planes`.
- **4 Espacios Reservados para Diseños Propios (`landing/assets/README_DISENOS.md`):** carga automática al colocar archivos en `landing/assets/custom/` (`hero-showcase.webp` 16:9, `crm-preview.webp` 16:10, `mobile-showcase.webp` 4:5 y `registro-visual.webp` 4:3).
- **Registro Self-Service Transaccional (`/registro` + `POST /api/saas/registro`, Tarea `3.2` / `v0.6.0`):**
  - Verificación en tiempo real de subdominio y correo (`GET /api/saas/registro/disponibilidad`, con sugerencia clicable si el subdominio está reservado u ocupado y sin filtrar datos de otros tenants).
  - Aprovisionamiento atómico con rollback automático en caso de error: crea `organizaciones` (hash PBKDF2 600k + `acepto_terminos_en` y `version_terminos`), `Sucursal Matriz`, usuario `Dueño` con PIN, `agenda_config`, `agenda_plantilla_semanal` (7 días), `servicios_catalogo` (3 servicios semilla), `suscripciones` (ciclo mensual o anual) y asiento `REGISTRO_SELF_SERVICE` en `bitacora_auditoria`.
  - Protección anti-spam (`3/min` y `10/h` por IP con HTTP `429` + `Retry-After`) y **auto-login 1-Click** hacia `/` con JWT operativo activo desde el primer segundo.
- **Páginas Legales (`/privacidad` y `/terminos`):** Aviso de Privacidad Integral conforme a LFPDPPP (roles Responsable/Encargado, declaración de cookies de Google AdSense en Freemium y derechos ARCO) y Términos y Condiciones SaaS México.

---

## 9. Ciberseguridad y Cumplimiento (`v0.5.5` – `v0.6.0`)

El detalle completo y la matriz auditable se mantienen en `docs/SEGURIDAD_CUMPLIMIENTO.md`. Resumen de controles activos:

- **OWASP A01:** RBAC en servidor fail-closed, aislamiento estricto multi-tenant, JWT criptográfico `SuperAdmin` en todas las rutas administrativas y cierre de fuga de directorio/correos en `/api/contexto-inicial` y `/api/saas/registro/disponibilidad`.
- **NIST SP 800-63B / OWASP A02:** PBKDF2-HMAC-SHA256 (600,000 iteraciones + salt aleatorio de 16 bytes), comparación `hmac.compare_digest` y actualización transparente de hashes heredados.
- **OWASP A03:** consultas parametrizadas vía SDK Supabase, validación Pydantic y sanitización central `escapeHtml()` en vistas frontend.
- **OWASP A05:** CORS por lista blanca (`CORS_ALLOWED_ORIGINS`) y cabeceras defensivas (`CSP`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `HSTS`).
- **OWASP A07:** rate limiting en ventana deslizante (`SlidingWindowRateLimiter`, HTTP `429` + `Retry-After`) en todos los endpoints de login y registro público, más respuestas 401 uniformes anti-enumeración.
- **PCI-DSS (SAQ-A) e ISO 27001 / LFPDPPP:** cero almacenamiento de tarjetas en backend/BD, migración SQL de Row Level Security (`002_rls_multitenant_iso27001.sql`) y trazabilidad de consentimiento electrónico (`acepto_terminos_en` / `version_terminos`).

---

## 10. Referencia Rápida de Endpoints de la API (`v0.6.0`)

| Grupo | Método y Ruta | Protección | Descripción |
| :--- | :--- | :---: | :--- |
| **Salud** | `GET /api/health` | Público | Verifica estado operativo y versión (`0.6.0`). |
| **Web Comercial** | `GET /landing/`, `/registro`, `/privacidad`, `/terminos` | Público | Sitio comercial, registro *self-service* y textos legales. |
| **Registro Self-Service** | `GET /api/saas/registro/disponibilidad` | Rate Limit (30/min) | Valida disponibilidad de subdominio y correo en vivo sin exponer otros tenants. |
| **Registro Self-Service** | `POST /api/saas/registro` | Rate Limit (3/min · 10/h) | Aprovisiona organización, sucursal matriz, Dueño, agenda, servicios y suscripción con rollback y JWT inmediato. |
| **Catálogo SaaS** | `GET /api/saas/planes` | Público | Catálogo en vivo de planes y add-ons desde Supabase (o fallback referencial). |
| **Catálogo SaaS** | `GET /api/saas/suscripcion` | JWT Sesión | Suscripción vigente y add-ons contratados de la organización. |
| **Autenticación** | `GET /api/contexto-inicial` | Público | Branding mínimo del subdominio consultado (sin correos ni otros tenants). |
| **Autenticación** | `POST /api/saas/login` · `/api/auth/login-tenant` · `/api/auth/login-pin` | Rate Limit | Login corporativo, unificado o por PIN con PBKDF2 y JWT HS256. |
| **Autenticación** | `POST /api/auth/impersonate` | JWT Admin | Emite token temporal de 30 min para simulación de perfil y audita evento. |
| **Autorizaciones** | `POST /api/autorizaciones/solicitar` · `GET .../pendientes` · `POST .../{id}/resolver` | JWT Sesión | Aprobaciones remotas de supervisor con OTP de 6 dígitos (TTL 30 min). |
| **Publicidad** | `GET /api/adsense-config` | JWT Sesión | Configura Google AdSense únicamente en cuentas Freemium. |
| **Cuotas y Sucursales** | `GET /api/cuotas` · `POST /api/sucursales` | JWT Sesión | Consumo en tiempo real, planes/add-ons y alta de sucursales con cuota. |
| **Operación CRM** | `/api/dashboard`, `/api/disponibilidad*`, `/api/citas*`, `/api/clientes*`, `/api/mascotas`, `/api/inventario`, `/api/escanear`, `/api/caja`, `/api/checkout` | JWT + RBAC | Operación diaria aislada por organización y sucursal. |
| **Administración CRM** | `/api/agenda-config*`, `/api/personal*`, `/api/perfiles*`, `/api/bitacora` | JWT + RBAC | Configuración de sucursal, personal, matriz RBAC y bitácora. |
| **Super Admin** | `POST /api/superadmin/login` | Rate Limit | Login maestro con emisión de JWT `type='superadmin'` (8 h). |
| **Super Admin** | `GET /api/superadmin/dashboard`, `POST/PUT .../organizaciones*`, `.../toggle-estado`, `.../sucursales`, `.../impersonate`, `.../seed-freemium-demo` | JWT SuperAdmin | Gobierno multi-tenant, Kill-Switch, Impersonate y pruebas demo (bloqueadas en prod). |
| **Super Admin Catálogo** | `GET /api/superadmin/catalogo-planes`, `PATCH .../catalogo-planes/{codigo}`, `PATCH .../catalogo-addons/{codigo}`, `GET/POST .../organizaciones/{id}/addons` | JWT SuperAdmin | Edición en vivo de precios/cuotas y asignación de add-ons por organización. |

---

## 11. Mapa de Versiones de furgo.mx

| Versión | Hito / Alcance | Estado |
| :--- | :--- | :---: |
| `v0.4.0` | Login corporativo JWT `/api/saas/login`, Consola Super Admin y rebranding a `furgo.mx` (Tarea `2.1`). | Completado |
| `v0.5.0` | Motor de cuotas por plan (`QuotaService`) y modal de upgrade (Tarea `2.3`). | Completado |
| `v0.5.1` | Blindaje RBAC en backend, tokens temporales de Impersonate y aprobaciones remotas OTP (Tarea `2.2`). | Completado |
| `v0.5.2` | Google AdSense exclusivo en Plan Freemium (medidas oficiales), filtros Super Admin y `+ Freemium Demo` (Tarea `2.4`). | Completado |
| `v0.5.3` | Catálogo dinámico editable de planes, suscripciones y add-ons + Migración SQL `001` (Tarea `3.1`). | Completado |
| `v0.5.4` | Base de sitio web comercial Blue Heeler, 4 slots para diseños propios, `/registro`, `/privacidad` y `/terminos` (Tarea `3.1B`). | En revisión |
| `v0.5.5` | Blindaje integral de ciberseguridad OWASP / NIST / ISO 27001 + Migración SQL `002` RLS (38/38 pruebas). | Completado |
| **`v0.6.0`** *(Actual)* | **Registro público *self-service* transaccional (`POST /api/saas/registro`, disponibilidad en vivo, rollback y auto-login — Tarea `3.2`, 46/46 pruebas).** | **Completado** |
| `v0.7.0` *(Siguiente)* | Pasarela de pagos recurrentes (Stripe México / Mercado Pago) + webhooks firmados (Tarea `3.3`). | Pendiente |
| `v0.9.0` | Despliegue cloud en producción (`furgo.mx` en Vercel + FastAPI en Render/Railway + Supabase RLS — Tareas `4.1`–`4.3`). | Pendiente |
| `v1.0.0` | Aprobación Google AdSense, piloto beta con 5–10 estéticas reales y lanzamiento comercial (Tareas `4.4` y Fase 5). | Pendiente |
