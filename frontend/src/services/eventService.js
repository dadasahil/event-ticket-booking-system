import { apiRequest } from './api.js'

function toIsoStart(date) {
  return date ? new Date(`${date}T00:00:00`).toISOString() : undefined
}

function toIsoEnd(date) {
  return date ? new Date(`${date}T23:59:59.999`).toISOString() : undefined
}

export function getEvents(filters = {}, pagination = {}) {
  const params = new URLSearchParams()
  params.set('limit', String(pagination.limit ?? 20))
  params.set('offset', String(pagination.offset ?? 0))
  if (filters.name?.trim()) params.set('name', filters.name.trim())
  if (filters.venue?.trim()) params.set('venue', filters.venue.trim())
  if (filters.category?.trim()) params.set('category', filters.category.trim())
  if (filters.dateFrom) params.set('date_from', toIsoStart(filters.dateFrom))
  if (filters.dateTo) params.set('date_to', toIsoEnd(filters.dateTo))
  if (filters.minPrice !== '' && filters.minPrice != null) params.set('min_price', filters.minPrice)
  if (filters.maxPrice !== '' && filters.maxPrice != null) params.set('max_price', filters.maxPrice)

  const isSearching = Object.keys(filters).some((key) => Boolean(filters[key]?.toString().trim()))
  return apiRequest(`/events${isSearching ? '/search' : ''}?${params.toString()}`)
}

export function getEvent(eventId) {
  return apiRequest(`/events/${eventId}`)
}

export function createEvent(details) {
  return apiRequest('/events', { method: 'POST', body: details })
}

export function updateEvent(eventId, details) {
  return apiRequest(`/events/${eventId}`, { method: 'PUT', body: details })
}

export function deleteEvent(eventId) {
  return apiRequest(`/events/${eventId}`, { method: 'DELETE' })
}

export function addEventSeats(eventId, seats) {
  return apiRequest(`/events/${eventId}/add-seats`, {
    method: 'POST',
    body: { seats: Number(seats) },
  })
}

export function uploadEventPoster(eventId, image) {
  const formData = new FormData()
  formData.append('image', image)
  return apiRequest(`/events/${eventId}/poster`, { method: 'PUT', body: formData })
}
