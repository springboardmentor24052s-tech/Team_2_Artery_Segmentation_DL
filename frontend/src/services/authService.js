import { apiClient, refreshAuthSession } from './api';

function storeTokenResponse(tokenResponse) {
  const {
    access_token,
    refresh_token,
    expires_in,
  } = tokenResponse;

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
}

function clearSession() {
  localStorage.removeItem('arteryai_auth_token');
  localStorage.removeItem('arteryai_refresh_token');
  localStorage.removeItem('arteryai_token_expires_at');
  localStorage.removeItem('arteryai_user');
}

async function refreshSession() {
  const tokens = await refreshAuthSession();
  if (!tokens) {
    return null;
  }

  storeTokenResponse(tokens);
  return tokens;
}

export const authService = {
  async login({ email, password, rememberMe }) {
    const normalizedEmail = email.trim().toLowerCase();
    const response = await apiClient.post('/auth/login', {
      email: normalizedEmail,
      password,
    });

    storeTokenResponse(response.data);

    if (rememberMe) {
      localStorage.setItem('arteryai_remember_email', normalizedEmail);
    } else {
      localStorage.removeItem('arteryai_remember_email');
    }

    try {
      const user = await this.getCurrentUser();
      if (!user) {
        throw new Error('Login succeeded, but the user profile could not be loaded.');
      }

      return { user, token: response.data.access_token, tokens: response.data };
    } catch (error) {
      clearSession();
      throw error;
    }
  },

  /**
   * Register a new researcher account
   * Provisional Backend Route: POST /auth/register
   */
  async register({ fullName, email, password }) {
    const response = await apiClient.post('/auth/register', {
      name: fullName.trim(),
      email: email.trim().toLowerCase(),
      password,
    });

    const authenticatedSession = await this.login({
      email,
      password,
      rememberMe: false,
    });
    return { ...authenticatedSession, registeredUser: response.data };
  },

  /** Retrieve the current authenticated profile from /users/me. */
  async getCurrentUser() {
    let token = localStorage.getItem('arteryai_auth_token');
    const expiresAt = Number(
      localStorage.getItem('arteryai_token_expires_at') || 0
    );

    if (!token || (expiresAt && expiresAt <= Date.now())) {
      try {
        await refreshSession();
        token = localStorage.getItem('arteryai_auth_token');
      } catch {
        clearSession();
        return null;
      }
    }

    if (!token) {
      return null;
    }

    const response = await apiClient.get('/users/me');
    localStorage.setItem('arteryai_user', JSON.stringify(response.data));
    return response.data;
  },

  async requestPasswordReset() {
    throw new Error(
      'Password reset is not published by the deployed authentication API.'
    );
  },

  /** Revoke the refresh token and clear local session data. */
  async logout() {
    const refreshToken = localStorage.getItem('arteryai_refresh_token');
    try {
      if (refreshToken) {
        await apiClient.post('/auth/logout', {
          refresh_token: refreshToken,
        });
      }
    } finally {
      clearSession();
    }
    return true;
  },
};
