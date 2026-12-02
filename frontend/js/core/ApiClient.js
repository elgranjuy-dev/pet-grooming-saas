/**
 * ApiClient.js
 * Cliente HTTP POO desacoplado con URL base configurable:
 * - Si se define window.API_BASE_URL, la utiliza.
 * - Si se sirve desde el mismo servidor unificado (puerto 8001 o proxy HTTPS), usa `${window.location.origin}/api`.
 * - Si se abre desde servidor estático en puerto 3000 o file://, usa 'http://localhost:8001/api'.
 */
export class ApiClient {
  constructor(sessionManager = null) {
    const isUnifiedHttp =
      typeof window !== 'undefined' &&
      window.location &&
      window.location.protocol.startsWith('http') &&
      window.location.port !== '3000';

    const defaultBaseUrl = isUnifiedHttp
      ? `${window.location.origin}/api`
      : 'http://localhost:8001/api';

    this.baseUrl = (window.API_BASE_URL || defaultBaseUrl).replace(/\/+$/, '');
    this.sessionManager = sessionManager;
    this.onQuotaExceeded = null;
    this.superAdminTokenProvider = null;
  }

  setSessionManager(sessionManager) {
    this.sessionManager = sessionManager;
  }

  setOnQuotaExceeded(handler) {
    this.onQuotaExceeded = typeof handler === 'function' ? handler : null;
  }

  setSuperAdminTokenProvider(provider) {
    this.superAdminTokenProvider = typeof provider === 'function' ? provider : null;
  }

  getContext() {
    if (!this.sessionManager) return {};
    const session = this.sessionManager.getSession();
    if (!session) return {};
    return {
      organizacion_id: session.organizacion_id || '',
      sucursal_id: session.sucursal_id || '',
      usuario_activo: session.usuario_nombre || 'Sistema',
      rol_activo: session.rol || 'Operativo',
    };
  }

  buildUrl(endpoint, queryParams = {}) {
    const cleanEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
    const url = new URL(`${this.baseUrl}${cleanEndpoint}`);
    const ctx = this.getContext();

    if (ctx.organizacion_id && !queryParams.organizacion_id) {
      url.searchParams.set('organizacion_id', ctx.organizacion_id);
    }
    if (ctx.sucursal_id && !queryParams.sucursal_id) {
      url.searchParams.set('sucursal_id', ctx.sucursal_id);
    }

    Object.entries(queryParams).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        url.searchParams.set(key, String(value));
      }
    });

    return url.toString();
  }

  getAuthToken() {
    if (this.sessionManager && typeof this.sessionManager.getSaasToken === 'function') {
      const token = this.sessionManager.getSaasToken();
      if (token) return token;
    }
    try {
      return sessionStorage.getItem('saas_token') || '';
    } catch (_) {
      return '';
    }
  }

  buildHeaders(customHeaders = {}) {
    const ctx = this.getContext();
    const headers = {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      ...customHeaders,
    };

    const saasToken = this.getAuthToken();
    if (saasToken && !headers.Authorization && !headers.authorization) {
      headers['Authorization'] = `Bearer ${saasToken}`;
    }
    if (this.superAdminTokenProvider) {
      const saToken = this.superAdminTokenProvider();
      if (saToken && !headers['X-Superadmin-Token']) {
        headers['X-Superadmin-Token'] = saToken;
      }
    }
    if (ctx.organizacion_id) {
      headers['X-Organizacion-Id'] = ctx.organizacion_id;
    }
    if (ctx.sucursal_id) {
      headers['X-Sucursal-Id'] = ctx.sucursal_id;
    }
    if (ctx.usuario_activo) {
      headers['X-Usuario-Activo'] = encodeURIComponent(ctx.usuario_activo);
    }
    if (ctx.rol_activo) {
      headers['X-Rol-Activo'] = encodeURIComponent(ctx.rol_activo);
    }

    return headers;
  }

  enrichBody(body = {}) {
    if (!body || typeof body !== 'object' || Array.isArray(body)) {
      return body;
    }
    const ctx = this.getContext();
    return {
      organizacion_id: ctx.organizacion_id || undefined,
      sucursal_id: ctx.sucursal_id || undefined,
      usuario_actual: ctx.usuario_activo || 'Sistema',
      rol_actual: ctx.rol_activo || 'Operativo',
      ...body,
    };
  }

  async request(method, endpoint, { params = {}, body = null, headers = {} } = {}) {
    const url = this.buildUrl(endpoint, params);
    const options = {
      method,
      headers: this.buildHeaders(headers),
    };

    if (body !== null && method !== 'GET') {
      options.body = JSON.stringify(this.enrichBody(body));
    }

    const response = await fetch(url, options);
    let data = {};
    try {
      data = await response.json();
    } catch (_) {
      data = {};
    }

    if (!response.ok) {
      const detailObj =
        data && typeof data.detail === 'object' && data.detail !== null
          ? data.detail
          : null;

      const quotaPayload =
        response.status === 403 && detailObj && detailObj.code === 'QUOTA_EXCEEDED'
          ? detailObj
          : response.status === 403 && data && data.code === 'QUOTA_EXCEEDED'
          ? data
          : null;

      const rawMessage =
        quotaPayload?.message ||
        quotaPayload?.error ||
        (typeof data.detail === 'string'
          ? data.detail
          : detailObj?.message || detailObj?.detail || detailObj?.error) ||
        data.mensaje ||
        `Error HTTP ${response.status}`;

      const err = new Error(
        typeof rawMessage === 'string' ? rawMessage : JSON.stringify(rawMessage)
      );
      err.status = response.status;
      err.code = (detailObj && detailObj.code) || data.code || null;
      err.data = detailObj || data;

      if (quotaPayload) {
        err.isQuotaError = true;
        err.code = quotaPayload.code;
        err.quota = quotaPayload;

        if (typeof this.onQuotaExceeded === 'function') {
          try {
            this.onQuotaExceeded(quotaPayload);
          } catch (_) {}
        } else if (typeof window !== 'undefined' && typeof window.dispatchEvent === 'function') {
          window.dispatchEvent(
            new CustomEvent('furgo:quota-exceeded', { detail: quotaPayload })
          );
        }
      }

      throw err;
    }

    return data;
  }

  get(endpoint, params = {}) {
    return this.request('GET', endpoint, { params });
  }

  post(endpoint, body = {}, params = {}) {
    return this.request('POST', endpoint, { body, params });
  }

  put(endpoint, body = {}, params = {}) {
    return this.request('PUT', endpoint, { body, params });
  }

  delete(endpoint, params = {}) {
    return this.request('DELETE', endpoint, { params });
  }
}
