# Manual Funcional, Operativo y de Seguridad — furgo.mx

**Versión de la plataforma:** `v0.6.1`
**Fecha de actualización:** 11 de diciembre de 2026
**Suite automatizada:** `53/53` pruebas aprobadas (`pytest backend/tests/ -v`)
**Alcance:** Panel Operativo CRM Multi-Sucursal (incluyendo Retención Predictiva, Privacidad Financiera por Perfil, Corte de Caja Ciego con Reconteo y Cuaderno de Notas del Día), Consola Maestra Super Admin, Motor de Cuotas y Catálogo Dinámico de Planes/Add-ons, Google AdSense Freemium, Sitio Web Comercial (`/landing`, `/registro`, `/privacidad`, `/terminos`), Registro Público *Self-Service* Transaccional (`POST /api/saas/registro`) y Blindaje de Ciberseguridad (OWASP / NIST / ISO 27001 / PCI-DSS).

> **Documentos complementarios:** Para capacitación práctica paso a paso de clientes consultar `docs/GUIA_CAPACITACION_CLIENTES.md`; para despliegue cloud `docs/GUIA_MIGRACION_NUBE.md`; para traspaso rápido a agentes IA/desarrolladores `docs/HANDOFF_CONTEXTO_AGENTE.md`.

---

## 1. Visión General de furgo.mx

**furgo.mx** es una plataforma CRM SaaS **multi-tenant** y **multi-sucursal** diseñada específicamente para la operación integral de peluquerías caninas y centros de estética de mascotas en México y Latinoamérica. Combina gestión diaria de citas con cálculo automático de capacidad, retención predictiva de clientes basada en historial, expedientes clínicos y técnicos con lealtad QR, control de inventario y caja con corte ciego anti-fraude, privacidad financiera por perfil, cuaderno operativo de notas con supervisión del dueño, aprobaciones remotas OTP, sitio web comercial con alta *self-service* y Consola Super Admin para el gobierno global del negocio SaaS.

### 1.1 Componentes de la Plataforma

| Componente | Ruta / Acceso | Público Objetivo | Propósito Principal |
| :--- | :--- | :--- | :--- |
| **Panel Operativo CRM** | `/` (`frontend/index.html`) | Dueños, Administradores, Recepcionistas, Cajeros y Estilistas | Operación diaria: Dashboard + Predicciones de próximas citas, Agenda, Expedientes, Inventario, Caja con Corte Ciego, Notas del Día, Personal, Aprobaciones Remotas y Cuotas. |
| **Consola Super Admin** | `/superadmin.html` | Dueño del SaaS (Super Admin) | Monitoreo financiero (MRR/ARR), buscador dinámico y filtros de clientes SaaS, Onboarding 1-Click, edición en vivo del catálogo de planes/add-ons, Impersonate, Kill-Switch y auditoría global. |
| **Sitio Web Comercial** | `/landing/` (`landing/index.html`) | Prospectos (dueños de estéticas caninas) | Sitio comercial Blue Heeler × Editorial con Test Drive interactivo, calculadora ROI, galería con 4 espacios reservados para diseños propios, planes y add-ons en vivo desde API. |
| **Registro y Legales** | `/registro`, `/privacidad`, `/terminos` | Nuevas estéticas y cumplimiento LFPDPPP | Alta *self-service* transaccional con auto-login 1-Click, Aviso de Privacidad Integral (LFPDPPP + cookies Google AdSense) y Términos y Condiciones SaaS México. |
| **API Backend (FastAPI)** | `/api/*` (`backend/main.py`) | Clientes web e integraciones | Lógica de negocio POO, autenticación JWT HS256 / PBKDF2-HMAC-SHA256, rate limiting, RBAC en servidor, motor de disponibilidad, predicciones, cuotas, notas, corte ciego y persistencia en Supabase. |

### 1.2 Arquitectura Multi-Tenant y Multi-Sucursal

Toda la información de cada estética suscriptora está aislada en tres capas de defensa:

- **Nivel Organización (`organizacion_id`):** datos compartidos entre las sucursales de una misma marca (padrón de clientes, expedientes de mascotas, códigos de lealtad `PET-...`, perfiles RBAC, suscripciones, add-ons y cuotas).
- **Nivel Sucursal (`organizacion_id` + `sucursal_id`):** datos operativos aislados por ubicación física (agenda y citas, horarios semanales, excepciones, servicios, inventario, caja, modo de corte de caja, notas operativas, asistencias y bitácora operativa).
- **Defensa en Profundidad en PostgreSQL (RLS):** migraciones SQL `002_rls_multitenant_iso27001.sql` y `003_notas_operativas.sql` que habilitan **Row Level Security (RLS)** en Supabase y registran consentimiento legal `acepto_terminos_en` en `organizaciones`.

---

## 2. Acceso, Autenticación Segura y Espacio de Trabajo

### 2.1 Identificación por Subdominio y Pantalla Neutra

Al ingresar a `/`, **furgo.mx** detecta la organización correspondiente al subdominio mediante `GET /api/contexto-inicial`, devolviendo **únicamente** branding mínimo del tenant consultado (`id`, `nombre`, `subdominio` y nombres de sucursales activas), sin exponer correos de propietarios ni el directorio de otras estéticas.

Cuando se accede directamente al dominio raíz sin subdominio (por ejemplo `http://127.0.0.1:8001/` o `https://app.furgo.mx/`), la pantalla de inicio se muestra **100% neutra como `furgo.mx`** (nunca muestra el nombre de otra estética registrada).

La plataforma soporta tres flujos de autenticación protegidos contra fuerza bruta (**HTTP 429** tras 5 intentos fallidos en 60 segundos):

1. **Login Unificado de Colaboradores (`POST /api/auth/login-tenant` / `/api/login`):** cada colaborador inicia sesión con su usuario y contraseña/PIN. Emite un **JWT de sesión completa** con identidad verificada (`organizacion_id`, `sucursal_id`, `usuario_id`, `rol`).
2. **Login Corporativo SaaS (`POST /api/saas/login`):** autenticación del propietario mediante correo y contraseña verificada con **PBKDF2-HMAC-SHA256 (600,000 iteraciones + salt aleatorio de 16 bytes)** conforme a NIST SP 800-63B (con migración automática transparente desde hashes SHA-256 heredados). Emite JWT HS256 de 24 horas almacenado en `sessionStorage`.
3. **Login por PIN de Mostrador (`POST /api/auth/login-pin`):** compatible con estaciones compartidas de recepción/caja seleccionando organización, sucursal, colaborador y PIN.

**Protección Kill-Switch y Cuentas Bloqueadas:** si el Super Admin suspende una organización, el backend bloquea las peticiones operativas (HTTP `403`) y el frontend presenta una pantalla dedicada de cuenta bloqueada por falta de pago, ocultando el panel operativo y cualquier anuncio.

### 2.2 Control de Turno (Check-In y Check-Out con Corte de Caja Configurable)

- **Check-In automático:** registra la entrada del colaborador en `asistencias` y guarda `LOGIN_EXITOSO` en bitácora.
- **Check-Out con Corte de Caja (`POST /api/checkout`):** opera bajo el modo configurado para la sucursal (por defecto **`ciego_reconteo`** — ver Sección 4.5), valida el efectivo contado en gaveta, registra `hora_salida`, `monto_corte_caja` y diferencia auditable en `bitacora_auditoria`, y cierra la sesión de forma segura.

### 2.3 Espacio de Trabajo Modular (`WidgetManager`)

Todos los módulos permiten arrastrar y reordenar bloques (*Drag & Drop*), minimizar/expandir y maximizar a pantalla completa con persistencia en `localStorage`, además de barra lateral colapsable o modo navegación superior.

---

## 3. Blindaje RBAC, Privacidad Financiera, Aprobaciones Remotas e Impersonate

### 3.1 Cumplimiento RBAC en Servidor (`backend/core/rbac.py`)

El control de acceso se aplica **en el servidor** en cada endpoint operativo mediante dependencias FastAPI (`get_current_session`, `require_activity`, `require_any_activity`, `require_supervisor`):

- **Fail-closed:** si un rol no existe en la matriz del tenant, no recibe permisos.
- **Refresco en vivo:** cada petición verifica estado de suscripción (Kill-Switch), estado activo del colaborador y rol actual en `usuarios_crm`, previniendo uso de tokens tras desactivaciones o degradaciones de rol.
- **Anti-escalación:** un Administrador no puede otorgarse privilegios de Dueño ni modificar o eliminar al último Dueño activo.
- **Protección de operaciones críticas:** cancelaciones de citas cobradas, reversiones, descuentos y ajustes negativos de caja requieren autorización de supervisor.

### 3.2 Control de Privacidad Financiera (`caja_ver_ingresos_totales` — `v0.6.1`)

Para proteger la confidencialidad de la facturación global del negocio frente al personal operativo:

- **Dueño y Administrador (`edicion_total`):** visualizan ingresos históricos acumulados, ticket promedio global, gráficas históricas y todos los movimientos de caja.
- **Recepcionista, Cajero y Estilista (`sin_acceso` por defecto, editable por el Dueño):**
  - El backend en `GET /api/dashboard` sustituye automáticamente los acumulados históricos por métricas exclusivas de **hoy** (`alcance_ingresos: "solo_hoy"`).
  - El backend en `GET /api/caja` filtra estrictamente los movimientos para devolver **únicamente los del día actual** (`solo_hoy: true`), impidiendo reconstruir ventas semanales o mensuales desde el navegador o la API.
  - La interfaz muestra etiquetas claras de `Hoy` en KPIs y tabla de caja para operar cortes diarios sin exponer las utilidades del propietario.

### 3.3 Niveles Jerárquicos de Acceso

| Nivel | Etiqueta | Alcance Funcional |
| :--- | :--- | :--- |
| `sin_acceso` | **Sin Acceso** | Actividad bloqueada y oculta en interfaz y backend. |
| `lectura` | **Visibilidad** | Solo consulta; sin creación, edición ni cobros. |
| `operacion` | **Operación** | Ver, crear registros y ejecutar operaciones diarias. |
| `edicion_total` | **Edición Total** | Control completo, correcciones, cancelaciones y administración. |

### 3.4 Autorizaciones Remotas de Supervisor (PIN u OTP Móvil)

Cuando un Cajero o Recepcionista intenta ejecutar una operación restringida (código `SUPERVISOR_AUTH_REQUIRED`), el sistema abre un modal dual:

1. **PIN inmediato de Supervisor:** un Dueño o Administrador presente ingresa su PIN.
2. **Solicitud Online / OTP de 6 dígitos (`POST /api/autorizaciones/solicitar`):** envía una solicitud en vivo a la bandeja **Autorizaciones Remotas** del Dueño/Administrador (con badge en tiempo real), quien puede aprobarla o rechazarla desde su celular o PC (`POST /api/autorizaciones/{solicitud_id}/resolver`), emitiendo un código OTP de un solo uso con TTL de 30 minutos.

### 3.5 Modo Impersonate con Tokens Temporales (30 min)

Exclusivo para perfiles con permiso `cfg_perfiles_permisos` (**Dueño** y **Administrador**):

1. Al activar **Impersonate** (`POST /api/auth/impersonate`), el backend emite un **token JWT temporal de 30 minutos** (`type: "impersonate"`) con el claim firmado `impersonated_by`.
2. Durante la simulación, el backend aplica los permisos reales del rol simulado (evitando escalaciones) y etiqueta cada acción en bitácora con `[Impersonate por Admin]`.
3. Al salir, se restaura el JWT original y se audita `IMPERSONATE_FIN`.

---

## 4. Módulos del Panel Operativo CRM

### 4.1 Dashboard, KPIs y Motor Predictivo de Próximas Citas (`DashboardView` — `v0.6.1`)

Fotografía operativa y financiera en tiempo real (`GET /api/dashboard`):

- **KPIs adaptativos por perfil:** ingresos acumulados o del día (según `caja_ver_ingresos_totales`), ticket promedio, citas pendientes/completadas, clientes/mascotas, alertas de stock crítico, gráficas por método de pago/servicio/estilista y actividad reciente.
- **Widget Predictivo de Próximas Citas (`dash-predicciones-citas` + `backend/services/predicciones.py`):**
  - Analiza automáticamente el historial de citas completadas de cada mascota para calcular su intervalo real promedio (o cadencia base de 28 días si solo tiene 1 visita) y su fecha estimada de regreso.
  - Clasifica cada mascota en 4 estados: **`vencida`** (ya pasó su fecha ideal), **`esta_semana`** (próximos 7 días), **`proxima`** (8 a 14 días) y **`estable`**.
  - Incluye buscador dinámico, filtros rápidos por urgencia, **botón WhatsApp 1-Click** con mensaje personalizado listo para enviar, botón **Copiar recordatorio** y botón **Agendar** que prellena la agenda.
  - Respeta estrictamente el enmascaramiento telefónico RBAC para perfiles sin acceso al padrón completo.
- En cuentas **Freemium**, muestra el banner oficial de Google AdSense en el encabezado superior.

### 4.2 Agenda, Turnos y Motor de Disponibilidad (`AgendaView`)

Respaldado por **`AvailabilityEngine`**:

- Vistas **Día** y **Semana** con resumen financiero diario (*Por cobrar*, *Pendiente*, *Cobrado* y desglose por método de pago).
- Cálculo exacto de cupos cruzando plantilla semanal, horarios de comida, excepciones y citas activas (bloquea pasado con HTTP `400` y sobrecupo con HTTP `409`).
- Seguimiento de estancia en 5 etapas (`Por llegar`, `Recibida`, `En servicio`, `Lista para recoger`, `Entregada`).
- Acciones de ciclo de vida: agendar/reagendar, **Asistió y Cobrar** (registra ingreso en Caja + suma sello de lealtad), **No Asistió** y **Cancelar** (con autorización de supervisor si ya tenía cobro).

### 4.3 Clientes, Mascotas, Expedientes y Lealtad (`ClientesView`)

- **Buscador lateral privado (`GET /api/clientes/buscar`):** muestra coincidencias puntuales con teléfono enmascarado (`•••• ••1234`) y sanitización anti-XSS.
- **Padrón completo (`GET /api/clientes-mascotas/padron`):** reservado a Dueño/Administrador con filtros combinables por columna.
- **Expediente integral y ficha técnica canina:** raza, peso, edad, alergias médicas, temperamento, número de navaja, tipo de shampoo, estilo de corte, historial de visitas y hash de lealtad único `PET-...`.

### 4.4 Inventario, Escáner y Caja (`InventarioCajaView`)

- Gestión de existencias y alertas de `stock <= stock_minimo`.
- **Terminal de Escáner (`POST /api/escanear`):** lectura de tarjetas `PET-...`, consulta de producto, consumo de insumo (`descontar_insumo`) y venta en mostrador (`vender_producto` con abono automático en Caja).
- **Caja (`GET/POST /api/caja`):** consolidación de ingresos de citas, mostrador y movimientos manuales ligados al corte de turno (filtrada al día actual para perfiles sin permiso `caja_ver_ingresos_totales`).

### 4.5 Corte de Caja Configurable (`CorteCajaConfigService` — `v0.6.1`)

Configurable por sucursal en **Configuración y Personal** (`GET/PUT /api/caja/corte-config`, Migración `004_corte_caja_ciego.sql` con respaldo local automático). El modo predeterminado en todo el sistema es **`ciego_reconteo`**:

| Modo | Comportamiento en Check-Out (`POST /api/checkout`) | Uso Recomendado |
| :--- | :--- | :--- |
| **`ciego_reconteo`** *(Predeterminado)* | El cajero **no ve** el efectivo esperado antes de contar. Si hay diferencia en el **1er intento**, el sistema le pide recontar sin revelar la cifra esperada (`reconteo_requerido: true`). En el **2º intento**, cierra el turno: si existe **faltante**, se lo notifica en pantalla con el monto exacto para aclaración o reposición inmediata; si existe **sobrante**, confirma el cierre sin exponerlo y lo guarda en bitácora confidencial para auditoría del Dueño. | Estándar recomendado para control anti-fraude justo con empleados. |
| **`ciego_total`** | El cajero declara el efectivo contado sin ver nunca el monto esperado ni recibir retroalimentación de faltantes o sobrantes. La diferencia exacta se audita internamente para el Dueño/Administrador. | Sucursales con auditoría centralizada externa o caja cerrada por sobre. |
| **`abierto`** | Muestra el desglose esperado del día (efectivo, tarjeta, transferencia y total) antes de confirmar el corte. | Estéticas atendidas directamente por el propio Dueño. |

### 4.6 Cuaderno Flotante de Notas del Día (`NotasDelDiaManager` + `NotasOperativasService` — `v0.6.1`)

Accesible desde cualquier pantalla del CRM mediante el botón flotante y arrastrable **`Notas`** (`#fab-notas-dia`, ubicado en la esquina inferior derecha y con posición persistente en `localStorage`):

- **Pantalla completa:** al hacer clic abre un cuaderno de dos columnas (editor amplio a la izquierda + bitácora filtrable a la derecha).
- **Switch `Personales` vs `Públicas`:**
  - **Notas Personales:** ocultas a los demás colaboradores de la estética; solo su autor puede editarlas o eliminarlas. El perfil **`Dueño`** tiene **acceso total de supervisión en modo solo lectura** (identificadas con la insignia `Supervisión Dueño · Solo lectura`, sin botones de edición/borrado y con bloqueo `403` en servidor).
  - **Notas Públicas (Permanentes):** registro **inmutable** (no se puede editar ni eliminar una vez guardado). Al crearla, el autor elige exactamente qué perfiles (`perfiles_visibles`) podrán leerla; el Dueño siempre las puede consultar.
- **Calendario superior derecho (`#notas-fecha-input`):** permite consultar notas de días anteriores o registrar notas asignadas a una fecha específica.
- **Búsqueda instantánea y botón `Filtros` dinámico (en todos los perfiles):**
  - Buscador en tiempo real (insensible a acentos) por texto, título, autor, perfil o fecha, con botón `×` y `Esc`.
  - Panel desplegable **`Filtros`** con contador de filtros activos: **Rango de fechas** (`Esta fecha`, `Últimos 7 días`, `Últimos 30 días`, `Todas`), **Perfil del autor**, casilla **`Solo mis notas`** y botón **`Limpiar`**.

### 4.7 Configuración, Personal, Sucursales y Bitácora (`ConfigPersonalView`)

Administra reglas de agenda, plantilla semanal de 7 días, catálogo de servicios, excepciones de calendario, **modo de corte de caja**, matriz RBAC personalizable (incluyendo `caja_ver_ingresos_totales`), plantilla de colaboradores (con cuota `max_usuarios`), alta de sucursales (con cuota `max_sucursales`) y bitácora de auditoría (`GET /api/bitacora`).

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

Para permitir ajustar tarifas y cuotas tras el estudio de costos y competencia sin modificar código, la migración SQL `001_catalogo_planes_suscripciones_addons.sql` crea cuatro tablas en Supabase:

- `planes_catalogo`: precios mensual/anual, descuento anual, tarifa de sucursal extra, cuotas (`max_sucursales`, `max_usuarios`, `max_clientes`), características y bandera `es_precio_provisional`.
- `addons_catalogo`: paquetes de **WhatsApp Business** (200 y 500 mensajes/mes), **Timbrado CFDI 4.0** (50 y 200 timbres/mes) y **Sucursal Adicional**.
- `suscripciones`: historial y suscripción activa por organización (lista para webhooks de Stripe México / Mercado Pago en Fase 3).
- `addons_organizacion`: complementos contratados y consumo mensual por organización.

### 6.2 Tarifas Referenciales Iniciales (Editables en Super Admin)

| Plan | Mensual Referencial (MXN + IVA) | Máx. Sucursales | Máx. Usuarios | Máx. Clientes | Publicidad |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Freemium** | Gratis (MXN 0) | 1 | 2 | 100 | Sí (Google AdSense) |
| **Básico** | MXN 499 *(provisional)* | 1 | 5 | 500 | Sin anuncios |
| **Pro** *(Destacado)* | MXN 999 *(provisional)* | 5 | 25 | 5,000 | Sin anuncios |
| **Enterprise** | MXN 2,499 *(provisional)* | 20 | 100 | 50,000 | Sin anuncios |

**Motor de Cuotas y Modal de Upgrade (`QuotaService` + `UpgradePlanModal`):** cualquier alta que alcance el 100% de cuota devuelve HTTP `403` estructurado (`QUOTA_EXCEEDED`), audita `CUOTA_EXCEDIDA` y despliega el modal mostrando el consumo, planes disponibles, plan recomendado y la tira dinámica de **Complementos Opcionales (Add-ons)**.

---

## 7. Consola Maestra Super Admin (`/superadmin.html`)

Protegida al 100% mediante **JWT criptográfico exclusivo (`type: "superadmin"`, expiración 8h)** validado por `Depends(require_superadmin)` y enviada automáticamente en `X-Superadmin-Token`:

- **MRR & Clientes SaaS:** KPIs financieros globales (alimentados en vivo por el catálogo de planes), gráfica MRR por plan, **buscador dinámico siempre visible** en el encabezado del Directorio de Clientes SaaS (filtra en tiempo real por nombre, correo, plan, estado y sucursales, con botón `×` y tecla `Esc`), botón desplegable de **Filtros** por Plan y Estado, Kill-Switch 1-Click e **Impersonate** por organización y sucursal.
- **Alta Cliente 1-Click:** aprovisiona Organización (con contraseña hasheada en PBKDF2-HMAC-SHA256), Sucursal Matriz, usuario Dueño con PIN, agenda, plantilla semanal, servicios base y Kit de Bienvenida copiable.
- **Planes y Sucursales:** edición de cuotas/suscripciones y expansión de sucursales por tenant.
- **Catálogo Planes y Add-ons (`v0.5.3`):** pestaña dedicada para editar precios, cuotas, cantidades incluidas y cambiar de `Provisional` a `Precio Definitivo` en tiempo real sin tocar código.
- **Auditoría Global:** bitácora transversal multi-tenant con sanitización anti-XSS.
- **Herramientas de Demo y Capacitación (CLI):** `backend/scripts/seed_demo_tenants.py` y `backend/scripts/seed_citas_historicas.py` (genera >= 14 meses de citas con 8 arquetipos de frecuencia estructurada/aleatoria y caja histórica sincronizada; soporta `--todas`, `--reset` y `--dry-run`). El botón visual `+ Freemium Demo` fue retirado de la UI en `v0.6.1`.

---

## 8. Sitio Web Comercial, Registro Self-Service Transaccional y Legales (`v0.5.4` – `v0.6.0`)

Servido en `/landing/` (y con atajos limpios `/registro`, `/privacidad` y `/terminos`):

- **Diseño Blue Heeler × Editorial (`landing/index.html`, base de Tarea `3.1B`, en revisión visual):** Test Drive interactivo con nombre de estética personalizado, calculadora ROI, configurador de **4 planes** (`Freemium`, `Básico`, `Pro`, `Enterprise`) y bloque de **Add-ons** hidratados en vivo desde `GET /api/saas/planes`.
- **4 Espacios Reservados para Diseños Propios (`landing/assets/README_DISENOS.md`):** carga automática al colocar archivos en `landing/assets/custom/` (`hero-showcase.webp` 16:9, `crm-preview.webp` 16:10, `mobile-showcase.webp` 4:5 y `registro-visual.webp` 4:3).
- **Registro Self-Service Transaccional (`/registro` + `POST /api/saas/registro`, Tarea `3.2` / `v0.6.0`):**
  - Verificación en tiempo real de subdominio y correo (`GET /api/saas/registro/disponibilidad`, con sugerencia clicable si el subdominio está reservado u ocupado y sin filtrar datos de otros tenants).
  - Aprovisionamiento atómico con rollback automático en caso de error: crea `organizaciones` (hash PBKDF2 600k + `acepto_terminos_en` y `version_terminos`), `Sucursal Matriz`, usuario `Dueño` con PIN, `agenda_config`, `agenda_plantilla_semanal` (7 días), `servicios_catalogo` (3 servicios semilla), `suscripciones` (ciclo mensual o anual) y asiento `REGISTRO_SELF_SERVICE` en `bitacora_auditoria`.
  - Protección anti-spam (`3/min` y `10/h` por IP con HTTP `429` + `Retry-After`) y **auto-login 1-Click** hacia `/` con JWT operativo activo desde el primer segundo.
- **Páginas Legales (`/privacidad` y `/terminos`):** Aviso de Privacidad Integral conforme a LFPDPPP (roles Responsable/Encargado, declaración de cookies de Google AdSense en Freemium y derechos ARCO) y Términos y Condiciones SaaS México.

---

## 9. Migraciones SQL y Respaldo de Datos (`v0.6.1`)

| Orden | Archivo de Migración (`backend/scripts/migrations/`) | Propósito | Respaldo Automático si Falta en Supabase |
| :---: | :--- | :--- | :--- |
| `001` | `001_catalogo_planes_suscripciones_addons.sql` | Tablas `planes_catalogo`, `addons_catalogo`, `suscripciones`, `addons_organizacion` + semilla referencial. | Fallback referencial en memoria (`PlanesService`). |
| `002` | `002_rls_multitenant_iso27001.sql` | Habilita **Row Level Security (RLS)** en tablas multi-tenant y agrega `acepto_terminos_en` / `version_terminos` en `organizaciones`. | Fallback seguro sin columna opcional en `RegistroSelfService`. |
| `003` | `003_notas_operativas.sql` | Crea tabla `notas_operativas` con índices por sucursal/fecha/visibilidad y política RLS. | Respaldo JSON local `backend/data/notas_operativas.json`. |
| `004` | `004_corte_caja_ciego.sql` | Agrega columna `modo_corte_caja` (default `'ciego_reconteo'`) en `agenda_config` y restricción CHECK. | Respaldo JSON local `backend/data/corte_caja_config.json`. |

---

## 10. Ciberseguridad y Cumplimiento (`v0.5.5` – `v0.6.1`)

El detalle completo y la matriz auditable se mantienen en `docs/SEGURIDAD_CUMPLIMIENTO.md`. Resumen de controles activos:

- **OWASP A01:** RBAC en servidor fail-closed (incluyendo `caja_ver_ingresos_totales`), aislamiento multi-tenant, JWT criptográfico `SuperAdmin`, login neutro sin fuga de tenant, enmascaramiento telefónico en clientes y predicciones, y supervisión solo lectura del Dueño en notas personales.
- **NIST SP 800-63B / OWASP A02:** PBKDF2-HMAC-SHA256 (600,000 iteraciones + salt aleatorio de 16 bytes), comparación `hmac.compare_digest` y actualización transparente de hashes heredados.
- **OWASP A03:** consultas parametrizadas vía SDK Supabase, validación Pydantic y sanitización central `escapeHtml()` en todas las vistas frontend.
- **OWASP A04:** Corte de Caja `ciego_reconteo` anti-fraude, inmutabilidad de notas públicas, OTP de 6 dígitos y aprovisionamiento transaccional con rollback.
- **OWASP A05 & A07:** CORS por lista blanca (`CORS_ALLOWED_ORIGINS`), cabeceras defensivas (`CSP`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `HSTS`) y rate limiting en ventana deslizante (`HTTP 429` + `Retry-After`).
- **PCI-DSS (SAQ-A) e ISO 27001 / LFPDPPP:** cero almacenamiento de tarjetas, RLS en Supabase y trazabilidad de consentimiento electrónico (`acepto_terminos_en` / `version_terminos`).

---

## 11. Referencia Rápida de Endpoints de la API (`v0.6.1`)

| Grupo | Método y Ruta | Protección | Descripción |
| :--- | :--- | :---: | :--- |
| **Salud** | `GET /api/health` | Público | Verifica estado operativo y versión (`0.6.1`). |
| **Web Comercial** | `GET /landing/`, `/registro`, `/privacidad`, `/terminos` | Público | Sitio comercial, registro *self-service* y textos legales. |
| **Registro Self-Service** | `GET /api/saas/registro/disponibilidad` | Rate Limit (30/min) | Valida disponibilidad de subdominio y correo en vivo sin exponer otros tenants. |
| **Registro Self-Service** | `POST /api/saas/registro` | Rate Limit (3/min · 10/h) | Aprovisiona organización, sucursal matriz, Dueño, agenda, servicios y suscripción con rollback y JWT inmediato. |
| **Catálogo SaaS** | `GET /api/saas/planes` · `GET /api/saas/suscripcion` | Público / JWT | Catálogo en vivo de planes/add-ons y suscripción activa de la organización. |
| **Autenticación** | `GET /api/contexto-inicial` | Público | Branding mínimo del subdominio consultado (neutro si no hay subdominio). |
| **Autenticación** | `POST /api/saas/login` · `/api/auth/login-tenant` · `/api/auth/login-pin` | Rate Limit | Login corporativo, unificado o por PIN con PBKDF2 y JWT HS256. |
| **Autenticación** | `POST /api/auth/impersonate` | JWT Admin | Emite token temporal de 30 min para simulación de perfil y audita evento. |
| **Autorizaciones** | `POST /api/autorizaciones/solicitar` · `GET .../pendientes` · `POST .../{id}/resolver` | JWT Sesión | Aprobaciones remotas de supervisor con OTP de 6 dígitos (TTL 30 min). |
| **Publicidad** | `GET /api/adsense-config` | JWT Sesión | Configura Google AdSense únicamente en cuentas Freemium. |
| **Cuotas y Sucursales** | `GET /api/cuotas` · `POST /api/sucursales` | JWT Sesión | Consumo en tiempo real, planes/add-ons y alta de sucursales con cuota. |
| **Dashboard y Predicciones** | `GET /api/dashboard` | JWT + RBAC | KPIs (históricos o solo hoy según `caja_ver_ingresos_totales`) y lista predictiva de próximas citas. |
| **Caja y Corte Ciego** | `GET/POST /api/caja` · `GET/PUT /api/caja/corte-config` · `GET /api/caja/resumen-corte-hoy` · `POST /api/checkout` | JWT + RBAC | Movimientos filtrados por permiso, configuración de corte (`ciego_reconteo` default) y check-out con reconteo. |
| **Notas del Día** | `GET/POST /api/notas` (`?fecha=&rango=dia\|7d\|30d\|todas`) · `PUT/DELETE /api/notas/{id}` | JWT Sesión | Notas personales privadas (supervisión Dueño solo lectura) y notas públicas permanentes por perfil. |
| **Operación CRM** | `/api/disponibilidad*`, `/api/citas*`, `/api/clientes*`, `/api/mascotas`, `/api/inventario`, `/api/escanear` | JWT + RBAC | Agenda, expedientes, inventario y terminal de escáner aislados por organización/sucursal. |
| **Administración CRM** | `/api/agenda-config*`, `/api/personal*`, `/api/perfiles*`, `/api/bitacora` | JWT + RBAC | Configuración de sucursal, personal, matriz RBAC y bitácora. |
| **Super Admin** | `POST /api/superadmin/login` · `GET /api/superadmin/dashboard` · `/api/superadmin/organizaciones*` · `/api/superadmin/catalogo-*` | Rate Limit / JWT SuperAdmin | Gobierno multi-tenant, edición de catálogo de planes/add-ons, Kill-Switch, Impersonate y auditoría global. |

---

## 12. Mapa de Versiones y Trazabilidad de furgo.mx

| Versión | Hito / Alcance | Pruebas | Estado |
| :--- | :--- | :---: | :---: |
| `v0.4.0` | Login corporativo JWT `/api/saas/login`, Consola Super Admin y rebranding a `furgo.mx` (Tarea `2.1`). | Base | Completado |
| `v0.5.0` | Motor de cuotas por plan (`QuotaService`) y modal de upgrade (Tarea `2.3`). | — | Completado |
| `v0.5.1` | Blindaje RBAC en backend, tokens temporales de Impersonate y aprobaciones remotas OTP (Tarea `2.2`). | 9/9 | Completado |
| `v0.5.2` | Google AdSense exclusivo en Plan Freemium (medidas oficiales) y filtros Super Admin (Tarea `2.4`). | 19/19 | Completado |
| `v0.5.3` | Catálogo dinámico editable de planes, suscripciones y add-ons + Migración SQL `001` (Tarea `3.1`). | 25/25 | Completado |
| `v0.5.4` | Base de sitio web comercial Blue Heeler, 4 slots para diseños propios, `/registro`, `/privacidad` y `/terminos` (Tarea `3.1B`). | 31/31 | En revisión visual (3.1B) |
| `v0.5.5` | Blindaje integral de ciberseguridad OWASP / NIST / ISO 27001 + Migración SQL `002` RLS. | 38/38 | Completado |
| `v0.6.0` | Registro público *self-service* transaccional (`POST /api/saas/registro`, disponibilidad en vivo, rollback y auto-login — Tarea `3.2`). | 46/46 | Completado |
| **`v0.6.1`** *(Actual)* | **Retención predictiva en Dashboard, privacidad financiera por perfil (`caja_ver_ingresos_totales`), Corte de Caja Ciego con Reconteo por defecto (Migración `004`), Cuaderno Flotante de Notas con filtros dinámicos y supervisión total del Dueño (Migración `003`), buscador dinámico Super Admin, login neutro, generador histórico >= 1 año, Guía de Capacitación de Clientes, Guía de Migración Cloud y Contexto Maestro de Traspaso.** | **53/53** | **Completado** |
| `v0.7.0` *(Siguiente)* | Pasarela de pagos recurrentes (Stripe México / Mercado Pago) + webhooks firmados (Tarea `3.3`). | — | Pendiente |
| `v0.9.0` | Despliegue cloud en producción (`furgo.mx` en Vercel + FastAPI en Render/Railway + Supabase RLS — Tareas `4.1`–`4.3`). | — | Pendiente |
| `v1.0.0` | Aprobación Google AdSense, piloto beta con 5–10 estéticas reales y lanzamiento comercial (Tareas `4.4` y Fase 5). | — | Pendiente |
