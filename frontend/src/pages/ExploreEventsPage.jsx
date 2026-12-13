import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import EventCard from '../components/EventCard.jsx'
import StatusMessage from '../components/StatusMessage.jsx'
import { getEvents } from '../services/eventService.js'
import { useAuth } from '../hooks/AuthContext.jsx'

const categories = [
  { label: 'Concert', values: ['Music', 'Concert'] },
  { label: 'Conference', values: ['Conference'] },
  { label: 'Sports', values: ['Sports'] },
  { label: 'Theatre', values: ['Theatre', 'Film'] },
  { label: 'Movies', values: ['Film'] },
]
const initialFilters = { name: '', category: [], dateFrom: '', dateTo: '', minPrice: '', maxPrice: '' }

export default function ExploreEventsPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [filters, setFilters] = useState(() => {
    const selected = new URLSearchParams(location.search).get('category')
    const match = categories.find((category) => category.label.toLowerCase() === selected?.toLowerCase())
    return match ? { ...initialFilters, category: [match.label] } : initialFilters
  })
  const [events, setEvents] = useState([])
  const [total, setTotal] = useState(0)
  const [sort, setSort] = useState('upcoming')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const selected = new URLSearchParams(location.search).get('category')
    const match = categories.find((category) => category.label.toLowerCase() === selected?.toLowerCase())
    const nextCategory = match ? [match.label] : []
    setFilters((current) => current.category.join('|') === nextCategory.join('|')
      ? current
      : { ...current, category: nextCategory })
  }, [location.search])

  useEffect(() => {
    let active = true
    setLoading(true)
    const requestFilters = { ...filters, category: '' }
    getEvents(requestFilters)
      .then((page) => {
        if (!active) return
        let found = Array.isArray(page?.items) ? page.items : []
        if (filters.category.length) {
          const accepted = categories.filter((category) => filters.category.includes(category.label)).flatMap((category) => category.values.map((value) => value.toLowerCase()))
          found = found.filter((event) => accepted.includes(event.category.toLowerCase()))
        }
        found.sort((a, b) => sort === 'price-low' ? Number(a.ticket_price) - Number(b.ticket_price) : sort === 'price-high' ? Number(b.ticket_price) - Number(a.ticket_price) : new Date(a.event_datetime) - new Date(b.event_datetime))
        setEvents(found)
        setTotal(filters.category.length ? found.length : page?.total ?? found.length)
        setError('')
      })
      .catch((requestError) => active && setError(requestError.message))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [filters, sort])

  function update(name, value) { setFilters((current) => ({ ...current, [name]: value })) }
  function toggleCategory(category) {
    update('category', filters.category.includes(category) ? filters.category.filter((item) => item !== category) : [...filters.category, category])
  }

  return (
    <section className="mx-auto max-w-7xl px-5 pb-16 pt-8 sm:px-8 lg:px-10">
      <header className="mb-8">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-gold-700">Find your next experience</p>
        <h1 className="mt-2 text-4xl font-bold tracking-tight text-stone-950">Explore Events</h1>
        <p className="mt-2 text-lg text-stone-500">Search by event name or venue, then narrow it down.</p>
      </header>
      <label className="flex max-w-3xl items-center gap-3 rounded-2xl border border-stone-300 bg-white px-5 py-4 shadow-[0_14px_40px_-28px_rgba(70,55,20,.4)]" htmlFor="explore-search">
        <span aria-hidden="true" className="text-2xl text-stone-500">⌕</span>
        <input className="w-full border-0 bg-transparent text-base text-stone-900 outline-none placeholder:text-stone-400 focus:ring-0" id="explore-search" onChange={(e) => update('name', e.target.value)} placeholder="Search by event name or venue" value={filters.name} />
      </label>

      <div className="mt-8 grid items-start gap-8 lg:grid-cols-[18rem_minmax(0,1fr)]">
        <aside className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between"><h2 className="text-lg font-bold text-stone-900">Filters</h2><button className="text-sm font-semibold text-gold-800 hover:underline" onClick={() => { setFilters(initialFilters); navigate('/events', { replace: true }) }} type="button">Clear all</button></div>
          <fieldset className="mt-6"><legend className="font-semibold text-stone-900">Category</legend><div className="mt-3 space-y-3">{categories.map(({ label: category }) => <label className="flex cursor-pointer items-center gap-3 text-stone-700" key={category}><input checked={filters.category.includes(category)} className="h-4 w-4 accent-gold-600" onChange={() => toggleCategory(category)} type="checkbox" /><span className="text-gold-700">{category === 'Concert' ? '♫' : category === 'Conference' ? '♩' : category === 'Sports' ? '♜' : category === 'Movies' ? '▸' : '♧'}</span>{category}</label>)}</div></fieldset>
          <div className="mt-7"><h3 className="font-semibold text-stone-900">Date</h3><label className="mt-4 block text-sm font-medium text-stone-700" htmlFor="explore-start">Start date<input className="form-input" id="explore-start" onChange={(e) => update('dateFrom', e.target.value)} type="date" value={filters.dateFrom} /></label><label className="mt-4 block text-sm font-medium text-stone-700" htmlFor="explore-end">End date<input className="form-input" id="explore-end" onChange={(e) => update('dateTo', e.target.value)} type="date" value={filters.dateTo} /></label></div>
          <div className="mt-7"><h3 className="font-semibold text-stone-900">Ticket price (₹)</h3><div className="mt-4 grid grid-cols-2 gap-3"><label className="text-sm font-medium text-stone-700" htmlFor="price-min">Minimum<input className="form-input" id="price-min" min="0" onChange={(e) => update('minPrice', e.target.value)} placeholder="0" type="number" value={filters.minPrice} /></label><label className="text-sm font-medium text-stone-700" htmlFor="price-max">Maximum<input className="form-input" id="price-max" min="0" onChange={(e) => update('maxPrice', e.target.value)} placeholder="Any" type="number" value={filters.maxPrice} /></label></div></div>
          <Link className="mt-7 block text-sm font-semibold text-gold-800 hover:underline" to="/">← Back home</Link>
        </aside>

        <div>
          <div className="flex flex-wrap items-center justify-between gap-3"><p aria-live="polite" className="text-stone-500">{loading ? 'Finding events…' : `${total} events found`}{filters.category.length > 0 && <span className="ml-2 rounded-full bg-gold-100 px-3 py-1 text-xs font-semibold text-gold-900">{filters.category.join(', ')} selected</span>}</p><label className="sr-only" htmlFor="event-sort">Sort events</label><select className="rounded-xl border border-stone-300 bg-white px-4 py-3 text-stone-800" id="event-sort" onChange={(e) => setSort(e.target.value)} value={sort}><option value="upcoming">Upcoming first</option><option value="price-low">Price: low to high</option><option value="price-high">Price: high to low</option></select></div>
          <div className="mt-5"><StatusMessage>{error}</StatusMessage></div>
          {loading ? <p className="py-14 text-center text-stone-600" role="status">Loading events…</p> : events.length ? <div className="mt-5 grid gap-5 md:grid-cols-2 xl:grid-cols-3">{events.map((event) => <EventCard canBook={Boolean(user)} event={event} key={event.id} onBook={() => navigate(`/events/${event.id}`)} />)}</div> : <div className="mt-6 rounded-2xl border border-dashed border-gold-200 bg-white/80 p-12 text-center"><h2 className="text-xl font-semibold text-stone-900">No events match those filters</h2><p className="mt-2 text-stone-500">Try another category or clear your filters.</p></div>}
        </div>
      </div>
    </section>
  )
}
