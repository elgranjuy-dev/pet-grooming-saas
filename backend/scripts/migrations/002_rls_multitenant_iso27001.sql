-- =============================================================================
-- furgo.mx — Migración 002 (Seguridad ISO 27001 / OWASP A01 / LFPDPPP)
-- Habilitación de Row Level Security (RLS) Multi-Tenant y columna de consentimiento
-- Ejecutar en: Supabase SQL Editor (idempotente — seguro de re-ejecutar)
--
-- NOTA ARQUITECTÓNICA:
-- - El backend FastAPI opera con la clave `service_role` (que omite RLS por diseño
--   en Supabase y aplica aislamiento multi-tenant estricto en `backend/core/rbac.py`).
-- - Activar RLS bloquea cualquier acceso accidental con la clave pública `anon`
--   o consultas cruzadas entre organizaciones si alguna vez se consulta directo
--   con un JWT que incluya el claim `organizacion_id`.
-- =============================================================================

-- 1. Columna de marca de tiempo de consentimiento legal (LFPDPPP / NOM-151)
ALTER TABLE IF EXISTS organizaciones
    ADD COLUMN IF NOT EXISTS acepto_terminos_en TIMESTAMPTZ;

ALTER TABLE IF EXISTS organizaciones
    ADD COLUMN IF NOT EXISTS version_terminos TEXT DEFAULT '1.0';

-- 2. Función auxiliar para resolver el organizacion_id del JWT (fail-closed)
CREATE OR REPLACE FUNCTION public.furgo_jwt_org_id()
RETURNS UUID
LANGUAGE sql
STABLE
AS $$
    SELECT NULLIF(
        COALESCE(
            current_setting('request.jwt.claims', true)::jsonb ->> 'organizacion_id',
            current_setting('request.jwt.claims', true)::jsonb ->> 'org_id'
        ),
        ''
    )::uuid;
$$;

-- 3. Habilitar RLS y crear políticas de aislamiento por organizacion_id
DO $$
DECLARE
    tbl TEXT;
    tablas_tenant TEXT[] := ARRAY[
        'sucursales',
        'usuarios_crm',
        'clientes',
        'mascotas',
        'citas',
        'servicios',
        'productos',
        'caja_movimientos',
        'bitacora_auditoria',
        'agenda_config',
        'agenda_plantilla_semanal',
        'asistencias',
        'suscripciones',
        'addons_organizacion'
    ];
BEGIN
    -- Tabla organizaciones (aislada por id = organizacion_id del JWT)
    IF to_regclass('public.organizaciones') IS NOT NULL THEN
        EXECUTE 'ALTER TABLE public.organizaciones ENABLE ROW LEVEL SECURITY';
        EXECUTE 'DROP POLICY IF EXISTS furgo_org_isolation ON public.organizaciones';
        EXECUTE 'CREATE POLICY furgo_org_isolation ON public.organizaciones
                 FOR ALL
                 USING (id = public.furgo_jwt_org_id())
                 WITH CHECK (id = public.furgo_jwt_org_id())';
    END IF;

    -- Tablas hijas multi-tenant (aisladas por organizacion_id)
    FOREACH tbl IN ARRAY tablas_tenant LOOP
        IF to_regclass('public.' || tbl) IS NOT NULL THEN
            EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', tbl);
            EXECUTE format('DROP POLICY IF EXISTS furgo_tenant_isolation ON public.%I', tbl);
            EXECUTE format(
                'CREATE POLICY furgo_tenant_isolation ON public.%I
                 FOR ALL
                 USING (organizacion_id = public.furgo_jwt_org_id())
                 WITH CHECK (organizacion_id = public.furgo_jwt_org_id())',
                tbl
            );
        END IF;
    END LOOP;

    -- Catálogos públicos de solo lectura (planes_catalogo y addons_catalogo)
    IF to_regclass('public.planes_catalogo') IS NOT NULL THEN
        EXECUTE 'ALTER TABLE public.planes_catalogo ENABLE ROW LEVEL SECURITY';
        EXECUTE 'DROP POLICY IF EXISTS furgo_planes_public_read ON public.planes_catalogo';
        EXECUTE 'CREATE POLICY furgo_planes_public_read ON public.planes_catalogo
                 FOR SELECT
                 USING (activo = TRUE)';
    END IF;

    IF to_regclass('public.addons_catalogo') IS NOT NULL THEN
        EXECUTE 'ALTER TABLE public.addons_catalogo ENABLE ROW LEVEL SECURITY';
        EXECUTE 'DROP POLICY IF EXISTS furgo_addons_public_read ON public.addons_catalogo';
        EXECUTE 'CREATE POLICY furgo_addons_public_read ON public.addons_catalogo
                 FOR SELECT
                 USING (activo = TRUE)';
    END IF;
END $$;
