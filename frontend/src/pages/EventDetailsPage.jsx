import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router'
import { createBooking } from '../services/bookingService.js'
import { formatCurrency, formatEventDate, isEventUpcoming } from '../components/EventCard.jsx'
import StatusMessage from '../components/StatusMessage.jsx'
import { resolveApiAssetUrl } from '../services/api.js'
import { useAuth } from '../hooks/AuthContext.jsx'
import { getEvent } from '../services/eventService.js'

function DetailCard({ icon, label, children }) {
  return (
    <div className="flex min-h-28 items-center gap-4 rounded-2xl border border-stone-200 bg-white/95 p-5 shadow-sm sm:p-6">
      <span aria-hidden="true" className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-gold-100 text-2xl text-gold-800">{icon}</span>
      <div><p className="text-sm text-stone-500">{label}</p><p className="mt-1 font-medium text-stone-900">{children}</p></div>
    </div>
  )
}

export default function EventDetailsPage() {
  const { eventId } = useParams()
  const navigate = useNavigate()
  const location = useLocation()
  const { user } = useAuth()
  const [event, setEvent] = useState(null)
  const [error, setError] = useState('')
  const [bookingError, setBookingError] = useState('')
  const [isLoading, setIsLoading] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [tickets, setTickets] = useState(1)

  useEffect(() => {
    let active = true
    getEvent(eventId)
      .then((result) => active && setEvent(result))
      .catch((requestError) => active && setError(requestError.message))
      .finally(() => active && setIsLoading(false))
    return () => { active = false }
  }, [eventId])

  async function book() {
    if (!user) {
      navigate('/login', { state: { from: location.pathname } })
      return
    }
    setIsSubmitting(true)
    setBookingError('')
    try {
      await createBooking(event.id, tickets)
      navigate('/bookings', { state: { booked: true } })
    } catch (requestError) {
      setBookingError(requestError.message)
    } finally {
      setIsSubmitting(false)
    }
  }

  if (isLoading) return <p className="mx-auto max-w-7xl px-5 py-16 text-center text-stone-600" role="status">Loading event details…</p>
  if (error || !event) return <section className="mx-auto max-w-3xl px-5 py-16"><StatusMessage>{error || 'Event not found.'}</StatusMessage><Link className="mt-5 inline-block font-semibold text-gold-700" to="/">Back to events</Link></section>

  const eventDateTime = event.event_datetime || event.starts_at || event.date_time || event.event_date
  const upcoming = eventDateTime ? isEventUpcoming(eventDateTime) : true
  const available = Number(event.available_seats) || 0
  const total = Number(event.total_seats) || available
  const booked = Math.max(total - available, 0)
  const seatingArea = event.venue_area || event.area || event.venue
  const eventDate = eventDateTime ? new Date(eventDateTime) : null
  const date = eventDate && !Number.isNaN(eventDate.getTime()) ? new Intl.DateTimeFormat('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(eventDate) : 'Date to be announced'
  const time = eventDate && !Number.isNaN(eventDate.getTime()) ? new Intl.DateTimeFormat('en-IN', { hour: 'numeric', minute: '2-digit' }).format(eventDate) : 'Time to be announced'
  const mayBook = upcoming && available > 0

  return (
    <div className="pb-16">
      <section className="relative isolate overflow-hidden bg-gradient-to-b from-gold-700 via-stone-900 to-stone-950 text-white">
        {event.poster_url && <img alt={`${event.name} poster`} className="absolute inset-0 -z-20 h-full w-full object-cover opacity-25" src={resolveApiAssetUrl(event.poster_url)} />}
        <div className="absolute inset-0 -z-10 bg-gradient-to-t from-stone-950 via-stone-950/55 to-gold-950/20" />
        <div className="mx-auto flex min-h-[24rem] max-w-7xl flex-col justify-end px-5 pb-10 pt-16 sm:min-h-[29rem] sm:px-8 lg:px-10 lg:pb-14">
          <Link className="mb-auto inline-flex w-fit items-center gap-2 rounded-full border border-white/25 bg-black/20 px-4 py-2 text-sm font-semibold text-white backdrop-blur hover:bg-black/35" to="/">← Back to events</Link>
          <div className="flex flex-wrap items-center gap-3">
            <span className="rounded-full bg-stone-950/70 px-4 py-2 text-sm font-bold text-white">♫ &nbsp;{event.category}</span>
            <span className={`rounded-full px-4 py-2 text-sm font-semibold ${mayBook ? 'bg-emerald-50 text-emerald-700' : 'bg-stone-100 text-stone-700'}`}>● &nbsp;{mayBook ? 'Available' : upcoming ? 'Sold out' : 'Completed'}</span>
          </div>
          <h1 className="mt-5 max-w-4xl !text-4xl font-bold !text-white tracking-tight sm:!text-5xl lg:!text-6xl">{event.name}</h1>
          <p className="mt-4 text-lg text-white/85">{date} · {time} &nbsp; | &nbsp; {event.venue}</p>
        </div>
      </section>

      <section className="mx-auto grid max-w-7xl gap-8 px-5 pt-8 sm:px-8 lg:grid-cols-[minmax(0,1fr)_minmax(20rem,31rem)] lg:px-10 lg:pt-10">
        <div>
          <div className="grid gap-4 sm:grid-cols-2">
            <DetailCard icon="▦" label="Date">{date}</DetailCard>
            <DetailCard icon="◷" label="Start time">{time}</DetailCard>
          <DetailCard icon="♧" label="Venue / area">{seatingArea}</DetailCard>
            <DetailCard icon="▱" label="Ticket price">{formatCurrency(event.ticket_price)}</DetailCard>
          </div>

          <section className="mt-8">
            <h2 className="text-2xl font-bold text-stone-900">About this event</h2>
            <p className="mt-3 whitespace-pre-wrap text-base leading-7 text-stone-600">{event.description || 'Join us for a memorable live event.'}</p>
            {event.official_url && <a className="mt-5 inline-flex rounded-xl border border-gold-200 px-4 py-3 font-semibold text-gold-800 hover:bg-gold-50" href={event.official_url} rel="noreferrer" target="_blank">View official ticket page ↗</a>}
          </section>

          <section aria-label="Seat availability" className="mt-8 rounded-2xl border border-stone-200 bg-white/95 p-6 shadow-sm sm:p-8">
            <h2 className="flex items-center gap-3 text-xl font-bold text-stone-900"><span aria-hidden="true" className="text-gold-700">▣</span>Seat availability</h2>
            <div className="mt-6 grid grid-cols-3 text-center">
              <div><p className="text-2xl font-bold text-stone-900 sm:text-3xl">{total.toLocaleString('en-IN')}</p><p className="mt-1 text-sm text-stone-500">Total seats</p></div>
              <div><p className="text-2xl font-bold text-stone-900 sm:text-3xl">{booked.toLocaleString('en-IN')}</p><p className="mt-1 text-sm text-stone-500">Booked</p></div>
              <div><p className="text-2xl font-bold text-stone-900 sm:text-3xl">{available.toLocaleString('en-IN')}</p><p className="mt-1 text-sm text-stone-500">Available</p></div>
            </div>
            <div className="mt-6 h-3 overflow-hidden rounded-full bg-stone-100" role="img" aria-label={`${booked} of ${total} seats booked`}><div className="h-full rounded-full bg-gradient-to-r from-gold-400 to-gold-600" style={{ width: `${total ? Math.max(0.5, Math.min(100, (booked / total) * 100)) : 0}%` }} /></div>
            <p className="mt-3 text-sm text-stone-500">{total ? ((booked / total) * 100).toFixed(1) : '0.0'}% of seats are filled</p>
          </section>
        </div>

        <aside className="h-fit rounded-2xl border border-stone-200 bg-white/95 p-6 shadow-[0_16px_44px_-28px_rgba(80,60,20,.38)] sm:p-8 lg:sticky lg:top-28">
          <h2 className="text-2xl font-bold text-stone-900">Book tickets</h2>
          <dl className="mt-6 space-y-4 text-stone-500">
            <div className="flex items-center justify-between gap-4"><dt>Price per ticket</dt><dd className="font-semibold text-stone-900">{formatCurrency(event.ticket_price)}</dd></div>
            <div className="flex items-center justify-between gap-4"><dt>Seats available</dt><dd className="font-semibold text-stone-900">{available.toLocaleString('en-IN')}</dd></div>
          </dl>
          <label className="mt-6 block text-sm font-medium text-stone-800" htmlFor="ticket-count">Number of tickets</label>
          <div className="mt-2 flex h-16 items-center justify-between rounded-2xl border border-stone-200 bg-stone-50 px-3">
            <button aria-label="Decrease tickets" className="grid h-10 w-10 place-items-center rounded-xl text-2xl text-stone-600 hover:bg-stone-200 disabled:opacity-40" disabled={tickets <= 1} onClick={() => setTickets((count) => Math.max(1, count - 1))} type="button">−</button>
            <input aria-label="Number of tickets" className="w-20 bg-transparent text-center text-2xl font-bold text-stone-900 outline-none" id="ticket-count" max={available} min="1" onChange={(changeEvent) => setTickets(Math.max(1, Math.min(available || 1, Number(changeEvent.target.value) || 1)))} type="number" value={tickets} />
            <button aria-label="Increase tickets" className="grid h-10 w-10 place-items-center rounded-xl text-2xl text-stone-600 hover:bg-stone-200 disabled:opacity-40" disabled={tickets >= available} onClick={() => setTickets((count) => Math.min(available, count + 1))} type="button">+</button>
          </div>
          <div className="my-6 border-t border-stone-200" />
          <div className="flex items-center justify-between gap-3">
            <div><p className="text-stone-500">Total price</p><p className="text-sm text-stone-500">{tickets} × {formatCurrency(event.ticket_price)}</p></div>
            <p className="text-3xl font-bold text-stone-900">{formatCurrency(Number(event.ticket_price) * tickets)}</p>
          </div>
          {bookingError && <div className="mt-4"><StatusMessage>{bookingError}</StatusMessage></div>}
          <button className="mt-6 w-full rounded-2xl bg-gradient-to-b from-gold-400 to-gold-600 px-5 py-4 font-semibold text-stone-950 shadow-md shadow-gold-800/20 transition hover:from-gold-300 hover:to-gold-500 disabled:cursor-not-allowed disabled:from-stone-300 disabled:to-stone-300" disabled={!mayBook || isSubmitting} onClick={book} type="button">
            {isSubmitting ? 'Booking…' : !upcoming ? 'Event completed' : !available ? 'Sold out' : user ? 'Book Tickets' : 'Sign in to book'}
          </button>
          <Link className="mt-3 flex w-full items-center justify-center rounded-2xl border border-gold-500 px-5 py-4 font-semibold text-stone-800 transition hover:bg-gold-50" to="/">← &nbsp; Back to Events</Link>
        </aside>
      </section>
    </div>
  )
}
