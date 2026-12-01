-- =============================================================================
-- furgo.mx — Seed Rápido de 2 Estéticas Freemium de Prueba (Idempotente)
-- Contraseña corporativa: furgo2026 | PIN Dueño: 1234
-- Ejecutable directamente en Supabase SQL Editor.
-- =============================================================================
BEGIN;

-- 0. Garantizar que cualquier constraint previo en organizaciones.plan acepte 'Freemium'
DO $$
DECLARE
  v_constraint TEXT;
BEGIN
  FOR v_constraint IN
    SELECT conname
    FROM pg_constraint
    WHERE conrelid = 'organizaciones'::regclass
      AND contype = 'c'
      AND pg_get_constraintdef(oid) ILIKE '%plan%'
  LOOP
    EXECUTE format('ALTER TABLE organizaciones DROP CONSTRAINT IF EXISTS %I', v_constraint);
  END LOOP;
EXCEPTION WHEN undefined_table THEN
  NULL;
END $$;

-- 1. Patitas Express CDMX (Freemium · Activa)
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'patitas.express@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('Patitas Express CDMX', 'Freemium', 'Activa', 1, 2, 100, 'patitas.express@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Narvarte', 'Av. Universidad 412, Narvarte Poniente, CDMX', '5510203040', TRUE) RETURNING id INTO v_suc_0;

    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos)
    VALUES (v_org_id, v_suc_0, 'global', 60);

    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES
      (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);

    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES
      (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE),
      (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE),
      (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES
      (v_org_id, v_suc_0, 'Sofía Méndez', 'Dueño', '1234', TRUE),
      (v_org_id, v_suc_0, 'Diego Paredes', 'Estilista', '2222', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas)
    VALUES (v_org_id, 'Mariana Vargas', '5511223344', 'mariana.vargas@ejemplo.mx', 'Prefiere citas por la mañana') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras)
    VALUES (v_org_id, v_cli_id, 'Max', 'Schnauzer', 8.5, '4 años', 'Ninguna', 'Dócil', '7F', 'Hipoalergénico', 'Schnauzer clásico', 'PET-DB870FD8451E');
  END IF;
END $$;

-- 2. Huellitas del Barrio (Freemium · Activa)
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'huellitas.barrio@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('Huellitas del Barrio', 'Freemium', 'Activa', 1, 2, 100, 'huellitas.barrio@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Coyoacán', 'Miguel Ángel de Quevedo 680, Coyoacán, CDMX', '5544556677', TRUE) RETURNING id INTO v_suc_0;

    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos)
    VALUES (v_org_id, v_suc_0, 'global', 60);

    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES
      (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1),
      (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);

    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES
      (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE),
      (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE),
      (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES
      (v_org_id, v_suc_0, 'Andrea Lozano', 'Dueño', '1234', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas)
    VALUES (v_org_id, 'Jorge Ramírez', '5541001101', 'jorge.ramirez@ejemplo.mx', 'Cliente demo Freemium') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras)
    VALUES (v_org_id, v_cli_id, 'Rocky', 'Mestiza', 14.0, '6 años', 'Ninguna', 'Amigable', 'N/A', 'Antipulgas', 'Baño y cepillado', 'PET-57CEF6E8A3D3');
  END IF;
END $$;

COMMIT;
