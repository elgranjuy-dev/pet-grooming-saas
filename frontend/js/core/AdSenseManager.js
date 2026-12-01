/**
 * AdSenseManager.js
 * Gestor POO de monetización publicitaria con Google AdSense para furgo.mx (Tarea 2.4).
 * - Carga el script `adsbygoogle.js` EXCLUSIVAMENTE cuando el plan vigente es `freemium`.
 * - Renderiza contenedores no intrusivos en DashboardView y AgendaView sin obstruir
 *   botones de caja, cobro ni agendamiento.
 * - Oculta y limpia completamente los anuncios y el script al operar en planes de pago
 *   (Básico, Pro, Enterprise), al cerrar sesión o en cuentas bloqueadas por pago.
 */
export class AdSenseManager {
  static SCRIPT_ID = 'furgo-adsense-script';
  static ADSENSE_SRC_BASE = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js';

  static SLOTS = {
    dashboard: {
      containerId: 'adsense-slot-dashboard',
      label: 'Dashboard Operativo',
    },
    agenda: {
      containerId: 'adsense-slot-agenda',
      label: 'Agenda y Turnos',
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

        // Mantener sincronizado el plan en sesión si cambió en servidor (ej. tras upgrade)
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
        // Fallback seguro al plan de sesión si no hubo respuesta del endpoint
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
      ? `live:${cfg.clientId}:${slotId}:${cfg.testMode ? 'test' : 'prod'}`
      : 'standby:freemium';

    // Evitar reinicializar el mismo slot ya montado (protege cuota de impresiones AdSense)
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

    const adBodyHtml = isLiveAd
      ? `
        <div class="w-full overflow-hidden rounded-xl bg-slate-50/70 border border-slate-200/70 px-2 py-1.5 min-h-[72px] max-h-[104px] flex items-center justify-center">
          <ins class="adsbygoogle block w-full"
            style="display:block;min-height:60px;max-height:90px;"
            data-ad-client="${cfg.clientId}"
            data-ad-slot="${slotId}"
            data-ad-format="horizontal"
            data-full-width-responsive="true"
            ${cfg.testMode ? 'data-adtest="on"' : ''}></ins>
        </div>`
      : `
        <div class="w-full rounded-xl bg-gradient-to-r from-slate-50 via-blue-50/40 to-slate-50 border border-dashed border-slate-300 px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div class="flex items-center gap-3 min-w-0">
            <div class="w-8 h-8 rounded-lg bg-blue-100 text-blue-700 flex items-center justify-center shrink-0">
              <i class="fa-solid fa-rectangle-ad text-sm"></i>
            </div>
            <div class="min-w-0">
              <p class="text-xs font-bold text-slate-800 truncate">Espacio publicitario Google AdSense · Plan Freemium</p>
              <p class="text-[11px] text-slate-500">Ubicación no intrusiva (${def.label}). Este banner desaparece automáticamente en planes Básico, Pro y Enterprise.</p>
            </div>
          </div>
          <button type="button" data-adsense-upgrade-cta="true"
            class="px-3 py-1.5 rounded-lg bg-white hover:bg-blue-50 border border-blue-200 text-blue-700 font-bold text-[11px] transition shrink-0 cursor-pointer">
            Quitar anuncios desde $499/mes →
          </button>
        </div>`;

    container.innerHTML = `
      <div class="bg-white/95 rounded-2xl border border-slate-200/90 shadow-2xs p-2.5 sm:p-3 space-y-2">
        <div class="flex items-center justify-between gap-2 text-[10px]">
          <span class="inline-flex items-center gap-1.5 font-bold uppercase tracking-wider text-slate-400">
            <i class="fa-solid fa-circle-info text-slate-400"></i>
            <span>Publicidad · Plan Freemium</span>
          </span>
          <button type="button" data-adsense-upgrade-cta="true"
            class="text-blue-600 hover:text-blue-800 font-bold hover:underline transition cursor-pointer">
            Quitar anuncios (Mejorar plan)
          </button>
        </div>
        ${adBodyHtml}
      </div>`;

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
