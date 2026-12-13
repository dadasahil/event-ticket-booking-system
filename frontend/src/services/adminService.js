import { apiRequest } from './api.js'

export function getAdminDashboard() {
  return apiRequest('/admin/dashboard')
}

export function getAdminEvents(pagination = {}) {
  const params = new URLSearchParams({
    limit: String(pagination.limit ?? 100),
    offset: String(pagination.offset ?? 0),
  })
  return apiRequest(`/admin/events?${params.toString()}`)
}
