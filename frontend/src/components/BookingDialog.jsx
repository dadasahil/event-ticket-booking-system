import { useState } from 'react'
import { createBooking } from '../services/bookingService.js'
import { formatCurrency, formatEventDate } from './EventCard.jsx'
import StatusMessage from './StatusMessage.jsx'

export default function BookingDialog({ event, onClose, onSuccess }) {
  const [tickets, setTickets] = useState('1')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const ticketCount = Number(tickets)
  const isValid = Number.isInteger(ticketCount) && ticketCount > 0 && ticketCount <= event.available_seats

  async function submit(eventObject) {
    eventObject.preventDefault()
    if (!isValid) {
      setError('Choose a whole number of tickets within the available seat count.')
      return
    }

    setIsSubmitting(true)
    setError('')
    try {
      await createBooking(event.id, ticketCount)
      onSuccess()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-40 grid place-items-center bg-slate-950/60 p-4" onMouseDown={(eventObject) => eventObject.target === eventObject.currentTarget && onClose()}>
      <section aria-modal="true" className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl sm:p-8" role="dialog" aria-label="Book tickets">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.16em] text-gold-700">Reserve your place</p>
            <h2 className="mt-2 text-2xl font-bold text-slate-950" id="booking-dialog-title">{event.name}</h2>
            <p className="mt-1 text-sm text-slate-600">{formatEventDate(event.event_datetime)} · {event.venue}</p>
          </div>
          <button aria-label="Close booking dialog" className="rounded-lg p-2 text-slate-500 hover:bg-slate-100" onClick={onClose} type="button">×</button>
        </div>
        <form className="mt-6 space-y-5" onSubmit={submit}>
          <label className="block text-sm font-semibold text-slate-800" htmlFor="ticket-count">
            Number of tickets
            <input
              className="mt-2 block w-full rounded-xl border border-slate-300 px-4 py-3 text-base font-normal shadow-sm focus:border-gold-600 focus:outline-none focus:ring-2 focus:ring-gold-100"
              id="ticket-count"
              max={event.available_seats}
              min="1"
              onChange={(changeEvent) => setTickets(changeEvent.target.value)}
              type="number"
              value={tickets}
            />
          </label>
          <div className="flex items-center justify-between rounded-xl bg-slate-50 px-4 py-4">
            <span className="text-sm font-medium text-slate-600">Estimated total</span>
            <strong className="text-xl text-slate-950">{formatCurrency(Number(event.ticket_price) * (Number.isFinite(ticketCount) ? ticketCount : 0))}</strong>
          </div>
          <StatusMessage>{error}</StatusMessage>
          <div className="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
            <button className="rounded-xl border border-slate-300 px-5 py-3 font-semibold text-slate-700 hover:bg-slate-50" onClick={onClose} type="button">Keep browsing</button>
            <button className="rounded-xl bg-gold-600 px-5 py-3 font-semibold text-white hover:bg-gold-700 disabled:cursor-not-allowed disabled:bg-slate-300" disabled={!isValid || isSubmitting} type="submit">
              {isSubmitting ? 'Booking…' : 'Confirm booking'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}
