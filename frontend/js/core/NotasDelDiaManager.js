/**
 * NotasDelDiaManager.js
 * Botón flotante y arrastrable (esquina inferior derecha por defecto) accesible desde
 * cualquier pantalla del CRM, con modal en pantalla completa para:
 * - Switch entre Notas Personales (100% privadas del usuario, editables/eliminables)
 *   y Notas Públicas (permanentes e inmutables, seleccionando qué perfiles pueden verlas).
 */
import { escapeHtml } from './sanitize.js?v=1.0.0';

export class NotasDelDiaManager {
  static POS_STORAGE_KEY = 'furgo_notas_fab_pos_v1';

  constructor(apiClient, sessionManager, notify) {
    this.api = apiClient;
    this.session = sessionManager;
    this.notify = notify;

    this.visibilidad = 'personal'; // 'personal' | 'publica'
    this.fechaActiva = this._hoyLocal();
    this.notas = [];
    this.perfilesDisponibles = [];
    this.editandoNotaId = null;
    this.busqueda = '';
    this._wasDragging = false;
  }

  _hoyLocal() {
    return new Date().toLocaleDateString('sv-SE');
  }

  init() {
    this.fab = document.getElementById('fab-notas-dia');
    this.modal = document.getElementById('modal-notas-dia');
    if (!this.fab || !this.modal) return;

    this._restaurarPosicionFab();
    this._bindDragFab();
    this._bindModalEvents();

    window.addEventListener('resize', () => this._ajustarFabEnViewport());
  }

  mostrarFab(visible) {
    if (!this.fab) return;
    this.fab.classList.toggle('hidden', !visible);
    if (visible) {
      this._ajustarFabEnViewport();
      this.actualizarContadorHoy();
    } else {
      this.cerrarModal();
    }
  }

  _restaurarPosicionFab() {
    try {
      const raw = localStorage.getItem(NotasDelDiaManager.POS_STORAGE_KEY);
      if (!raw) return;
      const pos = JSON.parse(raw);
      if (typeof pos?.left === 'number' && typeof pos?.top === 'number') {
        this.fab.style.right = 'auto';
        this.fab.style.bottom = 'auto';
        this.fab.style.left = `${pos.left}px`;
        this.fab.style.top = `${pos.top}px`;
        this._ajustarFabEnViewport();
      }
    } catch (_) {}
  }

  _ajustarFabEnViewport() {
    if (!this.fab || this.fab.classList.contains('hidden')) return;
    if (!this.fab.style.left || this.fab.style.left === 'auto') return;
    const rect = this.fab.getBoundingClientRect();
    const maxLeft = Math.max(8, window.innerWidth - rect.width - 8);
    const maxTop = Math.max(8, window.innerHeight - rect.height - 8);
    const curLeft = parseFloat(this.fab.style.left) || maxLeft;
    const curTop = parseFloat(this.fab.style.top) || maxTop;
    const clampedLeft = Math.min(Math.max(8, curLeft), maxLeft);
    const clampedTop = Math.min(Math.max(8, curTop), maxTop);
    this.fab.style.left = `${clampedLeft}px`;
    this.fab.style.top = `${clampedTop}px`;
  }

  _bindDragFab() {
    let dragging = false;
    let startX = 0;
    let startY = 0;
    let origLeft = 0;
    let origTop = 0;

    this.fab.addEventListener('pointerdown', (e) => {
      if (e.button !== 0 && e.pointerType === 'mouse') return;
      dragging = true;
      this._wasDragging = false;
      const rect = this.fab.getBoundingClientRect();
      startX = e.clientX;
      startY = e.clientY;
      origLeft = rect.left;
      origTop = rect.top;
      this.fab.setPointerCapture?.(e.pointerId);
      this.fab.classList.add('scale-95', 'cursor-grabbing');
    });

    this.fab.addEventListener('pointermove', (e) => {
      if (!dragging) return;
      const dx = e.clientX - startX;
      const dy = e.clientY - startY;
      if (Math.hypot(dx, dy) > 6) {
        this._wasDragging = true;
      }
      if (!this._wasDragging) return;

      const rect = this.fab.getBoundingClientRect();
      const maxLeft = Math.max(8, window.innerWidth - rect.width - 8);
      const maxTop = Math.max(8, window.innerHeight - rect.height - 8);
      const nextLeft = Math.min(Math.max(8, origLeft + dx), maxLeft);
      const nextTop = Math.min(Math.max(8, origTop + dy), maxTop);

      this.fab.style.right = 'auto';
      this.fab.style.bottom = 'auto';
      this.fab.style.left = `${nextLeft}px`;
      this.fab.style.top = `${nextTop}px`;
    });

    const endDrag = (e) => {
      if (!dragging) return;
      dragging = false;
      this.fab.releasePointerCapture?.(e.pointerId);
      this.fab.classList.remove('scale-95', 'cursor-grabbing');

      if (this._wasDragging) {
        try {
          localStorage.setItem(
            NotasDelDiaManager.POS_STORAGE_KEY,
            JSON.stringify({
              left: parseFloat(this.fab.style.left),
              top: parseFloat(this.fab.style.top),
            })
          );
        } catch (_) {}
      } else {
        this.abrirModal();
      }
    };

    this.fab.addEventListener('pointerup', endDrag);
    this.fab.addEventListener('pointercancel', endDrag);
  }

  _bindModalEvents() {
    document.getElementById('btn-cerrar-modal-notas')?.addEventListener('click', () => {
      this.cerrarModal();
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && this.modal && !this.modal.classList.contains('hidden')) {
        this.cerrarModal();
      }
    });

    document.getElementById('notas-switch-personal')?.addEventListener('click', () => {
      this._cambiarVisibilidad('personal');
    });
    document.getElementById('notas-switch-publica')?.addEventListener('click', () => {
      this._cambiarVisibilidad('publica');
    });

    document.getElementById('notas-fecha-input')?.addEventListener('change', (e) => {
      this.fechaActiva = e.target.value || this._hoyLocal();
      this.cargarNotas();
    });

    document.getElementById('notas-busqueda-input')?.addEventListener('input', (e) => {
      this.busqueda = String(e.target.value || '').trim().toLowerCase();
      this._renderListaNotas();
    });

    document.getElementById('notas-check-todos-perfiles')?.addEventListener('change', (e) => {
      const checked = Boolean(e.target.checked);
      document.querySelectorAll('#notas-perfiles-grid input[type="checkbox"]').forEach((cb) => {
        cb.checked = checked;
      });
    });

    document.getElementById('btn-notas-cancelar-edicion')?.addEventListener('click', () => {
      this._limpiarFormulario();
    });

    document.getElementById('form-nueva-nota-dia')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      await this._guardarNota();
    });
  }

  async abrirModal() {
    if (!this.modal) return;
    this.fechaActiva = this._hoyLocal();
    const fechaInput = document.getElementById('notas-fecha-input');
    if (fechaInput) fechaInput.value = this.fechaActiva;

    this._limpiarFormulario();
    this._actualizarEstadoSwitch();
    this.modal.classList.remove('hidden');
    await this.cargarNotas();
    document.getElementById('notas-contenido-input')?.focus();
  }

  cerrarModal() {
    if (!this.modal) return;
    this.modal.classList.add('hidden');
    this._limpiarFormulario();
  }

  _cambiarVisibilidad(vis) {
    if (vis !== 'personal' && vis !== 'publica') return;
    this.visibilidad = vis;
    this._limpiarFormulario();
    this._actualizarEstadoSwitch();
    this._renderListaNotas();
  }

  _actualizarEstadoSwitch() {
    const esPublica = this.visibilidad === 'publica';
    const btnPers = document.getElementById('notas-switch-personal');
    const btnPub = document.getElementById('notas-switch-publica');
    const secPerfiles = document.getElementById('notas-perfiles-selector');
    const avisoPriv = document.getElementById('notas-aviso-privacidad');
    const avisoPub = document.getElementById('notas-aviso-inmutable');
    const btnGuardar = document.getElementById('btn-notas-guardar');

    if (btnPers) {
      btnPers.classList.toggle('bg-slate-900', !esPublica);
      btnPers.classList.toggle('text-white', !esPublica);
      btnPers.classList.toggle('shadow-sm', !esPublica);
      btnPers.classList.toggle('text-slate-600', esPublica);
    }
    if (btnPub) {
      btnPub.classList.toggle('bg-indigo-600', esPublica);
      btnPub.classList.toggle('text-white', esPublica);
      btnPub.classList.toggle('shadow-sm', esPublica);
      btnPub.classList.toggle('text-slate-600', !esPublica);
    }
    if (secPerfiles) secPerfiles.classList.toggle('hidden', !esPublica);
    if (avisoPriv) avisoPriv.classList.toggle('hidden', esPublica);
    if (avisoPub) avisoPub.classList.toggle('hidden', !esPublica);

    if (btnGuardar && !this.editandoNotaId) {
      btnGuardar.innerHTML = esPublica
        ? '<i class="fa-solid fa-lock mr-1.5"></i>Registrar Nota Pública Permanente'
        : '<i class="fa-solid fa-floppy-disk mr-1.5"></i>Guardar Nota Personal';
      btnGuardar.className = esPublica
        ? 'px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold shadow-sm transition cursor-pointer'
        : 'px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold shadow-sm transition cursor-pointer';
    }
  }

  _renderPerfilesCheckboxes() {
    const grid = document.getElementById('notas-perfiles-grid');
    if (!grid) return;

    const perfiles =
      this.perfilesDisponibles.length > 0
        ? this.perfilesDisponibles
        : (this.session.getPerfiles() || []).map((p) => p.nombre);

    const miRol = String(this.session.getSession()?.rol || 'Dueño');
    grid.innerHTML = perfiles
      .map((nombre) => {
        const checked = nombre.toLowerCase() === 'dueño' || nombre.toLowerCase() === miRol.toLowerCase();
        return `
          <label class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white hover:border-indigo-300 text-xs font-semibold text-slate-700 cursor-pointer select-none">
            <input type="checkbox" value="${escapeHtml(nombre)}" ${checked ? 'checked' : ''} class="rounded text-indigo-600 focus:ring-indigo-500" />
            <span>${escapeHtml(nombre)}</span>
          </label>`;
      })
      .join('');

    const allCb = document.getElementById('notas-check-todos-perfiles');
    if (allCb) allCb.checked = false;
  }

  async actualizarContadorHoy() {
    try {
      const data = await this.api.get('/notas', { fecha: this._hoyLocal() });
      const total = Number(data?.resumen?.total || 0);
      this._actualizarBadgeFab(total);
    } catch (_) {}
  }

  _actualizarBadgeFab(total) {
    const badge = document.getElementById('fab-notas-badge');
    if (!badge) return;
    badge.textContent = String(total);
    badge.classList.toggle('hidden', total <= 0);
  }

  async cargarNotas() {
    try {
      const data = await this.api.get('/notas', { fecha: this.fechaActiva });
      this.notas = Array.isArray(data.notas) ? data.notas : [];
      if (Array.isArray(data.perfiles_disponibles) && data.perfiles_disponibles.length) {
        this.perfilesDisponibles = data.perfiles_disponibles;
      }
      this._renderPerfilesCheckboxes();

      const res = data.resumen || {};
      const cPers = document.getElementById('notas-count-personal');
      const cPub = document.getElementById('notas-count-publica');
      if (cPers) cPers.textContent = String(res.personales ?? 0);
      if (cPub) cPub.textContent = String(res.publicas ?? 0);

      if (this.fechaActiva === this._hoyLocal()) {
        this._actualizarBadgeFab(Number(res.total ?? this.notas.length));
      }

      this._renderListaNotas();
    } catch (err) {
      this.notify(`Error al cargar notas: ${err.message}`, 'error');
    }
  }

  _limpiarFormulario() {
    this.editandoNotaId = null;
    const tituloEl = document.getElementById('notas-titulo-input');
    const contEl = document.getElementById('notas-contenido-input');
    const cancelBtn = document.getElementById('btn-notas-cancelar-edicion');
    if (tituloEl) tituloEl.value = '';
    if (contEl) contEl.value = '';
    if (cancelBtn) cancelBtn.classList.add('hidden');
    this._actualizarEstadoSwitch();
  }

  async _guardarNota() {
    const titulo = document.getElementById('notas-titulo-input')?.value.trim() || '';
    const contenido = document.getElementById('notas-contenido-input')?.value.trim() || '';
    if (!contenido) {
      this.notify('Escribe el contenido de la nota antes de guardar.', 'warning');
      return;
    }

    const btnGuardar = document.getElementById('btn-notas-guardar');
    if (btnGuardar) btnGuardar.disabled = true;

    try {
      if (this.editandoNotaId) {
        await this.api.put(`/notas/${encodeURIComponent(this.editandoNotaId)}`, {
          titulo,
          contenido,
        });
        this.notify('Nota personal actualizada.', 'success');
      } else {
        let perfilesSeleccionados = [];
        if (this.visibilidad === 'publica') {
          perfilesSeleccionados = Array.from(
            document.querySelectorAll('#notas-perfiles-grid input[type="checkbox"]:checked')
          ).map((cb) => cb.value);

          if (!perfilesSeleccionados.length) {
            this.notify('Selecciona al menos un perfil para la nota pública.', 'warning');
            if (btnGuardar) btnGuardar.disabled = false;
            return;
          }
        }

        await this.api.post('/notas', {
          visibilidad: this.visibilidad,
          titulo,
          contenido,
          perfiles_visibles: perfilesSeleccionados,
          fecha_nota: this.fechaActiva,
        });
        this.notify(
          this.visibilidad === 'publica'
            ? 'Nota pública registrada permanentemente.'
            : 'Nota personal guardada.',
          'success'
        );
      }

      this._limpiarFormulario();
      await this.cargarNotas();
    } catch (err) {
      this.notify(err.message || 'No se pudo guardar la nota.', 'error');
    } finally {
      if (btnGuardar) btnGuardar.disabled = false;
    }
  }

  _iniciarEdicionPersonal(nota) {
    if (!nota || !nota.puede_editar) return;
    this.visibilidad = 'personal';
    this.editandoNotaId = nota.id;
    this._actualizarEstadoSwitch();

    const tituloEl = document.getElementById('notas-titulo-input');
    const contEl = document.getElementById('notas-contenido-input');
    const cancelBtn = document.getElementById('btn-notas-cancelar-edicion');
    const btnGuardar = document.getElementById('btn-notas-guardar');

    if (tituloEl) tituloEl.value = nota.titulo || '';
    if (contEl) {
      contEl.value = nota.contenido || '';
      contEl.focus();
    }
    if (cancelBtn) cancelBtn.classList.remove('hidden');
    if (btnGuardar) {
      btnGuardar.innerHTML = '<i class="fa-solid fa-check mr-1.5"></i>Actualizar Nota Personal';
    }
  }

  async _eliminarNotaPersonal(nota) {
    if (!nota || !nota.puede_eliminar) return;
    if (!window.confirm('¿Eliminar esta nota personal?')) return;
    try {
      await this.api.delete(`/notas/${encodeURIComponent(nota.id)}`);
      this.notify('Nota personal eliminada.', 'info');
      if (this.editandoNotaId === nota.id) this._limpiarFormulario();
      await this.cargarNotas();
    } catch (err) {
      this.notify(err.message || 'No se pudo eliminar la nota.', 'error');
    }
  }

  _formatearHora(isoStr) {
    if (!isoStr) return '';
    try {
      return new Date(isoStr).toLocaleTimeString('es-MX', {
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch (_) {
      return '';
    }
  }

  _renderListaNotas() {
    const container = document.getElementById('notas-lista-container');
    if (!container) return;

    const filtradas = this.notas.filter((n) => {
      if (n.visibilidad !== this.visibilidad) return false;
      if (this.busqueda) {
        const hay = `${n.titulo} ${n.contenido} ${n.autor_nombre} ${n.autor_rol} ${(n.perfiles_visibles || []).join(' ')}`.toLowerCase();
        if (!hay.includes(this.busqueda)) return false;
      }
      return true;
    });

    if (!filtradas.length) {
      container.innerHTML = `
        <div class="rounded-2xl border border-dashed border-slate-300 bg-slate-50/70 p-8 text-center space-y-2">
          <i class="fa-regular fa-note-sticky text-3xl text-slate-300"></i>
          <p class="text-sm font-bold text-slate-600">
            ${
              this.visibilidad === 'publica'
                ? 'No hay notas públicas visibles para tu perfil en esta fecha.'
                : 'No tienes notas personales registradas en esta fecha.'
            }
          </p>
          <p class="text-xs text-slate-400">
            ${
              this.visibilidad === 'publica'
                ? 'Escribe una nota a la izquierda y selecciona qué perfiles podrán consultarla permanentemente.'
                : 'Tus notas personales son 100% privadas: nadie más en la estética puede verlas.'
            }
          </p>
        </div>`;
      return;
    }

    container.innerHTML = filtradas
      .map((n, idx) => {
        const hora = this._formatearHora(n.creado_en);
        const esPub = n.visibilidad === 'publica';
        const perfilesChips = esPub
          ? (n.perfiles_visibles || [])
              .map(
                (p) =>
                  `<span class="px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200 text-[10px] font-bold">${escapeHtml(p)}</span>`
              )
              .join(' ')
          : '';

        return `
          <article class="rounded-2xl border ${esPub ? 'border-indigo-200/80 bg-white' : 'border-slate-200 bg-amber-50/35'} p-4 shadow-sm space-y-2.5">
            <div class="flex flex-wrap items-start justify-between gap-2">
              <div class="min-w-0">
                ${n.titulo ? `<h4 class="text-sm font-extrabold text-slate-900">${escapeHtml(n.titulo)}</h4>` : ''}
                <p class="text-[11px] text-slate-500 flex flex-wrap items-center gap-1.5 mt-0.5">
                  <span class="font-bold text-slate-700">${escapeHtml(n.autor_nombre)}</span>
                  <span class="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 text-[10px] font-semibold">${escapeHtml(n.autor_rol || 'Colaborador')}</span>
                  ${hora ? `<span>· ${escapeHtml(hora)}</span>` : ''}
                </p>
              </div>
              <div class="flex items-center gap-1.5 shrink-0">
                ${
                  esPub
                    ? `<span class="px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-700 text-[10px] font-extrabold"><i class="fa-solid fa-lock mr-1"></i>Permanente</span>`
                    : `
                      <span class="px-2 py-0.5 rounded-full bg-slate-200 text-slate-700 text-[10px] font-bold"><i class="fa-solid fa-user-lock mr-1"></i>Privada</span>
                      <button type="button" data-nota-edit-idx="${idx}" class="px-2 py-1 rounded-lg bg-white border border-slate-200 hover:border-blue-400 text-slate-600 hover:text-blue-700 text-[11px] font-semibold cursor-pointer" title="Editar nota personal">
                        <i class="fa-solid fa-pen"></i>
                      </button>
                      <button type="button" data-nota-del-idx="${idx}" class="px-2 py-1 rounded-lg bg-white border border-slate-200 hover:border-rose-400 text-slate-600 hover:text-rose-700 text-[11px] font-semibold cursor-pointer" title="Eliminar nota personal">
                        <i class="fa-solid fa-trash"></i>
                      </button>
                    `
                }
              </div>
            </div>

            <div class="text-sm text-slate-800 whitespace-pre-wrap leading-relaxed">${escapeHtml(n.contenido)}</div>

            ${
              esPub
                ? `<div class="pt-2 border-t border-slate-100 flex flex-wrap items-center gap-1.5 text-[10px] text-slate-500">
                    <span class="font-bold uppercase tracking-wider">Visible para:</span>
                    ${perfilesChips}
                  </div>`
                : ''
            }
          </article>`;
      })
      .join('');

    container.querySelectorAll('[data-nota-edit-idx]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const i = Number(btn.getAttribute('data-nota-edit-idx'));
        this._iniciarEdicionPersonal(filtradas[i]);
      });
    });

    container.querySelectorAll('[data-nota-del-idx]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const i = Number(btn.getAttribute('data-nota-del-idx'));
        this._eliminarNotaPersonal(filtradas[i]);
      });
    });
  }
}
