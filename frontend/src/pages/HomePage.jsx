import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import BookingDialog from '../components/BookingDialog.jsx'
import EventCard, { formatEventDate } from '../components/EventCard.jsx'
import StatusMessage from '../components/StatusMessage.jsx'
import { useAuth } from '../hooks/AuthContext.jsx'
import { resolveApiAssetUrl } from '../services/api.js'
import { getEvents } from '../services/eventService.js'

const emptyFilters = {
  name: '', venue: '', category: '', dateFrom: '', dateTo: '', minPrice: '', maxPrice: '',
}

const CATEGORY_CARDS = [
  { label: 'Concerts', category: 'Concert', apiCategory: 'Music', symbol: '♫', description: 'Live music and memorable nights', artwork: '/category-art/concert.jpg' },
  { label: 'Conferences', category: 'Conference', apiCategory: 'Conference', symbol: '✳', description: 'Talks, workshops and big ideas', artwork: '/category-art/conference.jpg' },
  { label: 'Sports', category: 'Sports', apiCategory: 'Sports', symbol: '◉', description: 'Match days and fan moments', artwork: '/category-art/sports.jpg' },
  { label: 'Theatre', category: 'Theatre', apiCategory: 'Theatre', symbol: '✦', description: 'Stories brought to the stage', artwork: '/category-art/theatre.jpg' },
  { label: 'Movies', category: 'Film', apiCategory: 'Film', symbol: '▸', description: 'Fictional movie nights and premieres', artwork: '/category-art/movies.jpg' },
]

const BOOKING_STEPS = [
  ['01', 'Find your event', 'Browse the event catalogue and find a date that works for you.'],
  ['02', 'Choose your tickets', 'Select how many seats you need and review the total.'],
  ['03', 'Get confirmed', 'Your booking and event details stay together in My bookings.'],
]

export default function HomePage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState(emptyFilters)
  const [activeFilters, setActiveFilters] = useState({})
  const [events, setEvents] = useState([])
  const [activeCategory, setActiveCategory] = useState('')
  const [total, setTotal] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [isLoadingMore, setIsLoadingMore] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [selectedEvent, setSelectedEvent] = useState(null)
  const [refreshCount, setRefreshCount] = useState(0)
  const featuredEvent = events[0]

  useEffect(() => {
    let active = true
    setIsLoading(true)
    setError('')
    getEvents(activeFilters)
      .then((page) => {
        if (!active) return
        if (!Array.isArray(page?.items)) throw new Error('The event service returned an invalid response.')
        setEvents(page.items)
        setTotal(page.total)
      })
      .catch((requestError) => {
        if (active) setError(requestError.message)
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => { active = false }
  }, [activeFilters, refreshCount])

  useEffect(() => {
    const refresh = () => setRefreshCount((count) => count + 1)
    window.addEventListener('inventory:changed', refresh)
    return () => window.removeEventListener('inventory:changed', refresh)
  }, [])

  useEffect(() => {
    const revealElements = document.querySelectorAll('.reveal')
    if (!('IntersectionObserver' in window)) {
      revealElements.forEach((element) => element.classList.add('is-visible'))
      return undefined
    }
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return
        entry.target.classList.add('is-visible')
        observer.unobserve(entry.target)
      })
    }, { threshold: 0.12 })
    revealElements.forEach((element) => observer.observe(element))
    return () => observer.disconnect()
  }, [])

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }))
  }

  function search(event) {
    event.preventDefault()
    setSuccess('')
    setActiveCategory(form.category)
    setActiveFilters({ ...form })
  }

  function clearFilters() {
    setForm(emptyFilters)
    setActiveFilters({})
    setActiveCategory('')
  }

  function chooseCategory(category) {
    const selected = CATEGORY_CARDS.find((item) => item.category === category)
    navigate(`/events?category=${encodeURIComponent(selected?.category || category)}`)
  }

  async function loadMore() {
    setIsLoadingMore(true)
    setError('')
    try {
      const page = await getEvents(activeFilters, { offset: events.length })
      setEvents((current) => [...current, ...page.items])
      setTotal(page.total)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsLoadingMore(false)
    }
  }

  function startBooking(event) {
    if (!user) {
      navigate('/login')
      return
    }
    setSelectedEvent(event)
  }

  function bookingSucceeded() {
    setSelectedEvent(null)
    setSuccess('Tickets booked successfully. You can review them in My bookings.')
    window.dispatchEvent(new Event('inventory:changed'))
  }

  return (
    <>
      <section className="relative overflow-hidden border-b border-gold-100/80 bg-white/30">
        <div aria-hidden="true" className="absolute -right-24 -top-32 h-[30rem] w-[30rem] rounded-full bg-gold-200/35 blur-3xl" />
        <div className="mx-auto grid min-h-[34rem] max-w-7xl items-center gap-10 px-5 py-10 sm:px-8 sm:py-14 lg:min-h-[39rem] lg:grid-cols-[1.15fr_0.85fr] lg:px-10">
          <div className="relative z-10">
            <h1 className="mt-2 max-w-4xl text-5xl font-bold leading-[1.02] tracking-[-0.045em] text-stone-950 sm:text-6xl lg:text-[5.7rem]">Discover Experiences Worth Remembering.</h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-stone-600">Find your next unforgettable experience. Explore concerts, conferences, sports and live entertainment.</p>
            <form className="mt-8 flex max-w-3xl flex-col gap-2 rounded-2xl border border-stone-300 bg-white p-2 shadow-[0_16px_45px_-26px_rgba(60,50,20,.3)] sm:flex-row" onSubmit={search}>
              <label className="sr-only" htmlFor="hero-event-search">Search events by name</label>
              <span aria-hidden="true" className="grid min-h-12 w-12 place-items-center text-2xl text-stone-500">⌕</span>
              <input className="min-h-12 flex-1 rounded-xl border-0 bg-transparent px-2 text-base text-stone-900 outline-none placeholder:text-stone-400 focus:ring-0" id="hero-event-search" name="name" onChange={updateField} placeholder="Search events, artists, venues..." value={form.name} />
              <button className="gold-shine min-h-12 rounded-xl bg-gradient-to-b from-gold-400 to-gold-600 px-7 font-semibold text-stone-950 shadow-md shadow-gold-600/20 transition hover:-translate-y-0.5 hover:from-gold-300 hover:to-gold-500" type="submit">Search</button>
            </form>
            <div className="mt-5 flex flex-wrap items-center gap-2 text-sm text-stone-500">
              <Link className="mr-1 rounded-xl border border-stone-300 bg-white px-5 py-3 font-semibold text-stone-800 hover:bg-stone-50" to="/#events">Explore Events &nbsp; →</Link>
              <span className="mr-1">or browse by type:</span>
              {CATEGORY_CARDS.map((category) => (
                <Link className="rounded-full border border-stone-200 bg-white/80 px-3.5 py-1.5 font-medium text-stone-700 transition hover:border-gold-400 hover:bg-gold-50" key={category.category} to={`/events?category=${encodeURIComponent(category.category)}`}>{category.label}</Link>
              ))}
            </div>
          </div>

          <article className="group relative mx-auto hidden h-[34rem] w-full max-w-xl overflow-hidden rounded-[2.5rem] border border-white bg-gradient-to-b from-gold-400 via-gold-600 to-stone-950 shadow-[0_26px_70px_-34px_rgba(148,106,9,.5)] ring-1 ring-gold-200/80 lg:block lg:h-[39rem]">
            {featuredEvent?.poster_url ? (
              <img alt={`${featuredEvent.name} poster`} className="absolute inset-0 h-full w-full object-cover opacity-65 transition duration-500 group-hover:scale-[1.015]" src={resolveApiAssetUrl(featuredEvent.poster_url)} />
            ) : (
              <div className="absolute inset-0 grid place-items-center bg-gradient-to-b from-gold-400 via-gold-600 to-stone-950">
                <div className="text-center"><p className="text-xs font-bold uppercase tracking-[0.2em] text-gold-100">Event Ticketing</p><p className="mt-3 font-display text-3xl font-semibold text-stone-900">Your next<br />live moment</p></div>
              </div>
            )}
            {featuredEvent && <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-night/90 via-night/60 to-transparent px-7 pb-7 pt-24 text-white">
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-gold-200">Fictional sample event</p>
              <p className="mt-2 text-sm text-white/85">{formatEventDate(featuredEvent.event_datetime)} · {featuredEvent.venue}</p>
              <Link className="mt-4 inline-flex rounded-lg border border-white/40 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white backdrop-blur transition hover:bg-white/20" to={`/events/${featuredEvent.id}`}>View event details</Link>
            </div>}
          </article>
        </div>
      </section>

      <section className="mx-auto max-w-7xl scroll-mt-24 px-5 pt-16 sm:px-8 lg:px-10" id="categories">
        <div className="reveal">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-gold-700">Browse by category</p>
          <h2 className="mt-2 text-3xl font-semibold text-stone-950">Pick the kind of experience you are after.</h2>
        </div>
        <p className="mt-2 text-stone-500">Find your crowd and start exploring.</p>
        <div className="mt-7 grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-5">
          {CATEGORY_CARDS.map((category, index) => {
            const count = events.filter((event) => event.category.toLowerCase() === category.apiCategory.toLowerCase() || (category.category === 'Theatre' && event.category.toLowerCase() === 'film')).length
            return (
              <Link aria-label={`Explore ${category.label}`} className="group relative flex min-h-[21rem] flex-col justify-end overflow-hidden rounded-3xl bg-stone-950 p-6 text-left text-white shadow-[0_14px_34px_-25px_rgba(40,30,10,.5)] transition duration-300 hover:-translate-y-1 hover:shadow-[0_22px_40px_-24px_rgba(40,30,10,.6)]" key={category.category} to={`/events?category=${encodeURIComponent(category.category)}`}>
                <img alt="" aria-hidden="true" className="absolute inset-0 h-full w-full object-cover opacity-75 transition duration-500 group-hover:scale-105 group-hover:opacity-90" loading="lazy" src={category.artwork} />
                <span aria-hidden="true" className="absolute inset-0 bg-gradient-to-t from-stone-950 via-stone-950/40 to-transparent" />
                <span className="relative z-10">
                <span aria-hidden="true" className="mb-5 grid h-14 w-14 place-items-center rounded-2xl bg-white text-2xl text-gold-700">{category.symbol}</span>
                <span className="block font-display text-2xl font-semibold">{category.label}</span>
                <span className="mt-1 block max-w-xs text-sm text-white/85">{category.description}</span>
                <span className="mt-3 block text-sm font-medium text-white/80">{count} events</span>
                </span>
              </Link>
            )
          })}
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-5 pt-16 sm:px-8 lg:px-10">
        <div className="rounded-[1.75rem] border border-gold-200/80 bg-gradient-to-br from-white via-gold-50/80 to-gold-100/70 p-6 shadow-[0_20px_50px_-35px_rgba(148,106,9,.45)] sm:p-10">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-gold-700">Simple from the first click</p>
          <h2 className="mt-2 font-display text-3xl font-semibold text-stone-950">Booked in three steps</h2>
          <ol className="mt-7 grid gap-6 md:grid-cols-3">
            {BOOKING_STEPS.map(([number, title, description]) => (
              <li className="flex gap-4" key={number}>
                <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-gradient-to-b from-gold-300 to-gold-500 font-bold text-stone-900 shadow-md shadow-gold-600/20">{number}</span>
                <div><h3 className="font-semibold text-stone-900">{title}</h3><p className="mt-1 text-sm leading-6 text-stone-600">{description}</p></div>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="mx-auto max-w-7xl scroll-mt-24 px-5 pb-16 pt-16 sm:px-8 lg:px-10" id="events">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-gold-700">Starting soon, with seats still open</p>
            <h2 className="mt-2 font-display text-3xl font-semibold text-stone-950">Featured events</h2>
          </div>
            <p className="text-sm font-medium text-stone-500">{total} events found</p>
        </div>

        <div className="mt-6 flex gap-2 overflow-x-auto pb-1">
          {['All events', 'Concerts', 'Conferences', 'Sports', 'Theatre'].map((label) => <button className={`whitespace-nowrap rounded-full border px-4 py-2 text-sm font-medium transition ${label === 'All events' ? !activeCategory ? 'border-gold-600 bg-gold-500 text-stone-950' : 'border-stone-300 bg-white text-stone-600' : activeCategory === (label === 'Concerts' ? 'Music' : label.replace(/s$/, '')) ? 'border-gold-600 bg-gold-500 text-stone-950' : 'border-stone-300 bg-white text-stone-600 hover:bg-gold-50'}`} key={label} onClick={() => label === 'All events' ? clearFilters() : chooseCategory(label === 'Concerts' ? 'Music' : label.replace(/s$/, ''))} type="button">{label}</button>)}
        </div>

        <form className="mt-6 grid gap-4 rounded-2xl border border-gold-100 bg-white/85 p-5 shadow-[0_14px_42px_-28px_rgba(133,96,20,0.38)] backdrop-blur sm:grid-cols-2 lg:grid-cols-4" onSubmit={search}>
          <label className="form-label" htmlFor="filter-name">Event name<input className="form-input" id="filter-name" name="name" onChange={updateField} placeholder="Search an event" value={form.name} /></label>
          <label className="form-label" htmlFor="filter-venue">Venue<input className="form-input" id="filter-venue" name="venue" onChange={updateField} placeholder="City or venue" value={form.venue} /></label>
          <label className="form-label" htmlFor="filter-category">Category<input className="form-input" id="filter-category" name="category" onChange={updateField} placeholder="Music, film, theatre…" value={form.category} /></label>
          <label className="form-label" htmlFor="filter-from">From<input className="form-input" id="filter-from" name="dateFrom" onChange={updateField} type="date" value={form.dateFrom} /></label>
          <label className="form-label" htmlFor="filter-to">Through<input className="form-input" id="filter-to" name="dateTo" onChange={updateField} type="date" value={form.dateTo} /></label>
          <label className="form-label" htmlFor="filter-min-price">Minimum price (₹)<input className="form-input" id="filter-min-price" min="0" name="minPrice" onChange={updateField} placeholder="0" step="0.01" type="number" value={form.minPrice} /></label>
          <label className="form-label" htmlFor="filter-max-price">Maximum price (₹)<input className="form-input" id="filter-max-price" min="0" name="maxPrice" onChange={updateField} placeholder="No limit" step="0.01" type="number" value={form.maxPrice} /></label>
          <div className="flex flex-col justify-end gap-2 sm:flex-row lg:col-span-4">
            <button className="rounded-xl border border-stone-300 bg-white px-5 py-3 font-semibold text-stone-700 transition hover:border-gold-300 hover:bg-gold-50" onClick={clearFilters} type="button">Clear filters</button>
            <button className="rounded-xl bg-gradient-to-b from-gold-400 to-gold-600 px-5 py-3 font-semibold text-stone-950 shadow-sm hover:from-gold-300 hover:to-gold-500" type="submit">Search events</button>
          </div>
        </form>

        <div className="mt-5 space-y-3"><StatusMessage>{error}</StatusMessage><StatusMessage tone="success">{success}</StatusMessage></div>
        {isLoading ? (
          <p className="py-14 text-center text-stone-600" role="status">Loading upcoming events…</p>
        ) : events.length === 0 ? (
          <div className="mt-7 rounded-2xl border border-dashed border-gold-200 bg-white/75 px-6 py-12 text-center">
            <h3 className="font-display text-xl font-semibold text-stone-900">No upcoming events yet</h3>
            <p className="mt-2 text-sm text-stone-600">An administrator can add future sample events and upload their posters from the dashboard.</p>
            {user?.role === 'admin' && <Link className="mt-5 inline-flex rounded-xl bg-gold-500 px-5 py-3 font-semibold text-stone-950 hover:bg-gold-400" to="/admin">Create an event</Link>}
          </div>
        ) : (
          <div className="mt-7 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
            {events.map((event) => <EventCard canBook={Boolean(user)} event={event} key={event.id} onBook={(selected) => navigate(`/events/${selected.id}`)} />)}
          </div>
        )}
        {!isLoading && events.length > 0 && events.length < total && (
          <div className="mt-8 text-center"><button className="rounded-xl border border-stone-300 bg-white px-6 py-3 font-semibold text-stone-700 hover:border-gold-300 hover:bg-gold-50 disabled:cursor-wait disabled:text-stone-400" disabled={isLoadingMore} onClick={loadMore} type="button">{isLoadingMore ? 'Loading more…' : 'Load more events'}</button></div>
        )}
      </section>

      {selectedEvent && <BookingDialog event={selectedEvent} onClose={() => setSelectedEvent(null)} onSuccess={bookingSucceeded} />}
    </>
  )
}
