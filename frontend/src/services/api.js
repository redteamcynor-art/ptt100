import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API_BASE = `${BACKEND_URL}/api/v1`;

// Create axios instance
const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle response errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const statusCheckAPI = {
  // Get paginated status checks
  getStatusChecks: async (params = {}) => {
    const response = await api.get('/status-checks', { params });
    return response.data;
  },

  // Get single status check
  getStatusCheck: async (id) => {
    const response = await api.get(`/status-checks/${id}`);
    return response.data;
  },

  // Create status check
  createStatusCheck: async (data) => {
    const response = await api.post('/status-checks', data);
    return response.data;
  },

  // Update status check
  updateStatusCheck: async (id, data) => {
    const response = await api.put(`/status-checks/${id}`, data);
    return response.data;
  },

  // Delete status check
  deleteStatusCheck: async (id) => {
    const response = await api.delete(`/status-checks/${id}`);
    return response.data;
  },

  // Bulk update
  bulkUpdateStatusChecks: async (data) => {
    const response = await api.post('/status-checks/bulk-update', data);
    return response.data;
  },

  // Get analytics
  getStatusAnalytics: async () => {
    const response = await api.get('/analytics/status');
    return response.data;
  },

  // Get client analytics
  getClientAnalytics: async (clientName) => {
    const response = await api.get(`/analytics/clients/${clientName}`);
    return response.data;
  },

  // Get all clients analytics
  getAllClientsAnalytics: async () => {
    const response = await api.get('/analytics/clients');
    return response.data;
  }
};

export const authAPI = {
  login: async (email, password) => {
    const response = await api.post('/auth/login', { email, password });
    return response.data;
  },

  register: async (userData) => {
    const response = await api.post('/auth/register', userData);
    return response.data;
  },

  getCurrentUser: async () => {
    const response = await api.get('/auth/me');
    return response.data;
  }
};

export default api;