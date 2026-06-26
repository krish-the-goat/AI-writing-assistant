import axios from 'axios';

const API_URL = 'http://localhost:8000/api';

const getCookie = (name) => {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
  return null;
};

const api = axios.create({
  baseURL: API_URL,
  withCredentials: true,
  xsrfCookieName: 'csrf_token',
  xsrfHeaderName: 'X-CSRF-Token',
});

// Request interceptor — cookies are sent automatically, no manual token attachment needed
api.interceptors.request.use(
  (config) => config,
  (error) => Promise.reject(error)
);

let isRefreshing = false;
let failedQueue = [];

const processQueue = (error, token = null) => {
  failedQueue.forEach(prom => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

// Response interceptor — auto-redirect to login on 401 (expired/invalid session)
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    
    if (error.response?.status === 401 && !originalRequest._retry) {
      // Don't intercept auth endpoints like login or refresh itself
      if (originalRequest.url === '/auth/refresh' || originalRequest.url === '/auth/login') {
        window.location.href = '/login';
        return Promise.reject(error);
      }

      if (isRefreshing) {
        return new Promise(function(resolve, reject) {
          failedQueue.push({ resolve, reject });
        }).then(() => {
          return api(originalRequest);
        }).catch(err => {
          return Promise.reject(err);
        });
      }

      originalRequest._retry = true;
      isRefreshing = true;

      try {
        await axios.post(`${API_URL}/auth/refresh`, {}, { 
          withCredentials: true,
          headers: { 'X-CSRF-Token': getCookie('csrf_token') || '' }
        });
        processQueue(null);
        return api(originalRequest);
      } catch (err) {
        processQueue(err, null);
        window.location.href = '/login';
        return Promise.reject(err);
      } finally {
        isRefreshing = false;
      }
    }
    
    return Promise.reject(error);
  }
);

export const authService = {
  login: async (email, password) => {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);
    
    const response = await api.post('/auth/login', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded'
      }
    });
    return response.data;
  },
  
  register: async (email, password, full_name) => {
    const response = await api.post('/auth/register', { email, password, full_name });
    return response.data;
  },
  
  logout: async () => {
    await api.post('/auth/logout');
  },
  
  verifyEmail: async (email, code) => {
    const response = await api.post('/auth/verify', { email, code });
    return response.data;
  },
  
  getCurrentUser: async () => {
    const response = await api.get('/auth/me');
    return response.data;
  },

  forgotPassword: async (email) => {
    const response = await api.post('/auth/forgot-password', { email });
    return response.data;
  },

  resetPassword: async (email, code, new_password) => {
    const response = await api.post('/auth/reset-password', { email, code, new_password });
    return response.data;
  }
};

export const contentService = {
  generate: async (prompt, content_type, tone, word_count, onChunk) => {
    const response = await fetch(`${API_URL}/content/generate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRF-Token': getCookie('csrf_token') || '',
      },
      credentials: 'include',
      body: JSON.stringify({ prompt, content_type, tone, word_count })
    });
    
    if (!response.ok) {
      if (response.status === 401) {
        window.location.href = '/login';
        throw new Error('Session expired');
      }
      const errData = await response.json().catch(() => ({}));
      throw new Error(errData.detail || 'Failed to generate content');
    }
    
    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let done = false;
    let fullText = '';
    
    while (!done) {
      const { value, done: readerDone } = await reader.read();
      done = readerDone;
      if (value) {
        const chunk = decoder.decode(value, { stream: true });
        fullText += chunk;
        if (onChunk) onChunk(fullText);
      }
    }
    return fullText;
  },
  
  getHistory: async () => {
    const response = await api.get('/content/history');
    return response.data;
  },
  
  deleteHistory: async (id) => {
    const response = await api.delete(`/content/history/${id}`);
    return response.data;
  }
};

export default api;
