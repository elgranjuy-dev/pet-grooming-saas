-- =============================================================================
-- furgo.mx — Migración 004: Configuración de Tipo de Corte de Caja por Sucursal
-- Soporta: 'abierto', 'ciego_reconteo' (recomendado) y 'ciego_total'
-- Idempotente · Compatible con Supabase SQL Editor
-- =============================================================================
BEGIN;

ALTER TABLE IF EXISTS agenda_config
    ADD COLUMN IF NOT EXISTS modo_corte_caja TEXT NOT NULL DEFAULT 'ciego_reconteo';

ALTER TABLE IF EXISTS agenda_config
    ADD COLUMN IF NOT EXISTS tolerancia_corte NUMERIC(10, 2) NOT NULL DEFAULT 5.00;

COMMIT;
