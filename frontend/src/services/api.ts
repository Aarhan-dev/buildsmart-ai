import axios from 'axios';

const getBaseURL = () => {
  // Production: Vercel frontend → Render backend
  if (typeof window !== 'undefined' && window.location.hostname !== 'localhost') {
    return 'https://buildsmart-ai-miu0.onrender.com/api';
  }

  // Local development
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

  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      if (!window.location.pathname.includes('/login')) {
        localStorage.removeItem('buildsmart_token');
        localStorage.removeItem('buildsmart_user');
      }
    }

    return Promise.reject(error);
  }
);

export default api;
