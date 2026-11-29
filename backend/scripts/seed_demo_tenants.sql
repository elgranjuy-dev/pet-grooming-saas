-- =============================================================================
-- furgo.mx — Seed de 10 Empresas Ficticias Multi-Plan (Idempotente)
-- Contraseña corporativa para todas las cuentas demo: furgo2026
-- SHA-256: c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6
-- Ejecutable directamente en Supabase SQL Editor (no duplica si ya existen).
-- =============================================================================
BEGIN;

-- 1. Patitas Express CDMX (Freemium · Activa)
--    Escenario: Freemium al tope de colaboradores (2/2) y sucursales (1/1)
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
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_0, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Spa Deslanado Profundo', 90, 620.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Sofía Méndez', 'Dueño', '1234', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Diego Paredes', 'Estilista', '2222', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Mariana Vargas', '5511223344', 'mariana.vargas@ejemplo.mx', 'Prefiere citas por la mañana') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('869dd9dd-d99a-5d48-bceb-3faaf7c4427b'::uuid, v_org_id, v_cli_id, 'Max', 'Schnauzer', 8.5, '4 años', 'Ninguna', 'Dócil', '7F', 'Hipoalergénico', 'Schnauzer clásico', 'PET-DB870FD8451E');
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('0fa90a91-4fe1-5d2f-b180-25a357b1f9ad'::uuid, v_org_id, v_cli_id, 'Lola', 'French Poodle', 5.2, '2 años', 'Perfumes fuertes', 'Juguetón', '5F', 'Avena', 'Osito', 'PET-CB0C07C2FDB3');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Roberto Salinas', '5522334455', 'roberto.salinas@ejemplo.mx', 'Cliente frecuente quincenal') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('7aa618bd-f958-5f49-93fb-437161523677'::uuid, v_org_id, v_cli_id, 'Thor', 'Bulldog Francés', 11.4, '3 años', 'Piel sensible', 'Tranquilo', 'N/A', 'Clorhexidina', 'Solo baño y pliegues', 'PET-B83F25425171');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Claudia Ortiz', '5533445566', 'claudia.ortiz@ejemplo.mx', 'Paga con transferencia') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('9c2ad93d-14b7-5923-ad93-76405978bbe5'::uuid, v_org_id, v_cli_id, 'Nala', 'Shih Tzu', 6.1, '5 años', 'Ninguna', 'Dócil', '4F', 'Sedoso', 'Cachorro', 'PET-4C0F2F7B2315');
  END IF;
END $$;

-- 2. Huellitas del Barrio (Freemium · Activa)
--    Escenario: Freemium al 100% de clientes (5/5) — dispara Modal Upgrade al crear 6to cliente
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'huellitas.barrio@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('Huellitas del Barrio', 'Freemium', 'Activa', 1, 2, 5, 'huellitas.barrio@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Coyoacán', 'Miguel Ángel de Quevedo 680, Coyoacán, CDMX', '5544556677', TRUE) RETURNING id INTO v_suc_0;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_0, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Spa Deslanado Profundo', 90, 620.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Andrea Lozano', 'Dueño', '1234', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Jorge Ramírez', '5541001101', 'jorge.ramirez@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('eb993dbb-79b0-5152-9a42-18a16e5d49a7'::uuid, v_org_id, v_cli_id, 'Rocky', 'Mestiza', 14.0, '6 años', 'Ninguna', 'Amigable', 'N/A', 'Antipulgas', 'Baño y cepillado', 'PET-57CEF6E8A3D3');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Valeria Campos', '5541001102', 'valeria.campos@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('801657ad-9fd7-58b7-ac12-42c135ad556a'::uuid, v_org_id, v_cli_id, 'Kira', 'Pomerania', 3.4, '2 años', 'Ninguna', 'Nervioso', 'Tijera', 'Volumen', 'Boo a tijera', 'PET-9C4AC0F77DC0');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Héctor Morales', '5541001103', 'hector.morales@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('44ae00f6-7bfe-552a-9c1d-6692d8e8d945'::uuid, v_org_id, v_cli_id, 'Bruno', 'Pug', 9.2, '4 años', 'Pliegues sensibles', 'Dócil', 'N/A', 'Avena', 'Deslanado suave', 'PET-252202F1B4C3');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Patricia Núñez', '5541001104', 'patricia.nunez@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('f6dc6e17-ed8f-5320-a1f6-dc6956a3b8e1'::uuid, v_org_id, v_cli_id, 'Milo', 'Chihuahua', 2.8, '3 años', 'Ninguna', 'Tímido', 'N/A', 'Suave', 'Baño exprés', 'PET-4872C21B7CBD');
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('5b2ec777-fe70-521b-a300-14d2a4a3db73'::uuid, v_org_id, v_cli_id, 'Coco', 'Chihuahua', 3.1, '5 años', 'Ninguna', 'Dócil', 'N/A', 'Suave', 'Baño exprés', 'PET-A2386BF6D852');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Eduardo Vega', '5541001105', 'eduardo.vega@ejemplo.mx', 'Último cliente dentro de la cuota demo') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('3dcb9c9e-2f7d-538e-a414-d5132a4cce00'::uuid, v_org_id, v_cli_id, 'Toby', 'Beagle', 12.5, '4 años', 'Ninguna', 'Enérgico', 'N/A', 'Neutro', 'Baño + uñas', 'PET-4AD170AD7DF0');
  END IF;
END $$;

-- 3. Guau & Espuma Boutique (Freemium · Suspendida)
--    Escenario: Cuenta Suspendida (Kill-Switch activo en login)
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'guau.espuma@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('Guau & Espuma Boutique', 'Freemium', 'Suspendida', 1, 2, 100, 'guau.espuma@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Cholula', 'Av. Morelos 215, San Pedro Cholula, Puebla', '2223004050', TRUE) RETURNING id INTO v_suc_0;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_0, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Spa Deslanado Profundo', 90, 620.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Fernando Luna', 'Dueño', '1234', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Karla Ríos', 'Estilista', '3333', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Lucía Herrera', '2221112233', 'lucia.herrera@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('c5f0a218-4f1c-5b9a-bdf6-6121154f140e'::uuid, v_org_id, v_cli_id, 'Bimba', 'Maltés', 4.0, '3 años', 'Ninguna', 'Dócil', '5F', 'Blanqueador', 'Redondo', 'PET-DD80D2E01DC7');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Óscar Beltrán', '2224445566', 'oscar.beltran@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('7ff22258-dc44-52b9-8b7a-c435f2c2849b'::uuid, v_org_id, v_cli_id, 'Zeus', 'Husky Siberiano', 24.5, '3 años', 'Ninguna', 'Vocal', 'N/A', 'Deslanador', 'Deslanado profundo', 'PET-7925A3DAF354');
  END IF;
END $$;

-- 4. Lomitos Felices GDL (Básico · Activa)
--    Escenario: Plan Básico con 4 roles (Dueño, Recepcionista, Cajero, Estilista) y sucursales 1/1
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'lomitos.gdl@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('Lomitos Felices GDL', 'Básico', 'Activa', 1, 5, 500, 'lomitos.gdl@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Providencia', 'Av. Rubén Darío 910, Providencia, Guadalajara, Jal.', '3336102030', TRUE) RETURNING id INTO v_suc_0;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_0, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Spa Deslanado Profundo', 90, 620.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Paola Castellanos', 'Dueño', '1234', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Daniela Flores', 'Cajero', 'REC::2020', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Mateo Guzmán', 'Cajero', '3030', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Iván Navarro', 'Estilista', '4040', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Gabriela Soto', '3312001001', 'gabriela.soto@ejemplo.mx', 'Solicita moño rosa') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('8f86c898-83d4-552d-b7e1-3462050f5726'::uuid, v_org_id, v_cli_id, 'Frida', 'Yorkshire Terrier', 3.2, '4 años', 'Ninguna', 'Dócil', '7F', 'Sedoso', 'Cachorro largo', 'PET-349E3B281D94');
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('da769e46-ecbd-5dd5-9129-9d37db22ae19'::uuid, v_org_id, v_cli_id, 'Simba', 'Golden Retriever', 29.0, '5 años', 'Ninguna', 'Muy dócil', 'Tijera', 'Avena', 'Perfilado de faldón', 'PET-BE3A48A89E1F');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Alejandro Meza', '3312001002', 'alejandro.meza@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('c5acda94-c491-5a60-9750-fc8b97b75405'::uuid, v_org_id, v_cli_id, 'Duke', 'Cocker Spaniel', 13.5, '6 años', 'Otitis crónica', 'Tranquilo', '7F', 'Medicado', 'Cocker higiénico', 'PET-D59098B7D88A');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Renata Aguilar', '3312001003', 'renata.aguilar@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('76309e6a-30c8-5127-a595-adc1bad8adec'::uuid, v_org_id, v_cli_id, 'Bowie', 'Border Collie', 18.2, '2 años', 'Ninguna', 'Enérgico', 'N/A', 'Deslanador', 'Baño y perfilado', 'PET-B4AB29045516');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Sergio Delgado', '3312001004', 'sergio.delgado@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('1881e10f-1971-5248-95c4-cd67ce79ced0'::uuid, v_org_id, v_cli_id, 'Chispita', 'Bichón Frisé', 5.8, '3 años', 'Ninguna', 'Dócil', 'Tijera', 'Blanqueador', 'Nube', 'PET-1C5500B35D39');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Mónica Padilla', '3312001005', 'monica.padilla@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('48db132e-f21a-54a5-bf12-e27d386739d8'::uuid, v_org_id, v_cli_id, 'Oreo', 'Dachshund (Salchicha)', 7.4, '5 años', 'Ninguna', 'Curioso', 'N/A', 'Suave', 'Baño básico', 'PET-11DF4E3BFDA8');
  END IF;
END $$;

-- 5. Canino Chic Monterrey (Básico · Activa)
--    Escenario: Plan Básico al tope de colaboradores (5/5) — dispara Modal Upgrade a Pro
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'canino.chic@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('Canino Chic Monterrey', 'Básico', 'Activa', 1, 5, 500, 'canino.chic@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal San Pedro', 'Calzada del Valle 305, San Pedro Garza García, NL', '8183102030', TRUE) RETURNING id INTO v_suc_0;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_0, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Spa Deslanado Profundo', 90, 620.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Ricardo Garza', 'Dueño', '1234', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Fernanda Treviño', 'Administrador', '1111', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Luis Cantú', 'Cajero', '2222', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Giselle Lozano', 'Estilista', '3333', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Emilio Villarreal', 'Estilista', '4444', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Alejandra Sada', '8110002001', 'alejandra.sada@ejemplo.mx', 'Requiere factura CFDI') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('31d54e49-1576-5f75-a5a1-93c30a776cf1'::uuid, v_org_id, v_cli_id, 'Gucci', 'Poodle / Caniche', 4.9, '3 años', 'Ninguna', 'Dócil', '4F', 'Premium Keratina', 'Asiático', 'PET-8ECE32E03A8B');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Mauricio Elizondo', '8110002002', 'mauricio.elizondo@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('87f9c7b0-e12d-5c82-88d6-116f21b9b75f'::uuid, v_org_id, v_cli_id, 'Apolo', 'Labrador Retriever', 31.0, '4 años', 'Ninguna', 'Muy amigable', 'N/A', 'Deslanador', 'Deslanado', 'PET-348D76E008D0');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Regina Zambrano', '8110002003', 'regina.zambrano@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('9c54de8a-708e-5ed4-a955-4a37be1cd4cb'::uuid, v_org_id, v_cli_id, 'Mía', 'West Highland Terrier (Westie)', 7.6, '5 años', 'Dermatitis atópica', 'Tranquilo', '7F', 'Hipoalergénico', 'Westie clásico', 'PET-0429CDC8D2F4');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'David Marcos', '8110002004', 'david.marcos@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('fa221829-12b8-53ac-9a7d-7de74618752d'::uuid, v_org_id, v_cli_id, 'Rocco', 'Bulldog Inglés', 22.0, '4 años', 'Sensible al calor', 'Tranquilo', 'N/A', 'Clorhexidina', 'Baño tibio y pliegues', 'PET-840A22F756CD');
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('34e7cfbf-f863-5157-91ad-039e9b8709c2'::uuid, v_org_id, v_cli_id, 'Kobe', 'Bulldog Francés', 12.1, '2 años', 'Ninguna', 'Juguetón', 'N/A', 'Avena', 'Baño básico', 'PET-69A16D2384CA');
  END IF;
END $$;

-- 6. Spa Perruno Querétaro (Básico · Activa)
--    Escenario: Plan Básico en crecimiento saludable (3/5 usuarios)
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'spa.perruno@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('Spa Perruno Querétaro', 'Básico', 'Activa', 1, 5, 500, 'spa.perruno@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Juriquilla', 'Blvd. Universitario 540, Juriquilla, Querétaro', '4422103040', TRUE) RETURNING id INTO v_suc_0;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_0, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Spa Deslanado Profundo', 90, 620.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Beatriz Morales', 'Dueño', '1234', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Camila Reyes', 'Cajero', 'REC::2121', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Andrés Peña', 'Estilista', '3131', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Arturo Domínguez', '4421003001', 'arturo.dominguez@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('d1b3401a-3339-5d96-9380-ab9257bd381f'::uuid, v_org_id, v_cli_id, 'Canela', 'Cocker Spaniel', 11.8, '3 años', 'Ninguna', 'Dócil', '5F', 'Avena', 'Corto verano', 'PET-0900284CE414');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Ximena Acosta', '4421003002', 'ximena.acosta@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('adf41022-5a64-56d8-9fab-1cf9570db9c4'::uuid, v_org_id, v_cli_id, 'Mochi', 'Shiba Inu', 9.5, '2 años', 'Ninguna', 'Independiente', 'N/A', 'Deslanador', 'Deslanado completo', 'PET-0E082D04A194');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Gustavo Ibarra', '4421003003', 'gustavo.ibarra@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('f7f985c3-4425-5883-abcd-5e3f1b439da7'::uuid, v_org_id, v_cli_id, 'Luna', 'Samoyedo', 21.0, '4 años', 'Ninguna', 'Muy dócil', 'N/A', 'Blanqueador', 'Spa deslanado', 'PET-B148D307483C');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Silvia Méndez', '4421003004', 'silvia.mendez@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('151d06ef-030d-5c63-a668-8ad3add99001'::uuid, v_org_id, v_cli_id, 'Pelusa', 'Gato Persa', 4.2, '3 años', 'Ninguna', 'Tranquilo', '10', 'Felino suave', 'Desenredado e higiénico', 'PET-C051033041C4');
  END IF;
END $$;

-- 7. El Grooming Club MX (Pro · Activa)
--    Escenario: Plan Pro multi-sucursal (3/5 sucursales, 7/25 colaboradores)
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_suc_1 UUID;
  v_suc_2 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'grooming.club@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('El Grooming Club MX', 'Pro', 'Activa', 5, 25, 5000, 'grooming.club@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Roma Norte', 'Calle Orizaba 142, Roma Norte, CDMX', '5552001010', TRUE) RETURNING id INTO v_suc_0;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_0, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Spa Deslanado Profundo', 90, 620.0, TRUE);
    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Polanco', 'Av. Homero 520, Polanco, CDMX', '5552002020', TRUE) RETURNING id INTO v_suc_1;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_1, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Spa Deslanado Profundo', 90, 620.0, TRUE);
    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Satélite', 'Circuito Centro Comercial 88, Cd. Satélite, Edomex', '5552003030', TRUE) RETURNING id INTO v_suc_2;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_2, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Spa Deslanado Profundo', 90, 620.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Rodrigo Fuentes', 'Dueño', '1234', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Natalia Esquivel', 'Cajero', 'REC::2201', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Kevin Estrada', 'Estilista', '3301', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_1, 'Brenda Ochoa', 'Administrador', '1102', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_1, 'Hugo Tapia', 'Estilista', '3302', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_2, 'Tania Cabrera', 'Cajero', '2203', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_2, 'Sebastián Cruz', 'Estilista', '3303', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Camila Serrano', '5551007001', 'camila.serrano@ejemplo.mx', 'Asiste a Roma Norte y Polanco') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('80389f3d-adbf-5271-9758-2029968e4b87'::uuid, v_org_id, v_cli_id, 'Pipa', 'French Poodle', 6.4, '3 años', 'Ninguna', 'Dócil', '5F', 'Sedoso', 'Teddy Bear', 'PET-25F83B989817');
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('334f4189-2dcf-5975-9694-568763dc629c'::uuid, v_org_id, v_cli_id, 'Baco', 'Schnauzer', 9.1, '5 años', 'Ninguna', 'Tranquilo', '7F', 'Neutro', 'Clásico', 'PET-F304E267F791');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Esteban Robles', '5551007002', 'esteban.robles@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('3f060646-26c8-57bc-a23d-e88edd00fec0'::uuid, v_org_id, v_cli_id, 'Athena', 'Pastor Alemán', 28.5, '4 años', 'Ninguna', 'Obediente', 'N/A', 'Deslanador', 'Deslanado profundo', 'PET-413B0B00CF2A');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Paulina Cortés', '5551007003', 'paulina.cortes@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('e9d589f2-9b20-59c4-94c1-88eb65e92dd1'::uuid, v_org_id, v_cli_id, 'Waffle', 'Pomerania', 3.8, '2 años', 'Ninguna', 'Juguetón', 'Tijera', 'Volumen', 'Redondo', 'PET-9D867CC16304');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Ignacio León', '5551007004', 'ignacio.leon@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('95a23ced-e096-5ad7-80a8-d2b04f91e2da'::uuid, v_org_id, v_cli_id, 'Luka', 'Golden Retriever', 30.2, '3 años', 'Ninguna', 'Muy dócil', 'Tijera', 'Avena', 'Perfilado', 'PET-ED2805588B96');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Jimena Miranda', '5551007005', 'jimena.miranda@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('a6525ba7-f17a-5745-9169-334e8532ff8f'::uuid, v_org_id, v_cli_id, 'Nube', 'Maltés', 4.3, '6 años', 'Piel seca', 'Dócil', '4F', 'Hidratante', 'Cachorro', 'PET-AA2788B9C8EE');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Fabián Márquez', '5551007006', 'fabian.marquez@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('8ec08d02-29a8-5508-a599-e02c01f36b87'::uuid, v_org_id, v_cli_id, 'Dante', 'Boxer', 27.0, '4 años', 'Ninguna', 'Juguetón', 'N/A', 'Suave', 'Baño y uñas', 'PET-832C339683EF');
  END IF;
END $$;

-- 8. Bark & Shine Bajío (Pro · Activa)
--    Escenario: Plan Pro regional Bajío (2/5 sucursales, 5/25 colaboradores)
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_suc_1 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'bark.shine@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('Bark & Shine Bajío', 'Pro', 'Activa', 5, 25, 5000, 'bark.shine@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal León Norte', 'Blvd. Manuel J. Clouthier 310, León, Gto.', '4777101010', TRUE) RETURNING id INTO v_suc_0;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_0, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Spa Deslanado Profundo', 90, 620.0, TRUE);
    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Irapuato Centro', 'Av. Guerrero 450, Irapuato, Gto.', '4626202020', TRUE) RETURNING id INTO v_suc_1;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_1, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Spa Deslanado Profundo', 90, 620.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Adriana Padilla', 'Dueño', '1234', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Marco Antúnez', 'Cajero', '2345', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Yuliana Ponce', 'Estilista', '3456', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_1, 'César Villalobos', 'Administrador', '1456', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_1, 'Nadia Romero', 'Estilista', '4567', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Lorena Gallardo', '4771008001', 'lorena.gallardo@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('9e9313b5-d508-51a9-b6cc-2a3749e2af5a'::uuid, v_org_id, v_cli_id, 'Boby', 'Jack Russell Terrier', 7.1, '3 años', 'Ninguna', 'Activo', 'N/A', 'Neutro', 'Baño básico', 'PET-313EA6941591');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Raúl Esquivel', '4771008002', 'raul.esquivel@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('e2941ed7-467b-5300-9688-2c2443bd6749'::uuid, v_org_id, v_cli_id, 'Kala', 'Pastor Belga Malinois', 25.0, '3 años', 'Ninguna', 'Obediente', 'N/A', 'Antipulgas', 'Baño y cepillado', 'PET-261B83F7C52B');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Verónica Salas', '4621008003', 'veronica.salas@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('4f709782-279c-53a3-9f73-4321e62bc123'::uuid, v_org_id, v_cli_id, 'Peluche', 'Shih Tzu', 5.9, '4 años', 'Ninguna', 'Dócil', '5F', 'Avena', 'Verano', 'PET-8A4F583D265D');
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('ea2f1bfe-13f5-5498-a8b1-3a368c0c8fc0'::uuid, v_org_id, v_cli_id, 'Chispa', 'Yorkshire Terrier', 3.5, '2 años', 'Ninguna', 'Juguetón', '7F', 'Sedoso', 'Corto', 'PET-C5B6B9F63A95');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Óscar Medina', '4621008004', 'oscar.medina@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('37911c25-abda-561e-8db6-26dba81fa17c'::uuid, v_org_id, v_cli_id, 'Tyson', 'Pitbull', 26.0, '5 años', 'Piel sensible', 'Dócil', 'N/A', 'Hipoalergénico', 'Baño hidratante', 'PET-CC6C3D120961');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Elena Zúñiga', '4771008005', 'elena.zuniga@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('afb1e430-afca-5088-b6b9-9c4c9a243b26'::uuid, v_org_id, v_cli_id, 'Michi', 'Gato Siamés', 3.9, '4 años', 'Ninguna', 'Curioso', 'N/A', 'Felino', 'Baño en seco y uñas', 'PET-7BE6F10675AB');
  END IF;
END $$;

-- 9. Peludos Royal Mérida (Pro · Activa)
--    Escenario: Plan Pro al tope de sucursales (5/5) — dispara Modal Upgrade a Enterprise
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_suc_1 UUID;
  v_suc_2 UUID;
  v_suc_3 UUID;
  v_suc_4 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'peludos.royal@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('Peludos Royal Mérida', 'Pro', 'Activa', 5, 25, 5000, 'peludos.royal@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Altabrisa', 'Calle 7 #450, Altabrisa, Mérida, Yuc.', '9991100001', TRUE) RETURNING id INTO v_suc_0;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_0, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Spa Deslanado Profundo', 90, 620.0, TRUE);
    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Montebello', 'Av. Cámara de Comercio 220, Montebello, Mérida', '9991100002', TRUE) RETURNING id INTO v_suc_1;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_1, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Spa Deslanado Profundo', 90, 620.0, TRUE);
    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Francisco de Montejo', 'Calle 50 #310, Fco. de Montejo, Mérida', '9991100003', TRUE) RETURNING id INTO v_suc_2;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_2, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Spa Deslanado Profundo', 90, 620.0, TRUE);
    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Pensiones', 'Calle 11 #180, Pensiones, Mérida', '9991100004', TRUE) RETURNING id INTO v_suc_3;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_3, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_3, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_3, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_3, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_3, 'Spa Deslanado Profundo', 90, 620.0, TRUE);
    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Sucursal Centro', 'Calle 60 #495, Centro, Mérida', '9991100005', TRUE) RETURNING id INTO v_suc_4;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_4, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_4, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_4, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_4, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_4, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_4, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_4, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_4, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_4, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_4, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_4, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_4, 'Spa Deslanado Profundo', 90, 620.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Alejandra Peón', 'Dueño', '1234', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_1, 'José Patrón', 'Administrador', '1112', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_2, 'Marisol Chan', 'Cajero', 'REC::2223', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_3, 'Erick Balam', 'Cajero', '3334', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_4, 'Gaby Uc', 'Estilista', '4445', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Miguel Dzib', 'Estilista', '5556', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Isabel Cámara', '9992009001', 'isabel.camara@ejemplo.mx', 'Corte fresco por calor') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('88554669-fa20-5526-81a0-fe5c1de865bd'::uuid, v_org_id, v_cli_id, 'Koko', 'Poodle / Caniche', 6.0, '3 años', 'Ninguna', 'Dócil', '7F', 'Refrescante', 'Verano corto', 'PET-1344AE473A1E');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Javier Solís', '9992009002', 'javier.solis@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('8524cca7-ab66-564f-8e61-fe5ce616574b'::uuid, v_org_id, v_cli_id, 'Hachi', 'Akita', 33.0, '4 años', 'Ninguna', 'Serio', 'N/A', 'Deslanador', 'Deslanado intensivo', 'PET-E0C976751DCF');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Karla Briceño', '9992009003', 'karla.briceno@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('9ad6181b-8f9f-553a-b1cb-8320844e93c7'::uuid, v_org_id, v_cli_id, 'Dobby', 'Chihuahua', 2.9, '5 años', 'Ninguna', 'Tímido', 'N/A', 'Suave', 'Baño y uñas', 'PET-2361715557A0');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Manuel Cetina', '9992009004', 'manuel.cetina@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('5c36863d-38b1-5dce-808d-685bd410c18c'::uuid, v_org_id, v_cli_id, 'Simona', 'Bulldog Francés', 10.8, '2 años', 'Ninguna', 'Juguetón', 'N/A', 'Avena', 'Baño refrescante', 'PET-911BAE96A0A5');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Rosa María Aguilar', '9992009005', 'rosa.aguilar@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('d732fbba-c3cc-597e-8d1a-97aa65e96541'::uuid, v_org_id, v_cli_id, 'Tommy', 'Schnauzer', 8.2, '6 años', 'Ninguna', 'Dócil', '7F', 'Hipoalergénico', 'Schnauzer fresco', 'PET-A5A8C2A22C2F');
  END IF;
END $$;

-- 10. Grupo VetGroom Nacional (Enterprise · Activa)
--    Escenario: Plan Enterprise cadena nacional (4/20 sucursales, 9/100 colaboradores)
DO $$
DECLARE
  v_org_id UUID;
  v_suc_0 UUID;
  v_suc_1 UUID;
  v_suc_2 UUID;
  v_suc_3 UUID;
  v_cli_id UUID;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organizaciones WHERE lower(email_propietario) = 'grupo.vetgroom@demo.furgo.mx') THEN
    INSERT INTO organizaciones (nombre, plan, estado, max_sucursales, max_usuarios, max_clientes, email_propietario, password_hash)
    VALUES ('Grupo VetGroom Nacional', 'Enterprise', 'Activa', 20, 100, 50000, 'grupo.vetgroom@demo.furgo.mx', 'c53dcb311ae463de209297e65dbd7d11b694d61ff66faa2929789fe7626122d6')
    RETURNING id INTO v_org_id;

    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'CDMX Santa Fe', 'Av. Vasco de Quiroga 3800, Santa Fe, CDMX', '5580001001', TRUE) RETURNING id INTO v_suc_0;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_0, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_0, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_0, 'Spa Deslanado Profundo', 90, 620.0, TRUE);
    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Guadalajara Andares', 'Blvd. Puerta de Hierro 4965, Zapopan, Jal.', '3380001002', TRUE) RETURNING id INTO v_suc_1;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_1, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_1, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_1, 'Spa Deslanado Profundo', 90, 620.0, TRUE);
    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Monterrey Valle Oriente', 'Av. Lázaro Cárdenas 2400, San Pedro, NL', '8180001003', TRUE) RETURNING id INTO v_suc_2;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_2, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_2, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_2, 'Spa Deslanado Profundo', 90, 620.0, TRUE);
    INSERT INTO sucursales (organizacion_id, nombre, direccion, telefono, activa)
    VALUES (v_org_id, 'Cancún Zona Hotelera', 'Blvd. Kukulcán Km 12.5, Cancún, Q. Roo', '9988001004', TRUE) RETURNING id INTO v_suc_3;
    INSERT INTO agenda_config (organizacion_id, sucursal_id, modo_asignacion, intervalo_minutos) VALUES (v_org_id, v_suc_3, 'global', 60);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 0, 'Lunes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 1, 'Martes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 2, 'Miércoles', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 3, 'Jueves', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 4, 'Viernes', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 5, 'Sábado', TRUE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO agenda_plantilla_semanal (organizacion_id, sucursal_id, dia_semana, nombre_dia, activo, hora_apertura, hora_cierre, estilistas_activos, comida_inicio, comida_fin, estilistas_en_comida) VALUES (v_org_id, v_suc_3, 6, 'Domingo', FALSE, '09:00:00', '18:00:00', 2, '14:00:00', '15:00:00', 1);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_3, 'Baño Básico', 60, 350.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_3, 'Baño y Corte Completo', 90, 550.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_3, 'Corte de Uñas y Limpieza de Oídos', 30, 180.0, TRUE);
    INSERT INTO servicios_catalogo (organizacion_id, sucursal_id, nombre, duracion_minutos, precio_base, activo) VALUES (v_org_id, v_suc_3, 'Spa Deslanado Profundo', 90, 620.0, TRUE);

    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Lic. Alejandro Herrera', 'Dueño', '1234', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Valeria Montoya', 'Administrador', '1001', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Sofía Pacheco', 'Cajero', 'REC::2001', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_0, 'Bruno Lozano', 'Estilista', '3001', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_1, 'Gabriel Orozco', 'Administrador', '1002', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_1, 'Diana Cárdenas', 'Estilista', '3002', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_2, 'Héctor Montemayor', 'Cajero', '2003', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_2, 'Renata Leal', 'Estilista', '3003', TRUE);
    INSERT INTO usuarios_crm (organizacion_id, sucursal_id, nombre, rol, pin, activo) VALUES (v_org_id, v_suc_3, 'Paola Quintana', 'Cajero', 'REC::2004', TRUE);

    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Andrea Villaseñor', '5590010001', 'andrea.villasenor@ejemplo.mx', 'Membresía VIP') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('79b5635a-0ee2-55bb-ad29-66de435e2c73'::uuid, v_org_id, v_cli_id, 'Dior', 'Pomerania', 3.1, '2 años', 'Ninguna', 'Dócil', 'Tijera', 'Premium', 'Show cut', 'PET-1E53933AB774');
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('319f2e58-dbf3-55c2-9044-69d63225c25e'::uuid, v_org_id, v_cli_id, 'Chanel', 'Maltés', 3.7, '3 años', 'Ninguna', 'Dócil', 'Tijera', 'Blanqueador', 'Largo sedoso', 'PET-D4DB76C1829D');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Carlos Alberto Rangel', '3390010002', 'carlos.rangel@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('7fdb40fe-fe67-5849-9db3-215ff5e8c94d'::uuid, v_org_id, v_cli_id, 'Balto', 'Husky Siberiano', 26.0, '4 años', 'Ninguna', 'Amigable', 'N/A', 'Deslanador', 'Spa deslanado', 'PET-D5D5AFE59E24');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Marcela Quiroga', '8190010003', 'marcela.quiroga@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('a1c4f201-74d3-5585-9527-123b08fb2a40'::uuid, v_org_id, v_cli_id, 'Bethoven', 'San Bernardo', 58.0, '5 años', 'Ninguna', 'Muy tranquilo', 'N/A', 'Hidratante', 'Baño gigante y deslanado', 'PET-2E7CC9016A2B');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Luis Fernando Pineda', '9989010004', 'luis.pineda@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('73a19b5b-eba6-580f-be5d-3ea0c783d3f8'::uuid, v_org_id, v_cli_id, 'Maya', 'Golden Retriever', 27.5, '3 años', 'Ninguna', 'Dócil', 'Tijera', 'Avena', 'Fresco playa', 'PET-FC8330797212');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Sofía Santamaría', '5590010005', 'sofia.santamaria@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('3b60641e-5f4a-5404-ad4a-2e35c8b34766'::uuid, v_org_id, v_cli_id, 'Odin', 'Gran Danés', 54.0, '4 años', 'Ninguna', 'Tranquilo', 'N/A', 'Suave', 'Baño y uñas', 'PET-7EEACB8E20A1');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Miguel Ángel Lozano', '3390010006', 'miguel.lozano@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('6b838a62-f0cc-51ec-9d77-d58728f72c27'::uuid, v_org_id, v_cli_id, 'Nino', 'Basset Hound', 23.0, '6 años', 'Oídos sensibles', 'Dócil', 'N/A', 'Medicado', 'Baño + limpieza ótica', 'PET-AC57A186C667');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Daniela Bustamante', '8190010007', 'daniela.bustamante@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('444e4715-f658-5632-a528-6f2bd332dccd'::uuid, v_org_id, v_cli_id, 'Koda', 'Chow Chow', 24.0, '3 años', 'Ninguna', 'Reservado', 'N/A', 'Deslanador', 'Cepillado profundo', 'PET-D2149375A025');
    INSERT INTO clientes (organizacion_id, nombre, telefono, email, notas) VALUES (v_org_id, 'Alfonso Echeverría', '9989010008', 'alfonso.echeverria@ejemplo.mx', '') RETURNING id INTO v_cli_id;
    INSERT INTO mascotas (id, organizacion_id, cliente_id, nombre, raza, peso_kg, edad, alergias_medicas, temperamento, numero_navaja, tipo_shampoo, estilo_corte, codigo_barras) VALUES ('ef86320c-90d6-510c-8730-9ebdc95b86cb'::uuid, v_org_id, v_cli_id, 'Garfield', 'Gato Maine Coon', 7.8, '4 años', 'Ninguna', 'Tranquilo', 'N/A', 'Felino volumen', 'Baño y desenredado', 'PET-3509985D5A66');
  END IF;
END $$;

COMMIT;
