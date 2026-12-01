-- =============================================================================
-- furgo.mx — Migración 001 (Tarea 3.1)
-- Catálogo dinámico de Planes, Add-ons, Suscripciones y Add-ons por Organización
-- Ejecutar en: Supabase SQL Editor (idempotente — seguro de re-ejecutar)
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- -----------------------------------------------------------------------------
-- 1. CATÁLOGO DE PLANES (Fuente única de verdad editable tras estudio de costos)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS planes_catalogo (
    codigo TEXT PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE,
    descripcion TEXT NOT NULL DEFAULT '',
    moneda TEXT NOT NULL DEFAULT 'MXN',
    precio_mensual NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (precio_mensual >= 0),
    precio_anual NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (precio_anual >= 0),
    descuento_anual_pct INTEGER NOT NULL DEFAULT 0 CHECK (descuento_anual_pct >= 0 AND descuento_anual_pct <= 80),
    precio_sucursal_extra NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (precio_sucursal_extra >= 0),
    incluye_iva BOOLEAN NOT NULL DEFAULT FALSE,
    es_precio_provisional BOOLEAN NOT NULL DEFAULT TRUE,
    max_sucursales INTEGER NOT NULL DEFAULT 1 CHECK (max_sucursales >= 1),
    max_usuarios INTEGER NOT NULL DEFAULT 2 CHECK (max_usuarios >= 1),
    max_clientes INTEGER NOT NULL DEFAULT 100 CHECK (max_clientes >= 1),
    tiene_anuncios BOOLEAN NOT NULL DEFAULT FALSE,
    destacado BOOLEAN NOT NULL DEFAULT FALSE,
    caracteristicas JSONB NOT NULL DEFAULT '[]'::jsonb,
    orden INTEGER NOT NULL DEFAULT 0,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 2. CATÁLOGO DE ADD-ONS (WhatsApp/SMS, Timbrado CFDI 4.0, Sucursal Extra)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS addons_catalogo (
    codigo TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    categoria TEXT NOT NULL CHECK (categoria IN ('mensajeria', 'facturacion', 'capacidad', 'otro')),
    descripcion TEXT NOT NULL DEFAULT '',
    moneda TEXT NOT NULL DEFAULT 'MXN',
    precio_mensual NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (precio_mensual >= 0),
    unidad_medida TEXT NOT NULL DEFAULT 'paquete/mes',
    cantidad_incluida INTEGER NOT NULL DEFAULT 0 CHECK (cantidad_incluida >= 0),
    incluye_iva BOOLEAN NOT NULL DEFAULT FALSE,
    es_precio_provisional BOOLEAN NOT NULL DEFAULT TRUE,
    compatible_con_planes JSONB NOT NULL DEFAULT '["Básico","Pro","Enterprise"]'::jsonb,
    orden INTEGER NOT NULL DEFAULT 0,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 3. SUSCRIPCIONES POR ORGANIZACIÓN (Historial y ciclo vigente para pasarela)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suscripciones (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organizacion_id UUID NOT NULL REFERENCES organizaciones(id) ON DELETE CASCADE,
    plan_codigo TEXT NOT NULL REFERENCES planes_catalogo(codigo),
    plan_nombre TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'activa' CHECK (estado IN ('activa', 'prueba', 'pago_pendiente', 'suspendida', 'cancelada')),
    ciclo_facturacion TEXT NOT NULL DEFAULT 'mensual' CHECK (ciclo_facturacion IN ('mensual', 'anual')),
    precio_pactado NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (precio_pactado >= 0),
    moneda TEXT NOT NULL DEFAULT 'MXN',
    sucursales_extra INTEGER NOT NULL DEFAULT 0 CHECK (sucursales_extra >= 0),
    fecha_inicio TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    fecha_renovacion TIMESTAMPTZ,
    fecha_cancelacion TIMESTAMPTZ,
    pasarela TEXT NOT NULL DEFAULT 'manual' CHECK (pasarela IN ('manual', 'stripe', 'mercadopago')),
    pasarela_suscripcion_id TEXT,
    pasarela_cliente_id TEXT,
    notas TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_suscripciones_org_estado
    ON suscripciones (organizacion_id, estado);

CREATE INDEX IF NOT EXISTS idx_suscripciones_pasarela_ext
    ON suscripciones (pasarela, pasarela_suscripcion_id)
    WHERE pasarela_suscripcion_id IS NOT NULL;

-- -----------------------------------------------------------------------------
-- 4. ADD-ONS CONTRATADOS POR ORGANIZACIÓN (Consumo mensual y renovación)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS addons_organizacion (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organizacion_id UUID NOT NULL REFERENCES organizaciones(id) ON DELETE CASCADE,
    addon_codigo TEXT NOT NULL REFERENCES addons_catalogo(codigo),
    addon_nombre TEXT NOT NULL,
    categoria TEXT NOT NULL DEFAULT 'otro',
    estado TEXT NOT NULL DEFAULT 'activo' CHECK (estado IN ('activo', 'pausado', 'agotado', 'cancelado')),
    cantidad_contratada INTEGER NOT NULL DEFAULT 1 CHECK (cantidad_contratada >= 1),
    cuota_incluida INTEGER NOT NULL DEFAULT 0 CHECK (cuota_incluida >= 0),
    consumo_periodo INTEGER NOT NULL DEFAULT 0 CHECK (consumo_periodo >= 0),
    precio_pactado NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (precio_pactado >= 0),
    moneda TEXT NOT NULL DEFAULT 'MXN',
    fecha_inicio TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    fecha_renovacion TIMESTAMPTZ,
    pasarela TEXT NOT NULL DEFAULT 'manual' CHECK (pasarela IN ('manual', 'stripe', 'mercadopago')),
    pasarela_item_id TEXT,
    notas TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_addons_org_estado
    ON addons_organizacion (organizacion_id, estado);

CREATE INDEX IF NOT EXISTS idx_addons_org_codigo
    ON addons_organizacion (organizacion_id, addon_codigo);

-- -----------------------------------------------------------------------------
-- 5. SEMILLA REFERENCIAL IDEMPOTENTE (es_precio_provisional = TRUE)
--    Estos valores se editan en 1 solo lugar tras el estudio de costos/mercado.
-- -----------------------------------------------------------------------------
INSERT INTO planes_catalogo (
    codigo, nombre, descripcion, moneda, precio_mensual, precio_anual,
    descuento_anual_pct, precio_sucursal_extra, incluye_iva, es_precio_provisional,
    max_sucursales, max_usuarios, max_clientes, tiene_anuncios, destacado,
    caracteristicas, orden, activo
) VALUES
(
    'freemium',
    'Freemium',
    'Ideal para iniciar tu estética canina sin costo fijo (incluye espacios publicitarios).',
    'MXN', 0, 0, 0, 0, FALSE, TRUE,
    1, 2, 100, TRUE, FALSE,
    '["1 sucursal operativa","Hasta 2 usuarios con PIN","Hasta 100 clientes y expedientes caninos","Agenda, caja e inventario base","Incluye anuncios de Google AdSense"]'::jsonb,
    1, TRUE
),
(
    'basico',
    'Básico',
    'Operación diaria sin anuncios para estéticas independientes en crecimiento.',
    'MXN', 499, 4990, 16, 299, FALSE, TRUE,
    1, 5, 500, FALSE, FALSE,
    '["Sin anuncios publicitarios","1 sucursal operativa","Hasta 5 colaboradores con roles RBAC","Hasta 500 clientes y expedientes técnicos","Compatible con add-ons WhatsApp y CFDI 4.0"]'::jsonb,
    2, TRUE
),
(
    'pro',
    'Pro',
    'Gestión multi-sucursal, equipo ampliado y hasta 5,000 clientes.',
    'MXN', 999, 9990, 16, 299, FALSE, TRUE,
    5, 25, 5000, FALSE, TRUE,
    '["Sin anuncios publicitarios","Hasta 5 sucursales aisladas","Hasta 25 colaboradores con permisos y autorizaciones remotas","Hasta 5,000 clientes y control de comisiones","Compatible con todos los add-ons"]'::jsonb,
    3, TRUE
),
(
    'enterprise',
    'Enterprise',
    'Cadenas y franquicias con operación de alto volumen y soporte prioritario.',
    'MXN', 2499, 24990, 16, 249, FALSE, TRUE,
    20, 100, 50000, FALSE, FALSE,
    '["Sin anuncios publicitarios","Hasta 20 sucursales","Hasta 100 colaboradores","Hasta 50,000 clientes","Soporte prioritario y onboarding asistido"]'::jsonb,
    4, TRUE
)
ON CONFLICT (codigo) DO NOTHING;

INSERT INTO addons_catalogo (
    codigo, nombre, categoria, descripcion, moneda, precio_mensual,
    unidad_medida, cantidad_incluida, incluye_iva, es_precio_provisional,
    compatible_con_planes, orden, activo
) VALUES
(
    'whatsapp_pack_200',
    'WhatsApp Business 200',
    'mensajeria',
    'Paquete mensual de recordatorios automáticos de cita y avisos de mascota lista por WhatsApp.',
    'MXN', 149, 'mensajes/mes', 200, FALSE, TRUE,
    '["Freemium","Básico","Pro","Enterprise"]'::jsonb, 1, TRUE
),
(
    'whatsapp_pack_500',
    'WhatsApp Business 500',
    'mensajeria',
    'Paquete de mayor volumen para recordatorios, confirmaciones y campañas de reactivación.',
    'MXN', 299, 'mensajes/mes', 500, FALSE, TRUE,
    '["Básico","Pro","Enterprise"]'::jsonb, 2, TRUE
),
(
    'cfdi_pack_50',
    'Timbrado CFDI 4.0 (50 timbres)',
    'facturacion',
    'Emisión de facturas CFDI 4.0 ante el SAT sin amarre a terminal bancaria (efectivo, SPEI o tarjeta).',
    'MXN', 149, 'timbres/mes', 50, FALSE, TRUE,
    '["Básico","Pro","Enterprise"]'::jsonb, 3, TRUE
),
(
    'cfdi_pack_200',
    'Timbrado CFDI 4.0 (200 timbres)',
    'facturacion',
    'Paquete ampliado de timbrado electrónico CFDI 4.0 para estéticas con alta facturación.',
    'MXN', 399, 'timbres/mes', 200, FALSE, TRUE,
    '["Básico","Pro","Enterprise"]'::jsonb, 4, TRUE
),
(
    'sucursal_extra',
    'Sucursal Adicional',
    'capacidad',
    'Expande tu operación agregando una sucursal adicional independiente sin cambiar de plan.',
    'MXN', 299, 'sucursal/mes', 1, FALSE, TRUE,
    '["Básico","Pro","Enterprise"]'::jsonb, 5, TRUE
)
ON CONFLICT (codigo) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 6. BACKFILL IDEMPOTENTE DE SUSCRIPCIONES PARA ORGANIZACIONES EXISTENTES
-- -----------------------------------------------------------------------------
INSERT INTO suscripciones (
    organizacion_id, plan_codigo, plan_nombre, estado, ciclo_facturacion,
    precio_pactado, moneda, fecha_inicio, pasarela, notas
)
SELECT
    o.id,
    CASE
        WHEN LOWER(COALESCE(o.plan_nombre, '')) LIKE '%free%' THEN 'freemium'
        WHEN LOWER(COALESCE(o.plan_nombre, '')) LIKE '%bas%' OR LOWER(COALESCE(o.plan_nombre, '')) LIKE '%bás%' THEN 'basico'
        WHEN LOWER(COALESCE(o.plan_nombre, '')) LIKE '%ent%' THEN 'enterprise'
        ELSE 'pro'
    END AS plan_codigo,
    COALESCE(pc.nombre, 'Pro') AS plan_nombre,
    CASE
        WHEN LOWER(COALESCE(o.estado_suscripcion, 'activa')) = 'suspendida' THEN 'suspendida'
        ELSE 'activa'
    END AS estado,
    'mensual' AS ciclo_facturacion,
    COALESCE(pc.precio_mensual, 0) AS precio_pactado,
    'MXN' AS moneda,
    COALESCE(o.created_at, NOW()) AS fecha_inicio,
    'manual' AS pasarela,
    'Sincronización inicial desde organizaciones (Migración 001)'
FROM organizaciones o
LEFT JOIN planes_catalogo pc ON pc.codigo = CASE
    WHEN LOWER(COALESCE(o.plan_nombre, '')) LIKE '%free%' THEN 'freemium'
    WHEN LOWER(COALESCE(o.plan_nombre, '')) LIKE '%bas%' OR LOWER(COALESCE(o.plan_nombre, '')) LIKE '%bás%' THEN 'basico'
    WHEN LOWER(COALESCE(o.plan_nombre, '')) LIKE '%ent%' THEN 'enterprise'
    ELSE 'pro'
END
WHERE NOT EXISTS (
    SELECT 1 FROM suscripciones s WHERE s.organizacion_id = o.id
);
