const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

let tokenProvider = null;

export const setTokenProvider = (provider) => {
  tokenProvider = provider;
};

class UnauthorizedError extends Error {
  constructor(message = 'Unauthorized') {
    super(message);
    this.name = 'UnauthorizedError';
  }
}

const getHeaders = async (isMultipart = false) => {
  const headers = {};
  let token = null;

  if (tokenProvider) {
    token = await tokenProvider();
  } else {
    token = localStorage.getItem('authToken');
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  if (!isMultipart) {
    headers['Content-Type'] = 'application/json';
  }
  return headers;
};

const fetchWithAuth = async (endpoint, options = {}) => {
  const isMultipart = options.body instanceof FormData;
  const headers = await getHeaders(isMultipart);

  const config = {
    ...options,
    headers: {
      ...headers,
      ...options.headers,
    },
  };

  const response = await fetch(`${API_BASE_URL}${endpoint}`, config);

  if (response.status === 401) {
    // Session expired / invalid token.
    // IMPORTANT: Do NOT hard-reload the browser here (it can cause infinite reload loops).
    console.warn('Unauthorized (401) from API', { endpoint });
    try {
      localStorage.removeItem('authToken');
    } catch {
      // ignore
    }
    // Let the app decide how to handle (e.g. sign out / show AuthFlow).
    // NOTE: Some endpoints (like best-effort user sync) shouldn't force a global sign-out.
    if (!endpoint.startsWith('/auth/sync-user')) {
      window.dispatchEvent(new CustomEvent('api:unauthorized', { detail: { endpoint } }));
    }
    throw new UnauthorizedError('Unauthorized');
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || errorData.message || 'API request failed');
  }

  return response.json();
};

export const apiService = {
  auth: {
    login: async (email, password) => {
      const response = await fetch(`${API_BASE_URL}/auth/login-json`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Login failed');
      }
      return response.json();
    },
    register: async (name, email, password) => {
      const response = await fetch(`${API_BASE_URL}/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, email, password }),
      });
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Registration failed');
      }
      return response.json();
    },
    updateProfile: async (data) => {
      // Placeholder
    },
    syncUser: async (clerkUserId, userData) => {
      return fetchWithAuth('/auth/sync-user', {
        method: 'POST',
        body: JSON.stringify({
          clerkId: clerkUserId,
          ...userData
        }),
      });
    }
  },
  analytics: {
    getDashboardData: async (timeRange) => {
      const qs = new URLSearchParams({ time_range: timeRange || '7 Days' }).toString();
      return fetchWithAuth(`/metrics/overview?${qs}`, { method: 'GET' });
    },
    trackEvent: async ({ event_type, query = null, product_id = null }) => {
      return fetchWithAuth('/metrics/event', {
        method: 'POST',
        body: JSON.stringify({ event_type, query, product_id }),
      });
    }
  },
  products: {
    upload: async (file, mapping) => {
      const formData = new FormData();
      formData.append('file', file);
      if (mapping) {
        formData.append('mapping_config', JSON.stringify(mapping));
      }
      return fetchWithAuth('/products/upload', {
        method: 'POST',
        body: formData,
      });
    },
    async getStats() {
      return fetchWithAuth('/products/stats');
    },
    async sync(force = false) {
      return fetchWithAuth('/products/sync', {
        method: 'POST',
        body: JSON.stringify({ force }),
      });
    },
    saveMapping: async (mapping, name = 'default') => {
      return fetchWithAuth('/products/mapping', {
        method: 'POST',
        body: JSON.stringify({ mapping, name })
      });
    },
    list: async (params) => {
      const queryString = new URLSearchParams(params).toString();
      return fetchWithAuth(`/products?${queryString}`);
    },
    trending: async (limit = 20, merchantId = null) => {
      let url = `/products/trending?limit=${limit}`;
      if (merchantId) {
        url += `&merchant_id=${merchantId}`;
      }
      return fetchWithAuth(url);
    },
    getSyncStatus: async () => {
      return fetchWithAuth('/products/sync/status');
    },
    reset: async () => {
      return fetchWithAuth('/products/reset', {
        method: 'DELETE'
      });
    }
  },
  search: {
    // `opts` supports:
    // - legacy: string => userId
    // - object: { userId?: string, sessionId?: string }
    query: async (query, language = 'en', opts = null) => {
      const body = { query, language };
      if (typeof opts === 'string' && opts) {
        body.user_id = opts;
      } else if (opts && typeof opts === 'object') {
        if (opts.userId) body.user_id = opts.userId;
        if (opts.sessionId) body.session_id = opts.sessionId;
      }

      return fetchWithAuth('/ai/search', {
        method: 'POST',
        body: JSON.stringify(body)
      });
    }
  },
  customers: {
    create: async () => {
      return fetchWithAuth('/customers', {
        method: 'POST'
      });
    },
    uploadDataset: async (merchantId, file) => {
      const formData = new FormData();
      formData.append('file', file);
      let token;
      if (tokenProvider) {
        token = await tokenProvider();
      } else {
        token = localStorage.getItem('authToken');
      }

      const response = await fetch(`${API_BASE_URL}/customers/${merchantId}/datasets`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
          // Content-Type is set automatically by browser with boundary for FormData
        },
        body: formData
      });

      if (!response.ok) {
        throw new Error('Upload failed');
      }
      return response.json();
    }
  }
};

