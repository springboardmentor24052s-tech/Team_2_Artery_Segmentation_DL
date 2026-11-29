import axios from 'axios';

/**
 * Centralized Axios API client instance
 * 
 * Configured with provisional base URL from environment variables.
 * Ready for future backend integration without modifying frontend components.
 */

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

function clearStoredSession() {
  localStorage.removeItem('arteryai_auth_token');
  localStorage.removeItem('arteryai_refresh_token');
  localStorage.removeItem('arteryai_token_expires_at');
  localStorage.removeItem('arteryai_user');
  window.dispatchEvent(new Event('arteryai:session-expired'));
}

let refreshRequest = null;

export function refreshAuthSession() {
  const refreshToken = localStorage.getItem('arteryai_refresh_token');
  if (!refreshToken) {
    return Promise.resolve(null);
  }

  if (!refreshRequest) {
    refreshRequest = axios
      .post(
        `${API_BASE_URL}/auth/refresh`,
        { refresh_token: refreshToken },
        { headers: { 'Content-Type': 'application/json' } }
      )
      .then((response) => {
        const { access_token, refresh_token, expires_in } = response.data;
        const expiresIn = Number(expires_in);
        if (
          !access_token ||
          !refresh_token ||
          !Number.isFinite(expiresIn) ||
          expiresIn <= 0
        ) {
          throw new Error('The authentication server returned an invalid token response.');
        }

        localStorage.setItem('arteryai_auth_token', access_token);
        localStorage.setItem('arteryai_refresh_token', refresh_token);
        localStorage.setItem(
          'arteryai_token_expires_at',
          String(Date.now() + expiresIn * 1000)
        );
        return response.data;
      })
      .finally(() => {
        refreshRequest = null;
      });
  }

  return refreshRequest;
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  },
});

// Request interceptor to attach JWT token when backend authentication is connected
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('arteryai_auth_token');
    const expiresAt = Number(localStorage.getItem('arteryai_token_expires_at') || 0);

    if (token && expiresAt && expiresAt <= Date.now()) {
      localStorage.removeItem('arteryai_auth_token');
      localStorage.removeItem('arteryai_token_expires_at');
      localStorage.removeItem('arteryai_user');
    }

    const activeToken = localStorage.getItem('arteryai_auth_token');
    if (activeToken) {
      config.headers.Authorization = `Bearer ${activeToken}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for consistent error normalization
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const status = error.response?.status;

    if (
      status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      originalRequest.url !== '/auth/refresh'
    ) {
      originalRequest._retry = true;
      const refreshToken = localStorage.getItem('arteryai_refresh_token');

      if (refreshToken) {
        try {
          const tokens = await refreshAuthSession();
          if (!tokens?.access_token) {
            throw new Error('The authentication session could not be refreshed.');
          }

          originalRequest.headers = originalRequest.headers || {};
          originalRequest.headers.Authorization = `Bearer ${tokens.access_token}`;
          return apiClient(originalRequest);
        } catch {
          clearStoredSession();
        }
      }
    }

    if (
      status === 401 &&
      originalRequest &&
      originalRequest.url !== '/auth/login' &&
      originalRequest.url !== '/auth/register' &&
      originalRequest.url !== '/auth/refresh'
    ) {
      clearStoredSession();
    }

    const detail = error.response?.data?.detail;
    let message = error.response?.data?.message || error.message || 'An unexpected error occurred';

    if (Array.isArray(detail) && detail.length > 0) {
      message = detail.map((item) => item.msg || item.message).filter(Boolean).join('; ');
    } else if (typeof detail === 'string') {
      message = detail;
    }

    return Promise.reject({
      message,
      status,
      data: error.response?.data,
      isNetworkError: !error.response,
    });
  }
);

export const IS_MOCK_MODE = import.meta.env.VITE_USE_MOCK === 'true';

export default apiClient;
