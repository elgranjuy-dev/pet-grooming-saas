# Manual Funcional y Operativo de la Plataforma — furgo.mx

**Versión de la plataforma:** `v0.5.0`  
**Fecha de actualización:** 29 de noviembre de 2026  
**Alcance:** Panel Operativo CRM Multi-Sucursal, Consola Maestra Super Admin, Motor de Cuotas y Planes, y Landing Comercial.

---

## 1. Visión General de furgo.mx

**furgo.mx** es una plataforma CRM SaaS **multi-tenant** y **multi-sucursal** diseñada específicamente para la operación integral de peluquerías caninas y centros de estética de mascotas. Permite gestionar citas con cálculo automático de capacidad, expedientes clínicos y técnicos de mascotas con tarjetas de lealtad, control de caja e inventario con lector de códigos de barras, asistencia y permisos granulares de colaboradores, así como el gobierno comercial de toda la plataforma desde una Consola Super Admin.

### Componentes de la Plataforma

| Componente | Ruta / Acceso | Público Objetivo | Propósito Principal |
| :--- | :--- | :--- | :--- |
| **Panel Operativo CRM** | `/` (`frontend/index.html`) | Dueños, Administradores, Recepcionistas, Cajeros y Estilistas | Operación diaria de la estética y sus sucursales: agenda, expedientes, inventario, caja, personal y cuotas. |
| **Consola Super Admin** | `/superadmin.html` | Dueño del SaaS (Super Admin) | Monitoreo financiero (MRR/ARR), Onboarding 1-Click de nuevas estéticas, gestión de planes/cuotas, Kill-Switch y auditoría global. |
| **Landing Page Comercial** | `/landing` (`landing/index.html`) | Prospectos (dueños de estéticas caninas) | Sitio comercial con Test Drive interactivo, calculadora ROI, comparativa de planes, acceso por subdominio y captación de demos. |
| **API Backend (FastAPI)** | `/api/*` (`backend/main.py`) | Clientes web e integraciones | Lógica de negocio, autenticación JWT/PIN, motor de disponibilidad, motor de cuotas y persistencia en Supabase. |

### Arquitectura Multi-Tenant y Multi-Sucursal

Toda la información de cada estética suscriptora está aislada lógicamente mediante dos niveles de repositorio:

- **Nivel Organización (`organizacion_id`)**: datos compartidos entre todas las sucursales de una misma marca (padrón de clientes, expedientes de mascotas, códigos de lealtad `PET-...`, perfiles de permisos y catálogo de sucursales/cuotas). Así, un cliente puede atenderse en cualquier sucursal de la misma estética conservando su historial.
- **Nivel Sucursal (`organizacion_id` + `sucursal_id`)**: datos operativos estrictamente aislados por ubicación física (agenda y citas, configuración de horarios y plantilla semanal, excepciones de calendario, catálogo de servicios, existencias de inventario, movimientos de caja, asistencias del personal y bitácora operativa).

---

## 2. Acceso, Autenticación y Espacio de Trabajo

### 2.1 Identificación por Subdominio y Modos de Acceso

Al ingresar a la pantalla de inicio de sesión, **furgo.mx** detecta automáticamente la organización correspondiente a partir del subdominio (por ejemplo, `thebluedog.furgo.mx` o parámetro `?tenant=...`) mediante `GET /api/contexto-inicial`.

La plataforma soporta tres flujos de autenticación:

1. **Login Unificado de Colaboradores (`POST /api/auth/login-tenant` / `/api/login`)**: cada colaborador inicia sesión con su **nombre de usuario** y **contraseña/PIN**. El sistema identifica automáticamente su organización, sucursal y rol asignado, cargando únicamente las vistas autorizadas por su perfil.
2. **Login Corporativo SaaS con JWT (`POST /api/saas/login`)**: autenticación del propietario mediante `email_propietario` y contraseña validada con hash SHA-256. Emite un token **JWT HS256** (vigencia de 24 horas) almacenado en `sessionStorage` e inyectado automáticamente como encabezado `Authorization: Bearer <token>` en las peticiones subsecuentes.
3. **Login por PIN y Selección de Sucursal (`POST /api/auth/login-pin`)**: modo compatible para estaciones compartidas de mostrador seleccionando organización, sucursal, colaborador y PIN.

> **Protección Kill-Switch:** si el Super Admin marca una organización como `Suspendida`, todos los intentos de acceso (tanto corporativos como de colaboradores) son bloqueados inmediatamente con error HTTP `403`.

### 2.2 Control de Turno (Check-In y Check-Out con Corte de Caja)

- **Check-In automático:** cada inicio de sesión exitoso registra automáticamente la hora de entrada del colaborador en la tabla `asistencias` y guarda un evento `LOGIN_EXITOSO` en la bitácora de auditoría. La barra lateral muestra en todo momento la organización, sucursal, plan vigente, usuario activo, rol y hora de entrada.
- **Check-Out con Corte de Caja:** al finalizar la jornada, el colaborador utiliza el botón de cierre de turno en la barra lateral (`POST /api/checkout`). El sistema abre el modal de corte de caja para declarar el monto final contado, registra `hora_salida` y `monto_corte_caja` en `asistencias`, deja traza en la bitácora (`CHECKOUT_ASISTENCIA`) y cierra la sesión de forma segura.

### 2.3 Espacio de Trabajo Modular (Widgets Interactivos)

Todos los módulos del Panel Operativo están organizados en bloques inteligentes gestionados por `WidgetManager`, permitiendo que cada usuario adapte su pantalla sin perder información:

- **Reordenamiento (Drag & Drop):** arrastra cualquier bloque desde su barra de título o ícono de agarre para reorganizar el orden dentro del módulo.
- **Minimizar / Expandir:** colapsa temporalmente los bloques que no necesitas ver (clic en `-`/`+` o doble clic sobre la cabecera). Ningún bloque tiene botón de cerrar para evitar ocultamientos accidentales.
- **Maximizar a Pantalla Completa:** expande cualquier tabla, calendario o gráfica a pantalla completa (botón expandir; presiona `ESC` o clic fuera para restaurar).
- **Persistencia local:** el orden y estado minimizado de cada widget se guarda automáticamente en `localStorage` del navegador.

---

## 3. Roles, Perfiles, Matriz de Permisos y Modo Impersonate

**furgo.mx** incluye un motor de control de acceso basado en roles (**RBAC**) configurable por organización con **5 perfiles base del sistema** y soporte ilimitado para crear **perfiles personalizados** (por ejemplo: *Gerente de Sucursal*, *Bañador*, *Auxiliar*).

### 3.1 Niveles Jerárquicos de Acceso

Cada actividad dentro de los 6 módulos se configura de forma independiente con uno de cuatro niveles:

| Nivel | Etiqueta | Alcance Funcional |
| :--- | :--- | :--- |
| `sin_acceso` | **Sin Acceso** | Actividad bloqueada y oculta; el usuario no puede ver ni ejecutar esta función. |
| `lectura` | **Visibilidad** | Solo consulta de información; no permite crear, editar ni ejecutar cobros. |
| `operacion` | **Operación** | Permite ver, crear registros y ejecutar las acciones operativas del día a día. |
| `edicion_total` | **Edición Total** | Control completo: ver, crear, editar, corregir, cancelar o administrar el recurso. |

### 3.2 Matriz Base por Perfil del Sistema

El perfil **Dueño** está protegido por el sistema: siempre conserva acceso total al módulo de Configuración y a la Matriz de Perfiles para impedir bloqueos administrativos.

| Módulo / Actividad | Dueño | Administrador | Recepcionista | Cajero | Estilista |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Agenda — Acceso al calendario** | Edición Total | Edición Total | Operación | Operación | Visibilidad |
| **Agenda — KPIs financieros del día** | Edición Total | Edición Total | Visibilidad | Visibilidad | Sin Acceso |
| **Agenda — Agendar nuevas citas** | Edición Total | Edición Total | Edición Total | Operación | Sin Acceso |
| **Agenda — Asistencia y cobro** | Edición Total | Edición Total | Operación | Edición Total | Operación |
| **Agenda — Editar precios / cancelar** | Edición Total | Edición Total | Operación | Operación | Visibilidad |
| **Clientes — Padrón completo (BD)** | Edición Total | Edición Total | Sin Acceso | Sin Acceso | Sin Acceso |
| **Clientes — Buscador lateral privado** | Edición Total | Edición Total | Operación | Operación | Visibilidad |
| **Clientes — Expediente y perfil** | Edición Total | Edición Total | Operación | Visibilidad | Visibilidad |
| **Clientes — Alta/edición de dueños** | Edición Total | Edición Total | Operación | Operación | Sin Acceso |
| **Clientes — Alta/ficha de mascotas** | Edición Total | Edición Total | Operación | Operación | Visibilidad |
| **Dashboard — Acceso al módulo** | Edición Total | Edición Total | Visibilidad | Visibilidad | Sin Acceso |
| **Dashboard — KPIs financieros** | Edición Total | Edición Total | Visibilidad | Visibilidad | Sin Acceso |
| **Dashboard — Gráficas operativas** | Edición Total | Edición Total | Visibilidad | Visibilidad | Sin Acceso |
| **Dashboard — Alertas de stock** | Edición Total | Edición Total | Visibilidad | Visibilidad | Visibilidad |
| **Inventario — Acceso al módulo** | Edición Total | Edición Total | Operación | Operación | Operación |
| **Inventario — Alta/edición productos** | Edición Total | Edición Total | Visibilidad | Visibilidad | Visibilidad |
| **Inventario — Escáner consumo insumos** | Edición Total | Edición Total | Operación | Operación | Operación |
| **Inventario — Escáner venta mostrador** | Edición Total | Edición Total | Operación | Edición Total | Sin Acceso |
| **Caja — Acceso al módulo** | Edición Total | Edición Total | Operación | Edición Total | Sin Acceso |
| **Caja — Ingresos manuales** | Edición Total | Edición Total | Operación | Edición Total | Sin Acceso |
| **Caja — Corte de caja y arqueo** | Edición Total | Edición Total | Operación | Edición Total | Sin Acceso |
| **Configuración — Acceso y gestión total** | Edición Total | Edición Total | Sin Acceso | Sin Acceso | Sin Acceso |

### 3.3 Modo Impersonate (Simulación de Vistas)

Exclusivo para perfiles con permiso `cfg_perfiles_permisos` (**Dueño** y **Administrador**):

1. Desde el botón **Impersonate** de la barra lateral, el administrador puede elegir simular la vista de **cualquier perfil** (base o personalizado) o de un **colaborador específico**.
2. La interfaz aplica en vivo los permisos visuales de ese perfil y despliega un **banner superior persistente** indicando qué rol se está simulando y quién es el administrador original.
3. Al hacer clic en **Salir / Restaurar**, regresa de inmediato a su perfil original. Tanto el inicio (`IMPERSONATE_INICIO`) como el cierre (`IMPERSONATE_FIN`) se registran automáticamente en la bitácora de auditoría (`POST /api/auth/impersonate`).

---

## 4. Módulos del Panel Operativo CRM

### 4.1 Dashboard e Indicadores (`DashboardView`)

Ofrece una fotografía ejecutiva y operativa en tiempo real de la sucursal activa (`GET /api/dashboard`):

- **Indicadores Clave (KPIs):** ingresos totales acumulados, ingresos del día de hoy, ticket promedio por transacción, citas del día (desglosadas en pendientes y completadas), citas totales históricas, total de clientes y mascotas de la organización, y contador de alertas de inventario crítico.
- **Gráficas Interactivas (Chart.js):**
  - Distribución de ingresos por método de pago (Efectivo, Tarjeta, Transferencia, etc.).
  - Demanda operativa por tipo de servicio, estado de citas y productividad por estilista.
- **Panel de Alertas de Stock Crítico:** destaca todos los productos cuyo inventario actual es menor o igual a su stock mínimo configurado.
- **Monitor de Actividad Reciente:** listado rápido de las 10 citas más recientes/próximas y los últimos 10 movimientos registrados en caja.

### 4.2 Agenda, Turnos y Motor de Disponibilidad (`AgendaView`)

Es el núcleo operativo diario de la estética canina, respaldado por el motor **`AvailabilityEngine`**:

- **Vistas Día y Semana:** permite alternar entre la programación detallada de un día específico y la cuadrícula semanal completa (Lunes a Domingo), con navegación rápida (día/semana anterior, **Hoy**, siguiente).
- **Resumen Financiero Diario en Agenda:** calcula automáticamente sobre la fecha consultada: *Por cobrar total*, *Pendiente por cobrar*, *Cobrado real* y desglose por método de pago (*Efectivo*, *Tarjeta* y *Transferencia*).
- **Motor de Disponibilidad Anti-Sobrecupo (`GET /api/disponibilidad` y `/api/disponibilidad/semana`):**
  - Cruza la **plantilla semanal** (horario de apertura y cierre, estilistas activos, horario de comida y cuántos estilistas salen a comer), las **excepciones puntuales** (días cerrados o reducciones horarias) y las **citas ya programadas** (excluyendo canceladas).
  - Calcula cupos libres exactos por bloque considerando la duración real del servicio (mínimo 15 minutos).
  - **Bloqueos automáticos:** impide agendar o reprogramar en fechas u horarios ya pasados (HTTP `400`) y rechaza cualquier intento de sobrecupo simultáneo (HTTP `409`).
- **Seguimiento de Estancia en Cabina (5 Etapas):** cada tarjeta de cita permite actualizar en tiempo real la fase en que se encuentra la mascota:
  1. `Por llegar`
  2. `Recibida`
  3. `En servicio`
  4. `Lista para recoger`
  5. `Entregada`
- **Ciclo de Vida y Cobro de Citas:**
  - **Agendar / Reagendar (`POST /api/citas`, `PUT /api/citas/{id}`):** selecciona mascota (desde el expediente o mediante buscador integrado), servicio del catálogo (heredando duración y tarifa base editables), fecha, bloque horario disponible, estilista y notas especiales. Al reagendar, libera automáticamente el horario anterior.
  - **Marcar Asistió y Cobrar (`POST /api/citas/{id}/completar`):** marca la cita como `Completada`, registra o actualiza automáticamente el ingreso correspondiente en **Caja** con el método de pago elegido y sincroniza el contador `visitas_acumuladas` de la mascota.
  - **Marcar No Asistió (`POST /api/citas/{id}/no-asistio`):** registra la inasistencia (diferenciándola de una cancelación anticipada con aviso), libera el espacio en agenda, reversa cualquier cobro asociado en caja y recalcula el contador de lealtad.
  - **Cancelar con Aviso:** cambia el estado a `Cancelada`, limpia cualquier cobro previo en caja y libera el cupo.

### 4.3 Clientes, Mascotas, Expedientes y Lealtad (`ClientesView`)

Diseñado con **protección anti-robo de cartera** para resguardar la base de datos comercial de la estética:

- **Buscador Lateral Privado (`GET /api/clientes/buscar`):** disponible para recepción, caja y estilistas con mínimo 2 caracteres de búsqueda (por nombre del dueño, teléfono, nombre de mascota o código `PET-...`). Muestra únicamente coincidencias puntuales y **enmascara el celular** mostrando solo los últimos 4 dígitos (`•••• ••1234`), evitando la extracción masiva de la cartera.
- **Padrón Completo de Clientes y Mascotas (`GET /api/clientes-mascotas/padron`):** pestaña reservada por defecto para **Dueño** y **Administrador**. Presenta un selector entre la tabla general de **Clientes** y la tabla general de **Mascotas**, con **filtros combinables por columna** y limpieza rápida.
- **Expediente Integral del Cliente (`GET /api/clientes/{id}/expediente`):**
  - **Resumen de actividad:** total de mascotas, citas totales, citas completadas, citas programadas, monto total invertido, última visita y próxima cita.
  - **Historial unificado** de todas las citas del cliente a través de cualquier sucursal de la organización.
  - **Botón rápido para agendar cita** directamente para cualquiera de sus mascotas.
- **Ficha Técnica y Clínica de Mascotas (`POST /api/mascotas`):** almacena raza, peso (kg), edad, **alergias médicas**, **temperamento** (ej. Dócil), **número de navaja**, **tipo de shampoo** y **estilo de corte**, junto con su historial individual de servicios.
- **Programa de Lealtad con Hash Único (`PET-...`):** al registrar una mascota, `SecurityManager.generar_hash_lealtad` genera automáticamente un identificador único e irrepetible (`PET-` + 12 caracteres SHA-256 derivados del teléfono del dueño y el UUID de la mascota). El contador `visitas_acumuladas` se sincroniza automáticamente con las citas completadas reales.

### 4.4 Inventario y Terminal de Escáner (`InventarioCajaView`)

Centraliza el control de productos comerciales e insumos internos por sucursal:

- **Catálogo de Existencias (`GET /api/inventario`, `POST /api/inventario`):** registra productos e insumos especificando nombre, categoría (Insumo, Accesorio, Alimento, etc.), stock inicial, stock mínimo de alerta y precio de venta.
- **Alertas Automáticas:** cualquier artículo con `stock <= stock_minimo` se resalta como crítico tanto en el módulo de Inventario como en el Dashboard.
- **Terminal de Escáner Multipropósito (`POST /api/escanear`):** compatible con lectores de código de barras USB/Bluetooth o captura manual:
  - **Modo Lealtad (códigos `PET-...`):** reconoce instantáneamente la tarjeta de la mascota, muestra su ficha técnica, su dueño (con teléfono enmascarado) y su saldo actualizado de visitas acumuladas.
  - **Modo Consulta de Producto:** busca por ID o coincidencia de nombre en el inventario de la sucursal y muestra existencias y precio.
  - **Modo Consumo de Insumo (`descontar_insumo`):** descuenta del stock la cantidad consumida durante un servicio (ej. shampoo o acondicionador) validando suficiencia de inventario y registrando auditoría.
  - **Modo Venta en Mostrador (`vender_producto`):** descuenta el stock vendido y genera automáticamente el movimiento de ingreso correspondiente en **Caja** con el método de pago seleccionado.

### 4.5 Caja, Cobros y Cortes (`InventarioCajaView`)

Mantiene la trazabilidad financiera completa de cada sucursal (`GET /api/caja`, `POST /api/caja`):

- **Ingresos Automáticos:** consolida en tiempo real los cobros provenientes de citas marcadas como completadas y de ventas de mostrador registradas desde el escáner.
- **Registro de Ingresos Manuales:** permite capturar conceptos adicionales (propinas, servicios extra, pagos directos) indicando concepto, monto, método de pago (`Efectivo`, `Tarjeta`, `Transferencia`) y colaborador/estilista asociado.
- **Historial y Totales:** muestra el acumulado total de ingresos y el detalle cronológico de movimientos.
- **Arqueo y Corte al Cierre:** integrado directamente con el flujo de Check-Out del colaborador para dejar constancia del efectivo declarado al terminar el turno.

### 4.6 Configuración, Personal, Sucursales y Bitácora (`ConfigPersonalView`)

Módulo administrativo reservado al **Dueño** y **Administrador** (o perfiles autorizados), dividido en siete bloques operativos:

1. **Reglas Generales y Plantilla Semanal de Agenda (`GET/PUT /api/agenda-config`, `PUT /api/agenda-config/plantilla`):** define el modo de asignación, el intervalo de bloques (en minutos) y, para cada uno de los 7 días de la semana (Lunes a Domingo), si la sucursal opera, hora de apertura, hora de cierre, número de estilistas activos, horario de comida y cuántos estilistas descansan simultáneamente.
2. **Catálogo de Servicios (`POST/PUT /api/agenda-config/servicios`):** alta y gestión de los servicios de estética con su duración estándar en minutos y precio base.
3. **Excepciones de Calendario (`POST/PUT /api/agenda-config/excepciones`):** registra días festivos/cierres de día completo (`cerrado_todo_el_dia`) o ajustes temporales de capacidad en un rango horario específico con motivo documentado.
4. **Matriz de Perfiles y Permisos (`GET /api/perfiles`, `PUT /api/perfiles-matriz`, `POST/PUT/DELETE /api/perfiles`):** tabla interactiva para ajustar los niveles de acceso por módulo y actividad, crear perfiles personalizados, renombrarlos o eliminarlos (excepto los perfiles base del sistema).
5. **Administración de Colaboradores (`GET/POST /api/personal`, `PUT/DELETE /api/personal/{id}`):** gestiona toda la plantilla de la organización, asigna sucursal y perfil, permite cambiar nombre de usuario, contraseña/PIN o activar/desactivar acceso. Incluye validación contra nombres duplicados, control de cuota `max_usuarios` y protección que impide eliminar al último usuario con rol `Dueño`.
6. **Gestión de Sucursales (`POST /api/sucursales`):** permite dar de alta nuevas ubicaciones dentro de la organización (con nombre, dirección y teléfono), inicializando su configuración base de agenda y validando automáticamente la cuota `max_sucursales` del plan contratado.
7. **Bitácora de Auditoría (`GET /api/bitacora`):** muestra los últimos 100 eventos críticos de la sucursal (accesos exitosos y fallidos, altas/ediciones de citas, cobros, movimientos de inventario/caja, cambios de personal, simulaciones Impersonate y bloqueos por cuota excedida).

---

## 5. Planes de Suscripción, Motor de Cuotas y Actualización (Upgrade)

**furgo.mx** incorpora un **Motor de Cuotas (`QuotaService`)** que controla en tiempo real tres recursos por organización: **Sucursales**, **Colaboradores (Usuarios)** y **Clientes**.

### 5.1 Catálogo Oficial de Planes

| Plan | Precio Mensual (MXN) | Máx. Sucursales | Máx. Colaboradores | Máx. Clientes | Perfil Ideal |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Freemium** | Gratis ($0) | 1 | 2 | 100 | Inicio sin costo fijo para estéticas nuevas (incluye anuncios). |
| **Básico** | $499 | 1 | 5 | 500 | Operación diaria sin anuncios para estéticas independientes en crecimiento. |
| **Pro** *(Destacado)* | $999 | 5 | 25 | 5,000 | Gestión multi-sucursal, equipo ampliado y operación consolidada. |
| **Enterprise** | $2,499 | 20 | 100 | 50,000 | Cadenas y franquicias de alto volumen con soporte prioritario. |

### 5.2 Funcionamiento del Control de Cuotas y Modal de Upgrade

- **Consulta en tiempo real (`GET /api/cuotas`):** disponible desde el indicador del plan en la barra lateral y desde la sección de Configuración. Muestra barras de progreso por recurso (azul en uso normal, ámbar a partir del 80% y rojo al llegar al 100%).
- **Validación automática en altas:** los endpoints de creación de clientes (`POST /api/clientes`), personal (`POST /api/personal`) y sucursales (`POST /api/sucursales` y Super Admin) validan el límite configurado en `organizaciones` antes de insertar.
- **Respuesta ante límite alcanzado:** cuando una cuenta alcanza el 100% de un recurso, el backend bloquea la operación con **HTTP `403`** y código estructurado `QUOTA_EXCEEDED`, registra el evento `CUOTA_EXCEDIDA` en bitácora y el cliente frontend abre automáticamente el **Modal de Actualización de Plan (`UpgradePlanModal`)**.
- **Escalamiento guiado:** el modal destaca el recurso bloqueado, compara los cuatro planes, marca automáticamente el **plan recomendado** que resuelve el límite y genera una solicitud directa de actualización hacia `hola@furgo.mx` (o activación inmediata desde la Consola Super Admin).

---

## 6. Consola Maestra Super Admin (`furgo.mx`)

Accesible en `/superadmin.html`, está diseñada para que el operador del SaaS administre comercial y técnicamente a todas las estéticas suscriptoras desde un solo tablero:

### 6.1 Acceso y Tablero Financiero Global (`POST /api/superadmin/login`, `GET /api/superadmin/dashboard`)

- Autenticación mediante credenciales maestras configuradas en variables de entorno (`SUPERADMIN_EMAIL` / `SUPERADMIN_PASSWORD`).
- **KPIs Globales del SaaS:** MRR estimado, ARR proyectado (MRR × 12), total de organizaciones (activas y suspendidas), total de sucursales, colaboradores, clientes, mascotas y citas procesadas en toda la plataforma.
- **Gráfica de MRR por Plan:** distribución visual de ingresos mensuales recurrentes entre los planes suscritos.
- **Directorio de Tenants:** listado completo de organizaciones con consumo actual frente a cuotas contratadas (`usados / máximo`).

### 6.2 Onboarding 1-Click (`POST /api/superadmin/organizaciones`)

Permite dar de alta una estética canina completamente operativa en una sola transacción:

1. Crea la **Organización** con su plan, límites personalizados (u oficiales del plan), correo propietario único y contraseña corporativa hasheada (SHA-256).
2. Crea la **Sucursal Matriz** con dirección y teléfono.
3. Crea el usuario **Dueño** inicial con su PIN de acceso.
4. Aprovisiona automáticamente la **configuración base de agenda** (modo global, intervalos de 60 min), la **plantilla semanal de 7 días** (Lunes a Sábado de 09:00 a 18:00 con comida de 14:00 a 15:00; Domingo inactivo) y un **catálogo semilla de 3 servicios** (*Baño Básico*, *Baño y Corte Completo*, *Corte de Uñas y Limpieza de Oídos*).
5. Genera el **Kit de Bienvenida / Ficha de Acceso copiable** con la URL del subdominio (`https://<subdominio>.furgo.mx`), correo propietario, contraseña inicial, sucursal y PIN del Dueño.

### 6.3 Gobierno de Suscripciones, Sucursales, Kill-Switch y Auditoría Global

- **Edición de Plan y Cuotas (`PUT /api/superadmin/organizaciones/{org_id}`):** permite cambiar el plan (actualizando cuotas automáticamente) o asignar cuotas a la medida (`max_sucursales`, `max_usuarios`, `max_clientes`), así como actualizar correo o contraseña corporativa.
- **Alta de Sucursales por Tenant (`POST /api/superadmin/organizaciones/{org_id}/sucursales`):** agrega una nueva sucursal respetando la cuota `max_sucursales` e inicializa automáticamente su encargado (`Administrador`), horarios, plantilla semanal y servicios semilla.
- **Kill-Switch en Tiempo Real (`POST /api/superadmin/organizaciones/{org_id}/toggle-estado`):** alterna de forma inmediata el estado entre `Activa` y `Suspendida`, cortando o restableciendo el acceso de todos los usuarios de esa organización.
- **Bitácora de Auditoría Global:** concentra los últimos 60 eventos más recientes a través de todos los tenants registrados en `furgo.mx`.

---

## 7. Landing Page Comercial (`/landing`)

La carpeta independiente `landing/` (servida localmente en `/landing` o desplegable en un dominio raíz estático como `furgo.mx`) ofrece herramientas interactivas orientadas a la conversión comercial:

- **Test Drive Interactivo en Vivo:** el visitante escribe el nombre de su estética, visualiza al instante su subdominio simulado (`https://<estetica>.furgo.mx`) y prueba tres micro-simuladores: agenda inteligente respetando horarios de comida, tarjeta de lealtad con escaneo de sellos (`+1 visita`) y tablero de métricas de sucursal con alertas de stock.
- **Calculadora de ROI:** desliza citas diarias, ticket promedio y número de sucursales para proyectar recuperación de ingresos mensuales y horas administrativas ahorradas.
- **Configurador Interactivo de Plan y FAQ:** ayuda al prospecto a identificar el plan adecuado según su tamaño de operación.
- **Captación de Leads y Acceso de Clientes:** formulario de solicitud de demo (con soporte opcional para webhook), botones directos a WhatsApp contextuales y modal de acceso rápido por subdominio hacia el CRM operativo.

---

## 8. Referencia Rápida de Endpoints de la API (`v0.5.0`)

| Grupo | Método y Ruta | Descripción |
| :--- | :--- | :--- |
| **Salud** | `GET /api/health` | Verifica estado operativo y versión (`0.5.0`). |
| **Autenticación** | `GET /api/contexto-inicial` | Detecta tenant por subdominio y lista sucursales activas. |
| **Autenticación** | `POST /api/saas/login` | Login corporativo del propietario con emisión de JWT HS256 (24 h). |
| **Autenticación** | `POST /api/auth/login-tenant` | Login unificado de colaboradores o propietario (`Usuario + Contraseña/PIN`). |
| **Autenticación** | `POST /api/auth/login-pin` | Login operativo por PIN y sucursal. |
| **Autenticación** | `POST /api/auth/impersonate` | Registra inicio/fin de simulación de perfil en bitácora. |
| **Cuotas y Sucursales** | `GET /api/cuotas` | Consumo en tiempo real de sucursales, usuarios y clientes + catálogo de planes. |
| **Cuotas y Sucursales** | `POST /api/sucursales` | Alta de sucursal con validación de cuota `max_sucursales`. |
| **Dashboard** | `GET /api/dashboard` | KPIs, gráficas, alertas de stock, próximas citas y últimos movimientos de caja. |
| **Clientes y Mascotas** | `GET /api/clientes/buscar` | Buscador privado con teléfonos enmascarados (mín. 2 caracteres). |
| **Clientes y Mascotas** | `GET /api/clientes-mascotas/padron` | Padrón completo filtrable de clientes y mascotas (Dueño/Admin). |
| **Clientes y Mascotas** | `GET /api/clientes/{id}/expediente` | Expediente integral del cliente, historial y fichas técnicas de mascotas. |
| **Clientes y Mascotas** | `POST /api/clientes` | Alta de cliente con validación de cuota `max_clientes`. |
| **Clientes y Mascotas** | `POST /api/mascotas` | Alta de mascota y generación automática de hash de lealtad `PET-...`. |
| **Agenda y Citas** | `GET /api/disponibilidad` | Bloques disponibles y cupos para una fecha y duración. |
| **Agenda y Citas** | `GET /api/disponibilidad/semana` | Disponibilidad completa de los 7 días de la semana en lote. |
| **Agenda y Citas** | `GET /api/citas` | Lista citas (por fecha o rango) con resumen financiero del período. |
| **Agenda y Citas** | `POST /api/citas` / `PUT /api/citas/{id}` | Crea, reagenda, actualiza etapa de estancia, edita o cancela citas. |
| **Agenda y Citas** | `POST /api/citas/{id}/completar` | Marca Asistió, registra cobro en caja y sincroniza visitas de lealtad. |
| **Agenda y Citas** | `POST /api/citas/{id}/no-asistio` | Marca No Asistió, libera bloque, reversa cobro y actualiza lealtad. |
| **Inventario y Escáner** | `GET /api/inventario` / `POST /api/inventario` | Lista existencias/alertas y crea productos o insumos. |
| **Inventario y Escáner** | `POST /api/escanear` | Procesa tarjetas `PET-...` y acciones de inventario (consulta, descuento, venta). |
| **Caja y Turnos** | `GET /api/caja` / `POST /api/caja` | Lista movimientos e ingresos totales; registra ingresos manuales. |
| **Caja y Turnos** | `POST /api/checkout` | Registra salida de turno y monto de corte de caja en asistencias. |
| **Configuración** | `GET/PUT /api/agenda-config` | Consulta y actualiza reglas generales, plantilla semanal, servicios y excepciones. |
| **Personal y Perfiles** | `GET/POST /api/personal` · `PUT/DELETE /api/personal/{id}` | Gestión completa de colaboradores (con cuota `max_usuarios`) y asistencias. |
| **Personal y Perfiles** | `GET /api/perfiles` · `PUT /api/perfiles-matriz` | Consulta y edición masiva o individual de perfiles y permisos RBAC. |
| **Auditoría** | `GET /api/bitacora` | Consulta los últimos 100 eventos de auditoría de la sucursal. |
| **Super Admin** | `POST /api/superadmin/login` · `GET /api/superadmin/dashboard` | Acceso maestro y tablero global MRR/ARR, tenants y auditoría. |
| **Super Admin** | `POST/PUT /api/superadmin/organizaciones` | Onboarding 1-Click, actualización de planes/cuotas, Kill-Switch y alta de sucursales. |
