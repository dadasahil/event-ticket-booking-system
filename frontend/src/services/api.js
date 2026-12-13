const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '')
const API_ORIGIN = new URL(API_BASE_URL).origin

export function resolveApiAssetUrl(path) {
  if (!path) return ''
  const assetUrl = new URL(path, `${API_ORIGIN}/`)
  if (assetUrl.pathname.endsWith('/sample-anirudh-rhythm-rewired.jpg')) {
    assetUrl.searchParams.set('v', '2')
  }
  return assetUrl.toString()
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function apiRequest(path, { method = 'GET', body, headers = {} } = {}) {
  const token = window.sessionStorage.getItem('access_token')
  const requestHeaders = {
    Accept: 'application/json',
    ...headers,
  }

  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData
  if (body !== undefined && !isFormData) requestHeaders['Content-Type'] = 'application/json'
  if (token) requestHeaders.Authorization = `Bearer ${token}`

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers: requestHeaders,
    ...(body === undefined ? {} : { body: isFormData ? body : JSON.stringify(body) }),
  })

  if (response.status === 204) return null

  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401) window.dispatchEvent(new Event('auth:expired'))
    const detail = payload?.detail
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg).join(', ')
      : typeof detail === 'string'
        ? detail
        : 'The request could not be completed.'
    throw new ApiError(message, response.status)
  }

  return payload
}
