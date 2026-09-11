import axios from 'axios';

const getBaseURL = (): string => {
  // If explicitly configured in environment (Vercel / .env.local)
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL;
  }

  // Production: Vercel frontend → Render backend
  if (typeof window !== 'undefined' && window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1') {
    return 'https://buildsmart-ai-miu0.onrender.com/api';
  }

  // Local development fallback
  return 'http://localhost:8000/api';
};

const api = axios.create({
  baseURL: getBaseURL(),
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('buildsmart_token');

  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  // If payload is FormData, delete Content-Type so browser sets multipart boundary automatically
  if (config.data instanceof FormData && config.headers) {
    delete config.headers['Content-Type'];
  }

  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      if (typeof window !== 'undefined' && !window.location.pathname.includes('/login')) {
        localStorage.removeItem('buildsmart_token');
        localStorage.removeItem('buildsmart_user');
      }
    }

    return Promise.reject(error);
  }
);

export default api;
