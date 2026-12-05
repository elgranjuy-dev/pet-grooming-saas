/**
 * SessionManager.js
 * Gestiona el flujo de login por subdominio (Usuario + Contraseña),
 * persiste la sesión en sessionStorage, sincroniza la Matriz de Perfiles y Permisos
 * por módulo/actividad (niveles: sin_acceso, lectura, operacion, edicion_total)
 * y soporta modo "Impersonate".
 */
export class SessionManager {
  static STORAGE_KEY = 'furgo_session_v1';
  static SAAS_TOKEN_KEY = 'saas_token';
  static SAAS_ORG_KEY = 'furgo_saas_org_v1';
  static PERFILES_STORAGE_KEY = 'furgo_perfiles_permisos_v2';

  static DEFAULT_PERFILES = [
    {
      nombre: 'Dueño',
      descripcion: 'Control total de la organización, finanzas, padrón completo, configuración y perfiles.',
      es_sistema: true,
      protegido: true,
      niveles: {
        agenda_acceso_modulo: 'edicion_total',
        agenda_kpis_cobro_dia: 'edicion_total',
        agenda_crear_citas: 'edicion_total',
        agenda_asistencia_cobro: 'edicion_total',
        agenda_cancelar_editar: 'edicion_total',
        cli_acceso_padron_completo: 'edicion_total',
        cli_buscador_lateral: 'edicion_total',
        cli_expediente_perfil: 'edicion_total',
        cli_alta_edicion_clientes: 'edicion_total',
        cli_alta_edicion_mascotas: 'edicion_total',
        dash_acceso_modulo: 'edicion_total',
        dash_kpis_financieros: 'edicion_total',
        dash_graficas_operativas: 'edicion_total',
        dash_alertas_stock: 'edicion_total',
        inv_acceso_modulo: 'edicion_total',
        inv_catalogo_productos: 'edicion_total',
        inv_escaner_descuento: 'edicion_total',
        inv_escaner_venta: 'edicion_total',
        caja_acceso_modulo: 'edicion_total',
        caja_movimientos_manuales: 'edicion_total',
        caja_corte_turno: 'edicion_total',
        caja_ver_ingresos_totales: 'edicion_total',
        cfg_acceso_modulo: 'edicion_total',
        cfg_horarios_plantilla: 'edicion_total',
        cfg_catalogo_servicios: 'edicion_total',
        cfg_gestion_personal: 'edicion_total',
        cfg_perfiles_permisos: 'edicion_total',
      },
      permisos: {
        ver_dashboard: true,
        ver_agenda: true,
        ver_clientes: true,
        ver_inventario: true,
        ver_caja: true,
        ver_config: true,
        buscar_clientes: true,
        crear_clientes_mascotas: true,
        agendar_citas: true,
        gestionar_asistencia_citas: true,
        gestionar_inventario: true,
        registrar_caja: true,
        editar_configuracion: true,
        usar_impersonate: true,
      },
    },
    {
      nombre: 'Administrador',
      descripcion: 'Administración general de sucursal, clientes, agenda, inventario, personal y perfiles.',
      es_sistema: true,
      protegido: false,
      niveles: {
        agenda_acceso_modulo: 'edicion_total',
        agenda_kpis_cobro_dia: 'edicion_total',
        agenda_crear_citas: 'edicion_total',
        agenda_asistencia_cobro: 'edicion_total',
        agenda_cancelar_editar: 'edicion_total',
        cli_acceso_padron_completo: 'edicion_total',
        cli_buscador_lateral: 'edicion_total',
        cli_expediente_perfil: 'edicion_total',
        cli_alta_edicion_clientes: 'edicion_total',
        cli_alta_edicion_mascotas: 'edicion_total',
        dash_acceso_modulo: 'edicion_total',
        dash_kpis_financieros: 'edicion_total',
        dash_graficas_operativas: 'edicion_total',
        dash_alertas_stock: 'edicion_total',
        inv_acceso_modulo: 'edicion_total',
        inv_catalogo_productos: 'edicion_total',
        inv_escaner_descuento: 'edicion_total',
        inv_escaner_venta: 'edicion_total',
        caja_acceso_modulo: 'edicion_total',
        caja_movimientos_manuales: 'edicion_total',
        caja_corte_turno: 'edicion_total',
        caja_ver_ingresos_totales: 'edicion_total',
        cfg_acceso_modulo: 'edicion_total',
        cfg_horarios_plantilla: 'edicion_total',
        cfg_catalogo_servicios: 'edicion_total',
        cfg_gestion_personal: 'edicion_total',
        cfg_perfiles_permisos: 'edicion_total',
      },
      permisos: {
        ver_dashboard: true,
        ver_agenda: true,
        ver_clientes: true,
        ver_inventario: true,
        ver_caja: true,
        ver_config: true,
        buscar_clientes: true,
        crear_clientes_mascotas: true,
        agendar_citas: true,
        gestionar_asistencia_citas: true,
        gestionar_inventario: true,
        registrar_caja: true,
        editar_configuracion: true,
        usar_impersonate: true,
      },
    },
    {
      nombre: 'Recepcionista',
      descripcion: 'Atención en mostrador: búsqueda de clientes, alta de clientes/mascotas, agenda y cobros.',
      es_sistema: true,
      protegido: false,
      niveles: {
        agenda_acceso_modulo: 'operacion',
        agenda_kpis_cobro_dia: 'lectura',
        agenda_crear_citas: 'edicion_total',
        agenda_asistencia_cobro: 'operacion',
        agenda_cancelar_editar: 'operacion',
        cli_acceso_padron_completo: 'sin_acceso',
        cli_buscador_lateral: 'operacion',
        cli_expediente_perfil: 'operacion',
        cli_alta_edicion_clientes: 'operacion',
        cli_alta_edicion_mascotas: 'operacion',
        dash_acceso_modulo: 'lectura',
        dash_kpis_financieros: 'lectura',
        dash_graficas_operativas: 'lectura',
        dash_alertas_stock: 'lectura',
        inv_acceso_modulo: 'operacion',
        inv_catalogo_productos: 'lectura',
        inv_escaner_descuento: 'operacion',
        inv_escaner_venta: 'operacion',
        caja_acceso_modulo: 'operacion',
        caja_movimientos_manuales: 'operacion',
        caja_corte_turno: 'operacion',
        caja_ver_ingresos_totales: 'sin_acceso',
        cfg_acceso_modulo: 'sin_acceso',
        cfg_horarios_plantilla: 'sin_acceso',
        cfg_catalogo_servicios: 'sin_acceso',
        cfg_gestion_personal: 'sin_acceso',
        cfg_perfiles_permisos: 'sin_acceso',
      },
      permisos: {
        ver_dashboard: true,
        ver_agenda: true,
        ver_clientes: false,
        ver_inventario: true,
        ver_caja: true,
        ver_config: false,
        buscar_clientes: true,
        crear_clientes_mascotas: true,
        agendar_citas: true,
        gestionar_asistencia_citas: true,
        gestionar_inventario: true,
        registrar_caja: true,
        editar_configuracion: false,
        usar_impersonate: false,
      },
    },
    {
      nombre: 'Cajero',
      descripcion: 'Operación de cobros en caja, agenda del día, recepción y venta de productos con escáner.',
      es_sistema: true,
      protegido: false,
      niveles: {
        agenda_acceso_modulo: 'operacion',
        agenda_kpis_cobro_dia: 'lectura',
        agenda_crear_citas: 'operacion',
        agenda_asistencia_cobro: 'edicion_total',
        agenda_cancelar_editar: 'operacion',
        cli_acceso_padron_completo: 'sin_acceso',
        cli_buscador_lateral: 'operacion',
        cli_expediente_perfil: 'lectura',
        cli_alta_edicion_clientes: 'operacion',
        cli_alta_edicion_mascotas: 'operacion',
        dash_acceso_modulo: 'lectura',
        dash_kpis_financieros: 'lectura',
        dash_graficas_operativas: 'lectura',
        dash_alertas_stock: 'lectura',
        inv_acceso_modulo: 'operacion',
        inv_catalogo_productos: 'lectura',
        inv_escaner_descuento: 'operacion',
        inv_escaner_venta: 'edicion_total',
        caja_acceso_modulo: 'edicion_total',
        caja_movimientos_manuales: 'edicion_total',
        caja_corte_turno: 'edicion_total',
        caja_ver_ingresos_totales: 'sin_acceso',
        cfg_acceso_modulo: 'sin_acceso',
        cfg_horarios_plantilla: 'sin_acceso',
        cfg_catalogo_servicios: 'sin_acceso',
        cfg_gestion_personal: 'sin_acceso',
        cfg_perfiles_permisos: 'sin_acceso',
      },
      permisos: {
        ver_dashboard: true,
        ver_agenda: true,
        ver_clientes: false,
        ver_inventario: true,
        ver_caja: true,
        ver_config: false,
        buscar_clientes: true,
        crear_clientes_mascotas: true,
        agendar_citas: true,
        gestionar_asistencia_citas: true,
        gestionar_inventario: true,
        registrar_caja: true,
        editar_configuracion: false,
        usar_impersonate: false,
      },
    },
    {
      nombre: 'Estilista',
      descripcion: 'Operación en área de grooming: consulta de citas asignadas, expedientes técnicos e insumos.',
      es_sistema: true,
      protegido: false,
      niveles: {
        agenda_acceso_modulo: 'lectura',
        agenda_kpis_cobro_dia: 'sin_acceso',
        agenda_crear_citas: 'sin_acceso',
        agenda_asistencia_cobro: 'operacion',
        agenda_cancelar_editar: 'lectura',
        cli_acceso_padron_completo: 'sin_acceso',
        cli_buscador_lateral: 'lectura',
        cli_expediente_perfil: 'lectura',
        cli_alta_edicion_clientes: 'sin_acceso',
        cli_alta_edicion_mascotas: 'lectura',
        dash_acceso_modulo: 'sin_acceso',
        dash_kpis_financieros: 'sin_acceso',
        dash_graficas_operativas: 'sin_acceso',
        dash_alertas_stock: 'lectura',
        inv_acceso_modulo: 'operacion',
        inv_catalogo_productos: 'lectura',
        inv_escaner_descuento: 'operacion',
        inv_escaner_venta: 'sin_acceso',
        caja_acceso_modulo: 'sin_acceso',
        caja_movimientos_manuales: 'sin_acceso',
        caja_corte_turno: 'sin_acceso',
        caja_ver_ingresos_totales: 'sin_acceso',
        cfg_acceso_modulo: 'sin_acceso',
        cfg_horarios_plantilla: 'sin_acceso',
        cfg_catalogo_servicios: 'sin_acceso',
        cfg_gestion_personal: 'sin_acceso',
        cfg_perfiles_permisos: 'sin_acceso',
      },
      permisos: {
        ver_dashboard: false,
        ver_agenda: true,
        ver_clientes: false,
        ver_inventario: true,
        ver_caja: false,
        ver_config: false,
        buscar_clientes: true,
        crear_clientes_mascotas: false,
        agendar_citas: false,
        gestionar_asistencia_citas: true,
        gestionar_inventario: true,
        registrar_caja: false,
        editar_configuracion: false,
        usar_impersonate: false,
      },
    },
  ];

  constructor(apiClient) {
    this.api = apiClient;
    this.tenantDetectado = null;
    this.organizaciones = [];
    this.sucursales = [];
  }

  getSession() {
    try {
      const raw = sessionStorage.getItem(SessionManager.STORAGE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  }

  saveSession(sessionData) {
    sessionStorage.setItem(SessionManager.STORAGE_KEY, JSON.stringify(sessionData));
    if (sessionData && sessionData.saas_token) {
      this.setSaasToken(sessionData.saas_token);
    }
  }

  getSaasToken() {
    try {
      const token = sessionStorage.getItem(SessionManager.SAAS_TOKEN_KEY);
      if (token) return token;
    } catch (_) {}
    const s = this.getSession();
    return (s && s.saas_token) || null;
  }

  setSaasToken(token) {
    try {
      if (token) {
        sessionStorage.setItem(SessionManager.SAAS_TOKEN_KEY, String(token));
      } else {
        sessionStorage.removeItem(SessionManager.SAAS_TOKEN_KEY);
      }
    } catch (_) {}
  }

  clearSaasToken() {
    try {
      sessionStorage.removeItem(SessionManager.SAAS_TOKEN_KEY);
      sessionStorage.removeItem(SessionManager.SAAS_ORG_KEY);
    } catch (_) {}
  }

  getSaasOrg() {
    try {
      const raw = sessionStorage.getItem(SessionManager.SAAS_ORG_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  }

  saveSaasOrg(organizacion, sucursales = []) {
    try {
      sessionStorage.setItem(
        SessionManager.SAAS_ORG_KEY,
        JSON.stringify({ organizacion, sucursales })
      );
    } catch (_) {}
  }

  clearSession() {
    sessionStorage.removeItem(SessionManager.STORAGE_KEY);
    this.clearSaasToken();
  }

  getPerfiles() {
    try {
      const raw = localStorage.getItem(SessionManager.PERFILES_STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed) && parsed.length > 0) {
          return parsed;
        }
      }
    } catch (_) {}
    return SessionManager.DEFAULT_PERFILES;
  }

  setPerfiles(perfiles) {
    if (!Array.isArray(perfiles) || !perfiles.length) return;
    try {
      localStorage.setItem(SessionManager.PERFILES_STORAGE_KEY, JSON.stringify(perfiles));
    } catch (_) {}
  }

  async sincronizarPerfilesServidor() {
    try {
      const data = await this.api.get('/perfiles');
      if (Array.isArray(data.perfiles) && data.perfiles.length) {
        this.setPerfiles(data.perfiles);
        return data.perfiles;
      }
    } catch (_) {}
    return this.getPerfiles();
  }

  getPerfilConfig(rol = null) {
    const s = this.getSession();
    const roleName = String(rol || (s ? s.rol : 'Dueño')).trim();
    const perfiles = this.getPerfiles();
    const encontrado = perfiles.find(
      (p) => String(p.nombre || '').toLowerCase() === roleName.toLowerCase()
    );
    if (encontrado) return encontrado;
    return (
      SessionManager.DEFAULT_PERFILES.find(
        (p) => p.nombre.toLowerCase() === roleName.toLowerCase()
      ) || SessionManager.DEFAULT_PERFILES[0]
    );
  }

  getPermisosDePerfil(rol = null) {
    const perfil = this.getPerfilConfig(rol);
    return (perfil && perfil.permisos) || {};
  }

  getNivelesDePerfil(rol = null) {
    const perfil = this.getPerfilConfig(rol);
    return (perfil && perfil.niveles) || {};
  }

  getNivelActividad(activityKey, rol = null) {
    const niveles = this.getNivelesDePerfil(rol);
    return niveles[activityKey] || 'sin_acceso';
  }

  hasActivityAccess(activityKey, minLevel = 'lectura', rol = null) {
    const rank = { sin_acceso: 0, lectura: 1, operacion: 2, edicion_total: 3 };
    const actual = this.getNivelActividad(activityKey, rol);
    return (rank[actual] ?? 0) >= (rank[minLevel] ?? 1);
  }

  hasPermission(permisoKey, rol = null) {
    const permisos = this.getPermisosDePerfil(rol);
    return Boolean(permisos[permisoKey]);
  }

  isAuthenticated() {
    const s = this.getSession();
    return Boolean(s && s.organizacion_id && s.sucursal_id && s.usuario_id);
  }

  isCuentaBloqueada() {
    const s = this.getSession();
    if (!s) return false;
    return Boolean(
      s.cuenta_bloqueada ||
        String(s.organizacion_estado || 'Activa').trim().toLowerCase() !== 'activa'
    );
  }

  isSuperAdminImpersonating() {
    const s = this.getSession();
    return Boolean(s && s.superadmin_impersonating);
  }

  salirDeSuperAdminImpersonate() {
    const s = this.getSession();
    const returnUrl = (s && s.superadmin_return_url) || './superadmin.html';
    // Limpia únicamente la sesión operativa del tenant sin cerrar la sesión de Super Admin
    this.clearSession();
    return returnUrl;
  }

  canImpersonate() {
    const s = this.getSession();
    if (!s) return false;
    if (s.superadmin_impersonating) return true;
    if (s.is_impersonating && s.original_admin) {
      return (
        ['Dueño', 'Administrador'].includes(s.original_admin.rol) ||
        this.hasPermission('usar_impersonate', s.original_admin.rol)
      );
    }
    return (
      ['Dueño', 'Administrador'].includes(s.rol) ||
      this.hasPermission('usar_impersonate', s.rol)
    );
  }

  isImpersonating() {
    const s = this.getSession();
    return Boolean(s && s.is_impersonating && s.original_admin);
  }

  getOriginalAdmin() {
    const s = this.getSession();
    if (!s) return null;
    if (s.is_impersonating && s.original_admin) {
      return s.original_admin;
    }
    if (this.canImpersonate()) {
      return {
        usuario_id: s.usuario_id,
        usuario_nombre: s.usuario_nombre,
        rol: s.rol,
      };
    }
    return null;
  }

  async listarUsuariosSucursal() {
    const s = this.getSession();
    if (!s || !s.sucursal_id) return [];
    const data = await this.api.get(`/sucursales/${s.sucursal_id}/usuarios`, {
      organizacion_id: s.organizacion_id,
    });
    return data.usuarios || [];
  }

  esSupervisorReal() {
    const s = this.getSession();
    if (!s || s.is_impersonating) return false;
    return ['dueño', 'administrador'].includes(String(s.rol || '').trim().toLowerCase());
  }

  async iniciarImpersonate(targetUser) {
    const s = this.getSession();
    if (!s || !this.canImpersonate()) {
      throw new Error('Tu perfil no tiene permiso para usar Impersonate.');
    }

    const originalAdmin = this.getOriginalAdmin();
    if (
      originalAdmin &&
      targetUser.id === originalAdmin.usuario_id &&
      targetUser.rol === originalAdmin.rol &&
      !targetUser.es_rol_virtual
    ) {
      return await this.detenerImpersonate();
    }

    // Solicitar token JWT temporal firmado al servidor (30 min) antes de cambiar estado local
    const res = await this.api.post('/auth/impersonate', {
      accion: 'iniciar',
      target_usuario_id: targetUser.es_rol_virtual ? undefined : targetUser.id,
      es_rol_virtual: Boolean(targetUser.es_rol_virtual),
      target_nombre: targetUser.nombre,
      target_rol: targetUser.rol,
    });

    if (!res || !res.token) {
      throw new Error('El servidor no emitió un token temporal de Impersonate.');
    }

    const updatedSession = {
      ...s,
      saas_token: res.token,
      usuario_id: res.target_usuario_id || targetUser.id || originalAdmin.usuario_id,
      usuario_nombre: res.target_nombre || targetUser.nombre,
      rol: res.target_rol || targetUser.rol,
      sucursal_id: res.sucursal_id || s.sucursal_id,
      is_impersonating: true,
      impersonate_expires_at: res.token_expires_at || null,
      impersonate_ttl_minutes: res.expires_in_minutes || 30,
      original_admin: res.original_admin || originalAdmin,
    };

    this.saveSession(updatedSession);
    return updatedSession;
  }

  async detenerImpersonate() {
    const s = this.getSession();
    if (!s || !s.is_impersonating || !s.original_admin) {
      return s;
    }

    const res = await this.api.post('/auth/impersonate', {
      accion: 'salir',
    });

    if (!res || !res.token) {
      throw new Error('No se pudo restaurar el token de Administrador desde el servidor.');
    }

    const originalAdmin = s.original_admin;
    const restoredUser = res.usuario || {};
    const restoredSession = {
      ...s,
      saas_token: res.token,
      usuario_id: restoredUser.id || originalAdmin.usuario_id,
      usuario_nombre: restoredUser.nombre || originalAdmin.usuario_nombre,
      rol: restoredUser.rol || originalAdmin.rol,
      is_impersonating: false,
      impersonate_expires_at: null,
      impersonate_ttl_minutes: null,
      original_admin: null,
    };

    this.saveSession(restoredSession);
    return restoredSession;
  }

  detectarSubdominio() {
    const params = new URLSearchParams(window.location.search);
    const paramTenant = params.get('tenant') || params.get('subdominio') || params.get('org');
    if (paramTenant) return paramTenant.trim().toLowerCase();

    const host = (window.location.hostname || '').toLowerCase();
    if (!host || /^\d+(\.\d+){3}$/.test(host)) return '';

    const parts = host.split('.');
    const reserved = ['www', 'localhost', '127', 'app', 'api', 'admin'];
    if (host.endsWith('.localhost') && parts.length >= 2 && !reserved.includes(parts[0])) {
      return parts[0];
    }
    if (parts.length >= 3 && !reserved.includes(parts[0])) {
      return parts[0];
    }
    return '';
  }

  async cargarContextoInicial() {
    const subdominio = this.detectarSubdominio();
    const data = await this.api.get('/contexto-inicial', subdominio ? { subdominio } : {});
    this.tenantDetectado = data.tenant_detectado || null;
    this.organizaciones = data.organizaciones || [];
    this.sucursales = data.sucursales || [];
    return data;
  }

  async iniciarSesionSaas({ email, password }) {
    const emailLimpio = String(email || '').trim().toLowerCase();
    const res = await this.api.post('/saas/login', {
      email: emailLimpio,
      password: String(password || ''),
    });

    const token = res.token || '';
    if (token) {
      this.setSaasToken(token);
    }

    const organizacion = res.organizacion || {};
    const sucursales = Array.isArray(res.sucursales) ? res.sucursales : [];
    this.tenantDetectado = {
      ...organizacion,
      sucursales,
    };
    this.sucursales = sucursales;
    this.saveSaasOrg(organizacion, sucursales);

    return {
      token,
      saas_token: token,
      organizacion,
      sucursales,
    };
  }

  async iniciarSesionTenant({ usuario, password }) {
    const subdominio = this.detectarSubdominio();
    let saasToken = this.getSaasToken() || '';
    let saasOrg = null;

    // Si el identificador es correo corporativo, autenticar primero vía POST /api/saas/login para emitir JWT
    if (String(usuario || '').includes('@')) {
      try {
        const saasRes = await this.iniciarSesionSaas({
          email: usuario,
          password,
        });
        saasToken = saasRes.saas_token || saasToken;
        saasOrg = saasRes.organizacion || null;
      } catch (err) {
        const msg = String(err?.message || '').toLowerCase();
        if (msg.includes('suspendida') || msg.includes('403')) {
          throw err;
        }
        // Si no corresponde a email_propietario, continuar al flujo unificado de colaboradores
      }
    }

    const res = await this.api.post('/auth/login-tenant', {
      usuario,
      password,
      subdominio: subdominio || undefined,
      organizacion_id: saasOrg?.id || undefined,
    });

    const org = res.organizacion || saasOrg || {};
    const suc = res.sucursal || {};
    const usr = res.usuario || {};
    const asistencia = res.asistencia || {};
    // Priorizar siempre el JWT de sesión operativa completo (con usuario_id y rol)
    const finalToken = res.token || saasToken || '';

    if (finalToken) {
      this.setSaasToken(finalToken);
    }

    if (Array.isArray(res.perfiles) && res.perfiles.length) {
      this.setPerfiles(res.perfiles);
    }

    const estadoOrg = res.estado || org.estado || 'Activa';
    const cuentaBloqueada = Boolean(
      res.cuenta_bloqueada ||
        org.cuenta_bloqueada ||
        String(estadoOrg).trim().toLowerCase() !== 'activa'
    );

    const sessionPayload = {
      saas_token: finalToken || null,
      organizacion_id: res.organizacion_id || org.id,
      organizacion_nombre: res.organizacion_nombre || org.nombre || 'Organización',
      organizacion_plan: res.plan || org.plan_nombre || org.plan || 'Pro',
      organizacion_estado: estadoOrg,
      cuenta_bloqueada: cuentaBloqueada,
      motivo_bloqueo:
        res.motivo_bloqueo || org.motivo_bloqueo || (cuentaBloqueada ? 'Falta de pago' : null),
      sucursal_id: res.sucursal_id || suc.id,
      sucursal_nombre: res.sucursal_nombre || suc.nombre || 'Sucursal Matriz',
      usuario_id: usr.id,
      usuario_nombre: usr.nombre || usuario,
      rol: usr.rol || 'Estilista',
      asistencia_id: asistencia.id || null,
      hora_entrada: asistencia.hora_entrada || new Date().toISOString(),
      is_impersonating: false,
      impersonate_expires_at: null,
      original_admin: null,
    };

    this.saveSession(sessionPayload);
    return sessionPayload;
  }

  async cerrarTurno(montoCorteCaja = 0, opciones = {}) {
    const session = this.getSession();
    if (!session) return null;

    const realUserId =
      session.is_impersonating && session.original_admin
        ? session.original_admin.usuario_id
        : session.usuario_id;

    const payload = {
      asistencia_id: session.asistencia_id,
      usuario_id: realUserId,
      monto_corte_caja: Number(montoCorteCaja || 0),
      fondo_inicial: Number(opciones.fondo_inicial || 0),
      fecha_local: opciones.fecha_local || new Date().toLocaleDateString('sv-SE'),
      intento_corte: Number(opciones.intento_corte || 1),
      nota_aclaracion: opciones.nota_aclaracion || null,
      validar_corte: Boolean(opciones.validar_corte),
    };

    try {
      const res = await this.api.post('/checkout', payload);
      if (res && res.requiere_reconteo && res.cerrado === false) {
        return res;
      }
      this.clearSession();
      return res;
    } catch (err) {
      if (!opciones.mantenerSesionEnError) {
        this.clearSession();
      }
      throw err;
    }
  }

  getAllowedTabs(rol = null) {
    const session = this.getSession();
    const roleName = rol || (session ? session.rol : 'Dueño');
    const permisos = this.getPermisosDePerfil(roleName);

    const tabMap = [
      { key: 'ver_dashboard', tab: 'dashboard' },
      { key: 'ver_agenda', tab: 'agenda' },
      { key: 'ver_clientes', tab: 'clientes' },
      { key: 'ver_inventario', tab: 'inventario' },
      { key: 'ver_caja', tab: 'caja' },
      { key: 'ver_config', tab: 'config' },
    ];

    const allowed = tabMap.filter((item) => Boolean(permisos[item.key])).map((item) => item.tab);
    return allowed.length ? allowed : ['agenda'];
  }

  aplicarPermisosVisuales() {
    const session = this.getSession();
    if (!session) return [];

    const rolActivo = session.rol;
    const allowedTabs = this.getAllowedTabs(rolActivo);
    const navButtons = document.querySelectorAll('[data-tab-target]');

    navButtons.forEach((btn) => {
      const target = btn.getAttribute('data-tab-target');
      if (allowedTabs.includes(target)) {
        btn.classList.remove('hidden');
      } else {
        btn.classList.add('hidden');
      }
    });

    // Permisos operativos y de visibilidad según los niveles por actividad del perfil activo
    const canBuscarClientes = this.hasActivityAccess('cli_buscador_lateral', 'lectura', rolActivo);
    const canCrearClientes = this.hasActivityAccess('cli_alta_edicion_clientes', 'operacion', rolActivo);
    const canAgendarCitas = this.hasActivityAccess('agenda_crear_citas', 'operacion', rolActivo);
    const canVerKpisAgenda = this.hasActivityAccess('agenda_kpis_cobro_dia', 'lectura', rolActivo);
    const canAltaProductos = this.hasActivityAccess('inv_catalogo_productos', 'operacion', rolActivo);
    const canUsarEscaner =
      this.hasActivityAccess('inv_escaner_descuento', 'operacion', rolActivo) ||
      this.hasActivityAccess('inv_escaner_venta', 'operacion', rolActivo);
    const canRegistrarCaja = this.hasActivityAccess('caja_movimientos_manuales', 'operacion', rolActivo);
    const canEditarConfig = this.hasPermission('editar_configuracion', rolActivo);

    // 1. Buscador global y botón Registrar Nuevo Cliente en menú lateral
    const formBuscador = document.getElementById('form-buscador-clientes');
    if (formBuscador) {
      formBuscador.classList.toggle('hidden', !canBuscarClientes);
    }
    const btnNuevoCliente = document.getElementById('btn-sidebar-nuevo-cliente');
    if (btnNuevoCliente) {
      btnNuevoCliente.classList.toggle('hidden', !canCrearClientes);
    }
    const boxBuscadorLateral = document.getElementById('sidebar-buscador-global-box');
    if (boxBuscadorLateral) {
      boxBuscadorLateral.classList.toggle('hidden', !canBuscarClientes && !canCrearClientes);
    }

    // 2. Agenda: KPIs financieros superiores y botón "+ Nueva Cita"
    const kpisAgendaTop = document.getElementById('agenda-kpis-top');
    if (kpisAgendaTop) {
      kpisAgendaTop.classList.toggle('hidden', !canVerKpisAgenda);
    }
    const btnNuevaCitaAgenda = document.getElementById('btn-agenda-abrir-modal-cita');
    if (btnNuevaCitaAgenda) {
      btnNuevaCitaAgenda.classList.toggle('hidden', !canAgendarCitas);
    }

    // 3. Formularios de Inventario y Caja
    const formCrearProd = document.getElementById('form-crear-producto');
    if (formCrearProd) {
      formCrearProd.classList.toggle('hidden', !canAltaProductos);
    }
    const formEscaner = document.getElementById('form-escaner');
    if (formEscaner) {
      formEscaner.classList.toggle('hidden', !canUsarEscaner);
    }
    const formCajaManual = document.getElementById('form-caja-manual');
    if (formCajaManual) {
      formCajaManual.classList.toggle('hidden', !canRegistrarCaja);
    }

    // 4. Elementos marcados con data-role-admin-only
    const adminOnlyEls = document.querySelectorAll('[data-role-admin-only]');
    const isAdminOrConfig =
      ['Dueño', 'Administrador'].includes(rolActivo) || canEditarConfig;
    adminOnlyEls.forEach((el) => {
      el.classList.toggle('hidden', !isAdminOrConfig);
    });

    // 5. Botón de Impersonate en el menú lateral
    const btnImpersonate = document.getElementById('btn-open-impersonate');
    if (btnImpersonate) {
      btnImpersonate.classList.toggle('hidden', !this.canImpersonate());
    }

    return allowedTabs;
  }
}
