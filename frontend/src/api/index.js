import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000
})

export const loginApi = (data) => api.post('/login', data)
export const registerApi = (data) => api.post('/register', data)
export const predictApi = (data) => api.post('/predict', data)
export const strategyApi = (data) => api.post('/strategy', data)
export const verifyOfficialApi = (data) => api.post('/verify-official', data)
export const getCategoriesApi = () => api.get('/categories')
export const getCategoryDetailApi = (category) => api.get(`/categories/${category}`)

export const ocrApi = (formData) => api.post('/ocr', formData, {
  headers: { 'Content-Type': 'multipart/form-data' },
  timeout: 60000
})

export const getUsersApi = () => api.get('/admin/users')
export const updateUserApi = (id, data) => api.put(`/admin/users/${id}`, data)
export const deleteUserApi = (id) => api.delete(`/admin/users/${id}`)

export const getScienceListApi = () => api.get('/admin/science')
export const addScienceApi = (data) => api.post('/admin/science', data)
export const updateScienceApi = (id, data) => api.put(`/admin/science/${id}`, data)
export const deleteScienceApi = (id) => api.delete(`/admin/science/${id}`)

const adminHeaders = () => ({
  headers: { 'X-Admin': localStorage.getItem('isAdmin') || '0' }
})

export const getMonitoringRecordsApi = (params) => api.get('/monitoring/records', { params })
export const getMonitoringRecordApi = (id) => api.get(`/monitoring/records/${id}`)
export const getMonitoringStatusApi = () => api.get('/monitoring/status')
export const collectNowApi = () => api.post('/monitoring/collect', {}, adminHeaders())
export const retryMonitoringRecordApi = (id) => api.post(`/monitoring/records/${id}/retry`, {}, adminHeaders())
export const getMonitoringKeywordsApi = () => api.get('/monitoring/keywords')
export const addMonitoringKeywordApi = (data) => api.post('/monitoring/keywords', data, adminHeaders())
export const updateMonitoringKeywordApi = (id, data) => api.put(`/monitoring/keywords/${id}`, data, adminHeaders())
export const deleteMonitoringKeywordApi = (id) => api.delete(`/monitoring/keywords/${id}`, adminHeaders())
export const getMonitoringSettingsApi = () => api.get('/monitoring/settings')
export const updateMonitoringSettingsApi = (data) => api.put('/monitoring/settings', data, adminHeaders())

export default api
