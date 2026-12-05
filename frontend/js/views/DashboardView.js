/**
 * DashboardView.js
 * Vista POO encargada de renderizar KPIs financieros/operativos, predicciones
 * inteligentes de próximas citas (retención proactiva), gráficas Chart.js,
 * alertas de stock bajo y últimas citas de la sucursal activa.
 */
import { escapeHtml } from '../core/sanitize.js?v=1.0.0';

export class DashboardView {
  constructor(apiClient, notify) {
    this.api = apiClient;
    this.notify = notify;
    this.adManager = null;
    this.onNavigateTab = null;
    this.chartMetodos = null;
    this.chartServicios = null;
    this.prediccionesData = { resumen: {}, items: [] };
    this.predFiltro = 'todas';
    this.predBusqueda = '';
  }

  setAdManager(adManager) {
    this.adManager = adManager || null;
  }

  setOnNavigateTab(callback) {
    this.onNavigateTab = typeof callback === 'function' ? callback : null;
  }

  renderAdBanner() {
    if (this.adManager && typeof this.adManager.renderSlot === 'function') {
      this.adManager.renderSlot('dashboard');
    }
  }

  init() {
    const refreshBtn = document.getElementById('btn-refresh-dashboard');
    if (refreshBtn) {
      refreshBtn.addEventListener('click', () => this.load());
    }

    document.querySelectorAll('[data-pred-filter]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.predFiltro = btn.getAttribute('data-pred-filter') || 'todas';
        this.renderPrediccionesCitas();
      });
    });

    const predSearch = document.getElementById('dash-pred-search');
    predSearch?.addEventListener('input', (e) => {
      this.predBusqueda = String(e.target.value || '').trim().toLowerCase();
      this.renderPrediccionesCitas();
    });
  }

  async load() {
    this.renderAdBanner();
    try {
      const fecha_local = new Date().toLocaleDateString('sv-SE');
      const data = await this.api.get('/dashboard', { fecha_local });
      this.renderKpis(data.kpis || {});
      this.prediccionesData = data.predicciones_citas || { resumen: {}, items: [] };
      this.renderPrediccionesCitas();
      this.renderCharts(data.graficas || {});
      this.renderAlertasStock(data.alertas_stock || []);
      this.renderProximasCitas(data.proximas_citas || []);
      this.renderAdBanner();
    } catch (err) {
      this.notify(`Error al cargar Dashboard: ${err.message}`, 'error');
    }
  }

  static normalizarTexto(txt) {
    return String(txt || '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .trim();
  }

  formatCurrency(val) {
    return new Intl.NumberFormat('es-MX', {
      style: 'currency',
      currency: 'MXN',
    }).format(Number(val || 0));
  }

  formatearFechaCorta(isoDate) {
    if (!isoDate) return '-';
    const m = String(isoDate).match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (m) return `${m[3]}/${m[2]}/${m[1]}`;
    return String(isoDate);
  }

  formatearFechaHoraCivil(isoStr) {
    if (!isoStr) return '-';
    const s = String(isoStr).trim();
    const match = s.match(/^(\d{4})-(\d{2})-(\d{2})[T\s](\d{2}):(\d{2})/);
    if (match) {
      const [, y, m, d, hh, mm] = match;
      return `${d}/${m}/${y}, ${hh}:${mm}`;
    }
    try {
      return new Date(s).toLocaleString('es-MX', {
        dateStyle: 'short',
        timeStyle: 'short',
      });
    } catch (_) {
      return s;
    }
  }

  renderKpis(kpis) {
    const setText = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };

    const soloDia = Boolean(kpis.solo_dia_actual || kpis.ingresos_totales === null);
    const labelIngresosEl = document.getElementById('kpi-ingresos-label');
    if (soloDia) {
      if (labelIngresosEl) labelIngresosEl.textContent = 'Ingresos de Hoy (Corte del Día)';
      setText('kpi-ingresos-totales', this.formatCurrency(kpis.ingresos_hoy));
      setText('kpi-ingresos-hoy', 'Histórico acumulado restringido por perfil');
    } else {
      if (labelIngresosEl) labelIngresosEl.textContent = 'Ingresos de Sucursal';
      setText('kpi-ingresos-totales', this.formatCurrency(kpis.ingresos_totales));
      setText('kpi-ingresos-hoy', `Hoy: ${this.formatCurrency(kpis.ingresos_hoy)}`);
    }
    setText('kpi-citas-hoy', String(kpis.citas_hoy ?? 0));

    const compHoy = kpis.citas_hoy_completadas ?? 0;
    const pendHoy = kpis.citas_hoy_pendientes ?? 0;
    const totHist = kpis.citas_totales ?? 0;
    setText(
      'kpi-citas-resumen',
      `${compHoy} completadas hoy · ${pendHoy} pendientes hoy (Histórico: ${totHist})`
    );
    setText('kpi-clientes-total', String(kpis.total_clientes ?? 0));
    setText('kpi-mascotas-total', `${kpis.total_mascotas ?? 0} mascotas registradas`);
    setText('kpi-alertas-stock', String(kpis.alertas_inventario ?? 0));
  }

  renderPrediccionesCitas() {
    const tbody = document.getElementById('dashboard-predicciones-tbody');
    if (!tbody) return;

    const resumen = this.prediccionesData?.resumen || {};
    const items = Array.isArray(this.prediccionesData?.items) ? this.prediccionesData.items : [];

    // Actualizar encabezados y contadores
    const totalBadge = document.getElementById('dash-pred-total-badge');
    const ingresoBadge = document.getElementById('dash-pred-ingreso-badge');
    const footnoteEl = document.getElementById('dash-pred-footnote');

    if (totalBadge) {
      const n = Number(resumen.total_oportunidades ?? items.length);
      totalBadge.textContent = `${n} ${n === 1 ? 'oportunidad' : 'oportunidades'}`;
    }
    if (ingresoBadge) {
      if (resumen.ingreso_estimado_mxn === null || resumen.ingreso_estimado_mxn === undefined) {
        ingresoBadge.classList.add('hidden');
      } else {
        ingresoBadge.classList.remove('hidden');
        ingresoBadge.textContent = `Est. ${this.formatCurrency(resumen.ingreso_estimado_mxn || 0)}`;
      }
    }

    const countsMap = {
      todas: items.length,
      esta_semana: Number(resumen.esta_semana ?? items.filter((i) => i.urgencia === 'esta_semana').length),
      vencida: Number(resumen.vencidas ?? items.filter((i) => i.urgencia === 'vencida').length),
      proximos_15: Number(resumen.proximos_15 ?? items.filter((i) => i.urgencia === 'proximos_15').length),
      regulares: Number(resumen.regulares_alta_confianza ?? items.filter((i) => i.confianza === 'Alta').length),
    };

    document.querySelectorAll('[data-pred-count]').forEach((el) => {
      const k = el.getAttribute('data-pred-count');
      if (k && Object.prototype.hasOwnProperty.call(countsMap, k)) {
        el.textContent = `(${countsMap[k]})`;
      }
    });

    document.querySelectorAll('[data-pred-filter]').forEach((btn) => {
      const active = btn.getAttribute('data-pred-filter') === this.predFiltro;
      btn.classList.toggle('bg-indigo-600', active);
      btn.classList.toggle('text-white', active);
      btn.classList.toggle('border-indigo-600', active);
      btn.classList.toggle('bg-white', !active);
      btn.classList.toggle('text-slate-700', !active);
      btn.classList.toggle('border-slate-200', !active);
    });

    const busqNorm = DashboardView.normalizarTexto(this.predBusqueda);
    const filtrados = items.filter((item) => {
      if (this.predFiltro === 'regulares' && item.confianza !== 'Alta') return false;
      if (
        ['esta_semana', 'vencida', 'proximos_15'].includes(this.predFiltro) &&
        item.urgencia !== this.predFiltro
      ) {
        return false;
      }
      if (busqNorm) {
        const hay = DashboardView.normalizarTexto(
          `${item.cliente_nombre} ${item.mascota_nombre} ${item.mascota_raza} ${item.servicio_sugerido} ${item.patron}`
        );
        if (!hay.includes(busqNorm)) return false;
      }
      return true;
    });

    if (footnoteEl) {
      const excluidas = Number(resumen.ya_agendadas_excluidas || 0);
      footnoteEl.textContent =
        `Calculado con mediana + tendencia reciente de citas completadas (horizonte de ${this.prediccionesData?.horizonte_dias || 30} días).` +
        (excluidas > 0 ? ` Se omitieron ${excluidas} mascota(s) que ya tienen cita futura agendada.` : '');
    }

    if (!filtrados.length) {
      tbody.innerHTML = `
        <tr>
          <td colspan="5" class="py-6 text-center text-slate-400 text-xs">
            ${
              items.length
                ? 'No hay clientes en esta categoría o búsqueda.'
                : 'Aún no hay suficientes citas completadas para proyectar próximas visitas.'
            }
          </td>
        </tr>`;
      return;
    }

    tbody.innerHTML = filtrados
      .map((p, idx) => {
        const urgenciaStyles = {
          vencida: 'bg-rose-100 text-rose-700 border-rose-200',
          esta_semana: 'bg-amber-100 text-amber-800 border-amber-200',
          proximos_15: 'bg-blue-100 text-blue-700 border-blue-200',
          proximo_mes: 'bg-slate-100 text-slate-600 border-slate-200',
        };
        const confStyles = {
          Alta: 'bg-emerald-50 text-emerald-700 border-emerald-200',
          Media: 'bg-sky-50 text-sky-700 border-sky-200',
          Baja: 'bg-slate-100 text-slate-600 border-slate-200',
        };
        const urgCls = urgenciaStyles[p.urgencia] || urgenciaStyles.proximo_mes;
        const confCls = confStyles[p.confianza] || confStyles.Baja;

        const waUrl = p.telefono_whatsapp
          ? `https://wa.me/${encodeURIComponent(p.telefono_whatsapp)}?text=${encodeURIComponent(p.mensaje_sugerido || '')}`
          : null;

        return `
          <tr class="border-b border-slate-100 hover:bg-slate-50/80 transition">
            <td class="py-2 px-2.5">
              <p class="text-xs font-bold text-slate-800">${escapeHtml(p.cliente_nombre)}</p>
              <p class="text-[11px] text-slate-500">
                <i class="fa-solid fa-paw text-indigo-400 mr-1"></i><strong class="text-slate-700">${escapeHtml(p.mascota_nombre)}</strong>${p.mascota_raza ? ` · ${escapeHtml(p.mascota_raza)}` : ''}
                <span class="ml-1 font-mono text-[10px] text-slate-400">${escapeHtml(p.telefono_enmascarado)}</span>
              </p>
            </td>
            <td class="py-2 px-2.5">
              <div class="flex flex-wrap items-center gap-1">
                <span class="px-2 py-0.5 rounded-full border text-[10px] font-bold ${confCls}">
                  c/${Number(p.cadencia_dias)}d · ${escapeHtml(p.patron)}
                </span>
              </div>
              <p class="text-[10px] text-slate-400 mt-0.5">
                ${Number(p.total_visitas)} visitas · Confianza ${escapeHtml(p.confianza)}${p.horario_habitual ? ` · ${escapeHtml(p.horario_habitual)}` : ''}
              </p>
            </td>
            <td class="py-2 px-2.5">
              <span class="inline-block px-2 py-0.5 rounded-full border text-[10px] font-extrabold ${urgCls}">
                ${escapeHtml(p.urgencia_label)}
              </span>
              <p class="text-[10px] text-slate-500 mt-0.5">
                Últ: ${escapeHtml(this.formatearFechaCorta(p.ultima_visita))} → Est: <strong class="text-slate-700">${escapeHtml(this.formatearFechaCorta(p.fecha_estimada))}</strong>
              </p>
            </td>
            <td class="py-2 px-2.5">
              <p class="text-xs font-semibold text-slate-800">${escapeHtml(p.servicio_sugerido)}</p>
              <p class="text-[10px] font-bold text-emerald-700">${escapeHtml(this.formatCurrency(p.precio_estimado))}</p>
            </td>
            <td class="py-2 px-2.5 text-right whitespace-nowrap">
              <div class="inline-flex items-center gap-1">
                ${
                  waUrl
                    ? `<a href="${waUrl}" target="_blank" rel="noopener noreferrer"
                        class="px-2 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-bold transition inline-flex items-center gap-1"
                        title="Enviar recordatorio por WhatsApp">
                        <i class="fa-brands fa-whatsapp"></i><span class="hidden md:inline">WhatsApp</span>
                      </a>`
                    : ''
                }
                <button type="button" data-pred-copy-idx="${idx}"
                  class="px-2 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-[11px] font-semibold transition cursor-pointer"
                  title="Copiar mensaje sugerido para contactar al cliente">
                  <i class="fa-regular fa-copy"></i>
                </button>
                <button type="button" data-pred-agendar-idx="${idx}"
                  class="px-2 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-[11px] font-bold transition cursor-pointer"
                  title="Ir a Agenda para apartar cita">
                  <i class="fa-solid fa-calendar-plus mr-0.5"></i><span class="hidden lg:inline">Agendar</span>
                </button>
              </div>
            </td>
          </tr>`;
      })
      .join('');

    tbody.querySelectorAll('[data-pred-copy-idx]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const i = Number(btn.getAttribute('data-pred-copy-idx'));
        const item = filtrados[i];
        if (!item?.mensaje_sugerido) return;
        try {
          await navigator.clipboard.writeText(item.mensaje_sugerido);
          this.notify(`Mensaje copiado para ${item.cliente_nombre} (${item.mascota_nombre}).`, 'success');
        } catch (_) {
          this.notify(item.mensaje_sugerido, 'info');
        }
      });
    });

    tbody.querySelectorAll('[data-pred-agendar-idx]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const i = Number(btn.getAttribute('data-pred-agendar-idx'));
        const item = filtrados[i];
        if (this.onNavigateTab) {
          this.onNavigateTab('agenda');
          if (item) {
            this.notify(
              `Agenda lista para programar a ${item.mascota_nombre} (${item.servicio_sugerido}).`,
              'info'
            );
          }
        }
      });
    });
  }

  renderCharts(graficas) {
    if (typeof window.Chart === 'undefined') return;

    const metodosObj = graficas.ingresos_por_metodo || {};
    const metodosLabels = Object.keys(metodosObj);
    const metodosValues = Object.values(metodosObj);

    const ctxMetodos = document.getElementById('chart-ingresos-metodo');
    if (ctxMetodos) {
      if (this.chartMetodos) this.chartMetodos.destroy();
      this.chartMetodos = new window.Chart(ctxMetodos, {
        type: 'doughnut',
        data: {
          labels: metodosLabels.length ? metodosLabels : ['Sin movimientos'],
          datasets: [
            {
              data: metodosValues.length ? metodosValues : [1],
              backgroundColor: metodosValues.length
                ? ['#2563eb', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899']
                : ['#e2e8f0'],
              borderWidth: 0,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: 'bottom' },
          },
        },
      });
    }

    const serviciosObj = graficas.citas_por_servicio || {};
    const srvLabels = Object.keys(serviciosObj);
    const srvValues = Object.values(serviciosObj);

    const ctxServicios = document.getElementById('chart-citas-servicio');
    if (ctxServicios) {
      if (this.chartServicios) this.chartServicios.destroy();
      this.chartServicios = new window.Chart(ctxServicios, {
        type: 'bar',
        data: {
          labels: srvLabels.length ? srvLabels : ['Sin citas'],
          datasets: [
            {
              label: 'Citas por Servicio',
              data: srvValues.length ? srvValues : [0],
              backgroundColor: '#3b82f6',
              borderRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: { beginAtZero: true, ticks: { precision: 0 } },
          },
          plugins: {
            legend: { display: false },
          },
        },
      });
    }
  }

  renderAlertasStock(alertas) {
    const container = document.getElementById('dashboard-alertas-stock');
    if (!container) return;

    if (!alertas.length) {
      container.innerHTML = `
        <div class="text-sm text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg p-3 flex items-center gap-2">
          <i class="fa-solid fa-circle-check"></i>
          <span>Todo el inventario de la sucursal se encuentra en niveles óptimos.</span>
        </div>`;
      return;
    }

    container.innerHTML = alertas
      .map(
        (p) => `
        <div class="flex items-center justify-between p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-sm">
          <div>
            <p class="font-semibold text-slate-800">${escapeHtml(p.nombre)}</p>
            <p class="text-xs text-slate-500">${escapeHtml(p.categoria || 'Insumo')}</p>
          </div>
          <span class="px-2.5 py-1 rounded-full text-xs font-bold bg-red-100 text-red-700">
            Stock: ${Number(p.stock || 0)} / Min: ${Number(p.stock_minimo || 0)}
          </span>
        </div>`
      )
      .join('');
  }

  renderProximasCitas(citas) {
    const tbody = document.getElementById('dashboard-proximas-citas');
    if (!tbody) return;

    if (!citas.length) {
      tbody.innerHTML = `
        <tr>
          <td colspan="4" class="py-6 text-center text-slate-400 text-sm">
            No hay citas registradas en esta sucursal.
          </td>
        </tr>`;
      return;
    }

    tbody.innerHTML = citas
      .slice(0, 6)
      .map((c) => {
        const fechaFmt = this.formatearFechaHoraCivil(c.fecha_hora);
        const badgeColor =
          String(c.estado).toLowerCase() === 'completada'
            ? 'bg-emerald-100 text-emerald-700'
            : 'bg-blue-100 text-blue-700';
        return `
          <tr class="border-b border-slate-100 hover:bg-slate-50">
            <td class="py-2.5 px-3 text-xs font-medium text-slate-700">${escapeHtml(fechaFmt)}</td>
            <td class="py-2.5 px-3 text-sm font-semibold text-slate-800">${escapeHtml(c.servicio || '-')}</td>
            <td class="py-2.5 px-3 text-xs text-slate-600">${escapeHtml(c.estilista || 'Por asignar')}</td>
            <td class="py-2.5 px-3">
              <span class="px-2 py-0.5 rounded-full text-xs font-semibold ${badgeColor}">
                ${escapeHtml(c.estado || 'Programada')}
              </span>
            </td>
          </tr>`;
      })
      .join('');
  }
}
