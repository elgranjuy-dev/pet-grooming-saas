-- =============================================================================
-- furgo.mx — Migración 003: Tabla de Notas Operativas (Personales y Públicas)
-- Idempotente · Compatible con Supabase SQL Editor · Incluye RLS Multi-Tenant
-- =============================================================================
BEGIN;

CREATE TABLE IF NOT EXISTS notas_operativas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organizacion_id UUID NOT NULL REFERENCES organizaciones(id) ON DELETE CASCADE,
    sucursal_id UUID NOT NULL REFERENCES sucursales(id) ON DELETE CASCADE,
    fecha_nota DATE NOT NULL DEFAULT CURRENT_DATE,
    autor_usuario_id TEXT NOT NULL,
    autor_nombre TEXT NOT NULL,
    autor_rol TEXT NOT NULL,
    visibilidad TEXT NOT NULL CHECK (visibilidad IN ('personal', 'publica')),
    perfiles_visibles JSONB NOT NULL DEFAULT '[]'::jsonb,
    titulo TEXT NOT NULL DEFAULT '',
    contenido TEXT NOT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_notas_operativas_org_suc_fecha
    ON notas_operativas (organizacion_id, sucursal_id, fecha_nota DESC);

CREATE INDEX IF NOT EXISTS idx_notas_operativas_autor_vis
    ON notas_operativas (organizacion_id, autor_usuario_id, visibilidad);

-- Defensa en profundidad (ISO 27001 / Multi-Tenant RLS)
ALTER TABLE notas_operativas ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename = 'notas_operativas'
          AND policyname = 'service_role_all_notas_operativas'
    ) THEN
        CREATE POLICY service_role_all_notas_operativas
            ON notas_operativas
            FOR ALL
            USING (auth.role() = 'service_role')
            WITH CHECK (auth.role() = 'service_role');
    END IF;
END $$;

COMMIT;
