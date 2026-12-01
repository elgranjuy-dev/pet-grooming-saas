/**
 * AdSenseManager.js
 * Gestor POO de monetización publicitaria con Google AdSense para furgo.mx (Tarea 2.4).
 * - Carga el script `adsbygoogle.js` EXCLUSIVAMENTE cuando el plan vigente es `freemium`.
 * - Renderiza contenedores con medidas oficiales estándar de Google AdSense:
 *   1. Encabezado superior en DashboardView y AgendaView:
 *      Leaderboard 728x90 px (Desktop) / Large Mobile Banner 320x100 px (Móvil).
 *   2. Menú lateral izquierdo (sidebar):
 *      Small Square 200x200 px (encaja exacto dentro del ancho de 248 px del sidebar).
 * - Oculta y limpia completamente los anuncios y el script al operar en planes de pago
 *   (Básico, Pro, Enterprise), al cerrar sesión o en cuentas bloqueadas por pago.
 */
export class AdSenseManager {
  static SCRIPT_ID = 'furgo-adsense-script';
  static ADSENSE_SRC_BASE = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js';

  static SLOTS = {
    dashboard: {
      containerId: 'adsense-slot-dashboard',
      label: 'Encabezado Dashboard',
      placement: 'leaderboard',
      desktopSize: '728×90',
      mobileSize: '320×100',
      formatName: 'Leaderboard',
    },
    agenda: {
      containerId: 'adsense-slot-agenda',
      label: 'Encabezado Agenda',
      placement: 'leaderboard',
      desktopSize: '728×90',
      mobileSize: '320×100',
      formatName: 'Leaderboard',
    },
    sidebar: {
      containerId: 'adsense-slot-sidebar',
      label: 'Menú Lateral',
      placement: 'sidebar_square',
      desktopSize: '200×200',
      mobileSize: '200×200',
      formatName: 'Small Square',
    },
  };

  constructor(apiClient, sessionManager, onRequestUpgrade = null) {
    this.api = apiClient;
    this.session = sessionManager;
    this.onRequestUpgrade = typeof onRequestUpgrade === 'function' ? onRequestUpgrade : null;

    this.serverConfig = null;
    this.configOrgId = null;
    this.renderedSlots = new Map();
  }

  static normalizarPlan(plan) {
    return String(plan || '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .trim()
      .toLowerCase();
  }

  static isFreemiumPlan(plan) {
    const norm = AdSenseManager.normalizarPlan(plan);
    return norm === 'freemium' || norm === 'gratis' || norm === 'free';
  }

  static isValidClientId(clientId) {
    return /^ca-pub-\d{6,}$/.test(String(clientId || '').trim());
  }

  getPlanActual() {
    const s = this.session?.getSession?.() || null;
    if (!s) return '';
    if (this.serverConfig && this.configOrgId === s.organizacion_id && this.serverConfig.plan) {
      return this.serverConfig.plan;
    }
    return s.organizacion_plan || '';
  }

  isSessionFreemium() {
    const s = this.session?.getSession?.() || null;
    if (!s || !s.organizacion_id) return false;
    if (typeof this.session?.isCuentaBloqueada === 'function' && this.session.isCuentaBloqueada()) {
      return false;
    }

    if (this.serverConfig && this.configOrgId === s.organizacion_id) {
      return Boolean(this.serverConfig.mostrar_anuncios) && AdSenseManager.isFreemiumPlan(this.serverConfig.plan);
    }

    return AdSenseManager.isFreemiumPlan(s.organizacion_plan);
  }

  getEffectiveAdConfig() {
    const globalCfg =
      typeof window !== 'undefined' && window.FURGO_ADSENSE_CONFIG
        ? window.FURGO_ADSENSE_CONFIG
        : {};
    const srv = this.serverConfig || {};
    const clientId = String(srv.client_id || globalCfg.client_id || '').trim();
    const slots = {
      dashboard: String(srv.slots?.dashboard || globalCfg.slots?.dashboard || '').trim(),
      agenda: String(srv.slots?.agenda || globalCfg.slots?.agenda || '').trim(),
      sidebar: String(srv.slots?.sidebar || globalCfg.slots?.sidebar || '').trim(),
    };
    const testMode = Boolean(srv.test_mode || globalCfg.test_mode);

    return {
      clientId: AdSenseManager.isValidClientId(clientId) ? clientId : null,
      slots,
      testMode,
    };
  }

  async syncWithSession({ forceRefresh = false } = {}) {
    const s = this.session?.getSession?.() || null;
    if (!s || !s.organizacion_id) {
      this.hideAndCleanup();
      return { mostrar_anuncios: false, plan: null };
    }

    if (typeof this.session?.isCuentaBloqueada === 'function' && this.session.isCuentaBloqueada()) {
      this.hideAndCleanup();
      return { mostrar_anuncios: false, plan: s.organizacion_plan || null };
    }

    const debeConsultar = forceRefresh || !this.serverConfig || this.configOrgId !== s.organizacion_id;
    if (debeConsultar && this.api && typeof this.api.get === 'function') {
      try {
        const res = await this.api.get('/adsense-config');
        this.serverConfig = res || null;
        this.configOrgId = s.organizacion_id;

        if (res && res.plan && s.organizacion_plan !== res.plan) {
          const updated = { ...s, organizacion_plan: res.plan };
          if (typeof this.session.saveSession === 'function') {
            this.session.saveSession(updated);
          }
          const planBadge = typeof document !== 'undefined' ? document.getElementById('sidebar-plan-nombre') : null;
          if (planBadge) {
            planBadge.textContent = `Plan ${res.plan}`;
          }
        }
      } catch (_) {
        if (this.configOrgId !== s.organizacion_id) {
          this.serverConfig = null;
          this.configOrgId = s.organizacion_id;
        }
      }
    }

    if (!this.isSessionFreemium()) {
      this.hideAndCleanup();
      return { mostrar_anuncios: false, plan: this.getPlanActual() };
    }

    const cfg = this.getEffectiveAdConfig();
    if (cfg.clientId) {
      this.ensureScriptLoaded(cfg.clientId);
    }

    this.renderAllSlots();
    return { mostrar_anuncios: true, plan: this.getPlanActual(), client_id: cfg.clientId };
  }

  ensureScriptLoaded(clientId) {
    if (typeof document === 'undefined') return false;
    if (!this.isSessionFreemium()) return false;
    if (!AdSenseManager.isValidClientId(clientId)) return false;

    const existing = document.getElementById(AdSenseManager.SCRIPT_ID);
    const expectedSrc = `${AdSenseManager.ADSENSE_SRC_BASE}?client=${encodeURIComponent(clientId)}`;
    if (existing) {
      if (existing.getAttribute('src') === expectedSrc) {
        return true;
      }
      existing.remove();
    }

    const script = document.createElement('script');
    script.id = AdSenseManager.SCRIPT_ID;
    script.async = true;
    script.src = expectedSrc;
    script.setAttribute('crossorigin', 'anonymous');
    script.dataset.furgoPlan = 'freemium';
    document.head.appendChild(script);
    return true;
  }

  removeAdScript() {
    if (typeof document === 'undefined') return;
    const script = document.getElementById(AdSenseManager.SCRIPT_ID);
    if (script) {
      script.remove();
    }
  }

  hideSlot(slotKey) {
    if (typeof document === 'undefined') return;
    const def = AdSenseManager.SLOTS[slotKey];
    if (!def) return;
    const el = document.getElementById(def.containerId);
    if (!el) return;

    el.classList.add('hidden');
    el.innerHTML = '';
    el.dataset.adState = 'hidden';
    el.dataset.adPlan = AdSenseManager.normalizarPlan(this.getPlanActual()) || 'none';
    this.renderedSlots.delete(slotKey);
  }

  hideAndCleanup() {
    Object.keys(AdSenseManager.SLOTS).forEach((key) => this.hideSlot(key));
    this.removeAdScript();
    this.renderedSlots.clear();
  }

  renderAllSlots() {
    if (!this.isSessionFreemium()) {
      this.hideAndCleanup();
      return;
    }
    Object.keys(AdSenseManager.SLOTS).forEach((key) => this.renderSlot(key));
  }

  _buildSidebarHtml(def, cfg, slotId, isLiveAd) {
    const adBodyHtml = isLiveAd
      ? `
        <div class="w-[200px] h-[200px] mx-auto overflow-hidden rounded-lg bg-slate-950/70 border border-slate-700/80 flex items-center justify-center">
          <ins class="adsbygoogle furgo-adsense-sidebar-square"
            style="display:inline-block;width:200px;height:200px"
            data-ad-client="${cfg.clientId}"
            data-ad-slot="${slotId}"
            ${cfg.testMode ? 'data-adtest="on"' : ''}></ins>
        </div>`
      : `
        <div class="w-[200px] h-[200px] mx-auto rounded-lg bg-gradient-to-br from-slate-800 via-slate-800/95 to-blue-950/80 border border-dashed border-slate-600 p-3 flex flex-col items-center justify-between text-center">
          <span class="px-2 py-0.5 rounded-full bg-blue-500/20 border border-blue-400/30 text-blue-200 text-[9px] font-extrabold uppercase tracking-wider">
            Google AdSense · 200×200
          </span>
          <div class="space-y-1">
            <div class="w-9 h-9 rounded-xl bg-blue-600/25 text-blue-300 flex items-center justify-center mx-auto">
              <i class="fa-solid fa-rectangle-ad text-base"></i>
            </div>
            <p class="text-[11px] font-bold text-slate-100 leading-tight">Small Square Oficial</p>
            <p class="text-[10px] text-slate-400 leading-snug">Solo visible en cuentas Freemium.</p>
          </div>
          <button type="button" data-adsense-upgrade-cta="true"
            class="w-full py-1.5 px-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-bold text-[10px] transition cursor-pointer">
            Quitar anuncios →
          </button>
        </div>`;

    return `
      <div class="rounded-xl bg-slate-800/70 border border-slate-700/80 p-2 space-y-1.5">
        <div class="flex items-center justify-between gap-1 text-[9px] px-0.5">
          <span class="font-bold uppercase tracking-wider text-slate-400">Publicidad · 200×200</span>
          <button type="button" data-adsense-upgrade-cta="true"
            class="text-amber-300 hover:text-amber-200 font-bold hover:underline cursor-pointer">
            Quitar
          </button>
        </div>
        ${adBodyHtml}
      </div>`;
  }

  _buildLeaderboardHtml(def, cfg, slotId, isLiveAd) {
    const adBodyHtml = isLiveAd
      ? `
        <div class="w-full overflow-x-auto flex items-center justify-center py-0.5">
          <ins class="adsbygoogle furgo-adsense-leaderboard"
            data-ad-client="${cfg.clientId}"
            data-ad-slot="${slotId}"
            ${cfg.testMode ? 'data-adtest="on"' : ''}></ins>
        </div>`
      : `
        <div class="w-full overflow-x-auto flex items-center justify-center">
          <div class="furgo-adsense-leaderboard rounded-xl bg-gradient-to-r from-slate-50 via-blue-50/60 to-indigo-50/40 border border-dashed border-slate-300 px-3.5 py-2 flex items-center justify-between gap-3 shrink-0">
            <div class="flex items-center gap-3 min-w-0">
              <div class="w-9 h-9 rounded-xl bg-blue-100 text-blue-700 flex items-center justify-center shrink-0">
                <i class="fa-solid fa-rectangle-ad text-base"></i>
              </div>
              <div class="min-w-0 text-left">
                <p class="text-xs font-extrabold text-slate-800 truncate">
                  Google AdSense · Leaderboard <span class="hidden md:inline">728×90 px</span><span class="md:hidden">320×100 px</span>
                </p>
                <p class="text-[11px] text-slate-500 truncate">
                  Encabezado oficial Plan Freemium (${def.label}) — oculto en planes de pago.
                </p>
              </div>
            </div>
            <button type="button" data-adsense-upgrade-cta="true"
              class="hidden sm:inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-bold text-[11px] shadow-2xs transition shrink-0 cursor-pointer">
              <span>Quitar anuncios</span>
              <i class="fa-solid fa-arrow-right text-[10px]"></i>
            </button>
          </div>
        </div>`;

    return `
      <div class="bg-white rounded-2xl border border-slate-200/90 shadow-2xs px-3 py-2 space-y-1.5">
        <div class="flex items-center justify-between gap-2 text-[10px]">
          <span class="inline-flex items-center gap-1.5 font-bold uppercase tracking-wider text-slate-400">
            <i class="fa-solid fa-circle-info text-slate-400"></i>
            <span>Publicidad · Plan Freemium · <span class="hidden md:inline">728×90</span><span class="md:hidden">320×100</span></span>
          </span>
          <button type="button" data-adsense-upgrade-cta="true"
            class="text-blue-600 hover:text-blue-800 font-bold hover:underline transition cursor-pointer">
            Quitar anuncios (Mejorar plan)
          </button>
        </div>
        ${adBodyHtml}
      </div>`;
  }

  renderSlot(slotKey) {
    if (typeof document === 'undefined') return false;
    const def = AdSenseManager.SLOTS[slotKey];
    if (!def) return false;
    const container = document.getElementById(def.containerId);
    if (!container) return false;

    if (!this.isSessionFreemium()) {
      this.hideSlot(slotKey);
      return false;
    }

    const cfg = this.getEffectiveAdConfig();
    const slotId = cfg.slots[slotKey] || '';
    const isLiveAd = Boolean(cfg.clientId && slotId);
    const renderSignature = isLiveAd
      ? `live:${def.placement}:${cfg.clientId}:${slotId}:${cfg.testMode ? 'test' : 'prod'}`
      : `standby:${def.placement}:freemium`;

    if (
      this.renderedSlots.get(slotKey) === renderSignature &&
      !container.classList.contains('hidden') &&
      container.innerHTML.trim() !== ''
    ) {
      return true;
    }

    if (cfg.clientId) {
      this.ensureScriptLoaded(cfg.clientId);
    }

    container.classList.remove('hidden');
    container.dataset.adState = isLiveAd ? 'live' : 'standby';
    container.dataset.adPlan = 'freemium';
    container.dataset.adFormat = def.formatName;
    container.dataset.adSize = def.desktopSize;

    container.innerHTML =
      def.placement === 'sidebar_square'
        ? this._buildSidebarHtml(def, cfg, slotId, isLiveAd)
        : this._buildLeaderboardHtml(def, cfg, slotId, isLiveAd);

    container.querySelectorAll('[data-adsense-upgrade-cta]').forEach((btn) => {
      btn.addEventListener('click', () => {
        if (this.onRequestUpgrade) {
          this.onRequestUpgrade();
        }
      });
    });

    if (isLiveAd && typeof window !== 'undefined') {
      try {
        window.adsbygoogle = window.adsbygoogle || [];
        window.adsbygoogle.push({});
      } catch (_) {
        // Ad blockers o entornos sin red no deben interrumpir la operación del CRM
      }
    }

    this.renderedSlots.set(slotKey, renderSignature);
    return true;
  }
}
