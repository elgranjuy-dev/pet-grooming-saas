/**
 * App.js
 * Controlador principal POO del Frontend Operativo.
 * Inicializa ApiClient, SessionManager, WidgetManager y las vistas modulares, gestionando
 * el flujo de login por subdominio (Usuario + Contraseña), vistas dinámicas por rol,
 * modo Impersonate para Administrador/Dueño, barra lateral colapsable y Check-Out.
 */
import { ApiClient } from './core/ApiClient.js?v=0.9.9';
import { SessionManager } from './core/SessionManager.js?v=0.9.11';
import { WidgetManager } from './core/WidgetManager.js?v=0.9.5';
import { UpgradePlanModal } from './core/UpgradePlanModal.js?v=0.9.11';
import { AdSenseManager } from './core/AdSenseManager.js?v=1.0.1';
import { NotasDelDiaManager } from './core/NotasDelDiaManager.js?v=1.1.0';
import { DashboardView } from './views/DashboardView.js?v=0.9.8';
import { AgendaView } from './views/AgendaView.js?v=0.9.8';
import { ClientesView } from './views/ClientesView.js?v=0.9.10';
import { InventarioCajaView } from './views/InventarioCajaView.js?v=0.9.6';
import { ConfigPersonalView } from './views/ConfigPersonalView.js?v=0.9.10';

export class App {
  constructor() {
    this.api = new ApiClient();
    this.session = new SessionManager(this.api);
    this.api.setSessionManager(this.session);

    const notifyBound = this.notify.bind(this);
    this.upgradeModal = new UpgradePlanModal(this.api, this.session, notifyBound);
    this.api.setOnQuotaExceeded((quotaData) => {
      this.upgradeModal.openFromQuotaError(quotaData);
    });
    this.adSense = new AdSenseManager(this.api, this.session, () => {
      this.upgradeModal.openResumenCuotas();
    });
    this.notas = new NotasDelDiaManager(this.api, this.session, notifyBound);

    this.widgets = new WidgetManager(notifyBound);
    this.views = {
      dashboard: new DashboardView(this.api, notifyBound),
      agenda: new AgendaView(this.api, notifyBound),
      clientes: new ClientesView(this.api, notifyBound),
      inventario: new InventarioCajaView(this.api, notifyBound),
      caja: null,
      config: new ConfigPersonalView(this.api, notifyBound),
    };
    this.views.dashboard.setAdManager(this.adSense);
    this.views.dashboard.setOnNavigateTab((tab) => this.switchTab(tab));
    this.views.agenda.setAdManager(this.adSense);
    this.views.caja = this.views.inventario;
    this.activeTab = 'dashboard';
    this._authPollTimer = null;
    this._remoteWaitTimer = null;
    this._authSupContext = null;
    this._superAdminBypassSuspended = false;
  }

  async init() {
    this.widgets.init();
    this.upgradeModal.init();
    this.notas.init();
    this.views.dashboard.init();
    this.views.agenda.init();
    this.views.clientes.init();
    this.views.inventario.init();
    this.views.config.init();

    this.bindLoginEvents();
    this.bindSuspendedScreenEvents();
    this.bindNavigationEvents();
    this.bindSidebarAndCheckoutEvents();
    this.bindImpersonateEvents();
    this.bindAutorizacionesEvents();

    if (this.session.isAuthenticated()) {
      if (!this.session.isCuentaBloqueada()) {
        await this.session.sincronizarPerfilesServidor();
      }
      this.mostrarPanelOperativo();
    } else {
      await this.mostrarPantallaLogin();
    }
  }

  bindSuspendedScreenEvents() {
    const btnLogout = document.getElementById('btn-suspended-logout');
    if (btnLogout) {
      btnLogout.addEventListener('click', async () => {
        this._superAdminBypassSuspended = false;
        if (this.session.isSuperAdminImpersonating()) {
          this.volverASuperAdmin();
          return;
        }
        this.session.clearSession();
        await this.mostrarPantallaLogin();
      });
    }

    const btnBypass = document.getElementById('btn-suspended-superadmin-bypass');
    if (btnBypass) {
      btnBypass.addEventListener('click', async () => {
        if (!this.session.isSuperAdminImpersonating()) return;
        this._superAdminBypassSuspended = true;
        await this.session.sincronizarPerfilesServidor();
        this.mostrarPanelOperativo();
      });
    }
  }

  notify(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const palette = {
      success: 'bg-emerald-600 text-white',
      error: 'bg-red-600 text-white',
      warning: 'bg-amber-500 text-white',
      info: 'bg-slate-800 text-white',
    };

    const toast = document.createElement('div');
    toast.className = `px-4 py-3 rounded-xl shadow-lg text-xs font-semibold flex items-center gap-2 transition transform duration-200 ${
      palette[type] || palette.info
    }`;
    toast.innerHTML = `<i class="fa-solid fa-bell"></i><span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.remove();
    }, 3800);
  }

  bindLoginEvents() {
    const formLogin = document.getElementById('form-login-tenant');
    if (formLogin) {
      formLogin.addEventListener('submit', async (e) => {
        e.preventDefault();
        await this.ejecutarLoginTenant();
      });
    }
  }

  async mostrarPantallaLogin() {
    this.detenerPollingAutorizaciones();
    this.adSense.hideAndCleanup();
    this.notas.mostrarFab(false);
    this._superAdminBypassSuspended = false;
    document.title = 'furgo.mx — Panel Operativo Multi-Sucursal';
    document.getElementById('impersonate-banner')?.classList.add('hidden');
    document.getElementById('suspended-screen')?.classList.add('hidden');
    document.getElementById('login-screen')?.classList.remove('hidden');
    document.getElementById('app-shell')?.classList.add('hidden');

    try {
      const ctx = await this.session.cargarContextoInicial();
      const tenant = ctx.tenant_detectado;
      const nombreEl = document.getElementById('login-tenant-nombre');
      const subEl = document.getElementById('login-tenant-subdominio');
      if (tenant) {
        if (nombreEl) nombreEl.textContent = tenant.nombre || 'furgo.mx';
        if (subEl) {
          subEl.textContent = `Acceso al sistema · ${tenant.subdominio || 'portal'}.furgo.mx`;
        }
      } else {
        if (nombreEl) nombreEl.textContent = 'furgo.mx';
        if (subEl) {
          subEl.textContent = 'Ingresa tu correo corporativo o usuario y contraseña';
        }
      }
    } catch (_) {
      // Si aún no hay conexión, mantiene título por defecto
    }
  }

  async ejecutarLoginTenant() {
    const usuario = document.getElementById('login-usuario-input')?.value.trim();
    const password = document.getElementById('login-password-input')?.value.trim();

    if (!usuario || !password) {
      this.notify('Ingresa tu usuario y contraseña.', 'warning');
      return;
    }

    try {
      const sesion = await this.session.iniciarSesionTenant({
        usuario,
        password,
      });
      const passInput = document.getElementById('login-password-input');
      if (passInput) passInput.value = '';
      if (!sesion.cuenta_bloqueada) {
        this.notify(
          `Sesión iniciada: ${sesion.usuario_nombre} — Vista ${sesion.rol}`,
          'success'
        );
      }
      this.mostrarPanelOperativo();
    } catch (err) {
      this.notify(err.message || 'Usuario o contraseña incorrectos.', 'error');
    }
  }

  mostrarPantallaBloqueadaPorPago(session) {
    this.adSense.hideAndCleanup();
    this.notas.mostrarFab(false);
    const orgNombre = session.organizacion_nombre || 'Tu Estética';
    const planNombre = session.organizacion_plan || 'Pro';

    document.title = `Cuenta Bloqueada — ${orgNombre} | furgo.mx`;
    document.getElementById('login-screen')?.classList.add('hidden');
    document.getElementById('app-shell')?.classList.add('hidden');
    document.getElementById('suspended-screen')?.classList.remove('hidden');

    const metaEl = document.getElementById('suspended-org-meta');
    const orgNameEl = document.getElementById('suspended-org-nombre');
    const mailLink = document.getElementById('btn-suspended-regularizar-pago');
    const btnBypass = document.getElementById('btn-suspended-superadmin-bypass');

    if (metaEl) metaEl.textContent = `${orgNombre} · Plan ${planNombre}`;
    if (orgNameEl) orgNameEl.textContent = orgNombre;
    if (mailLink) {
      const subject = encodeURIComponent(`Regularización de pago furgo.mx — ${orgNombre}`);
      const body = encodeURIComponent(
        `Hola equipo de furgo.mx,\n\nNecesito regularizar el pago de la cuenta "${orgNombre}" (Plan ${planNombre}) para reactivar mi acceso.\n\nGracias.`
      );
      mailLink.href = `mailto:hola@furgo.mx?subject=${subject}&body=${body}`;
    }
    if (btnBypass) {
      btnBypass.classList.toggle('hidden', !this.session.isSuperAdminImpersonating());
    }
  }

  mostrarPanelOperativo() {
    const s = this.session.getSession();
    if (!s) return;

    this.actualizarBannerImpersonate();

    // Si la cuenta está suspendida por falta de pago, mostrar pantalla dedicada de bloqueo
    if (this.session.isCuentaBloqueada() && !this._superAdminBypassSuspended) {
      this.mostrarPantallaBloqueadaPorPago(s);
      return;
    }

    document.title = s.organizacion_nombre
      ? `${s.organizacion_nombre} — furgo.mx`
      : 'furgo.mx — Panel Operativo Multi-Sucursal';

    document.getElementById('login-screen')?.classList.add('hidden');
    document.getElementById('suspended-screen')?.classList.add('hidden');
    document.getElementById('app-shell')?.classList.remove('hidden');

    const setText = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };

    setText('sidebar-org-nombre', s.organizacion_nombre);
    setText('sidebar-sucursal-nombre', s.sucursal_nombre);
    setText('sidebar-plan-nombre', `Plan ${s.organizacion_plan || 'Pro'}`);
    setText('sidebar-usuario-nombre', s.usuario_nombre);
    setText('sidebar-usuario-rol', s.rol);
    setText(
      'sidebar-hora-entrada',
      s.hora_entrada
        ? new Date(s.hora_entrada).toLocaleTimeString('es-MX', {
            hour: '2-digit',
            minute: '2-digit',
          })
        : '--:--'
    );

    this.renderBotonesImpersonatePerfiles();
    this.actualizarVisibilidadAutorizaciones();
    // Sincronizar visibilidad de Google AdSense según el plan vigente (exclusivo Freemium)
    this.adSense.syncWithSession({ forceRefresh: true });
    this.notas.mostrarFab(true);

    const allowedTabs = this.session.aplicarPermisosVisuales();
    const targetTab = allowedTabs.includes(this.activeTab)
      ? this.activeTab
      : allowedTabs.includes('dashboard')
      ? 'dashboard'
      : allowedTabs[0] || 'agenda';
    this.switchTab(targetTab);
  }

  actualizarBannerImpersonate() {
    const s = this.session.getSession();
    const banner = document.getElementById('impersonate-banner');
    const modeBadgeEl = document.getElementById('impersonate-banner-mode-badge');
    const orgWrapEl = document.getElementById('impersonate-banner-org-wrap');
    const orgNameEl = document.getElementById('impersonate-banner-org-name');
    const targetNameEl = document.getElementById('impersonate-banner-target-name');
    const targetRoleEl = document.getElementById('impersonate-banner-target-role');
    const adminNameEl = document.getElementById('impersonate-banner-admin-name');
    const btnExitUserTop = document.getElementById('btn-exit-impersonate-top');
    const btnExitSuperAdmin = document.getElementById('btn-exit-superadmin-impersonate');
    const btnOpenSidebar = document.getElementById('btn-open-impersonate');
    const labelSidebar = document.getElementById('label-btn-impersonate');

    const isImp = this.session.isImpersonating();
    const isSuperAdminImp = this.session.isSuperAdminImpersonating();
    const esBloqueada = this.session.isCuentaBloqueada();
    const mostrarBanner = isImp || isSuperAdminImp;

    if (banner) {
      banner.classList.toggle('hidden', !mostrarBanner);
    }

    if (mostrarBanner && s) {
      const expText =
        isImp && s.impersonate_expires_at
          ? ` · Token temporal expira ${new Date(s.impersonate_expires_at).toLocaleTimeString('es-MX', {
              hour: '2-digit',
              minute: '2-digit',
            })}`
          : '';
      if (modeBadgeEl) {
        modeBadgeEl.innerHTML = isSuperAdminImp
          ? '<i class="fa-solid fa-crown"></i> SuperAdmin Impersonate'
          : '<i class="fa-solid fa-user-secret"></i> Impersonating';
      }
      if (orgWrapEl && orgNameEl) {
        orgWrapEl.classList.toggle('hidden', !isSuperAdminImp);
        if (isSuperAdminImp) {
          orgNameEl.textContent = esBloqueada
            ? `${s.organizacion_nombre || 'Empresa'} · Pago pendiente`
            : `${s.organizacion_nombre || 'Empresa'} · ${s.organizacion_plan || 'Pro'}`;
          orgWrapEl.className = esBloqueada
            ? 'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-amber-400/25 border border-amber-300/60 text-amber-100 font-extrabold text-[11px]'
            : 'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-white/15 border border-white/30 text-blue-100 font-extrabold text-[11px]';
        }
      }
      if (targetNameEl) targetNameEl.textContent = s.usuario_nombre;
      if (targetRoleEl) targetRoleEl.textContent = `${s.rol}${expText}`;
      if (adminNameEl) {
        adminNameEl.textContent = isSuperAdminImp
          ? 'Super Admin furgo.mx'
          : s.original_admin?.usuario_nombre || 'Administrador';
      }
      if (btnExitUserTop) {
        btnExitUserTop.classList.toggle('hidden', !isImp);
      }
      if (btnExitSuperAdmin) {
        btnExitSuperAdmin.classList.toggle('hidden', !isSuperAdminImp);
      }
      if (labelSidebar) {
        labelSidebar.textContent = isImp
          ? `Impersonating: ${s.rol}`
          : 'Impersonate Rol';
      }
      if (btnOpenSidebar) {
        btnOpenSidebar.className =
          'w-full py-1.5 px-3 rounded-xl bg-blue-600 hover:bg-blue-500 border border-blue-400 text-white text-xs font-extrabold transition flex items-center justify-center gap-2 shadow';
      }
    } else {
      if (orgWrapEl) orgWrapEl.classList.add('hidden');
      if (btnExitSuperAdmin) btnExitSuperAdmin.classList.add('hidden');
      if (btnExitUserTop) btnExitUserTop.classList.remove('hidden');
      if (labelSidebar) {
        labelSidebar.textContent = 'Impersonate';
      }
      if (btnOpenSidebar) {
        btnOpenSidebar.className =
          'w-full py-1.5 px-3 rounded-xl bg-blue-600/20 hover:bg-blue-600/35 border border-blue-500/40 text-blue-300 text-xs font-bold transition flex items-center justify-center gap-2';
      }
    }
  }

  volverASuperAdmin() {
    const returnUrl = this.session.salirDeSuperAdminImpersonate();
    window.location.href = returnUrl || './superadmin.html';
  }

  bindImpersonateEvents() {
    const btnOpenSidebar = document.getElementById('btn-open-impersonate');
    const btnChangeTop = document.getElementById('btn-change-impersonate-top');
    const btnExitTop = document.getElementById('btn-exit-impersonate-top');
    const btnExitSuperAdmin = document.getElementById('btn-exit-superadmin-impersonate');
    const btnCloseModal = document.getElementById('btn-cerrar-modal-impersonate');
    const btnRestoreModal = document.getElementById('btn-modal-restore-admin');
    const modal = document.getElementById('modal-impersonate');

    if (btnOpenSidebar) {
      btnOpenSidebar.addEventListener('click', () => this.abrirModalImpersonate());
    }
    if (btnChangeTop) {
      btnChangeTop.addEventListener('click', () => this.abrirModalImpersonate());
    }
    if (btnExitTop) {
      btnExitTop.addEventListener('click', () => this.salirDeImpersonate());
    }
    if (btnExitSuperAdmin) {
      btnExitSuperAdmin.addEventListener('click', () => this.volverASuperAdmin());
    }
    if (btnRestoreModal) {
      btnRestoreModal.addEventListener('click', () => this.salirDeImpersonate());
    }
    if (btnCloseModal && modal) {
      btnCloseModal.addEventListener('click', () => modal.classList.add('hidden'));
      modal.addEventListener('click', (e) => {
        if (e.target === modal) modal.classList.add('hidden');
      });
    }

    this.renderBotonesImpersonatePerfiles();
  }

  renderBotonesImpersonatePerfiles() {
    const rolesListEl = document.getElementById('impersonate-roles-list');
    if (!rolesListEl) return;

    const perfiles = this.session.getPerfiles();
    if (Array.isArray(perfiles) && perfiles.length) {
      rolesListEl.innerHTML = perfiles
        .map((p) => {
          const totalActivos = Object.values(p.permisos || {}).filter(Boolean).length;
          return `
            <button type="button" data-impersonate-role="${p.nombre}"
              class="p-2.5 rounded-xl border border-slate-200 hover:border-blue-500 hover:bg-blue-50/60 text-left transition group cursor-pointer">
              <p class="font-extrabold text-slate-800 group-hover:text-blue-700 flex items-center justify-between">
                <span class="truncate">${p.nombre}</span>
                <i class="fa-solid fa-arrow-right text-[10px] text-slate-400 group-hover:text-blue-600"></i>
              </p>
              <p class="text-[10px] text-slate-500 mt-0.5 line-clamp-1">${totalActivos} permisos activos</p>
            </button>
          `;
        })
        .join('');
    }

    rolesListEl.querySelectorAll('[data-impersonate-role]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const rol = btn.getAttribute('data-impersonate-role');
        if (!rol) return;
        const orig = this.session.getOriginalAdmin();
        await this.ejecutarImpersonate({
          id: orig?.usuario_id,
          nombre: `Perfil ${rol}`,
          rol,
          es_rol_virtual: true,
        });
      });
    });
  }

  async abrirModalImpersonate() {
    if (!this.session.canImpersonate()) {
      this.notify('Tu perfil no tiene permiso para usar Impersonate.', 'warning');
      return;
    }

    this.renderBotonesImpersonatePerfiles();

    const modal = document.getElementById('modal-impersonate');
    const listContainer = document.getElementById('impersonate-users-list');
    const activeBox = document.getElementById('modal-impersonate-active-box');
    const activeDesc = document.getElementById('modal-impersonate-active-desc');

    if (!modal || !listContainer) return;

    const currentSession = this.session.getSession();
    const isImp = this.session.isImpersonating();
    const origAdmin = this.session.getOriginalAdmin();

    if (activeBox) {
      activeBox.classList.toggle('hidden', !isImp);
      if (isImp && activeDesc && currentSession) {
        activeDesc.textContent = `Viendo como: ${currentSession.usuario_nombre} (${currentSession.rol})`;
      }
    }

    modal.classList.remove('hidden');
    listContainer.innerHTML = `<div class="p-3 text-center text-slate-400">Cargando colaboradores de la sucursal...</div>`;

    try {
      const usuarios = await this.session.listarUsuariosSucursal();
      if (!usuarios.length) {
        listContainer.innerHTML = `<div class="p-3 text-center text-slate-400 bg-slate-50 rounded-xl">No hay otros colaboradores registrados aún. Puedes usar la simulación rápida por rol abajo.</div>`;
        return;
      }

      const badgeColor = (rol) => {
        const map = {
          'Dueño': 'bg-purple-100 text-purple-800',
          'Administrador': 'bg-indigo-100 text-indigo-800',
          'Recepcionista': 'bg-amber-100 text-amber-800',
          'Cajero': 'bg-emerald-100 text-emerald-800',
          'Estilista': 'bg-blue-100 text-blue-800',
        };
        return map[rol] || 'bg-slate-100 text-slate-700';
      };

      listContainer.innerHTML = usuarios
        .map((u) => {
          const esAdminOriginal = origAdmin && u.id === origAdmin.usuario_id;
          const esActivoActual =
            currentSession &&
            u.id === currentSession.usuario_id &&
            u.nombre === currentSession.usuario_nombre &&
            u.rol === currentSession.rol;

          return `
            <div class="flex items-center justify-between gap-3 p-3 rounded-xl border ${
              esActivoActual
                ? 'border-blue-500 bg-blue-50/70'
                : 'border-slate-200 hover:border-slate-300 bg-white'
            } transition">
              <div class="flex items-center gap-2.5 min-w-0">
                <div class="w-8 h-8 rounded-xl ${
                  esActivoActual ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600'
                } flex items-center justify-center font-extrabold shrink-0">
                  ${(u.nombre || 'U').charAt(0).toUpperCase()}
                </div>
                <div class="min-w-0">
                  <p class="font-extrabold text-slate-900 truncate">
                    ${u.nombre}
                    ${
                      esAdminOriginal
                        ? '<span class="ml-1 text-[10px] font-bold text-slate-400">(Tu usuario Admin)</span>'
                        : ''
                    }
                  </p>
                  <span class="inline-block mt-0.5 px-2 py-0.5 rounded-full text-[10px] font-bold ${badgeColor(
                    u.rol
                  )}">${u.rol}</span>
                </div>
              </div>
              <div class="shrink-0">
                ${
                  esActivoActual
                    ? `<span class="px-2.5 py-1 rounded-lg bg-blue-600 text-white font-bold text-[11px] inline-flex items-center gap-1">
                        <i class="fa-solid fa-check text-[10px]"></i> Activo
                      </span>`
                    : `<button type="button" data-impersonate-uid="${u.id}"
                        class="btn-select-impersonate-user px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-blue-600 text-white font-bold text-[11px] transition inline-flex items-center gap-1.5">
                        <i class="fa-solid fa-user-secret text-[10px]"></i>
                        <span>${esAdminOriginal ? 'Volver a Admin' : 'Impersonate'}</span>
                      </button>`
                }
              </div>
            </div>
          `;
        })
        .join('');

      listContainer.querySelectorAll('.btn-select-impersonate-user').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const uid = btn.getAttribute('data-impersonate-uid');
          const target = usuarios.find((x) => x.id === uid);
          if (target) {
            await this.ejecutarImpersonate(target);
          }
        });
      });
    } catch (err) {
      listContainer.innerHTML = `<div class="p-3 text-center text-red-600 bg-red-50 rounded-xl">${
        err.message || 'No se pudo cargar la lista de usuarios.'
      }</div>`;
    }
  }

  async ejecutarImpersonate(targetUser) {
    try {
      const updated = await this.session.iniciarImpersonate(targetUser);
      document.getElementById('modal-impersonate')?.classList.add('hidden');
      this.mostrarPanelOperativo();

      if (updated.is_impersonating) {
        this.notify(
          `Modo Impersonate activo: viendo como ${updated.usuario_nombre} (${updated.rol})`,
          'info'
        );
      } else {
        this.notify(`Has regresado a tu sesión de ${updated.rol}.`, 'success');
      }
    } catch (err) {
      this.notify(err.message || 'No fue posible activar Impersonate.', 'error');
    }
  }

  async salirDeImpersonate() {
    try {
      const restored = await this.session.detenerImpersonate();
      document.getElementById('modal-impersonate')?.classList.add('hidden');
      this.mostrarPanelOperativo();
      this.notify(
        `Modo Impersonate finalizado. Sesión restaurada: ${restored.usuario_nombre} (${restored.rol})`,
        'success'
      );
    } catch (err) {
      this.notify(err.message || 'Error al salir de Impersonate.', 'error');
    }
  }

  bindNavigationEvents() {
    const navButtons = document.querySelectorAll('[data-tab-target]');
    navButtons.forEach((btn) => {
      btn.addEventListener('click', () => {
        const target = btn.getAttribute('data-tab-target');
        if (target) this.switchTab(target);
      });
    });
  }

  async switchTab(tabName) {
    const allowedTabs = this.session.getAllowedTabs();
    if (!allowedTabs.includes(tabName)) {
      this.notify('El perfil actual no tiene acceso a este módulo.', 'warning');
      return;
    }

    this.activeTab = tabName;

    document.querySelectorAll('[data-tab-target]').forEach((btn) => {
      const isTarget = btn.getAttribute('data-tab-target') === tabName;
      btn.classList.toggle('active', isTarget);
      btn.classList.toggle('bg-blue-600', isTarget);
      btn.classList.toggle('text-white', isTarget);
      btn.classList.toggle('text-slate-300', !isTarget);
    });

    document.querySelectorAll('.tab-view').forEach((section) => {
      section.classList.add('hidden');
    });

    const activeSection = document.getElementById(`view-${tabName}`);
    if (activeSection) {
      activeSection.classList.remove('hidden');
    }

    const viewInstance = this.views[tabName];
    if (viewInstance && typeof viewInstance.load === 'function') {
      await viewInstance.load();
    }

    if (tabName === 'dashboard' || tabName === 'agenda') {
      this.adSense.renderSlot(tabName);
    }
  }

  aplicarPosicionMenu(pos) {
    const appShell = document.getElementById('app-shell');
    const sidebar = document.getElementById('sidebar');
    const iconEl = document.getElementById('icon-toggle-menu-pos');
    const labelEl = document.getElementById('label-toggle-menu-pos');
    if (!appShell) return;

    const esTop = pos === 'top';
    appShell.classList.toggle('menu-top', esTop);
    if (esTop && sidebar) {
      sidebar.classList.remove('collapsed');
    }

    if (iconEl) {
      iconEl.className = esTop
        ? 'fa-solid fa-table-columns text-xs'
        : 'fa-solid fa-arrow-up-from-bracket text-xs';
    }
    if (labelEl) {
      labelEl.textContent = esTop ? 'Menú Izquierda' : 'Menú Arriba';
    }
    try {
      localStorage.setItem('furgo_menu_position', esTop ? 'top' : 'left');
    } catch (_) {}
  }

  bindSidebarAndCheckoutEvents() {
    const btnToggleSidebar = document.getElementById('btn-toggle-sidebar');
    const btnToggleMenuPos = document.getElementById('btn-toggle-menu-pos');
    const sidebar = document.getElementById('sidebar');
    const appShell = document.getElementById('app-shell');

    // Restaurar preferencia guardada (izquierda por defecto)
    try {
      const savedPos =
        localStorage.getItem('furgo_menu_position') ||
        localStorage.getItem('pet_grooming_menu_position') ||
        'left';
      this.aplicarPosicionMenu(savedPos);
    } catch (_) {}

    if (btnToggleMenuPos && appShell) {
      btnToggleMenuPos.addEventListener('click', () => {
        const nuevaPos = appShell.classList.contains('menu-top') ? 'left' : 'top';
        this.aplicarPosicionMenu(nuevaPos);
        this.notify(
          nuevaPos === 'top'
            ? 'Menú movido a la parte superior.'
            : 'Menú movido a la parte izquierda.',
          'info'
        );
      });
    }

    if (btnToggleSidebar && sidebar) {
      btnToggleSidebar.addEventListener('click', () => {
        sidebar.classList.toggle('collapsed');
      });
    }

    const btnCheckout = document.getElementById('btn-checkout-turno');
    const modalCorte = document.getElementById('modal-corte-caja');
    const btnCerrarCorte = document.getElementById('btn-cerrar-modal-corte-caja');
    const btnCancelarCorte = document.getElementById('btn-cancelar-modal-corte-caja');
    const formCorte = document.getElementById('form-corte-caja-turno');
    const inputFondo = document.getElementById('corte-fondo-inicial');
    const inputContado = document.getElementById('corte-efectivo-contado');
    const inputNotaCorte = document.getElementById('corte-nota-aclaracion');
    const wrapNotaCorte = document.getElementById('corte-nota-aclaracion-wrap');
    const gridEsperados = document.getElementById('corte-esperados-grid');
    const bannerCiego = document.getElementById('corte-modo-ciego-banner');
    const alertaReconteo = document.getElementById('corte-reconteo-alerta');
    const boxDif = document.getElementById('corte-diferencia-box');
    const btnSubmitCorte = document.getElementById('btn-submit-corte-caja');

    this._efectivoVentasHoy = 0;
    this._corteMostrarEsperados = false;
    this._corteModoActivo = 'ciego_reconteo';
    this._corteIntentoActual = 1;

    const actualizarDiferenciaCorte = () => {
      if (!this._corteMostrarEsperados) return;
      const fondo = Number(inputFondo?.value || 0);
      const contado = Number(inputContado?.value || 0);
      const esperadoTotal = fondo + (this._efectivoVentasHoy || 0);
      const diff = Number((contado - esperadoTotal).toFixed(2));

      const boxEl = document.getElementById('corte-diferencia-box');
      const valEl = document.getElementById('corte-diferencia-valor');
      if (!boxEl || !valEl) return;

      if (Math.abs(diff) < 0.01) {
        boxEl.className = 'p-2.5 rounded-xl bg-emerald-100/80 border border-emerald-300 flex items-center justify-between';
        valEl.className = 'font-mono font-black text-sm text-emerald-800';
        valEl.textContent = '$0.00 (Cuadre exacto)';
      } else if (diff > 0) {
        boxEl.className = 'p-2.5 rounded-xl bg-blue-100/80 border border-blue-300 flex items-center justify-between';
        valEl.className = 'font-mono font-black text-sm text-blue-800';
        valEl.textContent = `+$${diff.toFixed(2)} (Sobrante en caja)`;
      } else {
        boxEl.className = 'p-2.5 rounded-xl bg-rose-100/80 border border-rose-300 flex items-center justify-between';
        valEl.className = 'font-mono font-black text-sm text-rose-800';
        valEl.textContent = `-$${Math.abs(diff).toFixed(2)} (Faltante en caja)`;
      }
    };

    if (inputFondo) inputFondo.addEventListener('input', actualizarDiferenciaCorte);
    if (inputContado) inputContado.addEventListener('input', actualizarDiferenciaCorte);

    if (btnCerrarCorte && modalCorte) {
      btnCerrarCorte.addEventListener('click', () => modalCorte.classList.add('hidden'));
    }
    if (btnCancelarCorte && modalCorte) {
      btnCancelarCorte.addEventListener('click', () => modalCorte.classList.add('hidden'));
    }

    if (btnCheckout) {
      btnCheckout.addEventListener('click', async () => {
        if (!modalCorte) return;
        modalCorte.classList.remove('hidden');

        this._corteIntentoActual = 1;
        if (alertaReconteo) {
          alertaReconteo.classList.add('hidden');
          alertaReconteo.textContent = '';
        }
        if (wrapNotaCorte) wrapNotaCorte.classList.add('hidden');
        if (inputNotaCorte) inputNotaCorte.value = '';
        if (btnSubmitCorte) {
          btnSubmitCorte.innerHTML = '<i class="fa-solid fa-door-open mr-1"></i>Confirmar Corte y Cerrar Turno';
        }

        const puedeVerCaja =
          this.session.hasActivityAccess('caja_acceso_modulo', 'lectura') ||
          this.session.hasActivityAccess('caja_corte_turno', 'lectura');

        if (!puedeVerCaja) {
          this._efectivoVentasHoy = 0;
          this._corteMostrarEsperados = false;
          this._corteModoActivo = 'ciego_total';
          if (gridEsperados) gridEsperados.classList.add('hidden');
          if (boxDif) boxDif.classList.add('hidden');
          if (bannerCiego) {
            bannerCiego.classList.remove('hidden');
            bannerCiego.innerHTML = '<i class="fa-solid fa-door-open mr-1.5"></i>Registra tu salida de turno.';
          }
          if (inputFondo) inputFondo.value = '0';
          if (inputContado) inputContado.value = '0';
          return;
        }

        try {
          const hoyIso = new Date().toLocaleDateString('sv-SE');
          const resumen = await this.api.get('/caja/resumen-corte-hoy', { fecha_local: hoyIso });
          this._corteModoActivo = resumen.modo_corte_caja || 'ciego_reconteo';
          this._corteMostrarEsperados = Boolean(resumen.mostrar_esperados);

          if (this._corteMostrarEsperados) {
            const efec = Number(resumen.efectivo_esperado || 0);
            const tarj = Number(resumen.tarjeta_hoy || 0);
            const transf = Number(resumen.transferencia_hoy || 0);
            this._efectivoVentasHoy = efec;

            if (gridEsperados) gridEsperados.classList.remove('hidden');
            if (boxDif) boxDif.classList.remove('hidden');
            if (bannerCiego) bannerCiego.classList.add('hidden');

            const elEfec = document.getElementById('corte-efectivo-esperado');
            const elTarj = document.getElementById('corte-tarjeta-hoy');
            const elTransf = document.getElementById('corte-transferencia-hoy');
            if (elEfec) elEfec.textContent = `$${efec.toFixed(2)}`;
            if (elTarj) elTarj.textContent = `$${tarj.toFixed(2)}`;
            if (elTransf) elTransf.textContent = `$${transf.toFixed(2)}`;
            if (inputFondo) inputFondo.value = '0';
            if (inputContado) inputContado.value = efec.toFixed(2);
            actualizarDiferenciaCorte();
          } else {
            this._efectivoVentasHoy = 0;
            if (gridEsperados) gridEsperados.classList.add('hidden');
            if (boxDif) boxDif.classList.add('hidden');
            if (bannerCiego) {
              bannerCiego.classList.remove('hidden');
              bannerCiego.innerHTML =
                this._corteModoActivo === 'ciego_reconteo'
                  ? '<i class="fa-solid fa-eye-slash mr-1.5"></i><strong>Corte Ciego con Reconteo:</strong> Cuenta físicamente tu gaveta e ingresa el monto real. Si hay diferencia el sistema te pedirá verificar antes de cerrar.'
                  : '<i class="fa-solid fa-eye-slash mr-1.5"></i><strong>Corte 100% Ciego:</strong> Cuenta físicamente tu gaveta e ingresa el efectivo real. La conciliación se audita directamente en la bitácora del Dueño.';
            }
            if (inputFondo) inputFondo.value = '0';
            if (inputContado) {
              inputContado.value = '';
              inputContado.focus();
            }
          }
        } catch (_) {}
      });
    }

    if (formCorte) {
      formCorte.addEventListener('submit', async (e) => {
        e.preventDefault();
        const monto = Number(inputContado?.value || 0);
        const fondo = Number(inputFondo?.value || 0);
        const nota = inputNotaCorte?.value.trim() || '';
        const hoyIso = new Date().toLocaleDateString('sv-SE');

        try {
          const res = await this.session.cerrarTurno(monto, {
            fondo_inicial: fondo,
            fecha_local: hoyIso,
            intento_corte: this._corteIntentoActual,
            nota_aclaracion: nota || null,
            validar_corte: true,
          });

          if (res && res.requiere_reconteo && res.cerrado === false) {
            this._corteIntentoActual += 1;
            if (alertaReconteo) {
              alertaReconteo.textContent =
                res.mensaje ||
                'Tu conteo no coincide con la caja del día. Vuelve a contar la gaveta y revisa cobros Efectivo vs. Tarjeta.';
              alertaReconteo.classList.remove('hidden');
            }
            if (wrapNotaCorte) wrapNotaCorte.classList.remove('hidden');
            if (btnSubmitCorte) {
              btnSubmitCorte.innerHTML =
                '<i class="fa-solid fa-check-double mr-1"></i>Confirmar 2do Conteo y Cerrar Turno';
            }
            inputContado?.focus();
            inputContado?.select?.();
            return;
          }

          modalCorte?.classList.add('hidden');
          if (res && res.faltante_detectado && Number(res.faltante_detectado) > 0) {
            this.notify(
              `Turno cerrado · Faltante detectado de $${Number(res.faltante_detectado).toFixed(2)} MXN (reportado en bitácora al Dueño).`,
              'warning'
            );
          } else {
            this.notify(
              res?.mensaje || 'Corte de caja registrado y turno cerrado correctamente.',
              'info'
            );
          }
          await this.mostrarPantallaLogin();
        } catch (err) {
          this.session.clearSession();
          modalCorte?.classList.add('hidden');
          this.notify(`Sesión finalizada (${err.message})`, 'warning');
          await this.mostrarPantallaLogin();
        }
      });
    }
  }

  // -------------------------------------------------------------------------
  // AUTORIZACIÓN DE SUPERVISOR (PIN INMEDIATO + APROBACIÓN REMOTA EN LÍNEA)
  // -------------------------------------------------------------------------
  bindAutorizacionesEvents() {
    const btnOpenBandeja = document.getElementById('btn-open-autorizaciones');
    const modalBandeja = document.getElementById('modal-bandeja-autorizaciones');
    const btnCerrarBandeja = document.getElementById('btn-cerrar-bandeja-auth');
    const btnRefreshBandeja = document.getElementById('btn-refresh-bandeja-auth');

    if (btnOpenBandeja) {
      btnOpenBandeja.addEventListener('click', () => this.abrirBandejaAutorizaciones());
    }
    if (btnCerrarBandeja && modalBandeja) {
      btnCerrarBandeja.addEventListener('click', () => modalBandeja.classList.add('hidden'));
      modalBandeja.addEventListener('click', (e) => {
        if (e.target === modalBandeja) modalBandeja.classList.add('hidden');
      });
    }
    if (btnRefreshBandeja) {
      btnRefreshBandeja.addEventListener('click', () => this.cargarBandejaAutorizaciones());
    }

    // Modal de solicitud / ingreso de PIN de supervisor
    const modalSup = document.getElementById('modal-autorizacion-supervisor');
    const btnCerrarSup = document.getElementById('btn-cerrar-modal-auth-sup');
    const btnCancelarPin = document.getElementById('btn-cancelar-auth-sup');
    const btnCancelarRemoto = document.getElementById('btn-cancelar-auth-remoto');
    const tabPin = document.getElementById('tab-auth-modo-pin');
    const tabRemoto = document.getElementById('tab-auth-modo-remoto');
    const formPin = document.getElementById('form-auth-sup-pin');
    const formRemoto = document.getElementById('form-auth-sup-remoto');

    const cerrarModalSup = () => {
      if (this._remoteWaitTimer) {
        clearInterval(this._remoteWaitTimer);
        this._remoteWaitTimer = null;
      }
      this._authSupContext = null;
      modalSup?.classList.add('hidden');
    };

    if (btnCerrarSup) btnCerrarSup.addEventListener('click', cerrarModalSup);
    if (btnCancelarPin) btnCancelarPin.addEventListener('click', cerrarModalSup);
    if (btnCancelarRemoto) btnCancelarRemoto.addEventListener('click', cerrarModalSup);
    if (modalSup) {
      modalSup.addEventListener('click', (e) => {
        if (e.target === modalSup) cerrarModalSup();
      });
    }

    const activarTab = (modo) => {
      if (!tabPin || !tabRemoto || !formPin || !formRemoto) return;
      if (modo === 'remoto') {
        tabRemoto.className = 'py-2 px-3 rounded-lg bg-white text-slate-900 font-extrabold text-[11px] shadow-2xs transition cursor-pointer';
        tabPin.className = 'py-2 px-3 rounded-lg text-slate-600 hover:text-slate-900 font-bold text-[11px] transition cursor-pointer';
        formPin.classList.add('hidden');
        formRemoto.classList.remove('hidden');
      } else {
        tabPin.className = 'py-2 px-3 rounded-lg bg-white text-slate-900 font-extrabold text-[11px] shadow-2xs transition cursor-pointer';
        tabRemoto.className = 'py-2 px-3 rounded-lg text-slate-600 hover:text-slate-900 font-bold text-[11px] transition cursor-pointer';
        formRemoto.classList.add('hidden');
        formPin.classList.remove('hidden');
        document.getElementById('input-auth-sup-pin')?.focus();
      }
    };

    if (tabPin) tabPin.addEventListener('click', () => activarTab('pin'));
    if (tabRemoto) tabRemoto.addEventListener('click', () => activarTab('remoto'));
    this._activarTabAuthSup = activarTab;

    if (formPin) {
      formPin.addEventListener('submit', async (e) => {
        e.preventDefault();
        const pinInput = document.getElementById('input-auth-sup-pin');
        const errEl = document.getElementById('auth-sup-error');
        const pin = (pinInput?.value || '').trim();
        if (!pin) {
          if (errEl) {
            errEl.textContent = 'Ingresa el PIN de un Dueño o Administrador (o el código de 6 dígitos).';
            errEl.classList.remove('hidden');
          }
          return;
        }
        if (errEl) errEl.classList.add('hidden');
        const ctx = this._authSupContext;
        if (!ctx || typeof ctx.onPinSubmit !== 'function') return;

        try {
          await ctx.onPinSubmit(pin);
          if (pinInput) pinInput.value = '';
          cerrarModalSup();
        } catch (err) {
          if (errEl) {
            errEl.textContent = err.message || 'PIN de supervisor inválido.';
            errEl.classList.remove('hidden');
          }
        }
      });
    }

    if (formRemoto) {
      formRemoto.addEventListener('submit', async (e) => {
        e.preventDefault();
        const ctx = this._authSupContext;
        if (!ctx) return;

        const motivoInput = document.getElementById('input-auth-sup-motivo');
        const btnEnviar = document.getElementById('btn-enviar-auth-remoto');
        const estadoBox = document.getElementById('auth-sup-remoto-estado');
        const tituloEl = document.getElementById('auth-sup-remoto-titulo');
        const folioEl = document.getElementById('auth-sup-remoto-folio');
        const detalleEl = document.getElementById('auth-sup-remoto-detalle');

        const motivo = (motivoInput?.value || '').trim();
        if (!motivo) {
          this.notify('Escribe el motivo para que el Dueño/Supervisor pueda aprobar desde su celular.', 'warning');
          motivoInput?.focus();
          return;
        }

        try {
          if (btnEnviar) btnEnviar.disabled = true;
          const res = await this.api.post('/autorizaciones/solicitar', {
            accion: ctx.accion || 'cancelar_cita',
            recurso_id: ctx.recursoId,
            motivo,
            resumen: ctx.resumen || ctx.descripcion || '',
          });
          const sol = res.solicitud || {};
          if (estadoBox) estadoBox.classList.remove('hidden');
          if (folioEl) folioEl.textContent = `Folio #${String(sol.id || '').slice(0, 8)}`;
          if (tituloEl) tituloEl.textContent = 'Solicitud enviada · Esperando aprobación en línea...';
          if (detalleEl) {
            detalleEl.innerHTML =
              'El Dueño o Administrador ya puede aprobarla desde su celular o PC en <strong>Autorizaciones</strong>.';
          }
          this.notify('Solicitud enviada al Dueño/Supervisor. Esperando aprobación...', 'info');

          if (this._remoteWaitTimer) clearInterval(this._remoteWaitTimer);
          this._remoteWaitTimer = setInterval(async () => {
            try {
              const data = await this.api.get('/autorizaciones/pendientes');
              const actual = (data.solicitudes || []).find((x) => x.id === sol.id);
              if (!actual) return;

              if (actual.estado === 'consumida') {
                clearInterval(this._remoteWaitTimer);
                this._remoteWaitTimer = null;
                this.notify(
                  `Aprobado y ejecutado remotamente por ${actual.supervisor_nombre || 'Supervisor'}.`,
                  'success'
                );
                if (typeof ctx.onRemoteApproved === 'function') {
                  await ctx.onRemoteApproved(actual, true);
                }
                cerrarModalSup();
              } else if (actual.estado === 'aprobada') {
                clearInterval(this._remoteWaitTimer);
                this._remoteWaitTimer = null;
                this.notify(
                  `Aprobado remotamente por ${actual.supervisor_nombre || 'Supervisor'}. Aplicando acción...`,
                  'success'
                );
                if (typeof ctx.onRemoteApproved === 'function') {
                  await ctx.onRemoteApproved(actual, false);
                }
                cerrarModalSup();
              } else if (actual.estado === 'rechazada') {
                clearInterval(this._remoteWaitTimer);
                this._remoteWaitTimer = null;
                if (tituloEl) tituloEl.textContent = 'Solicitud rechazada por el Supervisor';
                if (detalleEl) {
                  detalleEl.textContent = actual.nota_supervisor
                    ? `Motivo: ${actual.nota_supervisor}`
                    : 'El supervisor rechazó esta solicitud.';
                }
                if (btnEnviar) btnEnviar.disabled = false;
                this.notify('El Supervisor rechazó la solicitud.', 'warning');
              }
            } catch (_) {}
          }, 4000);
        } catch (err) {
          if (btnEnviar) btnEnviar.disabled = false;
          this.notify(`No se pudo enviar la solicitud: ${err.message}`, 'error');
        }
      });
    }
  }

  solicitarAutorizacionSupervisor({ accion, recursoId, descripcion, resumen = '', onPinSubmit, onRemoteApproved }) {
    const modal = document.getElementById('modal-autorizacion-supervisor');
    if (!modal) return;

    if (this._remoteWaitTimer) {
      clearInterval(this._remoteWaitTimer);
      this._remoteWaitTimer = null;
    }

    this._authSupContext = { accion, recursoId, descripcion, resumen, onPinSubmit, onRemoteApproved };

    const descEl = document.getElementById('auth-sup-descripcion');
    const pinInput = document.getElementById('input-auth-sup-pin');
    const motivoInput = document.getElementById('input-auth-sup-motivo');
    const errEl = document.getElementById('auth-sup-error');
    const estadoBox = document.getElementById('auth-sup-remoto-estado');
    const btnEnviar = document.getElementById('btn-enviar-auth-remoto');

    if (descEl) descEl.textContent = descripcion || 'Esta operación requiere autorización de Supervisor.';
    if (pinInput) pinInput.value = '';
    if (motivoInput) motivoInput.value = '';
    if (errEl) errEl.classList.add('hidden');
    if (estadoBox) estadoBox.classList.add('hidden');
    if (btnEnviar) btnEnviar.disabled = false;

    if (typeof this._activarTabAuthSup === 'function') {
      this._activarTabAuthSup('pin');
    }
    modal.classList.remove('hidden');
    pinInput?.focus();
  }

  actualizarVisibilidadAutorizaciones() {
    const btn = document.getElementById('btn-open-autorizaciones');
    const esSup = this.session.esSupervisorReal();
    if (btn) {
      btn.classList.toggle('hidden', !esSup);
    }
    if (esSup) {
      this.iniciarPollingAutorizaciones();
    } else {
      this.detenerPollingAutorizaciones();
    }
  }

  iniciarPollingAutorizaciones() {
    this.detenerPollingAutorizaciones();
    this.actualizarBadgeAutorizaciones();
    this._authPollTimer = setInterval(() => {
      if (this.session.esSupervisorReal()) {
        this.actualizarBadgeAutorizaciones();
      }
    }, 15000);
  }

  detenerPollingAutorizaciones() {
    if (this._authPollTimer) {
      clearInterval(this._authPollTimer);
      this._authPollTimer = null;
    }
  }

  async actualizarBadgeAutorizaciones() {
    try {
      const data = await this.api.get('/autorizaciones/pendientes', { solo_pendientes: true });
      const count = Number(data.pendientes_count || 0);
      const badge = document.getElementById('badge-autorizaciones-pendientes');
      if (badge) {
        badge.textContent = String(count);
        badge.classList.toggle('hidden', count <= 0);
      }
    } catch (_) {}
  }

  async abrirBandejaAutorizaciones() {
    const modal = document.getElementById('modal-bandeja-autorizaciones');
    if (!modal) return;
    modal.classList.remove('hidden');
    await this.cargarBandejaAutorizaciones();
  }

  async cargarBandejaAutorizaciones() {
    const listEl = document.getElementById('bandeja-autorizaciones-lista');
    if (!listEl) return;
    listEl.innerHTML = `<div class="p-6 text-center text-slate-400">Cargando solicitudes...</div>`;

    try {
      const data = await this.api.get('/autorizaciones/pendientes');
      const items = data.solicitudes || [];
      this.actualizarBadgeAutorizaciones();

      if (!items.length) {
        listEl.innerHTML = `
          <div class="p-6 text-center text-slate-500 bg-white rounded-xl border border-slate-200">
            <i class="fa-solid fa-circle-check text-emerald-500 text-2xl mb-2"></i>
            <p class="font-bold text-slate-700">Sin solicitudes pendientes</p>
            <p class="text-[11px] text-slate-400 mt-0.5">Cuando un cajero o recepcionista solicite cancelar o revertir una cita, aparecerá aquí para aprobarla con 1 toque.</p>
          </div>
        `;
        return;
      }

      const accionLabel = (acc) => {
        const map = {
          cancelar_cita: 'Cancelar Cita',
          revertir_cobro_cita: 'Revertir Cobro / No Asistió',
          editar_precio_cita: 'Descuento / Rebaja de Precio',
          ajuste_caja: 'Ajuste Negativo en Caja',
        };
        return map[acc] || acc;
      };

      const badgeEstado = (est) => {
        const map = {
          pendiente: 'bg-amber-100 text-amber-800 border-amber-200',
          aprobada: 'bg-emerald-100 text-emerald-800 border-emerald-200',
          consumida: 'bg-blue-100 text-blue-800 border-blue-200',
          rechazada: 'bg-rose-100 text-rose-800 border-rose-200',
          expirada: 'bg-slate-100 text-slate-500 border-slate-200',
        };
        return map[est] || 'bg-slate-100 text-slate-700 border-slate-200';
      };

      listEl.innerHTML = items
        .slice(0, 20)
        .map((s) => {
          const esPend = s.estado === 'pendiente';
          const hora = s.creada_en
            ? new Date(s.creada_en).toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' })
            : '';
          return `
            <div class="bg-white rounded-xl border ${esPend ? 'border-amber-300 shadow-sm' : 'border-slate-200'} p-3.5 space-y-2.5">
              <div class="flex items-start justify-between gap-2">
                <div>
                  <span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-extrabold border ${badgeEstado(s.estado)} uppercase">
                    ${s.estado}
                  </span>
                  <h4 class="font-extrabold text-slate-900 text-xs mt-1">${accionLabel(s.accion)}</h4>
                  <p class="text-[11px] text-slate-500">
                    Solicita: <strong class="text-slate-700">${s.solicitante_nombre}</strong> (${s.solicitante_rol}) · ${hora}
                  </p>
                </div>
                ${
                  s.codigo_aprobacion
                    ? `<div class="text-right shrink-0">
                        <span class="block text-[9px] font-bold uppercase text-slate-400">Código OTP</span>
                        <span class="font-mono font-black text-sm text-indigo-700 tracking-wider">${s.codigo_aprobacion}</span>
                      </div>`
                    : ''
                }
              </div>

              ${s.resumen ? `<p class="text-[11px] font-semibold text-slate-700 bg-slate-50 rounded-lg px-2.5 py-1.5 border border-slate-100">${s.resumen}</p>` : ''}
              <p class="text-[11px] text-slate-600"><strong class="text-slate-700">Motivo:</strong> ${s.motivo || 'Sin motivo'}</p>

              ${
                esPend
                  ? `<div class="grid grid-cols-2 gap-2 pt-1">
                      <button type="button" data-auth-resolver="rechazar" data-auth-id="${s.id}"
                        class="py-2 px-3 rounded-xl bg-rose-50 hover:bg-rose-100 border border-rose-200 text-rose-700 font-extrabold text-xs transition cursor-pointer">
                        <i class="fa-solid fa-xmark mr-1"></i>Rechazar
                      </button>
                      <button type="button" data-auth-resolver="aprobar" data-auth-id="${s.id}"
                        class="py-2 px-3 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold text-xs shadow transition cursor-pointer">
                        <i class="fa-solid fa-check mr-1"></i>Aprobar
                      </button>
                    </div>`
                  : s.supervisor_nombre
                  ? `<p class="text-[10px] text-slate-400">Resuelta por <strong>${s.supervisor_nombre}</strong> (${s.supervisor_rol})</p>`
                  : ''
              }
            </div>
          `;
        })
        .join('');

      listEl.querySelectorAll('[data-auth-resolver]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const id = btn.getAttribute('data-auth-id');
          const decision = btn.getAttribute('data-auth-resolver');
          await this.resolverSolicitudRemota(id, decision);
        });
      });
    } catch (err) {
      listEl.innerHTML = `<div class="p-4 text-center text-rose-600 bg-rose-50 rounded-xl">${err.message}</div>`;
    }
  }

  async resolverSolicitudRemota(solicitudId, decision) {
    try {
      const res = await this.api.post(`/autorizaciones/${solicitudId}/resolver`, {
        decision,
        ejecutar_accion: true,
      });
      this.notify(res.mensaje || 'Solicitud actualizada.', decision === 'aprobar' ? 'success' : 'info');
      await this.cargarBandejaAutorizaciones();
      if (res.accion_ejecutada && this.views.agenda && typeof this.views.agenda._sincronizarVistasDependientes === 'function') {
        await this.views.agenda._sincronizarVistasDependientes();
      }
    } catch (err) {
      this.notify(`Error al resolver solicitud: ${err.message}`, 'error');
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const app = new App();
  app.init();
  window.furgoApp = app;
});
