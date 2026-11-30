/**
 * RegistroApp.js
 * Controlador POO para el flujo de registro público self-service de furgo.mx (Tarea 3.2).
 * Permite dar de alta una nueva estética canina, consultar disponibilidad en vivo,
 * elegir plan, aprovisionar la estructura completa en < 10 segundos y entrar
 * directamente al panel operativo con la sesión JWT recién emitida.
 */
import { ApiClient } from './core/ApiClient.js?v=0.9.8';
import { SessionManager } from './core/SessionManager.js?v=0.9.9';

const DEFAULT_PLANES = [
  {
    id: 'freemium',
    nombre: 'Freemium',
    precio_mensual: 0,
    max_sucursales: 1,
    max_usuarios: 2,
    max_clientes: 100,
    descripcion: 'Ideal para iniciar sin costo fijo (incluye anuncios).',
    destacado: false,
    es_gratis: true,
  },
  {
    id: 'basico',
    nombre: 'Básico',
    precio_mensual: 499,
    max_sucursales: 1,
    max_usuarios: 5,
    max_clientes: 500,
    descripcion: 'Operación diaria sin anuncios para estéticas en crecimiento.',
    destacado: false,
    es_gratis: false,
  },
  {
    id: 'pro',
    nombre: 'Pro',
    precio_mensual: 999,
    max_sucursales: 5,
    max_usuarios: 25,
    max_clientes: 5000,
    descripcion: 'Gestión multi-sucursal, equipo ampliado y hasta 5,000 clientes.',
    destacado: true,
    es_gratis: false,
  },
  {
    id: 'enterprise',
    nombre: 'Enterprise',
    precio_mensual: 2499,
    max_sucursales: 20,
    max_usuarios: 100,
    max_clientes: 50000,
    descripcion: 'Cadenas y franquicias con operación de alto volumen.',
    destacado: false,
    es_gratis: false,
  },
];

export class RegistroApp {
  constructor() {
    this.api = new ApiClient();
    this.session = new SessionManager(this.api);
    this.api.setSessionManager(this.session);

    this.currentStep = 1;
    this.planes = [...DEFAULT_PLANES];
    this.selectedPlan = 'Freemium';
    this.emailDisponible = null;
    this._availabilityTimer = null;
    this._lastSummaryText = '';
    this._isSubmitting = false;
  }

  async init() {
    this.bindEvents();
    await this.cargarPlanes();
    this.aplicarParametrosUrl();
    this.renderPlanes();
    this.actualizarVistaPrevia();
    this.irAPaso(1);
  }

  notify(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const palette = {
      success: 'bg-emerald-600 text-white',
      error: 'bg-amber-700 text-white',
      warning: 'bg-amber-500 text-white',
      info: 'bg-slate-800 text-white',
    };

    const toast = document.createElement('div');
    toast.className = `px-4 py-3 rounded-xl shadow-lg text-xs font-semibold flex items-center gap-2 transition ${
      palette[type] || palette.info
    }`;
    toast.innerHTML = `<i class="fa-solid fa-bell"></i><span>${this.escapeHtml(message)}</span>`;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
  }

  escapeHtml(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  slugify(texto) {
    const clean = String(texto || '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .replace(/[^a-z0-9]/g, '');
    return clean || 'tuestetica';
  }

  formatNumber(num) {
    return new Intl.NumberFormat('es-MX').format(Number(num || 0));
  }

  async cargarPlanes() {
    try {
      const data = await this.api.get('/saas/planes');
      if (Array.isArray(data?.planes) && data.planes.length) {
        this.planes = data.planes;
      }
    } catch (_) {
      this.planes = [...DEFAULT_PLANES];
    }
  }

  aplicarParametrosUrl() {
    const params = new URLSearchParams(window.location.search);
    const planParam = (params.get('plan') || '').trim().toLowerCase();
    if (planParam) {
      const match = this.planes.find(
        (p) =>
          p.id.toLowerCase() === planParam ||
          this.slugify(p.nombre) === this.slugify(planParam)
      );
      if (match) {
        this.selectedPlan = match.nombre;
      }
    }

    const nombreParam = (params.get('estetica') || params.get('nombre') || '').trim();
    const inputEstetica = document.getElementById('reg-nombre-estetica');
    if (nombreParam && inputEstetica) {
      inputEstetica.value = nombreParam;
    }

    const emailParam = (params.get('email') || '').trim();
    const inputEmail = document.getElementById('reg-email');
    if (emailParam && inputEmail) {
      inputEmail.value = emailParam;
    }
  }

  renderPlanes() {
    const grid = document.getElementById('reg-planes-grid');
    const hiddenInput = document.getElementById('reg-plan-input');
    if (!grid) return;

    if (hiddenInput) hiddenInput.value = this.selectedPlan;

    grid.innerHTML = this.planes
      .map((plan) => {
        const isSelected = plan.nombre === this.selectedPlan;
        const priceLabel =
          Number(plan.precio_mensual) === 0
            ? 'Gratis'
            : `$${this.formatNumber(plan.precio_mensual)}/mes`;
        const badgeHtml = plan.destacado
          ? '<span class="px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-700 text-[10px] font-extrabold">Popular</span>'
          : plan.es_gratis
          ? '<span class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 text-[10px] font-extrabold">Sin costo</span>'
          : '';

        return `
          <button type="button" data-select-plan="${this.escapeHtml(plan.nombre)}"
            class="text-left p-3.5 rounded-2xl border-2 transition cursor-pointer ${
              isSelected
                ? 'border-blue-600 bg-blue-50/70 shadow-sm'
                : 'border-slate-200 bg-white hover:border-blue-300'
            }">
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-1.5">
                <span class="font-extrabold text-sm text-slate-900">${this.escapeHtml(plan.nombre)}</span>
                ${badgeHtml}
              </div>
              <span class="text-xs font-extrabold ${isSelected ? 'text-blue-700' : 'text-slate-700'}">${priceLabel}</span>
            </div>
            <p class="text-[11px] text-slate-500 mt-1 line-clamp-2">${this.escapeHtml(plan.descripcion)}</p>
            <p class="text-[10px] font-bold text-slate-600 mt-2">
              ${plan.max_sucursales} suc · ${plan.max_usuarios} usuarios · ${this.formatNumber(plan.max_clientes)} clientes
            </p>
          </button>
        `;
      })
      .join('');

    grid.querySelectorAll('[data-select-plan]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.selectedPlan = btn.getAttribute('data-select-plan') || 'Freemium';
        this.renderPlanes();
        this.actualizarVistaPrevia();
      });
    });
  }

  actualizarVistaPrevia() {
    const nombreVal = (document.getElementById('reg-nombre-estetica')?.value || '').trim();
    const slug = this.slugify(nombreVal);
    const planObj =
      this.planes.find((p) => p.nombre === this.selectedPlan) || this.planes[0];

    const setEl = (id, txt) => {
      const el = document.getElementById(id);
      if (el) el.textContent = txt;
    };

    setEl('preview-nombre-estetica', nombreVal || 'Tu Estética Canina');
    setEl('preview-subdominio-url', `https://${slug}.furgo.mx`);

    const hintEl = document.getElementById('reg-subdominio-hint');
    if (hintEl) {
      hintEl.innerHTML = `Tu enlace sugerido será <strong class="font-mono text-blue-700">${this.escapeHtml(slug)}.furgo.mx</strong>`;
    }

    if (planObj) {
      const priceTxt =
        Number(planObj.precio_mensual) === 0
          ? '$0/mes'
          : `$${this.formatNumber(planObj.precio_mensual)} MXN/mes`;
      setEl('preview-plan-badge', `Plan ${planObj.nombre} · ${priceTxt}`);
      setEl('preview-quota-suc', String(planObj.max_sucursales));
      setEl('preview-quota-usr', String(planObj.max_usuarios));
      setEl('preview-quota-cli', this.formatNumber(planObj.max_clientes));
    }
  }

  mostrarError(mensaje, mostrarLinkLogin = false) {
    const banner = document.getElementById('registro-error-banner');
    const textEl = document.getElementById('registro-error-text');
    const loginLink = document.getElementById('registro-error-login-link');
    if (!banner || !textEl) return;

    if (!mensaje) {
      banner.classList.add('hidden');
      return;
    }
    textEl.textContent = mensaje;
    if (loginLink) {
      loginLink.classList.toggle('hidden', !mostrarLinkLogin);
    }
    banner.classList.remove('hidden');
  }

  irAPaso(step) {
    this.currentStep = step;
    this.mostrarError('');

    const subtitles = {
      1: 'Paso 1 de 3 · Datos del negocio y plan',
      2: 'Paso 2 de 3 · Cuenta del Dueño, contraseña y PIN',
      3: 'Paso 3 de 3 · Horario base y activación instantánea',
    };
    const subEl = document.getElementById('step-subtitle');
    if (subEl) subEl.textContent = subtitles[step] || '';

    [1, 2, 3].forEach((n) => {
      document.getElementById(`step-panel-${n}`)?.classList.toggle('hidden', n !== step);
      const pill = document.querySelector(`[data-step-indicator="${n}"]`);
      if (!pill) return;
      if (n === step) {
        pill.className =
          'step-pill flex items-center gap-2 px-3 py-2 rounded-xl border text-left transition bg-blue-600 text-white border-blue-600 shadow-sm';
      } else if (n < step) {
        pill.className =
          'step-pill flex items-center gap-2 px-3 py-2 rounded-xl border text-left transition bg-emerald-50 text-emerald-800 border-emerald-200 cursor-pointer';
      } else {
        pill.className =
          'step-pill flex items-center gap-2 px-3 py-2 rounded-xl border text-left transition bg-white text-slate-500 border-slate-200';
      }
    });
  }

  validarPaso1() {
    const nombreEstetica = (document.getElementById('reg-nombre-estetica')?.value || '').trim();
    const nombreSucursal = (document.getElementById('reg-nombre-sucursal')?.value || '').trim();

    if (nombreEstetica.length < 2) {
      this.mostrarError('Ingresa el nombre comercial de tu estética (mínimo 2 caracteres).');
      document.getElementById('reg-nombre-estetica')?.focus();
      return false;
    }
    if (nombreSucursal.length < 2) {
      this.mostrarError('Ingresa el nombre de tu Sucursal Matriz (mínimo 2 caracteres).');
      document.getElementById('reg-nombre-sucursal')?.focus();
      return false;
    }
    return true;
  }

  validarPaso2() {
    const nombreDueno = (document.getElementById('reg-nombre-dueno')?.value || '').trim();
    const email = (document.getElementById('reg-email')?.value || '').trim().toLowerCase();
    const password = document.getElementById('reg-password')?.value || '';
    const confirmPassword = document.getElementById('reg-confirm-password')?.value || '';
    const pin = (document.getElementById('reg-pin')?.value || '').trim();

    if (nombreDueno.length < 2) {
      this.mostrarError('Ingresa el nombre completo del Dueño o Administrador.');
      document.getElementById('reg-nombre-dueno')?.focus();
      return false;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      this.mostrarError('Ingresa un correo electrónico corporativo válido.');
      document.getElementById('reg-email')?.focus();
      return false;
    }
    if (this.emailDisponible === false) {
      this.mostrarError(
        `El correo ${email} ya está registrado en furgo.mx. Inicia sesión o usa otro correo.`,
        true
      );
      document.getElementById('reg-email')?.focus();
      return false;
    }
    if (password.trim().length < 8) {
      this.mostrarError('La contraseña debe tener al menos 8 caracteres.');
      document.getElementById('reg-password')?.focus();
      return false;
    }
    if (password !== confirmPassword) {
      this.mostrarError('Las contraseñas no coinciden. Verifícalas e intenta nuevamente.');
      document.getElementById('reg-confirm-password')?.focus();
      return false;
    }
    if (!/^\d{4,6}$/.test(pin)) {
      this.mostrarError('El PIN de supervisor debe contener entre 4 y 6 dígitos numéricos.');
      document.getElementById('reg-pin')?.focus();
      return false;
    }
    return true;
  }

  validarPaso3() {
    const apertura = document.getElementById('reg-hora-apertura')?.value || '09:00';
    const cierre = document.getElementById('reg-hora-cierre')?.value || '18:00';
    const estilistas = Number(document.getElementById('reg-estilistas')?.value || 0);
    const acepta = Boolean(document.getElementById('reg-acepta-terminos')?.checked);

    if (!apertura || !cierre || cierre <= apertura) {
      this.mostrarError('La hora de cierre debe ser posterior a la hora de apertura.');
      return false;
    }
    if (!Number.isInteger(estilistas) || estilistas < 1 || estilistas > 20) {
      this.mostrarError('La cantidad de estilistas iniciales debe estar entre 1 y 20.');
      return false;
    }
    if (!acepta) {
      this.mostrarError(
        'Debes aceptar los Términos de Servicio y el Aviso de Privacidad para continuar.'
      );
      return false;
    }
    return true;
  }

  actualizarFuerzaPassword(pwd) {
    const bar = document.getElementById('reg-pwd-strength-bar');
    const label = document.getElementById('reg-pwd-strength-label');
    if (!bar || !label) return;

    const val = String(pwd || '');
    let score = 0;
    if (val.length >= 8) score += 1;
    if (/[A-Z]/.test(val) && /[a-z]/.test(val)) score += 1;
    if (/\d/.test(val)) score += 1;
    if (/[^A-Za-z0-9]/.test(val) || val.length >= 12) score += 1;

    const estilos = [
      { w: '0%', cls: 'bg-slate-300', txt: 'Usa al menos 8 caracteres.' },
      { w: '25%', cls: 'bg-amber-500', txt: 'Básica — agrega números o mayúsculas.' },
      { w: '55%', cls: 'bg-blue-500', txt: 'Aceptable — buena base de seguridad.' },
      { w: '80%', cls: 'bg-indigo-600', txt: 'Fuerte — excelente contraseña.' },
      { w: '100%', cls: 'bg-emerald-600', txt: 'Muy fuerte — máxima protección.' },
    ];
    const st = val.length === 0 ? estilos[0] : estilos[Math.min(4, Math.max(1, score))];
    bar.className = `h-full transition-all duration-200 ${st.cls}`;
    bar.style.width = st.w;
    label.textContent = st.txt;
  }

  programarVerificacionEmail() {
    clearTimeout(this._availabilityTimer);
    const emailInput = document.getElementById('reg-email');
    const statusEl = document.getElementById('reg-email-status');
    const email = (emailInput?.value || '').trim().toLowerCase();

    this.emailDisponible = null;
    if (!statusEl) return;

    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      statusEl.textContent = '';
      return;
    }

    statusEl.className = 'text-[11px] font-semibold text-slate-400';
    statusEl.textContent = 'Verificando…';

    this._availabilityTimer = setTimeout(async () => {
      try {
        const res = await this.api.get('/saas/registro/disponibilidad', { email });
        if (res.email_disponible === true) {
          this.emailDisponible = true;
          statusEl.className = 'text-[11px] font-bold text-emerald-600';
          statusEl.innerHTML = '<i class="fa-solid fa-circle-check mr-1"></i>Disponible';
        } else if (res.email_disponible === false) {
          this.emailDisponible = false;
          statusEl.className = 'text-[11px] font-bold text-amber-600';
          statusEl.innerHTML = '<i class="fa-solid fa-triangle-exclamation mr-1"></i>Ya registrado';
        }
      } catch (_) {
        statusEl.textContent = '';
      }
    }, 350);
  }

  guardarSesionAutomatica(res) {
    const org = res.organizacion || {};
    const suc = res.sucursal || {};
    const usr = res.usuario || {};
    const asistencia = res.asistencia || {};

    if (Array.isArray(res.perfiles) && res.perfiles.length) {
      this.session.setPerfiles(res.perfiles);
    }

    const sessionPayload = {
      saas_token: res.token || null,
      organizacion_id: res.organizacion_id || org.id,
      organizacion_nombre: res.organizacion_nombre || org.nombre || 'Organización',
      organizacion_plan: res.plan || org.plan_nombre || org.plan || this.selectedPlan,
      organizacion_estado: res.estado || org.estado || 'Activa',
      cuenta_bloqueada: Boolean(res.cuenta_bloqueada),
      motivo_bloqueo: res.motivo_bloqueo || null,
      sucursal_id: res.sucursal_id || suc.id,
      sucursal_nombre: res.sucursal_nombre || suc.nombre || 'Sucursal Matriz',
      usuario_id: usr.id,
      usuario_nombre: usr.nombre || 'Dueño',
      rol: usr.rol || 'Dueño',
      asistencia_id: asistencia.id || null,
      hora_entrada: asistencia.hora_entrada || new Date().toISOString(),
      is_impersonating: false,
      impersonate_expires_at: null,
      original_admin: null,
    };

    this.session.saveSession(sessionPayload);
  }

  mostrarPantallaExito(res) {
    document.getElementById('registro-steps-header')?.classList.add('hidden');
    document.getElementById('form-registro-self-service')?.classList.add('hidden');
    document.getElementById('registro-loading-state')?.classList.add('hidden');
    document.getElementById('registro-success-state')?.classList.remove('hidden');

    const elapsedMs = Number(res.tiempo_aprovisionamiento_ms || 0);
    const elapsedSec = (elapsedMs / 1000).toFixed(2);
    const slaBadge = document.getElementById('success-sla-badge');
    if (slaBadge) {
      slaBadge.innerHTML = `<i class="fa-solid fa-bolt"></i><span>Aprovisionada en ${elapsedSec} s · Lista para operar</span>`;
    }

    const aprov = res.aprovisionamiento || {};
    const checklistItems = [
      { label: 'Organización creada', ok: Boolean(aprov.organizacion_creada) },
      { label: 'Sucursal Matriz activa', ok: Boolean(aprov.sucursal_creada) },
      { label: 'Usuario Dueño + PIN', ok: Boolean(aprov.usuario_dueno_creado) },
      { label: `${aprov.dias_horario_creados || 7} días de horario`, ok: Number(aprov.dias_horario_creados || 0) >= 7 },
      { label: `${aprov.servicios_base_creados || 3} servicios base`, ok: Number(aprov.servicios_base_creados || 0) >= 1 },
      { label: 'Sesión JWT activa', ok: Boolean(res.token) },
    ];

    const checklistEl = document.getElementById('success-checklist');
    if (checklistEl) {
      checklistEl.innerHTML = checklistItems
        .map(
          (item) => `
          <div class="p-2.5 rounded-xl bg-emerald-50/70 border border-emerald-200 flex items-center gap-2 text-emerald-900 font-semibold">
            <i class="fa-solid fa-circle-check text-emerald-600 shrink-0"></i>
            <span class="truncate">${this.escapeHtml(item.label)}</span>
          </div>
        `
        )
        .join('');
    }

    const cred = res.credenciales_entrega || {};
    const credGrid = document.getElementById('success-credentials-grid');
    if (credGrid) {
      credGrid.innerHTML = `
        <div><span class="text-slate-400 block text-[10px] font-bold uppercase">Estética</span><strong>${this.escapeHtml(cred.organizacion_nombre || res.organizacion_nombre)}</strong></div>
        <div><span class="text-slate-400 block text-[10px] font-bold uppercase">Plan Activo</span><strong>${this.escapeHtml(cred.plan || res.plan)}</strong></div>
        <div><span class="text-slate-400 block text-[10px] font-bold uppercase">Portal</span><strong class="font-mono text-blue-700">${this.escapeHtml(cred.portal_url || res.portal_url)}</strong></div>
        <div><span class="text-slate-400 block text-[10px] font-bold uppercase">Correo Corporativo</span><strong>${this.escapeHtml(cred.email_propietario)}</strong></div>
        <div><span class="text-slate-400 block text-[10px] font-bold uppercase">Sucursal Inicial</span><strong>${this.escapeHtml(cred.sucursal_inicial || res.sucursal_nombre)}</strong></div>
        <div><span class="text-slate-400 block text-[10px] font-bold uppercase">Dueño</span><strong>${this.escapeHtml(cred.usuario_dueno)}</strong></div>
      `;
    }

    this._lastSummaryText = [
      `furgo.mx — Resumen de Alta Self-Service`,
      `Estética: ${cred.organizacion_nombre || res.organizacion_nombre}`,
      `Portal: ${cred.portal_url || res.portal_url}`,
      `Plan: ${cred.plan || res.plan}`,
      `Correo: ${cred.email_propietario}`,
      `Sucursal Matriz: ${cred.sucursal_inicial || res.sucursal_nombre}`,
      `Dueño: ${cred.usuario_dueno}`,
    ].join('\n');
  }

  async enviarRegistro(e) {
    e.preventDefault();
    if (this._isSubmitting) return;

    if (!this.validarPaso1()) {
      this.irAPaso(1);
      return;
    }
    if (!this.validarPaso2()) {
      this.irAPaso(2);
      return;
    }
    if (!this.validarPaso3()) {
      return;
    }

    const payload = {
      nombre_estetica: (document.getElementById('reg-nombre-estetica')?.value || '').trim(),
      nombre_sucursal: (document.getElementById('reg-nombre-sucursal')?.value || 'Sucursal Matriz').trim(),
      direccion_sucursal: (document.getElementById('reg-direccion-sucursal')?.value || '').trim(),
      telefono_sucursal: (document.getElementById('reg-telefono-sucursal')?.value || '').trim(),
      plan: this.selectedPlan,
      nombre_dueno: (document.getElementById('reg-nombre-dueno')?.value || '').trim(),
      email_propietario: (document.getElementById('reg-email')?.value || '').trim().toLowerCase(),
      password: document.getElementById('reg-password')?.value || '',
      confirmar_password: document.getElementById('reg-confirm-password')?.value || '',
      pin_dueno: (document.getElementById('reg-pin')?.value || '').trim(),
      hora_apertura: document.getElementById('reg-hora-apertura')?.value || '09:00',
      hora_cierre: document.getElementById('reg-hora-cierre')?.value || '18:00',
      estilistas_iniciales: Number(document.getElementById('reg-estilistas')?.value || 2),
      acepta_terminos: Boolean(document.getElementById('reg-acepta-terminos')?.checked),
    };

    this._isSubmitting = true;
    this.mostrarError('');
    document.getElementById('form-registro-self-service')?.classList.add('hidden');
    document.getElementById('registro-loading-state')?.classList.remove('hidden');

    try {
      const res = await this.api.post('/saas/registro', payload);
      this.guardarSesionAutomatica(res);
      this.mostrarPantallaExito(res);
      this.notify('¡Estética creada y sesión iniciada!', 'success');
    } catch (err) {
      document.getElementById('registro-loading-state')?.classList.add('hidden');
      document.getElementById('form-registro-self-service')?.classList.remove('hidden');

      const esDuplicado = err?.code === 'EMAIL_ALREADY_REGISTERED' || err?.status === 409;
      if (esDuplicado) {
        this.emailDisponible = false;
        this.irAPaso(2);
      }

      // Extraer mensaje limpio si FastAPI devolvió errores de validación 422
      let msg = err?.message || 'No se pudo completar el registro.';
      if (err?.status === 422 && Array.isArray(err?.data?.detail) && err.data.detail.length) {
        const firstErr = err.data.detail[0];
        msg = firstErr?.msg || msg;
      }

      this.mostrarError(msg, esDuplicado);
      this.notify(msg, 'error');
    } finally {
      this._isSubmitting = false;
    }
  }

  bindEvents() {
    document.getElementById('reg-nombre-estetica')?.addEventListener('input', () => {
      this.actualizarVistaPrevia();
    });

    document.getElementById('reg-email')?.addEventListener('input', () => {
      this.programarVerificacionEmail();
    });

    document.getElementById('reg-password')?.addEventListener('input', (e) => {
      this.actualizarFuerzaPassword(e.target.value);
    });

    document.getElementById('btn-toggle-reg-pwd')?.addEventListener('click', () => {
      const pwdInput = document.getElementById('reg-password');
      const icon = document.querySelector('#btn-toggle-reg-pwd i');
      if (!pwdInput) return;
      const isPwd = pwdInput.type === 'password';
      pwdInput.type = isPwd ? 'text' : 'password';
      if (icon) {
        icon.className = isPwd ? 'fa-solid fa-eye-slash' : 'fa-solid fa-eye';
      }
    });

    // Solo dígitos en el PIN
    document.getElementById('reg-pin')?.addEventListener('input', (e) => {
      e.target.value = String(e.target.value || '').replace(/\D/g, '').slice(0, 6);
    });

    // Navegación del wizard
    document.getElementById('btn-step-1-next')?.addEventListener('click', () => {
      if (this.validarPaso1()) this.irAPaso(2);
    });
    document.getElementById('btn-step-2-back')?.addEventListener('click', () => this.irAPaso(1));
    document.getElementById('btn-step-2-next')?.addEventListener('click', () => {
      if (this.validarPaso2()) this.irAPaso(3);
    });
    document.getElementById('btn-step-3-back')?.addEventListener('click', () => this.irAPaso(2));

    document.querySelectorAll('[data-step-indicator]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const target = Number(btn.getAttribute('data-step-indicator'));
        if (target < this.currentStep) {
          this.irAPaso(target);
        }
      });
    });

    document
      .getElementById('form-registro-self-service')
      ?.addEventListener('submit', (e) => this.enviarRegistro(e));

    // Modal de Términos
    const modalTerminos = document.getElementById('modal-terminos');
    document.getElementById('btn-open-terminos')?.addEventListener('click', () => {
      modalTerminos?.classList.remove('hidden');
    });
    document.getElementById('btn-close-terminos')?.addEventListener('click', () => {
      modalTerminos?.classList.add('hidden');
    });
    document.getElementById('btn-accept-terminos-modal')?.addEventListener('click', () => {
      const cb = document.getElementById('reg-acepta-terminos');
      if (cb) cb.checked = true;
      modalTerminos?.classList.add('hidden');
    });

    // Botones de pantalla de éxito
    document.getElementById('btn-entrar-panel')?.addEventListener('click', () => {
      window.location.href = './index.html';
    });

    document.getElementById('btn-copy-summary')?.addEventListener('click', async () => {
      if (!this._lastSummaryText) return;
      try {
        await navigator.clipboard.writeText(this._lastSummaryText);
        this.notify('Resumen copiado al portapapeles.', 'success');
      } catch (_) {
        this.notify('No se pudo copiar automáticamente.', 'warning');
      }
    });
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const app = new RegistroApp();
  app.init();
});
