/**
 * SuperAdminApp.js
 * Controlador POO para la Consola Maestra de furgo.mx (/superadmin.html).
 * Permite:
 * - Login Maestro Super Admin
 * - Visualización de MRR/ARR y métricas globales
 * - Onboarding 1-Click de nuevos clientes furgo.mx (Organización + Sucursal + Usuario PIN + Agenda)
 * - Gestión de planes, cuotas, expansión de sucursales y Kill-Switch (Activa/Suspendida)
 */
import { ApiClient } from './core/ApiClient.js?v=0.9.9';
import { escapeHtml } from './core/sanitize.js?v=1.0.0';

export class SuperAdminApp {
  static STORAGE_KEY = 'furgo_superadmin_session_v1';

  static PLAN_LIMITS = {
    'Freemium': { max_sucursales: 1, max_usuarios: 2, max_clientes: 100 },
    'Básico': { max_sucursales: 1, max_usuarios: 5, max_clientes: 500 },
    'Pro': { max_sucursales: 5, max_usuarios: 25, max_clientes: 5000 },
    'Enterprise': { max_sucursales: 20, max_usuarios: 100, max_clientes: 50000 },
  };

  constructor() {
    this.api = new ApiClient();
    this.api.setSuperAdminTokenProvider(() => this.getSuperAdminToken());
    this.organizaciones = [];
    this.chartMrr = null;
    this.selectedOrgId = null;
    this.catalogo = null;
    this.filtros = {
      plan: 'todos',
      estado: 'todos',
      busqueda: '',
    };
  }

  init() {
    this.bindEvents();
    if (this.isAuthenticated()) {
      this.mostrarConsola();
    } else {
      this.mostrarLogin();
    }
  }

  isAuthenticated() {
    return Boolean(this.getSuperAdminToken());
  }

  getSuperAdminToken() {
    try {
      const raw = sessionStorage.getItem(SuperAdminApp.STORAGE_KEY);
      if (!raw) return '';
      const parsed = JSON.parse(raw);
      return parsed?.token || '';
    } catch {
      return '';
    }
  }

  notify(message, type = 'info') {
    const container = document.getElementById('sa-toast-container');
    if (!container) return;

    const palette = {
      success: 'bg-emerald-600 text-white',
      error: 'bg-red-600 text-white',
      warning: 'bg-amber-500 text-white',
      info: 'bg-indigo-600 text-white',
    };

    const toast = document.createElement('div');
    toast.className = `px-4 py-3 rounded-xl shadow-lg text-xs font-semibold flex items-center gap-2 ${
      palette[type] || palette.info
    }`;
    toast.innerHTML = `<i class="fa-solid fa-crown"></i><span>${escapeHtml(message)}</span>`;
    container.appendChild(toast);

    setTimeout(() => toast.remove(), 4000);
  }

  bindEvents() {
    // Login Maestro
    document.getElementById('form-sa-login')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      await this.ejecutarLogin();
    });

    // Logout
    document.getElementById('btn-sa-logout')?.addEventListener('click', () => {
      sessionStorage.removeItem(SuperAdminApp.STORAGE_KEY);
      this.mostrarLogin();
    });

    // Colapsar barra lateral
    document.getElementById('btn-sa-toggle-sidebar')?.addEventListener('click', () => {
      document.getElementById('sidebar')?.classList.toggle('collapsed');
    });

    // Navegación de pestañas
    document.querySelectorAll('[data-sa-tab]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const target = btn.getAttribute('data-sa-tab');
        if (target) this.switchTab(target);
      });
    });

    document.getElementById('btn-sa-ir-onboarding')?.addEventListener('click', () => {
      this.switchTab('onboarding');
    });

    document.getElementById('btn-sa-refresh')?.addEventListener('click', () => {
      this.cargarDashboard();
    });

    document.getElementById('btn-sa-seed-freemium')?.addEventListener('click', async () => {
      await this.crearFreemiumsDemo();
    });

    document.getElementById('btn-sa-reload-catalogo')?.addEventListener('click', async () => {
      await this.cargarCatalogoPlanes();
      this.notify('Catálogo de planes y add-ons actualizado.', 'info');
    });

    // Botón desplegable de filtros (Plan, Estado y búsqueda)
    document.getElementById('btn-sa-toggle-filtros')?.addEventListener('click', () => {
      const panel = document.getElementById('sa-filtros-panel');
      const btn = document.getElementById('btn-sa-toggle-filtros');
      if (!panel) return;
      const abierto = panel.classList.toggle('hidden') === false;
      if (btn) btn.setAttribute('aria-expanded', String(abierto));
    });

    document.querySelectorAll('[data-sa-filter-plan]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.filtros.plan = btn.getAttribute('data-sa-filter-plan') || 'todos';
        this.aplicarFiltrosOrganizaciones();
      });
    });

    document.querySelectorAll('[data-sa-filter-estado]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.filtros.estado = btn.getAttribute('data-sa-filter-estado') || 'todos';
        this.aplicarFiltrosOrganizaciones();
      });
    });

    document.getElementById('sa-filter-search')?.addEventListener('input', (e) => {
      this.filtros.busqueda = String(e.target.value || '').trim().toLowerCase();
      this.aplicarFiltrosOrganizaciones();
    });

    document.getElementById('btn-sa-limpiar-filtros')?.addEventListener('click', () => {
      this.limpiarFiltrosOrganizaciones();
    });

    // Auto-ajustar límites al cambiar Plan en Onboarding
    document.getElementById('ob-plan')?.addEventListener('change', (e) => {
      const lim = SuperAdminApp.PLAN_LIMITS[e.target.value];
      if (lim) {
        document.getElementById('ob-max-suc').value = lim.max_sucursales;
        document.getElementById('ob-max-usr').value = lim.max_usuarios;
        document.getElementById('ob-max-cli').value = lim.max_clientes;
      }
    });

    // Auto-ajustar límites al cambiar Plan en Edición
    document.getElementById('edit-org-plan')?.addEventListener('change', (e) => {
      const lim = SuperAdminApp.PLAN_LIMITS[e.target.value];
      if (lim) {
        document.getElementById('edit-org-max-suc').value = lim.max_sucursales;
        document.getElementById('edit-org-max-usr').value = lim.max_usuarios;
        document.getElementById('edit-org-max-cli').value = lim.max_clientes;
      }
    });

    // Onboarding 1-Click submit
    document.getElementById('form-sa-onboarding')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      await this.ejecutarOnboarding();
    });

    // Selector de organización en pestaña Gestión
    document.getElementById('tenant-manage-select')?.addEventListener('change', (e) => {
      this.seleccionarOrganizacionParaEdicion(e.target.value);
    });

    // Impersonate desde la pestaña Gestión de Clientes
    document.getElementById('btn-sa-impersonate-selected')?.addEventListener('click', async () => {
      const targetId =
        document.getElementById('tenant-manage-select')?.value || this.selectedOrgId;
      await this.impersonateOrganizacion(targetId);
    });

    // Guardar edición de suscripción
    document.getElementById('form-sa-editar-tenant')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      await this.guardarEdicionTenant();
    });

    // Agregar nueva sucursal a tenant
    document.getElementById('form-sa-nueva-sucursal')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      await this.agregarSucursalTenant();
    });
  }

  async ejecutarLogin() {
    const email = document.getElementById('sa-login-email')?.value.trim();
    const password = document.getElementById('sa-login-password')?.value.trim();

    try {
      const res = await this.api.post('/superadmin/login', { email, password });
      sessionStorage.setItem(SuperAdminApp.STORAGE_KEY, JSON.stringify(res));
      this.notify(res.mensaje || 'Acceso Super Admin concedido', 'success');
      await this.mostrarConsola();
    } catch (err) {
      this.notify(err.message || 'Credenciales incorrectas', 'error');
    }
  }

  mostrarLogin() {
    document.getElementById('sa-login-screen')?.classList.remove('hidden');
    document.getElementById('sa-app-shell')?.classList.add('hidden');
  }

  async mostrarConsola() {
    document.getElementById('sa-login-screen')?.classList.add('hidden');
    document.getElementById('sa-app-shell')?.classList.remove('hidden');
    await Promise.all([this.cargarDashboard(), this.cargarCatalogoPlanes()]);
  }

  switchTab(tabName) {
    document.querySelectorAll('[data-sa-tab]').forEach((btn) => {
      btn.classList.toggle('active', btn.getAttribute('data-sa-tab') === tabName);
    });

    document.querySelectorAll('.sa-tab-view').forEach((sec) => {
      sec.classList.toggle('hidden', sec.id !== `sa-view-${tabName}`);
    });

    if (tabName === 'catalogo') {
      this.cargarCatalogoPlanes();
    }
  }

  formatCurrency(val) {
    return new Intl.NumberFormat('es-MX', {
      style: 'currency',
      currency: 'MXN',
    }).format(Number(val || 0));
  }

  async cargarDashboard() {
    try {
      const data = await this.api.get('/superadmin/dashboard');
      this.organizaciones = data.organizaciones || [];

      this.renderKpis(data.kpis || {});
      this.renderChartMrr(data.graficas?.mrr_por_plan || {});
      this.actualizarContadoresFiltros();
      this.aplicarFiltrosOrganizaciones();
      this.poblarSelectorEdicion(this.organizaciones);
      this.renderAuditoria(data.bitacora_global || []);
    } catch (err) {
      if (err?.status === 401) {
        sessionStorage.removeItem(SuperAdminApp.STORAGE_KEY);
        this.mostrarLogin();
        this.notify('Tu sesión de Super Admin expiró. Inicia sesión nuevamente.', 'warning');
        return;
      }
      this.notify(`Error al cargar datos globales: ${err.message}`, 'error');
    }
  }

  static normalizarTexto(val) {
    return String(val || '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .trim()
      .toLowerCase();
  }

  obtenerOrganizacionesFiltradas() {
    const planFiltro = SuperAdminApp.normalizarTexto(this.filtros.plan || 'todos');
    const estadoFiltro = SuperAdminApp.normalizarTexto(this.filtros.estado || 'todos');
    const busqueda = SuperAdminApp.normalizarTexto(this.filtros.busqueda || '');

    return (this.organizaciones || []).filter((o) => {
      const planOrg = SuperAdminApp.normalizarTexto(o.plan || 'Pro');
      const estadoOrg = SuperAdminApp.normalizarTexto(o.estado || 'Activa');

      if (planFiltro !== 'todos' && planOrg !== planFiltro) {
        return false;
      }
      if (estadoFiltro === 'activa' && estadoOrg !== 'activa') {
        return false;
      }
      if (estadoFiltro === 'suspendida' && estadoOrg === 'activa') {
        return false;
      }
      if (busqueda) {
        const hayNombre = SuperAdminApp.normalizarTexto(o.nombre).includes(busqueda);
        const hayEmail = SuperAdminApp.normalizarTexto(o.email_propietario).includes(busqueda);
        if (!hayNombre && !hayEmail) return false;
      }
      return true;
    });
  }

  actualizarContadoresFiltros() {
    const orgs = this.organizaciones || [];
    const conteoPlanes = { freemium: 0, basico: 0, pro: 0, enterprise: 0 };
    let activas = 0;
    let suspendidas = 0;

    orgs.forEach((o) => {
      const p = SuperAdminApp.normalizarTexto(o.plan || 'Pro');
      if (Object.prototype.hasOwnProperty.call(conteoPlanes, p)) {
        conteoPlanes[p] += 1;
      }
      const esActiva = SuperAdminApp.normalizarTexto(o.estado || 'Activa') === 'activa';
      if (esActiva) activas += 1;
      else suspendidas += 1;
    });

    document.querySelectorAll('[data-count-plan]').forEach((el) => {
      const key = SuperAdminApp.normalizarTexto(el.getAttribute('data-count-plan'));
      el.textContent = `(${conteoPlanes[key] ?? 0})`;
    });
    document.querySelectorAll('[data-count-estado]').forEach((el) => {
      const key = SuperAdminApp.normalizarTexto(el.getAttribute('data-count-estado'));
      el.textContent = `(${key === 'activa' ? activas : suspendidas})`;
    });
  }

  aplicarFiltrosOrganizaciones() {
    const filtradas = this.obtenerOrganizacionesFiltradas();
    const total = (this.organizaciones || []).length;

    const countEl = document.getElementById('sa-orgs-count');
    if (countEl) {
      countEl.textContent = `${filtradas.length} de ${total}`;
    }

    let activos = 0;
    if (this.filtros.plan !== 'todos') activos += 1;
    if (this.filtros.estado !== 'todos') activos += 1;
    if (this.filtros.busqueda) activos += 1;

    const badgeEl = document.getElementById('sa-filtros-badge');
    if (badgeEl) {
      badgeEl.textContent = String(activos);
      badgeEl.classList.toggle('hidden', activos === 0);
    }

    const btnLimpiar = document.getElementById('btn-sa-limpiar-filtros');
    if (btnLimpiar) {
      btnLimpiar.classList.toggle('hidden', activos === 0);
    }

    document.querySelectorAll('[data-sa-filter-plan]').forEach((btn) => {
      const val = btn.getAttribute('data-sa-filter-plan');
      const isSelected = val === this.filtros.plan;
      btn.classList.toggle('bg-indigo-600', isSelected);
      btn.classList.toggle('text-white', isSelected);
      btn.classList.toggle('border-indigo-600', isSelected);
      btn.classList.toggle('bg-white', !isSelected);
      btn.classList.toggle('text-slate-700', !isSelected);
      btn.classList.toggle('border-slate-200', !isSelected);
    });

    document.querySelectorAll('[data-sa-filter-estado]').forEach((btn) => {
      const val = btn.getAttribute('data-sa-filter-estado');
      const isSelected = val === this.filtros.estado;
      btn.classList.toggle('bg-indigo-600', isSelected);
      btn.classList.toggle('text-white', isSelected);
      btn.classList.toggle('border-indigo-600', isSelected);
      btn.classList.toggle('bg-white', !isSelected);
      btn.classList.toggle('text-slate-700', !isSelected);
      btn.classList.toggle('border-slate-200', !isSelected);
    });

    this.renderOrgsTable(filtradas);
  }

  limpiarFiltrosOrganizaciones() {
    this.filtros = { plan: 'todos', estado: 'todos', busqueda: '' };
    const searchInput = document.getElementById('sa-filter-search');
    if (searchInput) searchInput.value = '';
    this.aplicarFiltrosOrganizaciones();
  }

  async crearFreemiumsDemo() {
    const btn = document.getElementById('btn-sa-seed-freemium');
    if (btn) btn.disabled = true;
    try {
      const res = await this.api.post('/superadmin/seed-freemium-demo', {});
      this.notify(res.mensaje || 'Estéticas Freemium demo listas.', 'success');
      await this.cargarDashboard();
      // Abrir filtros y seleccionar Freemium para encontrarlas al instante
      const panel = document.getElementById('sa-filtros-panel');
      const toggleBtn = document.getElementById('btn-sa-toggle-filtros');
      if (panel) panel.classList.remove('hidden');
      if (toggleBtn) toggleBtn.setAttribute('aria-expanded', 'true');
      this.filtros.plan = 'Freemium';
      this.filtros.estado = 'todos';
      this.aplicarFiltrosOrganizaciones();
    } catch (err) {
      this.notify(err.message || 'No se pudieron crear las estéticas Freemium demo.', 'error');
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  renderKpis(kpis) {
    const setText = (id, text) => {
      const el = document.getElementById(id);
      if (el) el.textContent = text;
    };

    setText('sa-kpi-mrr', this.formatCurrency(kpis.mrr_estimado));
    setText('sa-kpi-arr', `ARR Anual: ${this.formatCurrency(kpis.arr_estimado)}`);
    setText('sa-kpi-orgs-total', String(kpis.total_organizaciones ?? 0));
    setText(
      'sa-kpi-orgs-detalle',
      `${kpis.organizaciones_activas ?? 0} activas · ${kpis.organizaciones_suspendidas ?? 0} suspendidas`
    );
    setText('sa-kpi-sucursales', `${kpis.total_sucursales ?? 0} sucursales`);
    setText('sa-kpi-usuarios', `${kpis.total_usuarios ?? 0} colaboradores activos`);
    setText('sa-kpi-mascotas', `${kpis.total_mascotas ?? 0} mascotas`);
    setText(
      'sa-kpi-citas',
      `${kpis.total_clientes ?? 0} clientes · ${kpis.total_citas ?? 0} citas`
    );
  }

  renderChartMrr(mrrPorPlan) {
    if (typeof window.Chart === 'undefined') return;
    const ctx = document.getElementById('sa-chart-mrr-plan');
    if (!ctx) return;

    if (this.chartMrr) this.chartMrr.destroy();

    const labels = Object.keys(mrrPorPlan);
    const values = Object.values(mrrPorPlan);

    this.chartMrr = new window.Chart(ctx, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          {
            label: 'MRR ($ MXN)',
            data: values,
            backgroundColor: ['#10b981', '#0ea5e9', '#6366f1', '#9333ea'],
            borderRadius: 8,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true } },
      },
    });
  }

  renderOrgsTable(orgs) {
    const tbody = document.getElementById('sa-orgs-tbody');
    if (!tbody) return;

    if (!orgs.length) {
      const hayFiltros =
        this.filtros.plan !== 'todos' ||
        this.filtros.estado !== 'todos' ||
        Boolean(this.filtros.busqueda);
      const esFiltroFreemium =
        SuperAdminApp.normalizarTexto(this.filtros.plan) === 'freemium';

      tbody.innerHTML = `
        <tr>
          <td colspan="5" class="py-7 px-3 text-center text-slate-500 text-xs space-y-2.5">
            <p class="font-semibold">${
              hayFiltros
                ? 'No hay organizaciones que coincidan con los filtros seleccionados.'
                : 'No hay organizaciones registradas.'
            }</p>
            <div class="flex flex-wrap items-center justify-center gap-2">
              ${
                esFiltroFreemium
                  ? `<button type="button" id="btn-sa-empty-seed-freemium"
                      class="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-[11px] transition cursor-pointer">
                      <i class="fa-solid fa-flask mr-1"></i>Crear 2 Freemium Demo ahora
                    </button>`
                  : ''
              }
              ${
                hayFiltros
                  ? `<button type="button" id="btn-sa-empty-clear-filters"
                      class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-[11px] transition cursor-pointer">
                      Limpiar filtros
                    </button>`
                  : ''
              }
            </div>
          </td>
        </tr>`;

      document.getElementById('btn-sa-empty-clear-filters')?.addEventListener('click', () => {
        this.limpiarFiltrosOrganizaciones();
      });
      document.getElementById('btn-sa-empty-seed-freemium')?.addEventListener('click', async () => {
        await this.crearFreemiumsDemo();
      });
      return;
    }

    const planBadgeCls = (plan) => {
      const norm = SuperAdminApp.normalizarTexto(plan);
      if (norm === 'freemium') return 'bg-emerald-100 text-emerald-800';
      if (norm === 'basico') return 'bg-sky-100 text-sky-800';
      if (norm === 'enterprise') return 'bg-purple-100 text-purple-800';
      return 'bg-indigo-100 text-indigo-800';
    };

    tbody.innerHTML = orgs
      .map((o) => {
        const u = o.uso || {};
        const esActiva = String(o.estado || 'Activa').toLowerCase() === 'activa';
        const badgeEstado = esActiva
          ? 'bg-emerald-100 text-emerald-700'
          : 'bg-amber-100 text-amber-800';

        return `
          <tr class="border-b border-slate-100 hover:bg-slate-50 text-xs">
            <td class="py-2.5 px-2">
              <div class="font-bold text-slate-900">${escapeHtml(o.nombre)}</div>
              <div class="text-[11px] text-slate-500">${escapeHtml(o.email_propietario || 'Sin correo asignado')}</div>
            </td>
            <td class="py-2.5 px-2">
              <span class="px-2 py-0.5 rounded font-bold text-[11px] ${planBadgeCls(o.plan)}">${escapeHtml(o.plan)}</span>
              <div class="text-[11px] text-slate-500 mt-0.5">$${Number(o.precio_mensual || 0)}/mes</div>
            </td>
            <td class="py-2.5 px-2 text-[11px] text-slate-600">
              <div><strong>Suc:</strong> ${Number(u.sucursales_usadas || 0)}/${Number(u.max_sucursales || 0)}</div>
              <div><strong>Usr:</strong> ${Number(u.usuarios_usados || 0)}/${Number(u.max_usuarios || 0)} · <strong>Cli:</strong> ${Number(u.clientes_usados || 0)}/${Number(u.max_clientes || 0)}</div>
            </td>
            <td class="py-2.5 px-2">
              <span class="px-2 py-0.5 rounded-full text-[11px] font-bold ${badgeEstado}">
                ${escapeHtml(o.estado || 'Activa')}
              </span>
            </td>
            <td class="py-2.5 px-2 text-right space-x-1 whitespace-nowrap">
              <button type="button" data-impersonate-org="${escapeHtml(o.id)}"
                class="btn-sa-impersonate px-2.5 py-1 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-bold text-[11px] shadow-2xs transition cursor-pointer"
                title="Ingresar directamente al panel de esta empresa sin credenciales">
                <i class="fa-solid fa-user-secret mr-1"></i>Impersonate
              </button>
              <button type="button" data-manage-org="${o.id}"
                class="btn-sa-manage px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-[11px] cursor-pointer">
                <i class="fa-solid fa-pen-to-square mr-1"></i>Gestionar
              </button>
              <button type="button" data-toggle-org="${o.id}"
                class="btn-sa-toggle px-2.5 py-1 rounded-lg ${
                  esActiva
                    ? 'bg-amber-50 hover:bg-amber-100 text-amber-800'
                    : 'bg-emerald-50 hover:bg-emerald-100 text-emerald-700'
                } font-bold text-[11px] cursor-pointer">
                <i class="fa-solid ${esActiva ? 'fa-ban' : 'fa-circle-check'} mr-1"></i>${
                  esActiva ? 'Suspender' : 'Activar'
                }
              </button>
            </td>
          </tr>`;
      })
      .join('');

    tbody.querySelectorAll('.btn-sa-impersonate').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const orgId = btn.getAttribute('data-impersonate-org');
        await this.impersonateOrganizacion(orgId);
      });
    });

    tbody.querySelectorAll('.btn-sa-toggle').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const orgId = btn.getAttribute('data-toggle-org');
        await this.toggleEstadoOrganizacion(orgId);
      });
    });

    tbody.querySelectorAll('.btn-sa-manage').forEach((btn) => {
      btn.addEventListener('click', () => {
        const orgId = btn.getAttribute('data-manage-org');
        this.seleccionarOrganizacionParaEdicion(orgId);
        this.switchTab('tenants');
      });
    });
  }

  async impersonateOrganizacion(orgId, sucursalId = null) {
    if (!orgId) {
      this.notify('Selecciona primero una organización para hacer Impersonate.', 'warning');
      return;
    }

    try {
      const res = await this.api.post(
        `/superadmin/organizaciones/${orgId}/impersonate`,
        sucursalId ? { sucursal_id: sucursalId } : {}
      );

      const org = res.organizacion || {};
      const suc = res.sucursal || {};
      const usr = res.usuario || {};
      const token = res.token || '';

      const estadoOrg = res.estado || org.estado || 'Activa';
      const cuentaBloqueada = Boolean(
        res.cuenta_bloqueada ||
          org.cuenta_bloqueada ||
          String(estadoOrg).trim().toLowerCase() !== 'activa'
      );

      const sessionPayload = {
        saas_token: token || null,
        organizacion_id: res.organizacion_id || org.id,
        organizacion_nombre: res.organizacion_nombre || org.nombre || 'Organización',
        organizacion_plan: res.plan || org.plan_nombre || org.plan || 'Pro',
        organizacion_estado: estadoOrg,
        cuenta_bloqueada: cuentaBloqueada,
        motivo_bloqueo:
          res.motivo_bloqueo || org.motivo_bloqueo || (cuentaBloqueada ? 'Falta de pago' : null),
        sucursal_id: res.sucursal_id || suc.id,
        sucursal_nombre: res.sucursal_nombre || suc.nombre || 'Sucursal Matriz',
        usuario_id: usr.id || org.id,
        usuario_nombre: usr.nombre || 'Dueño',
        rol: usr.rol || 'Dueño',
        asistencia_id: null,
        hora_entrada: new Date().toISOString(),
        is_impersonating: false,
        original_admin: null,
        superadmin_impersonating: true,
        superadmin_return_url: './superadmin.html',
      };

      sessionStorage.setItem('furgo_session_v1', JSON.stringify(sessionPayload));
      if (token) {
        sessionStorage.setItem('saas_token', String(token));
      } else {
        sessionStorage.removeItem('saas_token');
      }
      if (Array.isArray(res.perfiles) && res.perfiles.length) {
        try {
          localStorage.setItem('furgo_perfiles_permisos_v2', JSON.stringify(res.perfiles));
        } catch (_) {}
      }

      this.notify(
        `Entrando a ${sessionPayload.organizacion_nombre} (${sessionPayload.sucursal_nombre})...`,
        'success'
      );
      window.location.href = './index.html';
    } catch (err) {
      this.notify(`No se pudo iniciar Impersonate: ${err.message}`, 'error');
    }
  }

  async toggleEstadoOrganizacion(orgId) {
    try {
      const res = await this.api.post(`/superadmin/organizaciones/${orgId}/toggle-estado`);
      this.notify(res.mensaje, 'info');
      await this.cargarDashboard();
    } catch (err) {
      this.notify(err.message, 'error');
    }
  }

  async ejecutarOnboarding() {
    const payload = {
      nombre: document.getElementById('ob-nombre')?.value.trim(),
      plan: document.getElementById('ob-plan')?.value || 'Pro',
      max_sucursales: Number(document.getElementById('ob-max-suc')?.value || 5),
      max_usuarios: Number(document.getElementById('ob-max-usr')?.value || 25),
      max_clientes: Number(document.getElementById('ob-max-cli')?.value || 5000),
      email_propietario: document.getElementById('ob-email')?.value.trim(),
      password_propietario: document.getElementById('ob-password')?.value.trim() || 'admin1234',
      nombre_sucursal_inicial:
        document.getElementById('ob-sucursal-nombre')?.value.trim() || 'Sucursal Matriz',
      direccion_sucursal: document.getElementById('ob-sucursal-dir')?.value.trim() || '',
      telefono_sucursal: document.getElementById('ob-sucursal-tel')?.value.trim() || '',
      nombre_dueno_inicial:
        document.getElementById('ob-dueno-nombre')?.value.trim() || 'Administrador Principal',
      pin_dueno_inicial: document.getElementById('ob-dueno-pin')?.value.trim() || '1234',
    };

    try {
      const res = await this.api.post('/superadmin/organizaciones', payload);
      const cred = res.credenciales_entrega || {};
      const box = document.getElementById('ob-credenciales-box');
      if (box) {
        box.innerHTML = `
          <div class="text-emerald-400 font-bold mb-1">✓ CLIENTE APROVISIONADO</div>
          <div><span class="text-slate-400">Empresa:</span> ${cred.organizacion_nombre} (${cred.plan})</div>
          ${cred.portal_url ? `<div><span class="text-slate-400">Portal:</span> <span class="text-indigo-300">${cred.portal_url}</span></div>` : ''}
          <div><span class="text-slate-400">Correo furgo.mx:</span> ${cred.email_propietario}</div>
          <div><span class="text-slate-400">Contraseña:</span> ${cred.password_propietario}</div>
          <div><span class="text-slate-400">Sucursal:</span> ${cred.sucursal_inicial}</div>
          <div><span class="text-slate-400">Usuario Dueño:</span> ${cred.usuario_dueno}</div>
          <div><span class="text-slate-400">PIN Operativo:</span> <span class="text-amber-300 font-bold">${cred.pin_dueno}</span></div>
        `;
      }
      this.notify(res.mensaje, 'success');
      document.getElementById('form-sa-onboarding')?.reset();
      await this.cargarDashboard();
    } catch (err) {
      this.notify(`Error en Onboarding: ${err.message}`, 'error');
    }
  }

  poblarSelectorEdicion(orgs) {
    const select = document.getElementById('tenant-manage-select');
    if (!select) return;

    select.innerHTML = orgs
      .map((o) => `<option value="${o.id}">${o.nombre} (${o.plan} — ${o.estado})</option>`)
      .join('');

    if (orgs.length) {
      const targetId =
        this.selectedOrgId && orgs.some((o) => o.id === this.selectedOrgId)
          ? this.selectedOrgId
          : orgs[0].id;
      select.value = targetId;
      this.seleccionarOrganizacionParaEdicion(targetId);
    }
  }

  seleccionarOrganizacionParaEdicion(orgId) {
    this.selectedOrgId = orgId;
    const select = document.getElementById('tenant-manage-select');
    if (select && select.value !== orgId) select.value = orgId;

    const org = this.organizaciones.find((o) => o.id === orgId);
    if (!org) return;

    document.getElementById('edit-org-nombre').value = org.nombre || '';
    document.getElementById('edit-org-estado').value = org.estado || 'Activa';
    document.getElementById('edit-org-plan').value = org.plan || 'Pro';
    document.getElementById('edit-org-max-suc').value = org.max_sucursales ?? 5;
    document.getElementById('edit-org-max-usr').value = org.max_usuarios ?? 25;
    document.getElementById('edit-org-max-cli').value = org.max_clientes ?? 5000;
    document.getElementById('edit-org-email').value = org.email_propietario || '';
    document.getElementById('edit-org-password').value = '';

    const sucsContainer = document.getElementById('tenant-sucursales-lista');
    if (sucsContainer) {
      const sucs = org.sucursales || [];
      sucsContainer.innerHTML = sucs.length
        ? sucs
            .map(
              (s) => `
              <div class="p-2 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between gap-2 text-xs">
                <div class="min-w-0">
                  <span class="font-bold text-slate-800">${s.nombre}</span>
                  <span class="text-slate-500 ml-1">${s.direccion || ''}</span>
                </div>
                <div class="flex items-center gap-1.5 shrink-0">
                  <span class="px-2 py-0.5 rounded bg-emerald-100 text-emerald-700 font-semibold text-[10px]">
                    ${s.activa ? 'Activa' : 'Inactiva'}
                  </span>
                  <button type="button" data-impersonate-org="${org.id}" data-impersonate-suc="${s.id}"
                    class="btn-sa-impersonate-sucursal px-2 py-0.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white font-bold text-[10px] transition cursor-pointer"
                    title="Entrar directamente a esta sucursal">
                    <i class="fa-solid fa-user-secret mr-0.5"></i>Entrar
                  </button>
                </div>
              </div>`
            )
            .join('')
        : `<p class="text-xs text-slate-400">Sin sucursales registradas.</p>`;

      sucsContainer.querySelectorAll('.btn-sa-impersonate-sucursal').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const targetOrg = btn.getAttribute('data-impersonate-org');
          const targetSuc = btn.getAttribute('data-impersonate-suc');
          await this.impersonateOrganizacion(targetOrg, targetSuc);
        });
      });
    }
  }

  async guardarEdicionTenant() {
    if (!this.selectedOrgId) return;

    const payload = {
      nombre: document.getElementById('edit-org-nombre')?.value.trim(),
      estado: document.getElementById('edit-org-estado')?.value,
      plan: document.getElementById('edit-org-plan')?.value,
      max_sucursales: Number(document.getElementById('edit-org-max-suc')?.value || 1),
      max_usuarios: Number(document.getElementById('edit-org-max-usr')?.value || 5),
      max_clientes: Number(document.getElementById('edit-org-max-cli')?.value || 500),
      email_propietario: document.getElementById('edit-org-email')?.value.trim(),
    };
    const pwd = document.getElementById('edit-org-password')?.value.trim();
    if (pwd) payload.password_propietario = pwd;

    try {
      const res = await this.api.put(
        `/superadmin/organizaciones/${this.selectedOrgId}`,
        payload
      );
      this.notify(res.mensaje, 'success');
      await this.cargarDashboard();
    } catch (err) {
      this.notify(`Error al actualizar organización: ${err.message}`, 'error');
    }
  }

  async agregarSucursalTenant() {
    if (!this.selectedOrgId) return;

    const payload = {
      nombre: document.getElementById('add-suc-nombre')?.value.trim(),
      direccion: document.getElementById('add-suc-dir')?.value.trim(),
      telefono: document.getElementById('add-suc-tel')?.value.trim(),
      nombre_encargado:
        document.getElementById('add-suc-encargado')?.value.trim() || 'Encargado',
      pin_encargado: document.getElementById('add-suc-pin')?.value.trim() || '1234',
    };

    try {
      const res = await this.api.post(
        `/superadmin/organizaciones/${this.selectedOrgId}/sucursales`,
        payload
      );
      this.notify(res.mensaje, 'success');
      document.getElementById('form-sa-nueva-sucursal')?.reset();
      await this.cargarDashboard();
    } catch (err) {
      this.notify(err.message, 'error');
    }
  }

  renderAuditoria(eventos) {
    const tbody = document.getElementById('sa-auditoria-tbody');
    if (!tbody) return;

    if (!eventos.length) {
      tbody.innerHTML = `<tr><td colspan="4" class="py-6 text-center text-slate-400 text-xs">Sin eventos en bitácora global.</td></tr>`;
      return;
    }

    tbody.innerHTML = eventos
      .map((ev) => {
        const fechaFmt = ev.fecha
          ? new Date(ev.fecha).toLocaleString('es-MX', {
              dateStyle: 'short',
              timeStyle: 'short',
            })
          : '-';
        return `
          <tr class="border-b border-slate-100 text-xs">
            <td class="py-2 px-3 text-slate-500 whitespace-nowrap">${escapeHtml(fechaFmt)}</td>
            <td class="py-2 px-3 font-semibold text-slate-800">${escapeHtml(ev.usuario_nombre)} (${escapeHtml(ev.rol)})</td>
            <td class="py-2 px-3">
              <span class="px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 font-mono text-[11px]">${escapeHtml(ev.accion)}</span>
            </td>
            <td class="py-2 px-3 text-slate-600">${escapeHtml(ev.detalle || '-')}</td>
          </tr>`;
      })
      .join('');
  }

  async cargarCatalogoPlanes() {
    try {
      const data = await this.api.get('/superadmin/catalogo-planes');
      this.catalogo = data;

      // Mantener sincronizados los límites rápidos del selector de Onboarding/Edición
      (data.planes || []).forEach((p) => {
        SuperAdminApp.PLAN_LIMITS[p.nombre] = {
          max_sucursales: Number(p.max_sucursales || 1),
          max_usuarios: Number(p.max_usuarios || 2),
          max_clientes: Number(p.max_clientes || 100),
        };
      });

      this.renderCatalogoPlanes(data);
    } catch (err) {
      this.notify(`No se pudo cargar el catálogo de planes: ${err.message}`, 'warning');
    }
  }

  renderCatalogoPlanes(data) {
    const origenBadge = document.getElementById('sa-catalogo-origen-badge');
    const fallbackAlert = document.getElementById('sa-catalogo-fallback-alert');
    const planesGrid = document.getElementById('sa-catalogo-planes-grid');
    const addonsGrid = document.getElementById('sa-catalogo-addons-grid');

    const enSupabase = data?.origen === 'supabase';
    if (origenBadge) {
      origenBadge.textContent = enSupabase
        ? 'Conectado a Supabase (Editable)'
        : 'Modo Referencial (Falta Migración SQL 001)';
      origenBadge.className = enSupabase
        ? 'px-2.5 py-1 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-800'
        : 'px-2.5 py-1 rounded-full text-[11px] font-bold bg-amber-100 text-amber-800';
    }
    if (fallbackAlert) {
      fallbackAlert.classList.toggle('hidden', enSupabase);
    }

    if (planesGrid) {
      planesGrid.innerHTML = (data?.planes || [])
        .map(
          (p) => `
          <form class="sa-form-plan-catalogo rounded-2xl border border-slate-200 bg-slate-50/70 p-3.5 space-y-2.5 text-xs" data-plan-codigo="${p.codigo}">
            <div class="flex items-center justify-between gap-2 border-b border-slate-200 pb-2">
              <div>
                <span class="font-extrabold text-sm text-slate-900">${p.nombre}</span>
                <span class="ml-1.5 text-[10px] font-mono text-slate-400">${p.codigo}</span>
              </div>
              <span class="px-2 py-0.5 rounded-full text-[10px] font-bold ${
                p.es_precio_provisional ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-emerald-700'
              }">
                ${p.es_precio_provisional ? 'Provisional' : 'Precio Definitivo'}
              </span>
            </div>

            <div class="grid grid-cols-3 gap-2">
              <label class="block">
                <span class="block text-[10px] font-bold text-slate-500 mb-0.5">Mensual (MXN)</span>
                <input name="precio_mensual" type="number" step="1" min="0" value="${Number(p.precio_mensual || 0)}"
                  class="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-bold" />
              </label>
              <label class="block">
                <span class="block text-[10px] font-bold text-slate-500 mb-0.5">Anual (MXN)</span>
                <input name="precio_anual" type="number" step="1" min="0" value="${Number(p.precio_anual || 0)}"
                  class="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-bold" />
              </label>
              <label class="block">
                <span class="block text-[10px] font-bold text-slate-500 mb-0.5">Suc. Extra</span>
                <input name="precio_sucursal_extra" type="number" step="1" min="0" value="${Number(p.precio_sucursal_extra || 0)}"
                  class="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-bold" />
              </label>
            </div>

            <div class="grid grid-cols-3 gap-2">
              <label class="block">
                <span class="block text-[10px] font-bold text-slate-500 mb-0.5">Máx. Suc.</span>
                <input name="max_sucursales" type="number" min="1" value="${Number(p.max_sucursales || 1)}"
                  class="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs" />
              </label>
              <label class="block">
                <span class="block text-[10px] font-bold text-slate-500 mb-0.5">Máx. Usuarios</span>
                <input name="max_usuarios" type="number" min="1" value="${Number(p.max_usuarios || 2)}"
                  class="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs" />
              </label>
              <label class="block">
                <span class="block text-[10px] font-bold text-slate-500 mb-0.5">Máx. Clientes</span>
                <input name="max_clientes" type="number" min="1" value="${Number(p.max_clientes || 100)}"
                  class="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs" />
              </label>
            </div>

            <div class="flex items-center justify-between gap-2 pt-1">
              <label class="inline-flex items-center gap-1.5 text-[11px] font-semibold text-slate-600 cursor-pointer">
                <input name="es_precio_provisional" type="checkbox" ${p.es_precio_provisional ? 'checked' : ''} class="rounded border-slate-300" />
                <span>Precio provisional</span>
              </label>
              <button type="submit" class="px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-indigo-600 text-white font-bold text-[11px] transition cursor-pointer">
                <i class="fa-solid fa-floppy-disk mr-1"></i>Guardar
              </button>
            </div>
          </form>`
        )
        .join('');

      planesGrid.querySelectorAll('.sa-form-plan-catalogo').forEach((form) => {
        form.addEventListener('submit', async (e) => {
          e.preventDefault();
          await this.guardarPlanCatalogo(form.getAttribute('data-plan-codigo'), form);
        });
      });
    }

    if (addonsGrid) {
      addonsGrid.innerHTML = (data?.addons || [])
        .map(
          (ad) => `
          <form class="sa-form-addon-catalogo rounded-2xl border border-slate-200 bg-slate-50/70 p-3.5 space-y-2.5 text-xs" data-addon-codigo="${ad.codigo}">
            <div class="flex items-center justify-between gap-2 border-b border-slate-200 pb-2">
              <div class="min-w-0">
                <p class="font-extrabold text-xs text-slate-900 truncate">${ad.nombre}</p>
                <p class="text-[10px] text-slate-400 font-mono">${ad.codigo} · ${ad.categoria}</p>
              </div>
              <span class="px-2 py-0.5 rounded-full text-[10px] font-bold shrink-0 ${
                ad.es_precio_provisional ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-emerald-700'
              }">
                ${ad.es_precio_provisional ? 'Provisional' : 'Definitivo'}
              </span>
            </div>

            <div class="grid grid-cols-2 gap-2">
              <label class="block">
                <span class="block text-[10px] font-bold text-slate-500 mb-0.5">Precio/mes (MXN)</span>
                <input name="precio_mensual" type="number" step="1" min="0" value="${Number(ad.precio_mensual || 0)}"
                  class="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-bold" />
              </label>
              <label class="block">
                <span class="block text-[10px] font-bold text-slate-500 mb-0.5">Incluye (${ad.unidad_medida})</span>
                <input name="cantidad_incluida" type="number" min="0" value="${Number(ad.cantidad_incluida || 0)}"
                  class="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-bold" />
              </label>
            </div>

            <div class="flex items-center justify-between gap-2 pt-1">
              <label class="inline-flex items-center gap-1.5 text-[11px] font-semibold text-slate-600 cursor-pointer">
                <input name="es_precio_provisional" type="checkbox" ${ad.es_precio_provisional ? 'checked' : ''} class="rounded border-slate-300" />
                <span>Provisional</span>
              </label>
              <button type="submit" class="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-[11px] transition cursor-pointer">
                <i class="fa-solid fa-floppy-disk mr-1"></i>Guardar
              </button>
            </div>
          </form>`
        )
        .join('');

      addonsGrid.querySelectorAll('.sa-form-addon-catalogo').forEach((form) => {
        form.addEventListener('submit', async (e) => {
          e.preventDefault();
          await this.guardarAddonCatalogo(form.getAttribute('data-addon-codigo'), form);
        });
      });
    }
  }

  async guardarPlanCatalogo(codigo, form) {
    const fd = new FormData(form);
    const payload = {
      precio_mensual: Number(fd.get('precio_mensual') || 0),
      precio_anual: Number(fd.get('precio_anual') || 0),
      precio_sucursal_extra: Number(fd.get('precio_sucursal_extra') || 0),
      max_sucursales: Number(fd.get('max_sucursales') || 1),
      max_usuarios: Number(fd.get('max_usuarios') || 2),
      max_clientes: Number(fd.get('max_clientes') || 100),
      es_precio_provisional: form.querySelector('input[name="es_precio_provisional"]')?.checked ?? true,
    };

    try {
      const resp = await fetch(`/api/superadmin/catalogo-planes/${encodeURIComponent(codigo)}`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'X-Superadmin-Token': this.getSuperAdminToken() || 'superadmin-session',
        },
        body: JSON.stringify(payload),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data?.detail || `Error HTTP ${resp.status}`);
      this.notify(data.mensaje || 'Plan actualizado.', 'success');
      await Promise.all([this.cargarCatalogoPlanes(), this.cargarDashboard()]);
    } catch (err) {
      this.notify(err.message, 'error');
    }
  }

  async guardarAddonCatalogo(codigo, form) {
    const fd = new FormData(form);
    const payload = {
      precio_mensual: Number(fd.get('precio_mensual') || 0),
      cantidad_incluida: Number(fd.get('cantidad_incluida') || 0),
      es_precio_provisional: form.querySelector('input[name="es_precio_provisional"]')?.checked ?? true,
    };

    try {
      const resp = await fetch(`/api/superadmin/catalogo-addons/${encodeURIComponent(codigo)}`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'X-Superadmin-Token': this.getSuperAdminToken() || 'superadmin-session',
        },
        body: JSON.stringify(payload),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data?.detail || `Error HTTP ${resp.status}`);
      this.notify(data.mensaje || 'Add-on actualizado.', 'success');
      await this.cargarCatalogoPlanes();
    } catch (err) {
      this.notify(err.message, 'error');
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const app = new SuperAdminApp();
  window.superAdminApp = app;
  app.init();
});
