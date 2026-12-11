# Guía de Capacitación y Operación Diaria para Clientes — furgo.mx

**Versión de referencia:** `v0.6.1`
**Fecha de actualización:** 5 de diciembre de 2026
**Dirigido a:** Dueños de estéticas caninas, Administradores, Recepcionistas, Cajeros y Estilistas que operan su negocio con **furgo.mx**.

---

## 1. Bienvenida a furgo.mx

**furgo.mx** te ayuda a llevar el control completo de tu estética canina desde cualquier computadora o tablet: agenda sin sobrecupos, ficha técnica y alergias de cada mascota, recordatorios proactivos para que tus clientes regresen a tiempo, control de inventario y caja protegido contra fugas, notas operativas del equipo y permisos claros para cada puesto.

### Mapa Rápido de Perfiles (Qué puede hacer cada rol)

| Perfil | Qué ve y hace en el día a día | Qué NO puede ver o hacer por seguridad |
| :--- | :--- | :--- |
| **Dueño** | Control total de sucursales, ingresos históricos, predicciones de próximas citas, autorizaciones remotas, configuración de corte de caja, permisos RBAC, bitácora y **lectura de todas las notas** (incluyendo notas personales de su equipo en modo solo lectura). | Nadie puede eliminarlo si es el último Dueño activo. |
| **Administrador** | Operación integral de la sucursal, ingresos históricos, padrón completo de clientes, autorizaciones remotas (PIN/OTP), configuración operativa y gestión de personal. | No puede otorgarse privilegios de Dueño ni ver notas personales de otros compañeros. |
| **Recepcionista** | Agenda diaria y semanal, creación y seguimiento de citas en 5 etapas, alta de clientes/mascotas, buscador rápido (teléfono enmascarado) y Notas del Día. | No ve ingresos acumulados totales de la sucursal (solo lo del día), ni puede descargar el padrón completo de clientes. |
| **Cajero** | Cobro de citas, venta de productos en mostrador con escáner, movimientos de caja del día actual, cierre con **Corte de Caja Ciego con Reconteo** y Notas del Día. | No ve ingresos históricos de la sucursal; no puede cancelar citas cobradas ni aplicar descuentos/ajustes negativos sin PIN u OTP de supervisor. |
| **Estilista** | Consulta su agenda del día, ficha técnica de cada mascota (alergias, temperamento, navaja, shampoo, estilo de corte), descuenta insumos con escáner y usa Notas del Día. | No tiene acceso a finanzas históricas ni a configuración del negocio. |

---

## 2. Puesta en Marcha en 15 Minutos (Checklist Día 1 para el Dueño)

Al crear tu cuenta desde `/registro` (o recibir tu Kit de Bienvenida), tu sucursal ya trae horarios y servicios base precargados. Antes de abrir al público, sigue estos 5 pasos en **Configuración y Personal**:

1. **Ajusta tus horarios y capacidad de agenda:**
   - Revisa tu **Plantilla Semanal (Lunes a Domingo)**: hora de apertura, cierre, horario de comida y cuántos lugares simultáneos atiendes por bloque.
   - Si hay días festivos o cierres especiales, regístralos en **Excepciones de Calendario**.
2. **Personaliza tu Catálogo de Servicios:**
   - Edita o agrega tus servicios reales (ej. *Baño Básico*, *Baño y Corte Completo*, *Spa Deslanado*, *Corte de Uñas y Oídos*) con su precio y duración en minutos.
3. **Da de alta a tu equipo y sus PINs:**
   - Crea un usuario por cada empleado asignándole su perfil (`Administrador`, `Recepcionista`, `Cajero` o `Estilista`) y su PIN de acceso rápido.
   - *Buena práctica:* nunca compartas tu cuenta de Dueño; cada colaborador debe iniciar su turno con su propio usuario para que la bitácora y las asistencias queden exactas.
4. **Revisa la Matriz de Permisos (RBAC):**
   - Por defecto, `furgo.mx` ya protege la privacidad financiera: Recepcionista, Cajero y Estilista **no ven los ingresos totales acumulados** de la sucursal (solo los movimientos de hoy para cuadrar su turno).
   - Si en algún caso especial quieres habilitarle ingresos históricos a un perfil, puedes ajustarlo en el permiso **`Ver Ingresos Totales / Históricos`** dentro de la matriz de permisos.
5. **Verifica el modo de Corte de Caja:**
   - Por defecto viene activo **`Ciego con Reconteo` (recomendado)**. Más adelante (Sección 5) se detalla cómo capacitar a tus cajeros en este flujo.

---

## 3. Rutina Diaria Paso a Paso por Rol

### 3.1 Recepcionista: Agenda sin Sobrecupos y Seguimiento de Mascotas

1. **Agendar una cita:**
   - Entra a **Agenda**, elige fecha y haz clic en **Nueva Cita**.
   - El sistema calcula automáticamente los horarios con cupo disponible según tu plantilla y las citas ya agendadas (no permite agendar en el pasado ni generar sobrecupo).
2. **Registrar un cliente y mascota nueva:**
   - Si el cliente es nuevo, regístralo desde **Clientes y Mascotas** capturando siempre **alergias, temperamento, número de navaja, tipo de shampoo y estilo de corte**. Así cualquier estilista sabrá cómo atenderlo aunque cambie el personal.
   - Al guardar, se genera automáticamente su código único de lealtad **`PET-...`** (puedes imprimir o escanear su tarjeta para sumar sellos en cada visita).
3. **Actualizar el estado de estancia en 5 etapas:**
   - Conforme avanza la mascota, cambia su etapa en la agenda: `Por llegar` → `Recibida` → `En servicio` → `Lista para recoger` → `Entregada`.
4. **Registrar avisos importantes en Notas del Día:**
   - Haz clic en el botón flotante **`Notas`** (esquina inferior derecha) para dejar una **Nota Pública** dirigida a `Estilista` o `Dueño` (por ejemplo: *"La dueña de Max pidió no usar perfume y pasa por él a las 4:30 pm"*).

### 3.2 Estilista: Ficha Técnica y Control de Insumos

1. **Antes de iniciar el baño o corte:**
   - Revisa la cita en **Agenda** y abre la ficha de la mascota para verificar **alergias médicas**, **temperamento**, **navaja**, **shampoo** y **notas previas**.
2. **Descontar insumos consumidos:**
   - En **Inventario y Escáner**, escanea el código de barras del shampoo o insumo en modo **Descontar insumo** para mantener el inventario exacto y recibir alertas antes de quedarte sin producto.
3. **Dejar observaciones para la siguiente visita:**
   - Actualiza la ficha de la mascota o crea una **Nota Pública** en el botón flotante **`Notas`** (por ejemplo: *"Traía nudos fuertes detrás de las orejas; recomendar visita cada 3 semanas"*).

### 3.3 Cajero: Cobros, Autorizaciones Remotas y Corte de Caja

1. **Cobrar una cita:**
   - En **Agenda**, haz clic en **Asistió y Cobrar** sobre la cita correspondiente, selecciona el método de pago (`Efectivo`, `Tarjeta` o `Transferencia`) y confirma. El ingreso entra automáticamente a **Caja** y suma 1 sello de lealtad a la mascota.
2. **Vender productos de mostrador (correas, premios, shampoos):**
   - En **Inventario y Escáner**, usa el modo **Vender producto**: descuenta stock y registra el cobro en **Caja** en un solo paso.
3. **Cuando una acción requiere Autorización de Supervisor:**
   - Si necesitas cancelar una cita ya cobrada o registrar un ajuste/descuento restringido, el sistema abrirá la ventana de **Autorización de Supervisor**.
   - Tienes dos opciones:
     - **Si el Dueño/Admin está en la sucursal:** ingresa directamente su PIN de supervisor.
     - **Si el Dueño/Admin está fuera:** haz clic en **Solicitar aprobación online**. Al supervisor le aparecerá la solicitud en vivo en su celular o computadora y al aprobarla te dará un **código OTP de 6 dígitos** (de un solo uso) para completar la operación.
4. **Hacer el Corte de Caja al terminar el turno (Cerrar Turno / Check-Out):**
   - Ver la guía dedicada en la **Sección 5**.

---

## 4. Herramientas Clave del Dueño para Crecer y Controlar su Estética

### 4.1 Retención Proactiva: Predicción de Próximas Citas en Dashboard

En la pantalla principal (**Dashboard**), encontrarás el bloque **Clientes que Deberían Agendar Próximamente**:

- **Cómo funciona:** el sistema analiza el historial real de citas completadas de cada mascota (por ejemplo, si *Luna* viene cada 21 días o *Toby* cada 42 días) y calcula automáticamente cuándo le toca regresar.
- **Semáforo de prioridad:**
  - **Vencida (Rojo):** ya pasó su fecha esperada; prioridad máxima para recuperar al cliente.
  - **Esta semana (Ámbar):** le toca en los próximos 7 días; momento ideal para mandarle recordatorio y llenar huecos de la agenda.
  - **Próxima (Azul):** le toca en 8 a 14 días.
- **Acciones en 1 clic:**
  - **WhatsApp:** abre WhatsApp con un mensaje cordial ya redactado con el nombre del dueño y de la mascota.
  - **Copiar:** copia el mensaje al portapapeles para pegarlo donde prefieras.
  - **Agendar:** te lleva directo a crear su cita.

### 4.2 Cuaderno Flotante de Notas del Día (Uso y Supervisión)

El botón flotante **`Notas`** está siempre disponible en la esquina inferior derecha de cualquier pantalla y **puedes arrastrarlo** a cualquier borde de tu pantalla si te estorba.

- **Notas Personales:** recordatorios propios que el resto del personal **no puede ver**. Solo su autor puede editarlas o borrarlas. **El Dueño sí puede ver todas las notas personales del equipo en modo solo lectura** (`Supervisión Dueño · Solo lectura`) para mantener visibilidad total de su negocio.
- **Notas Públicas (Permanentes):** bitácora oficial compartida. Al crear una nota pública eliges exactamente qué perfiles pueden verla (`Dueño`, `Administrador`, `Recepcionista`, `Cajero`, `Estilista`). Una vez guardada, **no se puede editar ni borrar**, garantizando trazabilidad absoluta.
- **Calendario superior derecho:** sirve para consultar lo anotado en días pasados o dejar una nota programada en otra fecha.
- **Buscador y botón `Filtros` (en todos los perfiles):** permite buscar cualquier palabra (sin importar acentos) y filtrar por rango de fechas (`Esta fecha`, `Últimos 7 días`, `Últimos 30 días`, `Todas`), por **Perfil del autor** o marcar **`Solo mis notas`**.

### 4.3 Aprobaciones Remotas y Bitácora de Auditoría

- **Bandeja de Autorizaciones Remotas:** en la barra superior verás un contador cuando tu equipo solicite aprobar una cancelación o ajuste. Puedes aprobar o rechazar desde cualquier dispositivo.
- **Modo Impersonate (Probar como otro perfil):** desde la barra superior puedes simular temporalmente (30 min) la vista de `Cajero`, `Recepcionista` o `Estilista` para capacitarlos o verificar exactamente qué ven.
- **Bitácora de Auditoría:** en **Configuración y Personal** queda registro inmutable de inicios de sesión, cobros, cortes de caja (con diferencias exactas), notas públicas y autorizaciones.

---

## 5. Capacitación del Corte de Caja Ciego con Reconteo (Modo Predeterminado)

**Por qué existe este modo:** evita que el cajero "cuadre a ciegas copiando el número de la pantalla", previene errores de cambio y resguarda posibles sobrantes para auditoría del dueño, pero sigue siendo justo al avisar si falta dinero para que el cajero lo revise o reponga en el momento.

### Flujo paso a paso para el Cajero al cerrar su turno:

1. Haz clic en **Cerrar Turno / Corte de Caja**.
2. Cuenta físicamente todo el **efectivo** en tu gaveta (sin ver cuánto espera el sistema) y escribe el monto contado.
3. Haz clic en **Confirmar Corte**:
   - **Caso A — Tu conteo cuadra exacto:** el turno se cierra de inmediato y queda registrado sin diferencia.
   - **Caso B — Hay diferencia en el 1er intento:** el sistema **no muestra la cantidad esperada**, pero te avisa: *"Detectamos una diferencia en tu conteo. Por favor vuelve a contar tu efectivo e ingrésalo de nuevo"*. Esto te da una segunda oportunidad para detectar un billete pegado o un error de suma.
   - **Caso C — Confirmación en el 2º intento:** el turno se cierra definitivamente:
     - Si **falta dinero (faltante):** el sistema te informa en pantalla el monto exacto faltante para que puedas aclararlo o reponerlo de inmediato con tu encargado.
     - Si **sobra dinero (sobrante):** el sistema cierra el turno normalmente y registra el sobrante de manera confidencial en la **Bitácora de Auditoría** del Dueño para revisión administrativa.

> **Nota para el Dueño:** Si prefieres un corte **Abierto** (cuando tú mismo atiendes la caja) o **100% Ciego** (sin avisar faltantes al cajero), puedes cambiarlo en cualquier momento desde **Configuración y Personal → Configuración de Corte de Caja**.

---

## 6. Preguntas Frecuentes (FAQ) de Clientes

**¿Por qué mi cajero o recepcionista no ve cuánto vendimos en todo el mes?**
Por diseño de seguridad y privacidad financiera: `furgo.mx` les muestra únicamente los ingresos del **día actual** para que operen sus citas y cortes de caja sin conocer la facturación acumulada ni las utilidades del dueño. Solo `Dueño` y `Administrador` ven los totales históricos (configurable en la Matriz de Permisos).

**¿Por qué no se puede editar ni borrar una Nota Pública?**
Porque las Notas Públicas funcionan como una bitácora operativa permanente (incidencias con mascotas, acuerdos con clientes, entregas de turno). Si necesitas corregir o ampliar una nota pública, simplemente crea una nueva nota aclaratoria; así siempre conservas el historial intacto.

**¿Para qué sirve el calendario en la esquina superior derecha de Notas?**
Te permite viajar a cualquier fecha pasada para consultar notas de ese día o registrar una nota asociada a una fecha específica. Si quieres buscar notas sin recordar la fecha exacta, abre el botón **`Filtros`** y selecciona **`Últimos 30 días`** o **`Todas`**.

**¿Puedo personalizar el orden de las tarjetas en mi pantalla?**
Sí. Cada bloque del CRM se puede arrastrar para reordenarlo, minimizarlo o expandirlo a pantalla completa; tu acomodo se guarda automáticamente en tu navegador.

**¿Qué pasa si alcanzo el límite de clientes, usuarios o sucursales de mi plan?**
El sistema te avisará con una ventana clara mostrando tu consumo actual y los planes disponibles (o complementos opcionales como sucursales adicionales) para crecer sin perder ningún dato.
