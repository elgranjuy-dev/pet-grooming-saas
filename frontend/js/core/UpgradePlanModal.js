/**
 * UpgradePlanModal.js
 * Controlador POO para el Modal de Actualización de Plan (Upgrade) y Cuotas de furgo.mx.
 * - Se abre automáticamente ante cualquier error HTTP 403 estructurado (`QUOTA_EXCEEDED`).
 * - También puede abrirse manualmente desde el indicador de plan del menú lateral o Configuración
 *   para consultar el consumo actual de sucursales, colaboradores y clientes.
 */
export class UpgradePlanModal {
  static DEFAULT_PLANES = [
    {
      nombre: 'Freemium',
      precio_mensual: 0,
      max_sucursales: 1,
      max_usuarios: 2,
      max_clientes: 100,
      descripcion: 'Ideal para iniciar tu estética canina sin costo fijo (incluye anuncios).',
    },
    {
      nombre: 'Básico',
      precio_mensual: 499,
      max_sucursales: 1,
      max_usuarios: 5,
      max_clientes: 500,
      descripcion: 'Operación diaria sin anuncios para estéticas independientes en crecimiento.',
    },
    {
      nombre: 'Pro',
      precio_mensual: 999,
      max_sucursales: 5,
      max_usuarios: 25,
      max_clientes: 5000,
      descripcion: 'Gestión multi-sucursal, equipo ampliado y hasta 5,000 clientes.',
    },
    {
      nombre: 'Enterprise',
      precio_mensual: 2499,
      max_sucursales: 20,
      max_usuarios: 100,
      max_clientes: 50000,
      descripcion: 'Cadenas y franquicias con operación de alto volumen y soporte prioritario.',
    },
  ];

  constructor(apiClient, sessionManager, notify) {
    this.api = apiClient;
    this.session = sessionManager;
    this.notify = notify;
    this.ultimoContexto = null;
  }

  init() {
    const modal = document.getElementById('modal-upgrade-plan');
    const btnCerrar = document.getElementById('btn-cerrar-modal-upgrade');
    const btnCancelar = document.getElementById('btn-cancelar-modal-upgrade');
    const btnSidebarPlan = document.getElementById('btn-sidebar-plan-cuotas');

    const closeModal = () => this.close();

    if (btnCerrar) btnCerrar.addEventListener('click', closeModal);
    if (btnCancelar) btnCancelar.addEventListener('click', closeModal);
    if (modal) {
      modal.addEventListener('click', (e) => {
        if (e.target === modal) closeModal();
      });
    }

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && modal && !modal.classList.contains('hidden')) {
        closeModal();
      }
    });

    if (btnSidebarPlan) {
      btnSidebarPlan.addEventListener('click', () => this.openResumenCuotas());
    }

    // Escuchar evento global por si alguna vista o cliente HTTP secundario dispara el límite
    window.addEventListener('furgo:quota-exceeded', (event) => {
      if (event?.detail) {
        this.openFromQuotaError(event.detail);
      }
    });
  }

  close() {
    const modal = document.getElementById('modal-upgrade-plan');
    if (modal) modal.classList.add('hidden');
  }

  async openResumenCuotas() {
    const modal = document.getElementById('modal-upgrade-plan');
    if (!modal) return;

    const session = this.session?.getSession() || {};
    this.render({
      modoBloqueo: false,
      plan_actual: session.organizacion_plan || 'Pro',
      organizacion_nombre: session.organizacion_nombre || 'Tu Estética',
      cuotas_actuales: null,
      planes_disponibles: UpgradePlanModal.DEFAULT_PLANES,
      cargando: true,
    });
    modal.classList.remove('hidden');

    try {
      const resumen = await this.api.get('/cuotas');
      this.render({
        modoBloqueo: false,
        plan_actual: resumen.plan_actual,
        plan_sugerido: resumen.plan_sugerido,
        organizacion_nombre: resumen.organizacion_nombre,
        cuotas_actuales: resumen.cuotas,
        planes_disponibles: resumen.planes_disponibles || UpgradePlanModal.DEFAULT_PLANES,
        addons_disponibles: resumen.addons_disponibles || [],
        precios_provisionales: Boolean(resumen.precios_provisionales),
        cargando: false,
      });
    } catch (err) {
      if (this.notify) {
        this.notify(`No se pudieron consultar las cuotas del plan: ${err.message}`, 'warning');
      }
    }
  }

  openFromQuotaError(quotaData = {}) {
    const modal = document.getElementById('modal-upgrade-plan');
    if (!modal) return;

    const session = this.session?.getSession() || {};
    this.ultimoContexto = quotaData;

    this.render({
      modoBloqueo: true,
      recurso: quotaData.recurso || 'clientes',
      recurso_label: quotaData.recurso_label || 'Recurso',
      message:
        quotaData.message ||
        'Has alcanzado el límite de tu plan actual. Actualiza tu plan para continuar.',
      usados: quotaData.usados,
      limite: quotaData.limite,
      plan_actual: quotaData.plan_actual || session.organizacion_plan || 'Básico',
      plan_sugerido: quotaData.plan_sugerido || null,
      organizacion_nombre:
        quotaData.organizacion_nombre || session.organizacion_nombre || 'Tu Estética',
      cuotas_actuales: quotaData.cuotas_actuales || null,
      planes_disponibles:
        Array.isArray(quotaData.planes_disponibles) && quotaData.planes_disponibles.length
          ? quotaData.planes_disponibles
          : UpgradePlanModal.DEFAULT_PLANES,
      cargando: false,
    });

    modal.classList.remove('hidden');
  }

  async verificarCuotaAntesDeAlta(recurso) {
    try {
      const resumen = await this.api.get('/cuotas');
      const info = resumen?.cuotas?.[recurso];
      if (!info || !info.excedido) {
        return true;
      }

      const planActual = resumen.plan_actual || 'Básico';
      const orden = ['Freemium', 'Básico', 'Pro', 'Enterprise'];
      const planes = resumen.planes_disponibles || UpgradePlanModal.DEFAULT_PLANES;
      const campoMax =
        recurso === 'sucursales'
          ? 'max_sucursales'
          : recurso === 'usuarios'
          ? 'max_usuarios'
          : 'max_clientes';
      const idxActual = orden.indexOf(planActual);
      const candidatos = idxActual >= 0 ? orden.slice(idxActual + 1) : [];
      let planSugerido = resumen.plan_sugerido || null;
      for (const pName of candidatos) {
        const pObj = planes.find((x) => x.nombre === pName);
        if (pObj && Number(pObj[campoMax] || 0) > Number(info.usados || 0)) {
          planSugerido = pName;
          break;
        }
      }

      const etiqueta =
        recurso === 'sucursales'
          ? 'sucursales'
          : recurso === 'usuarios'
          ? 'colaboradores'
          : 'clientes';
      const invitacion = planSugerido
        ? `Pasa al siguiente nivel (Plan ${planSugerido}) para seguir creciendo sin interrupciones.`
        : 'Contáctanos para ampliar tu capacidad a la medida.';

      this.openFromQuotaError({
        code: 'QUOTA_EXCEEDED',
        recurso,
        recurso_label: info.label || etiqueta,
        organizacion_nombre: resumen.organizacion_nombre,
        plan_actual: planActual,
        plan_sugerido: planSugerido,
        usados: info.usados,
        limite: info.limite,
        message: `Llegaste al límite de ${info.limite} ${etiqueta} incluidos en tu plan ${planActual} (${info.usados}/${info.limite}). ${invitacion}`,
        cuotas_actuales: resumen.cuotas,
        planes_disponibles: planes.map((p) => ({
          ...p,
          es_recomendado: Boolean(planSugerido && p.nombre === planSugerido),
        })),
      });
      return false;
    } catch (_) {
      // Si falla la pre-consulta, el backend seguirá validando con HTTP 403 al enviar
      return true;
    }
  }

  escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  render(state) {
    const tituloEl = document.getElementById('upgrade-modal-titulo');
    const subtituloEl = document.getElementById('upgrade-modal-subtitulo');
    const planBadgeEl = document.getElementById('upgrade-modal-plan-actual');
    const alertaBox = document.getElementById('upgrade-modal-alerta-bloqueo');
    const alertaMsg = document.getElementById('upgrade-modal-alerta-mensaje');
    const alertaRecurso = document.getElementById('upgrade-modal-alerta-recurso');
    const alertaContador = document.getElementById('upgrade-modal-alerta-contador');
    const cuotasGrid = document.getElementById('upgrade-modal-cuotas-grid');
    const planesGrid = document.getElementById('upgrade-modal-planes-grid');
    const solicitudBox = document.getElementById('upgrade-modal-solicitud-confirmacion');

    if (solicitudBox) {
      solicitudBox.classList.add('hidden');
      solicitudBox.innerHTML = '';
    }

    const planActual = state.plan_actual || 'Pro';
    const orgNombre = state.organizacion_nombre || 'Tu Estética';

    if (tituloEl) {
      tituloEl.textContent = state.modoBloqueo
        ? 'Límite de cuota alcanzado'
        : 'Plan y Cuotas de tu Organización';
    }
    if (subtituloEl) {
      subtituloEl.textContent = state.modoBloqueo
        ? `${orgNombre} llegó al máximo permitido por su plan vigente`
        : `${orgNombre} · Consumo en tiempo real de sucursales, colaboradores y clientes`;
    }
    if (planBadgeEl) {
      planBadgeEl.textContent = `Plan ${planActual}`;
    }

    if (alertaBox) {
      alertaBox.classList.toggle('hidden', !state.modoBloqueo);
      if (state.modoBloqueo) {
        if (alertaMsg) alertaMsg.textContent = state.message || '';
        if (alertaRecurso) alertaRecurso.textContent = state.recurso_label || state.recurso || 'Cuota';
        if (alertaContador) {
          alertaContador.textContent =
            state.usados !== undefined && state.limite !== undefined
              ? `${state.usados} / ${state.limite} usados (100%)`
              : 'Límite alcanzado';
        }
      }
    }

    if (cuotasGrid) {
      if (state.cargando) {
        cuotasGrid.innerHTML = `
          <div class="sm:col-span-3 p-4 rounded-xl bg-slate-50 border border-slate-200 text-center text-slate-400">
            <i class="fa-solid fa-spinner fa-spin mr-1.5"></i>Consultando consumo del plan...
          </div>`;
      } else if (state.cuotas_actuales) {
        const items = [
          {
            key: 'sucursales',
            icon: 'fa-store',
            title: 'Sucursales',
            data: state.cuotas_actuales.sucursales,
          },
          {
            key: 'usuarios',
            icon: 'fa-users',
            title: 'Colaboradores',
            data: state.cuotas_actuales.usuarios,
          },
          {
            key: 'clientes',
            icon: 'fa-address-book',
            title: 'Clientes',
            data: state.cuotas_actuales.clientes,
          },
        ];

        cuotasGrid.innerHTML = items
          .map(({ key, icon, title, data }) => {
            if (!data) return '';
            const pct = Math.min(100, Number(data.porcentaje || 0));
            const esBloqueado = state.modoBloqueo && state.recurso === key;
            const enLimite = Boolean(data.excedido || pct >= 100);
            const cercaLimite = !enLimite && pct >= 80;
            const barColor = enLimite
              ? 'bg-amber-500'
              : cercaLimite
              ? 'bg-amber-400'
              : 'bg-blue-600';
            const cardBorder = esBloqueado
              ? 'border-amber-400 bg-amber-50/70 ring-2 ring-amber-200'
              : enLimite
              ? 'border-amber-200 bg-amber-50/40'
              : 'border-slate-200 bg-slate-50/70';

            return `
              <div class="p-3 rounded-xl border ${cardBorder} space-y-1.5">
                <div class="flex items-center justify-between gap-2">
                  <span class="font-extrabold text-slate-700 flex items-center gap-1.5">
                    <i class="fa-solid ${icon} ${enLimite ? 'text-amber-600' : 'text-blue-600'} text-[11px]"></i>
                    ${title}
                  </span>
                  <span class="font-mono font-black ${enLimite ? 'text-amber-800' : 'text-slate-900'} text-[11px]">
                    ${Number(data.usados).toLocaleString('es-MX')} / ${Number(data.limite).toLocaleString('es-MX')}
                  </span>
                </div>
                <div class="w-full h-2 rounded-full bg-slate-200 overflow-hidden">
                  <div class="h-full rounded-full transition-all duration-300 ${barColor}" style="width: ${pct}%"></div>
                </div>
                <div class="flex items-center justify-between text-[10px]">
                  <span class="${enLimite ? 'text-amber-700 font-bold' : 'text-slate-500'}">
                    ${enLimite ? 'Límite de tu plan actual' : `${Number(data.disponibles).toLocaleString('es-MX')} disponibles`}
                  </span>
                  <span class="font-bold text-slate-500">${pct}%</span>
                </div>
              </div>`;
          })
          .join('');
      } else {
        cuotasGrid.innerHTML = '';
      }
    }

    if (planesGrid) {
      const planes = state.planes_disponibles || UpgradePlanModal.DEFAULT_PLANES;
      const orden = ['Freemium', 'Básico', 'Pro', 'Enterprise'];
      const idxActual = orden.indexOf(planActual);

      planesGrid.innerHTML = planes
        .map((plan) => {
          const esActual = Boolean(plan.es_plan_actual) || plan.nombre === planActual;
          const esRecomendado =
            Boolean(plan.es_recomendado) || (state.plan_sugerido && plan.nombre === state.plan_sugerido);
          const idxPlan = orden.indexOf(plan.nombre);
          const esSuperior = idxActual === -1 ? !esActual : idxPlan > idxActual;
          const precioTexto =
            Number(plan.precio_mensual || 0) === 0
              ? 'Gratis'
              : `$${Number(plan.precio_mensual).toLocaleString('es-MX')}`;

          const cardClass = esRecomendado
            ? 'border-2 border-blue-600 bg-blue-50/40 shadow-md shadow-blue-600/10'
            : esActual
            ? 'border-2 border-slate-900 bg-slate-50'
            : 'border border-slate-200 bg-white hover:border-slate-300';

          return `
            <div class="rounded-2xl p-3.5 flex flex-col justify-between gap-3 transition ${cardClass}">
              <div class="space-y-2">
                <div class="flex items-center justify-between gap-1.5">
                  <h4 class="font-extrabold text-sm text-slate-900">${this.escapeHtml(plan.nombre)}</h4>
                  ${
                    esActual
                      ? '<span class="px-2 py-0.5 rounded-full bg-slate-900 text-white text-[10px] font-extrabold">Actual</span>'
                      : esRecomendado
                      ? '<span class="px-2 py-0.5 rounded-full bg-blue-600 text-white text-[10px] font-extrabold">Recomendado</span>'
                      : ''
                  }
                </div>

                <div>
                  <span class="text-xl font-black text-slate-900">${precioTexto}</span>
                  ${
                    Number(plan.precio_mensual || 0) > 0
                      ? '<span class="text-[10px] font-semibold text-slate-500"> MXN / mes</span>'
                      : '<span class="text-[10px] font-semibold text-slate-500"> · con anuncios</span>'
                  }
                </div>

                <p class="text-[11px] text-slate-500 leading-snug">${this.escapeHtml(plan.descripcion || '')}</p>

                <ul class="space-y-1 pt-1 text-[11px] text-slate-700 font-medium border-t border-slate-200/80">
                  <li class="flex items-center gap-1.5">
                    <i class="fa-solid fa-store text-blue-600 w-3.5 text-center"></i>
                    <span>Hasta <strong>${Number(plan.max_sucursales).toLocaleString('es-MX')}</strong> ${
            Number(plan.max_sucursales) === 1 ? 'sucursal' : 'sucursales'
          }</span>
                  </li>
                  <li class="flex items-center gap-1.5">
                    <i class="fa-solid fa-users text-indigo-600 w-3.5 text-center"></i>
                    <span>Hasta <strong>${Number(plan.max_usuarios).toLocaleString('es-MX')}</strong> colaboradores</span>
                  </li>
                  <li class="flex items-center gap-1.5">
                    <i class="fa-solid fa-address-book text-emerald-600 w-3.5 text-center"></i>
                    <span>Hasta <strong>${Number(plan.max_clientes).toLocaleString('es-MX')}</strong> clientes</span>
                  </li>
                </ul>
              </div>

              <div>
                ${
                  esActual
                    ? `<button type="button" disabled
                        class="w-full py-2 px-3 rounded-xl bg-slate-200 text-slate-500 font-bold text-[11px] cursor-not-allowed">
                        Plan Contratado
                      </button>`
                    : esSuperior
                    ? `<button type="button" data-upgrade-plan-target="${this.escapeHtml(plan.nombre)}"
                        class="btn-solicitar-upgrade-plan w-full py-2 px-3 rounded-xl ${
                          esRecomendado
                            ? 'bg-blue-600 hover:bg-blue-700 text-white shadow-sm shadow-blue-600/30'
                            : 'bg-slate-900 hover:bg-blue-600 text-white'
                        } font-extrabold text-[11px] transition flex items-center justify-center gap-1.5 cursor-pointer">
                        <i class="fa-solid fa-arrow-up-right-dots text-[10px]"></i>
                        <span>Actualizar a ${this.escapeHtml(plan.nombre)}</span>
                      </button>`
                    : `<span class="block text-center py-2 text-[10px] font-semibold text-slate-400">Plan inferior al actual</span>`
                }
              </div>
            </div>`;
        })
        .join('');

      planesGrid.querySelectorAll('.btn-solicitar-upgrade-plan').forEach((btn) => {
        btn.addEventListener('click', () => {
          const targetPlan = btn.getAttribute('data-upgrade-plan-target');
          if (targetPlan) {
            this.solicitarUpgrade(targetPlan, state);
          }
        });
      });
    }

    const addonsWrap = document.getElementById('upgrade-modal-addons-wrap');
    const addonsGrid = document.getElementById('upgrade-modal-addons-grid');
    const provisionalBadge = document.getElementById('upgrade-modal-provisional-badge');
    const addons = Array.isArray(state.addons_disponibles) ? state.addons_disponibles : [];

    if (addonsWrap && addonsGrid) {
      if (addons.length > 0) {
        addonsWrap.classList.remove('hidden');
        if (provisionalBadge) {
          provisionalBadge.classList.toggle('hidden', !state.precios_provisionales);
        }
        const iconMap = {
          mensajeria: 'fa-brands fa-whatsapp text-emerald-600',
          facturacion: 'fa-solid fa-file-invoice-dollar text-blue-600',
          capacidad: 'fa-solid fa-store text-indigo-600',
        };
        addonsGrid.innerHTML = addons
          .map((ad) => {
            const icon = iconMap[ad.categoria] || 'fa-solid fa-puzzle-piece text-slate-600';
            const precio = Number(ad.precio_mensual || 0).toLocaleString('es-MX');
            return `
              <div class="rounded-xl border border-slate-200 bg-slate-50/70 p-3 flex flex-col justify-between gap-1.5">
                <div class="flex items-start justify-between gap-2">
                  <div class="flex items-center gap-1.5 min-w-0">
                    <i class="${icon} text-xs shrink-0"></i>
                    <span class="font-bold text-xs text-slate-800 truncate">${this.escapeHtml(ad.nombre)}</span>
                  </div>
                  <span class="text-xs font-black text-slate-900 whitespace-nowrap">$${precio}</span>
                </div>
                <p class="text-[10px] text-slate-500 leading-snug">${this.escapeHtml(ad.descripcion || '')}</p>
                <div class="text-[10px] font-semibold text-slate-600">
                  Incluye: <strong>${Number(ad.cantidad_incluida || 0).toLocaleString('es-MX')}</strong> ${this.escapeHtml(ad.unidad_medida || '')}
                </div>
              </div>`;
          })
          .join('');
      } else {
        addonsWrap.classList.add('hidden');
        addonsGrid.innerHTML = '';
      }
    }
  }

  solicitarUpgrade(planDestino, state) {
    const orgNombre = state.organizacion_nombre || 'Mi Estética';
    const planActual = state.plan_actual || 'Actual';
    const recursoTxt = state.recurso_label ? ` (límite alcanzado en ${state.recurso_label})` : '';
    const asunto = encodeURIComponent(`Upgrade de plan furgo.mx — ${orgNombre} a Plan ${planDestino}`);
    const cuerpo = encodeURIComponent(
      `Hola equipo de furgo.mx,\n\nSolicito actualizar la suscripción de "${orgNombre}" del Plan ${planActual} al Plan ${planDestino}${recursoTxt}.\n\nGracias.`
    );
    const mailtoUrl = `mailto:hola@furgo.mx?subject=${asunto}&body=${cuerpo}`;

    const solicitudBox = document.getElementById('upgrade-modal-solicitud-confirmacion');
    if (solicitudBox) {
      solicitudBox.innerHTML = `
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
          <div class="flex items-start gap-2.5">
            <div class="w-8 h-8 rounded-xl bg-emerald-600 text-white flex items-center justify-center shrink-0">
              <i class="fa-solid fa-rocket text-xs"></i>
            </div>
            <div>
              <p class="font-extrabold text-emerald-950 text-xs">
                Solicitud de Upgrade a Plan ${this.escapeHtml(planDestino)} lista
              </p>
              <p class="text-[11px] text-emerald-800 mt-0.5">
                Mientras se activa el cobro automático en Fase 3, nuestro equipo activa tu nuevo plan de inmediato en <strong>hola@furgo.mx</strong> o desde la Consola Super Admin.
              </p>
            </div>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            <a href="${mailtoUrl}"
              class="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold text-[11px] inline-flex items-center gap-1.5 shadow-xs transition">
              <i class="fa-solid fa-envelope"></i> Enviar Solicitud
            </a>
          </div>
        </div>`;
      solicitudBox.classList.remove('hidden');
    }

    if (this.notify) {
      this.notify(
        `Upgrade a Plan ${planDestino} seleccionado. Envía tu solicitud a hola@furgo.mx para activarlo.`,
        'info'
      );
    }
  }
}
