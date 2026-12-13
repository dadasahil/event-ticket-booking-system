import { apiRequest } from './api.js'

export function createBooking(eventId, tickets) {
  return apiRequest(`/events/${eventId}/book`, {
    method: 'POST',
    body: { tickets: Number(tickets) },
  })
}

export function getMyBookings(pagination = {}) {
  const params = new URLSearchParams({
    limit: String(pagination.limit ?? 20),
    offset: String(pagination.offset ?? 0),
  })
  return apiRequest(`/bookings/me?${params.toString()}`)
}

export function cancelBooking(bookingId) {
  return apiRequest(`/bookings/${bookingId}/cancel`, { method: 'POST' })
}
