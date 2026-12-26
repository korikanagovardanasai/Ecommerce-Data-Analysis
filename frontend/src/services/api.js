import axios from 'axios'
import toast from 'react-hot-toast'

const rawApiUrl = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '')
const API_BASE_URL = rawApiUrl
  ? (rawApiUrl.endsWith('/api') ? rawApiUrl : `${rawApiUrl}/api`)
  : '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 20000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    if (error.config?._silentError || error.code === 'ERR_CANCELED') {
      return Promise.reject(error)
    }

    const status = error.response?.status
    const detail = error.response?.data?.detail

    if (status === 404) {
      // Don't toast for 404s, let components handle it
    } else if (error.code === 'ECONNABORTED') {
      toast.error('Request timed out. The server is taking too long to respond.')
    } else if (status === 503) {
      toast.error(detail || 'Service temporarily unavailable.')
    } else if (status >= 500) {
      toast.error(detail || 'Server error. Please try again later.')
    } else if (!error.response) {
      toast.error('Network error. Please check your connection.')
    }

    return Promise.reject(error)
  }
)

// Analytics
export const analyticsAPI = {
  getOverview: () => api.get('/analytics/overview'),
  getRevenue: (params) => api.get('/analytics/revenue', { params }),
  getOrders: (params) => api.get('/analytics/orders', { params }),
  getCustomers: (params) => api.get('/analytics/customers', { params }),
  getProducts: (params) => api.get('/analytics/products', { params }),
  getCategories: (params) => api.get('/analytics/categories', { params }),
  getPayments: () => api.get('/analytics/payments'),
  getDelivery: (params) => api.get('/analytics/delivery', { params }),
  getReviews: () => api.get('/analytics/reviews'),
}

// Customers
export const customersAPI = {
  getAll: (params) => api.get('/customers', { params }),
  getById: (id) => api.get(`/customers/${id}`),
  getProfile: (id) => api.get(`/customers/${id}/profile`),
  getRFM: (id) => api.get(`/customers/${id}/rfm`),
  getSegment: (id) => api.get(`/customers/${id}/segment`),
  getPrediction: (id) => api.get(`/customers/${id}/prediction`),
  getRecommendations: (id, params) => api.get(`/customers/${id}/recommendations`, { params }),
}

// Segments
export const segmentsAPI = {
  getAll: () => api.get('/segments'),
  getById: (id) => api.get(`/segments/${id}`),
}

// Products
export const productsAPI = {
  getAll: (params) => api.get('/products', { params }),
  getById: (id) => api.get(`/products/${id}`),
  getCategories: () => api.get('/categories'),
}

// Recommendations
export const recommendationsAPI = {
  getForCustomer: (id, params) => api.get(`/recommendations/${id}`, { params }),
}

// ML & AI
export const aiAPI = {
  getModelPerformance: () => api.get('/ml/model-performance'),
  getRfm: (id) => api.get(`/customers/${id}/rfm`),
  getPrediction: (id) => api.get(`/customers/${id}/prediction`),
  getRecommendations: (id) => api.get(`/customers/${id}/recommendations`),
  getGenAIInsights: (id) => api.get(`/customers/${id}/profile`),
}
export const mlAPI = aiAPI;

// AI Agent
export const agentAPI = {
  getStatus: () => api.get('/agent/status', { timeout: 10000, _silentError: true }),
  chat: (payload) => api.post('/agent/chat', payload, { timeout: 35000, _silentError: true }),
}

// Health & System
export const systemAPI = {
  check: () => api.get('/health'),
  getHealth: () => api.get('/health'),
}
export const healthAPI = systemAPI;

export default api
