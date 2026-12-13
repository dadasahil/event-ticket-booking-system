import { Link } from 'react-router'
import { resolveApiAssetUrl } from '../services/api.js'

export function formatCurrency(amount) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 2,
  }).format(Number(amount))
}

export function formatEventDate(value) {
  return new Intl.DateTimeFormat('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

export function isEventUpcoming(value) {
  return new Date(value).getTime() > Date.now()
}

export default function EventCard({ event, onBook, canBook }) {
  const isPastEvent = !isEventUpcoming(event.event_datetime)
  const unavailable = event.available_seats < 1 || isPastEvent
  const openDetails = () => onBook ? onBook(event) : null

  return (
    <article className="group flex h-full flex-col overflow-hidden rounded-3xl border border-stone-200 bg-white shadow-[0_14px_42px_-26px_rgba(80,60,20,.35)] transition duration-300 hover:-translate-y-1 hover:border-gold-300 hover:shadow-[0_22px_50px_-24px_rgba(80,60,20,.45)]">
      <div className="relative h-56 shrink-0 overflow-hidden bg-gradient-to-b from-gold-400 via-gold-700 to-stone-950">
        {event.poster_url && <img alt={`${event.name} poster`} className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.025]" loading="lazy" src={resolveApiAssetUrl(event.poster_url)} />}
        <span className="absolute left-4 top-4 rounded-full bg-stone-950/80 px-4 py-2 text-xs font-semibold text-white">{event.category}</span>
        <span className={`absolute right-4 top-4 rounded-full px-4 py-2 text-xs font-semibold ${isPastEvent ? 'bg-stone-100 text-stone-600' : 'bg-emerald-50 text-emerald-700'}`}>{isPastEvent ? 'Completed' : event.available_seats < 100 ? `Only ${event.available_seats} left` : '● Available'}</span>
      </div>
      <div className="flex h-full flex-col p-5 sm:p-6">
        <h2 className="text-xl font-bold tracking-tight text-stone-950">
          <Link className="hover:text-gold-700 focus-visible:outline-gold-600" to={`/events/${event.id}`}>
            {event.name}
          </Link>
        </h2>
        <p className="mt-3 flex items-center gap-2 text-sm text-stone-500"><span aria-hidden="true">⌖</span>{event.venue}</p>
        <p className="mt-2 flex items-center gap-2 text-sm text-stone-500"><span aria-hidden="true">▦</span>{formatEventDate(event.event_datetime)}</p>
        <div className="mt-auto flex items-end justify-between gap-3 pt-5">
          <p className="text-xs text-stone-500">From <strong className="mt-1 block text-2xl text-stone-950">{formatCurrency(event.ticket_price)}</strong></p>
          <button
            className="gold-shine rounded-xl bg-gradient-to-b from-gold-400 to-gold-600 px-5 py-3 text-sm font-semibold text-stone-950 shadow-sm transition hover:from-gold-300 hover:to-gold-500 disabled:cursor-not-allowed disabled:from-stone-300 disabled:to-stone-300 disabled:text-stone-600"
            type="button"
            onClick={openDetails}
            disabled={unavailable}
          >
            {isPastEvent ? 'Event completed' : unavailable ? 'Sold out' : 'Book tickets'}
          </button>
        </div>
      </div>
    </article>
  )
}
