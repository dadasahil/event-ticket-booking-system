import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router'
import StatusMessage from '../components/StatusMessage.jsx'
import { formatCurrency, formatEventDate, isEventUpcoming } from '../components/EventCard.jsx'
import { cancelBooking, getMyBookings } from '../services/bookingService.js'

function formatBookedAt(value) {
  return new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}

export default function MyBookingsPage() {
  const [bookings, setBookings] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadBookings = useCallback(async () => {
    setIsLoading(true)
    setError('')
    try {
      const page = await getMyBookings()
      setBookings(page.items)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    loadBookings()
  }, [loadBookings])

  async function cancel(booking) {
    if (!window.confirm(`Cancel your ${booking.tickets} ticket(s) for ${booking.event.name}?`)) return
    setError('')
    setSuccess('')
    try {
      await cancelBooking(booking.id)
      setSuccess('Your booking was cancelled and the seats are available again.')
      window.dispatchEvent(new Event('inventory:changed'))
      await loadBookings()
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  return (
    <section className="mx-auto max-w-7xl px-5 py-12 sm:px-8 lg:px-10">
      <div>
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-gold-700">Your tickets</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">My bookings</h1>
        <p className="mt-2 text-slate-600">Review your tickets and cancel an eligible booking before its event starts.</p>
      </div>
      <div className="mt-5 space-y-3"><StatusMessage>{error}</StatusMessage><StatusMessage tone="success">{success}</StatusMessage></div>
      {isLoading ? (
        <p className="py-16 text-center text-slate-600" role="status">Loading your bookings…</p>
      ) : bookings.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
          <h2 className="text-xl font-bold text-slate-900">No bookings yet</h2>
          <p className="mt-2 text-slate-600">Your confirmed tickets will appear here.</p>
          <Link className="mt-5 inline-flex rounded-xl bg-gold-600 px-5 py-3 font-semibold text-white hover:bg-gold-700" to="/">Browse events</Link>
        </div>
      ) : (
        <div className="mt-8 grid gap-5 lg:grid-cols-2">
          {bookings.map((booking) => {
            const canCancel = booking.status === 'confirmed' && isEventUpcoming(booking.event.event_datetime)
            return (
              <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6" key={booking.id}>
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <span className="rounded-full bg-gold-50 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-gold-800">{booking.event.category}</span>
                    <h2 className="mt-3 text-xl font-bold text-slate-950"><Link className="hover:text-gold-700" to={`/events/${booking.event_id}`}>{booking.event.name}</Link></h2>
                    <p className="mt-1 text-sm text-slate-600">{booking.event.venue}</p>
                  </div>
                  <span className={`rounded-full px-3 py-1 text-xs font-bold capitalize ${booking.status === 'confirmed' ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'}`}>
                    {booking.status}
                  </span>
                </div>
                <dl className="mt-5 grid grid-cols-2 gap-4 border-t border-slate-100 pt-5 text-sm">
                  <div><dt className="text-slate-500">Event date</dt><dd className="mt-1 font-semibold text-slate-900">{formatEventDate(booking.event.event_datetime)}</dd></div>
                  <div><dt className="text-slate-500">Tickets</dt><dd className="mt-1 font-semibold text-slate-900">{booking.tickets}</dd></div>
                  <div><dt className="text-slate-500">Total paid</dt><dd className="mt-1 font-semibold text-slate-900">{formatCurrency(booking.total_price)}</dd></div>
                  <div><dt className="text-slate-500">Booked</dt><dd className="mt-1 font-semibold text-slate-900">{formatBookedAt(booking.booked_at)}</dd></div>
                </dl>
                {canCancel && <button className="mt-5 rounded-xl border border-rose-200 px-4 py-2.5 text-sm font-semibold text-rose-700 hover:bg-rose-50" onClick={() => cancel(booking)} type="button">Cancel booking</button>}
              </article>
            )
          })}
        </div>
      )}
    </section>
  )
}
