/**
 * registro.js — Controlador de Registro Self-Service integrado en el sitio web de furgo.mx (Tarea 3.1B / 3.2)
 * - Consume en vivo GET /api/saas/planes (con fallback referencial offline)
 * - Preselecciona plan desde ?plan=freemium|basico|pro|enterprise
 * - Sincroniza subdominio en tiempo real, fortaleza de contraseña y timestamp legal ISO-8601
 * - Compatible con POST /api/saas/registro (Tarea 3.2) y modo vista previa validada
 */

const REGISTRO_FALLBACK_PLANES = [
  {
    codigo: 'freemium',
    nombre: 'Freemium',
    precio_mensual: 0,
    es_precio_provisional: true,
    max_sucursales: 1,
    max_usuarios: 2,
    max_clientes: 100,
    tiene_anuncios: true,
    caracteristicas: [
      '1 sucursal operativa',
      'Hasta 2 usuarios con PIN',
      'Hasta 100 clientes y expedientes',
      'Incluye espacios de Google AdSense',
    ],
  },
  {
    codigo: 'basico',
    nombre: 'Básico',
    precio_mensual: 499,
    es_precio_provisional: true,
    max_sucursales: 1,
    max_usuarios: 5,
    max_clientes: 500,
    tiene_anuncios: false,
    caracteristicas: [
      'Sin anuncios publicitarios',
      '1 sucursal operativa',
      'Hasta 5 colaboradores con RBAC',
      'Hasta 500 clientes y expedientes',
    ],
  },
  {
    codigo: 'pro',
    nombre: 'Pro',
    precio_mensual: 999,
    es_precio_provisional: true,
    max_sucursales: 5,
    max_usuarios: 25,
    max_clientes: 5000,
    tiene_anuncios: false,
    destacado: true,
    caracteristicas: [
      'Sin anuncios publicitarios',
      'Hasta 5 sucursales aisladas',
      'Hasta 25 colaboradores con PIN',
      'Hasta 5,000 clientes y comisiones',
    ],
  },
  {
    codigo: 'enterprise',
    nombre: 'Enterprise',
    precio_mensual: 2499,
    es_precio_provisional: true,
    max_sucursales: 20,
    max_usuarios: 100,
    max_clientes: 50000,
    tiene_anuncios: false,
    caracteristicas: [
      'Sin anuncios publicitarios',
      'Hasta 20 sucursales',
      'Hasta 100 colaboradores',
      'Hasta 50,000 clientes y soporte prioritario',
    ],
  },
];

function slugifySubdomain(raw) {
  return String(raw || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 42);
}

function escapeRegHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatMXNReg(val) {
  const num = Number(val || 0);
  if (num === 0) return 'Gratis';
  return new Intl.NumberFormat('es-MX', {
    style: 'currency',
    currency: 'MXN',
    maximumFractionDigits: 0,
  }).format(num);
}

function swapCustomSlotImages() {
  document.querySelectorAll('img[data-custom-src]').forEach((img) => {
    const customSrc = img.getAttribute('data-custom-src');
    if (!customSrc) return;
    const probe = new Image();
    probe.onload = () => {
      img.src = customSrc;
    };
    probe.src = customSrc;
  });
}

const LEGAL_VERSION = '1.0';
const SESSION_STORAGE_KEY = 'furgo_session_v1';
const SAAS_TOKEN_KEY = 'saas_token';
const SAAS_ORG_KEY = 'furgo_saas_org_v1';
const PERFILES_STORAGE_KEY = 'furgo_perfiles_permisos_v2';

function persistAutoLoginSession(data) {
  if (!data || !data.token || !data.organizacion_id || !data.sucursal_id || !data.usuario?.id) {
    return false;
  }
  try {
    const orgPayload = data.organizacion || {
      id: data.organizacion_id,
      nombre: data.organizacion_nombre,
      plan: data.plan,
      estado: 'Activa',
      subdominio: data.subdominio,
    };
    const sucursalesList = Array.isArray(data.sucursales) && data.sucursales.length
      ? data.sucursales
      : data.sucursal
        ? [data.sucursal]
        : [];

    const sessionObj = {
      saas_token: data.token,
      organizacion_id: String(data.organizacion_id),
      organizacion_nombre: String(data.organizacion_nombre || orgPayload.nombre || ''),
      organizacion_plan: String(data.plan || orgPayload.plan || 'Freemium'),
      organizacion_estado: String(orgPayload.estado || 'Activa'),
      cuenta_bloqueada: false,
      motivo_bloqueo: null,
      sucursal_id: String(data.sucursal_id),
      sucursal_nombre: String(data.sucursal_nombre || sucursalesList[0]?.nombre || 'Sucursal Matriz'),
      usuario_id: String(data.usuario.id),
      usuario_nombre: String(data.usuario.nombre || 'Dueño'),
      rol: String(data.usuario.rol || 'Dueño'),
      asistencia_id: null,
      hora_entrada: new Date().toISOString(),
      is_impersonating: false,
      impersonate_expires_at: null,
      original_admin: null,
    };

    sessionStorage.setItem(SAAS_TOKEN_KEY, String(data.token));
    sessionStorage.setItem(
      SAAS_ORG_KEY,
      JSON.stringify({ organizacion: orgPayload, sucursales: sucursalesList })
    );
    sessionStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(sessionObj));

    if (Array.isArray(data.perfiles) && data.perfiles.length) {
      localStorage.setItem(PERFILES_STORAGE_KEY, JSON.stringify(data.perfiles));
    }
    return true;
  } catch {
    return false;
  }
}

async function initRegistroPage() {
  const yearEl = document.getElementById('reg-footer-year');
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());

  swapCustomSlotImages();

  const params = new URLSearchParams(window.location.search);
  const initialPlanParam = (params.get('plan') || 'freemium').trim().toLowerCase();
  const billingParam = (params.get('billing') || params.get('ciclo') || 'mensual').trim().toLowerCase();
  const cicloFacturacion = billingParam === 'anual' ? 'anual' : 'mensual';

  let planes = [...REGISTRO_FALLBACK_PLANES];
  let addons = [];
  let preciosProvisionales = true;

  try {
    const resp = await fetch('/api/saas/planes', { cache: 'no-store' });
    if (resp.ok) {
      const cat = await resp.json();
      if (Array.isArray(cat.planes) && cat.planes.length) {
        planes = cat.planes;
      }
      if (Array.isArray(cat.addons)) {
        addons = cat.addons;
      }
      preciosProvisionales = Boolean(cat.precios_provisionales);
    }
  } catch {
    // Fallback offline silencioso
  }

  let selectedPlanCode = planes.some((p) => p.codigo === initialPlanParam)
    ? initialPlanParam
    : planes[0]?.codigo || 'freemium';

  const form = document.getElementById('form-registro-selfservice');
  const orgInput = document.getElementById('reg-org-nombre');
  const subInput = document.getElementById('reg-subdominio');
  const subStatusEl = document.getElementById('reg-sub-status');
  const pwdInput = document.getElementById('reg-password');
  const pwdFill = document.getElementById('reg-pwd-fill');
  const pwdLabel = document.getElementById('reg-pwd-label');
  const plansGrid = document.getElementById('reg-plans-grid');
  const addonsSec = document.getElementById('reg-addons-section');
  const addonsGrid = document.getElementById('reg-addons-grid');
  const resultCard = document.getElementById('reg-result-card');
  const apiErrEl = document.getElementById('reg-api-error');

  let subUserEdited = false;
  let subCheckTimer = null;
  let subCheckController = null;
  let lastSubAvailable = null;

  const checkSvg = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><polyline points="20 6 9 17 4 12" /></svg>`;

  function renderSubStatus(state, text, suggestion = null) {
    if (!subStatusEl) return;
    subStatusEl.className = 'subdomain-status';
    if (state === 'ok') subStatusEl.classList.add('is-ok');
    if (state === 'taken') subStatusEl.classList.add('is-taken');

    if (!text) {
      subStatusEl.innerHTML = '';
      return;
    }

    const suggestBtn = suggestion
      ? `<button type="button" class="subdomain-status__suggest" data-use-suggestion="${escapeRegHtml(suggestion)}">Usar ${escapeRegHtml(suggestion)}.furgo.mx</button>`
      : '';
    subStatusEl.innerHTML = `<span>${escapeRegHtml(text)}</span>${suggestBtn}`;

    const btnSug = subStatusEl.querySelector('[data-use-suggestion]');
    btnSug?.addEventListener('click', () => {
      const sug = btnSug.getAttribute('data-use-suggestion');
      if (sug && subInput) {
        subUserEdited = true;
        subInput.value = sug;
        setErr('subdominio', '');
        updateSummary();
        scheduleSubdomainCheck(sug, 0);
      }
    });
  }

  function scheduleSubdomainCheck(rawSub, delayMs = 380) {
    if (subCheckTimer) clearTimeout(subCheckTimer);
    if (subCheckController) {
      subCheckController.abort();
      subCheckController = null;
    }

    const clean = slugifySubdomain(rawSub);
    if (!clean || clean.length < 3) {
      lastSubAvailable = null;
      renderSubStatus('idle', '');
      return;
    }

    renderSubStatus('checking', `Verificando disponibilidad de ${clean}.furgo.mx...`);
    subCheckTimer = setTimeout(async () => {
      subCheckController = new AbortController();
      try {
        const res = await fetch(
          `/api/saas/registro/disponibilidad?subdominio=${encodeURIComponent(clean)}`,
          { cache: 'no-store', signal: subCheckController.signal }
        );
        if (!res.ok) {
          if (res.status === 429) {
            renderSubStatus('idle', 'Demasiadas verificaciones; espera unos segundos.');
          } else {
            renderSubStatus('idle', '');
          }
          return;
        }
        const info = await res.json();
        if (slugifySubdomain(subInput?.value) !== clean) return;

        if (info.subdominio_disponible === true) {
          lastSubAvailable = true;
          setErr('subdominio', '');
          renderSubStatus('ok', `✓ ${clean}.furgo.mx está disponible`);
        } else if (info.subdominio_disponible === false) {
          lastSubAvailable = false;
          renderSubStatus(
            'taken',
            info.motivo_subdominio || 'Ese subdominio no está disponible.',
            info.sugerencia_subdominio || null
          );
        }
      } catch (err) {
        if (err?.name !== 'AbortError') {
          renderSubStatus('idle', '');
        }
      }
    }, delayMs);
  }

  function updateSummary() {
    const plan = planes.find((p) => p.codigo === selectedPlanCode) || planes[0];
    if (!plan) return;

    const orgVal = (orgInput?.value || '').trim() || 'Tu Estética Canina';
    const subVal = slugifySubdomain(subInput?.value || orgVal) || 'mi-estetica';

    const sumOrg = document.getElementById('reg-sum-org');
    const sumUrl = document.getElementById('reg-sum-url');
    const sumBadge = document.getElementById('reg-sum-badge');
    const sumPrice = document.getElementById('reg-sum-price');
    const sumPeriod = document.getElementById('reg-sum-period');
    const sumProv = document.getElementById('reg-sum-provisional');
    const sumQuotas = document.getElementById('reg-sum-quotas');

    const precioMensual = Number(plan.precio_mensual || 0);
    const precioAnual = Number(plan.precio_anual || Math.round(precioMensual * 10));
    const mostrarAnual = cicloFacturacion === 'anual' && precioMensual > 0;

    if (sumOrg) sumOrg.textContent = orgVal;
    if (sumUrl) sumUrl.textContent = `https://${subVal}.furgo.mx`;
    if (sumBadge) {
      sumBadge.textContent = mostrarAnual
        ? `PLAN ${String(plan.nombre || '').toUpperCase()} · ANUAL`
        : `PLAN ${String(plan.nombre || '').toUpperCase()}`;
    }
    if (sumPrice) sumPrice.textContent = formatMXNReg(mostrarAnual ? precioAnual : precioMensual);
    if (sumPeriod) {
      if (precioMensual === 0) {
        sumPeriod.textContent = '· incluye Google Ads';
      } else if (mostrarAnual) {
        sumPeriod.textContent = 'MXN / año + IVA';
      } else {
        sumPeriod.textContent = 'MXN / mes + IVA';
      }
    }
    if (sumProv) {
      sumProv.hidden = !(preciosProvisionales && precioMensual > 0);
    }
    if (sumQuotas) {
      const items = Array.isArray(plan.caracteristicas) && plan.caracteristicas.length
        ? plan.caracteristicas
        : [
            `Hasta ${plan.max_sucursales} sucursal(es)`,
            `Hasta ${plan.max_usuarios} usuarios con PIN`,
            `Hasta ${Number(plan.max_clientes).toLocaleString('es-MX')} clientes`,
          ];
      sumQuotas.innerHTML = items.map((txt) => `<li>${checkSvg}<span>${escapeRegHtml(txt)}</span></li>`).join('');
    }
  }

  function renderPlans() {
    if (!plansGrid) return;
    plansGrid.innerHTML = planes
      .map((p) => {
        const selected = p.codigo === selectedPlanCode;
        return `
          <button type="button" class="plan-radio-card ${selected ? 'is-selected' : ''}" data-reg-plan="${escapeRegHtml(p.codigo)}" role="radio" aria-checked="${selected}">
            <div class="plan-radio-card__top">
              <span class="plan-radio-card__name">${escapeRegHtml(p.nombre)}</span>
              <span class="plan-radio-card__price">${formatMXNReg(p.precio_mensual)}</span>
            </div>
            <span class="plan-radio-card__meta">
              ${p.max_sucursales} suc. · ${p.max_usuarios} usuarios · ${Number(p.max_clientes).toLocaleString('es-MX')} clientes
            </span>
          </button>`;
      })
      .join('');

    plansGrid.querySelectorAll('[data-reg-plan]').forEach((btn) => {
      btn.addEventListener('click', () => {
        selectedPlanCode = btn.getAttribute('data-reg-plan') || 'freemium';
        renderPlans();
        updateSummary();
      });
    });
  }

  function renderAddons() {
    if (!addonsSec || !addonsGrid || !addons.length) return;
    addonsSec.hidden = false;
    addonsGrid.innerHTML = addons
      .map(
        (ad) => `
        <label class="addon-check-item">
          <input type="checkbox" name="addons_interes" value="${escapeRegHtml(ad.codigo)}" />
          <div>
            <strong style="display:block;color:var(--ink-primary);">${escapeRegHtml(ad.nombre)}</strong>
            <span style="color:var(--ink-muted);font-family:var(--font-mono);font-size:0.74rem;">
              ${formatMXNReg(ad.precio_mensual)}/mes · ${Number(ad.cantidad_incluida).toLocaleString('es-MX')} ${escapeRegHtml(ad.unidad_medida)}
            </span>
          </div>
        </label>`
      )
      .join('');
  }

  const setErr = (field, msg) => {
    const el = form?.querySelector(`[data-error-for="${field}"]`);
    if (el) el.textContent = msg || '';
  };

  orgInput?.addEventListener('input', () => {
    if (!subUserEdited && subInput) {
      subInput.value = slugifySubdomain(orgInput.value);
      scheduleSubdomainCheck(subInput.value);
    }
    updateSummary();
  });

  subInput?.addEventListener('input', () => {
    subUserEdited = true;
    subInput.value = slugifySubdomain(subInput.value);
    setErr('subdominio', '');
    updateSummary();
    scheduleSubdomainCheck(subInput.value);
  });

  pwdInput?.addEventListener('input', () => {
    const val = pwdInput.value || '';
    let score = 0;
    if (val.length >= 8) score += 1;
    if (/[A-Z]/.test(val)) score += 1;
    if (/[0-9]/.test(val)) score += 1;
    if (/[^A-Za-z0-9]/.test(val)) score += 1;

    const widths = ['0%', '28%', '55%', '80%', '100%'];
    const labels = ['Seguridad', 'Débil', 'Media', 'Fuerte', 'Muy fuerte'];
    const colors = ['var(--bg-mist)', '#dc2626', 'var(--accent-tan)', 'var(--accent-blue)', '#16a34a'];

    if (pwdFill) {
      pwdFill.style.width = widths[score];
      pwdFill.style.background = colors[score];
    }
    if (pwdLabel) pwdLabel.textContent = labels[score];
  });

  renderPlans();
  renderAddons();
  updateSummary();

  form?.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (apiErrEl) apiErrEl.textContent = '';

    const fd = new FormData(form);
    const planObj = planes.find((p) => p.codigo === selectedPlanCode) || planes[0];
    const payload = {
      organizacion_nombre: String(fd.get('organizacion_nombre') || '').trim(),
      subdominio: slugifySubdomain(fd.get('subdominio')),
      nombre_propietario: String(fd.get('nombre_propietario') || '').trim(),
      telefono: String(fd.get('telefono') || '').trim(),
      email_propietario: String(fd.get('email_propietario') || '').trim().toLowerCase(),
      password: String(fd.get('password') || ''),
      pin_dueno: String(fd.get('pin_dueno') || '').trim(),
      plan_codigo: planObj?.codigo || 'freemium',
      ciclo_facturacion: cicloFacturacion,
      addons_interes: fd.getAll('addons_interes').map(String),
      acepta_legales: Boolean(document.getElementById('reg-acepta-legales')?.checked),
      acepto_terminos_en: new Date().toISOString(),
      version_terminos: LEGAL_VERSION,
    };

    let valid = true;
    ['organizacion_nombre', 'subdominio', 'nombre_propietario', 'telefono', 'email_propietario', 'password', 'pin_dueno', 'acepta_legales'].forEach(
      (k) => setErr(k, '')
    );

    if (payload.organizacion_nombre.length < 2) { setErr('organizacion_nombre', 'Ingresa el nombre de tu estética.'); valid = false; }
    if (payload.subdominio.length < 3) { setErr('subdominio', 'El subdominio debe tener al menos 3 caracteres.'); valid = false; }
    if (lastSubAvailable === false) { setErr('subdominio', 'Elige un subdominio disponible antes de continuar.'); valid = false; }
    if (payload.nombre_propietario.length < 2) { setErr('nombre_propietario', 'Ingresa tu nombre completo.'); valid = false; }
    if (payload.telefono.replace(/\D/g, '').length < 10) { setErr('telefono', 'Ingresa un número válido de 10 dígitos.'); valid = false; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(payload.email_propietario)) { setErr('email_propietario', 'Ingresa un correo electrónico válido.'); valid = false; }
    if (payload.password.length < 8) { setErr('password', 'La contraseña debe tener al menos 8 caracteres.'); valid = false; }
    if (!/^\d{4}$/.test(payload.pin_dueno)) { setErr('pin_dueno', 'El PIN debe ser de 4 dígitos numéricos.'); valid = false; }
    if (!payload.acepta_legales) { setErr('acepta_legales', 'Debes aceptar el Aviso de Privacidad y los Términos para continuar.'); valid = false; }
    if (!valid) return;

    const btn = document.getElementById('btn-submit-registro');
    const restoreBtn = () => {
      if (btn) {
        btn.disabled = false;
        btn.textContent = 'Crear mi cuenta en furgo.mx →';
      }
    };
    if (btn) {
      btn.disabled = true;
      btn.textContent = 'Creando tu estética...';
    }

    let createdData = null;
    try {
      const resp = await fetch('/api/saas/registro', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      const body = await resp.json().catch(() => ({}));

      if (!resp.ok) {
        if (resp.status === 409 && body.detail && typeof body.detail === 'object') {
          const code = body.detail.code;
          const msg = body.detail.message || 'Registro en conflicto.';
          if (code === 'SUBDOMAIN_UNAVAILABLE') {
            lastSubAvailable = false;
            setErr('subdominio', msg);
            renderSubStatus('taken', msg, body.detail.sugerencia_subdominio || null);
            subInput?.focus();
          } else if (code === 'EMAIL_ALREADY_REGISTERED') {
            setErr('email_propietario', msg);
            document.getElementById('reg-email')?.focus();
          } else if (apiErrEl) {
            apiErrEl.textContent = msg;
          }
          restoreBtn();
          return;
        }

        if (resp.status === 422 && Array.isArray(body.detail)) {
          body.detail.forEach((item) => {
            const loc = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : null;
            const msg = String(item.msg || 'Dato inválido').replace(/^Value error,\s*/i, '');
            if (loc && form.querySelector(`[data-error-for="${loc}"]`)) {
              setErr(String(loc), msg);
            } else if (apiErrEl && !apiErrEl.textContent) {
              apiErrEl.textContent = msg;
            }
          });
          restoreBtn();
          return;
        }

        if (resp.status === 429) {
          const retryAfter = resp.headers.get('Retry-After');
          const msg = typeof body.detail === 'string'
            ? body.detail
            : `Demasiados intentos de registro.${retryAfter ? ` Intenta de nuevo en ${retryAfter}s.` : ''}`;
          if (apiErrEl) apiErrEl.textContent = msg;
          restoreBtn();
          return;
        }

        const genericMsg = typeof body.detail === 'string'
          ? body.detail
          : `No se pudo completar el registro (HTTP ${resp.status}).`;
        if (apiErrEl) apiErrEl.textContent = genericMsg;
        restoreBtn();
        return;
      }

      createdData = body;
    } catch {
      if (apiErrEl) {
        apiErrEl.textContent = 'No pudimos conectar con el servidor de furgo.mx. Verifica tu conexión e intenta nuevamente.';
      }
      restoreBtn();
      return;
    }

    const autoLoggedIn = persistAutoLoginSession(createdData);

    const titleEl = document.getElementById('reg-result-title');
    const descEl = document.getElementById('reg-result-desc');
    const summaryEl = document.getElementById('reg-result-summary');
    const panelBtn = document.getElementById('reg-btn-ir-panel');

    const orgDisplay = createdData.organizacion_nombre || payload.organizacion_nombre;
    const subDisplay = createdData.subdominio || payload.subdominio;
    const planDisplay = createdData.plan || planObj?.nombre || 'Freemium';
    const duracionMs = createdData.duracion_ms ? `${Math.round(createdData.duracion_ms)} ms` : null;

    if (titleEl) {
      titleEl.textContent = `¡${orgDisplay} ya está lista!`;
    }
    if (descEl) {
      descEl.textContent = autoLoggedIn
        ? 'Tu organización, Sucursal Matriz, usuario Dueño y horarios base fueron creados automáticamente. Tu sesión ya está activa: haz clic abajo para entrar directo a tu CRM.'
        : 'Tu organización, Sucursal Matriz y usuario Dueño fueron creados automáticamente. Ya puedes iniciar sesión.';
    }
    if (panelBtn) {
      panelBtn.textContent = autoLoggedIn
        ? 'Entrar directo a mi panel CRM →'
        : 'Ir a iniciar sesión →';
    }
    if (summaryEl) {
      summaryEl.innerHTML = `
        <div><strong>Estética:</strong> ${escapeRegHtml(orgDisplay)}</div>
        <div><strong>Subdominio:</strong> https://${escapeRegHtml(subDisplay)}.furgo.mx</div>
        <div><strong>Sucursal inicial:</strong> ${escapeRegHtml(createdData.sucursal_nombre || 'Sucursal Matriz')}</div>
        <div><strong>Plan activo:</strong> ${escapeRegHtml(planDisplay)} (${escapeRegHtml(cicloFacturacion)})</div>
        <div><strong>Usuario Dueño:</strong> ${escapeRegHtml(createdData.usuario?.nombre || payload.nombre_propietario)} · PIN ${escapeRegHtml(payload.pin_dueno)}</div>
        <div><strong>Correo:</strong> ${escapeRegHtml(payload.email_propietario)}</div>
        <div><strong>Consentimiento legal (v${escapeRegHtml(createdData.version_terminos || LEGAL_VERSION)}):</strong> ${escapeRegHtml(createdData.acepto_terminos_en || payload.acepto_terminos_en)}</div>
        ${duracionMs ? `<div><strong>Aprovisionamiento completado en:</strong> ${escapeRegHtml(duracionMs)}</div>` : ''}
      `;
    }

    form.hidden = true;
    resultCard?.classList.add('is-visible');
    restoreBtn();
  });

  document.getElementById('reg-btn-editar')?.addEventListener('click', () => {
    resultCard?.classList.remove('is-visible');
    if (form) form.hidden = false;
  });
}

document.addEventListener('DOMContentLoaded', initRegistroPage);
