import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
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

// Response interceptor to handle validation errors better
api.interceptors.response.use(
  response => response,
  error => {
    // Ensure error.response.data is always accessible
    if (error.response && !error.response.data) {
      error.response.data = {};
    }
    return Promise.reject(error);
  }
);

// Auth APIs
export const authAPI = {
  login: (username, password) => 
    api.post('/api/auth/login', { username, password }),
  
  getMe: () => 
    api.get('/api/auth/me'),

  changePassword: (old_password, new_password) =>
    api.post('/api/auth/change-password', { old_password, new_password }),
  
  logout: () => 
    api.post('/api/auth/logout'),
};

// Query APIs
export const queryAPI = {
  search: (query, top_k = 5) => 
    api.post('/api/query/search', { query, top_k }),
  
  ask: (query, top_k = 5) => 
    api.post('/api/query/ask', { query, top_k }),
  
  getStats: () => 
    api.get('/api/query/stats'),
};

// Feedback APIs
export const feedbackAPI = {
  quick: (case_id, is_helpful) => 
    api.post('/api/feedback/quick', { case_id, is_helpful }),
  
  logCase: (data) =>
    api.post('/api/feedback/log-case', data),
  
  submitNotHelpful: (data) =>
    api.post('/api/feedback/not-helpful', data),
  
  getStats: (case_id) => 
    api.get(`/api/feedback/stats/${case_id}`),
};

// Escalation APIs
export const escalationAPI = {
  create: (data) => 
    api.post('/api/escalation/create', data),
  
  getMyEscalations: () => 
    api.get('/api/escalation/my-escalations'),
  
  getNotifications: () =>
    api.get('/api/escalation/notifications'),
  
  acknowledgeNotification: (id) =>
    api.post(`/api/escalation/notifications/${id}/ack`),
  
  // Admin endpoints
  list: (params) => 
    api.get('/api/escalation/admin/list', { params }),
  
  get: (id) => 
    api.get(`/api/escalation/admin/item/${id}`),
  
  resolve: (id, data) => 
    api.post(`/api/escalation/admin/item/${id}/resolve`, data),
  
  getStats: () => 
    api.get('/api/escalation/admin/stats'),
};

// Admin APIs
export const adminAPI = {
  listUsers: (params) => 
    api.get('/api/admin/users', { params }),
  
  createUser: (data) => 
    api.post('/api/admin/users', data),

  updateUser: (id, data) =>
    api.put(`/api/admin/users/${id}`, data),

  deactivateUser: (id) =>
    api.delete(`/api/admin/users/${id}`),

  resetUserPassword: (id, data) =>
    api.post(`/api/admin/users/${id}/reset-password`, data),

  createKnowledgeRecord: (data) =>
    api.post('/api/admin/knowledge/manual-entry', data),
  
  getStats: () => 
    api.get('/api/admin/stats'),
};

export default api;
