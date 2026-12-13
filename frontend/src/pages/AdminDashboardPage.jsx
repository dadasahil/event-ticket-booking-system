import { useCallback, useEffect, useRef, useState } from 'react'
import { addEventSeats, createEvent, deleteEvent, updateEvent, uploadEventPoster } from '../services/eventService.js'
import { getAdminDashboard, getAdminEvents } from '../services/adminService.js'
import { getEvents } from '../services/eventService.js'
import { resolveApiAssetUrl } from '../services/api.js'
import { formatCurrency, formatEventDate, isEventUpcoming } from '../components/EventCard.jsx'
import StatusMessage from '../components/StatusMessage.jsx'

const blankForm = {
  event_code: '',
  name: '',
  description: '',
  official_url: '',
  venue: '',
  category: '',
  event_datetime: '',
  ticket_price: '',
  total_seats: '',
}

function toLocalDateTime(value) {
  const date = new Date(value)
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
  return local.toISOString().slice(0, 16)
}

function eventPayload(form) {
  return {
    event_code: form.event_code.trim(),
    name: form.name.trim(),
    description: form.description.trim() || null,
    official_url: form.official_url.trim() || null,
    venue: form.venue.trim(),
    category: form.category.trim(),
    event_datetime: new Date(form.event_datetime).toISOString(),
    ticket_price: form.ticket_price,
    total_seats: Number(form.total_seats),
  }
}

function AnimatedNumber({ value, isLoading }) {
  const target = Number(value) || 0
  const [count, setCount] = useState(0)

  useEffect(() => {
    if (isLoading) return undefined
    const startTime = Date.now()
    const timer = window.setInterval(() => {
      const progress = Math.min((Date.now() - startTime) / 520, 1)
      setCount(Math.round(target * (1 - (1 - progress) ** 3)))
      if (progress >= 1) window.clearInterval(timer)
    }, 20)
    return () => window.clearInterval(timer)
  }, [isLoading, target])

  return <>{isLoading || value == null ? '—' : count.toLocaleString('en-IN')}</>
}

export default function AdminDashboardPage({ previewMode = false }) {
  const [summary, setSummary] = useState({ total_events: 0, upcoming_events: 0, total_bookings: previewMode ? null : 0, available_seats: 0 })
  const [events, setEvents] = useState([])
  const [form, setForm] = useState(blankForm)
  const [posterFile, setPosterFile] = useState(null)
  const posterInputRef = useRef(null)
  const [editingPosterUrl, setEditingPosterUrl] = useState('')
  const [posterPreview, setPosterPreview] = useState('')
  const [editingEventId, setEditingEventId] = useState(null)
  const [seatInputs, setSeatInputs] = useState({})
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const refreshData = useCallback(async () => {
    if (previewMode) {
      const eventPage = await getEvents({}, { limit: 100, offset: 0 })
      const upcomingEvents = eventPage.items.filter((event) => isEventUpcoming(event.event_datetime))
      setSummary({
        total_events: eventPage.total,
        upcoming_events: upcomingEvents.length,
        total_bookings: null,
        available_seats: eventPage.items.reduce((total, event) => total + event.available_seats, 0),
      })
      setEvents(eventPage.items)
      return
    }
    const [dashboard, eventPage] = await Promise.all([getAdminDashboard(), getAdminEvents()])
    setSummary(dashboard)
    setEvents(eventPage.items)
  }, [previewMode])

  useEffect(() => {
    let active = true
    setIsLoading(true)
    refreshData()
      .catch((requestError) => active && setError(requestError.message))
      .finally(() => active && setIsLoading(false))
    return () => { active = false }
  }, [refreshData])

  useEffect(() => {
    if (!posterFile) {
      setPosterPreview(editingPosterUrl ? resolveApiAssetUrl(editingPosterUrl) : '')
      return undefined
    }
    const previewUrl = URL.createObjectURL(posterFile)
    setPosterPreview(previewUrl)
    return () => URL.revokeObjectURL(previewUrl)
  }, [posterFile, editingPosterUrl])

  function updateForm(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }))
  }

  async function submitEvent(event) {
    event.preventDefault()
    setError('')
    setSuccess('')
    setIsSaving(true)
    let savedEvent
    try {
      const payload = eventPayload(form)
      if (editingEventId) {
        savedEvent = await updateEvent(editingEventId, payload)
      } else {
        savedEvent = await createEvent(payload)
      }
    } catch (requestError) {
      setError(requestError.message)
      setIsSaving(false)
      return
    }

    let posterError = ''
    if (posterFile) {
      try {
        await uploadEventPoster(savedEvent.id, posterFile)
      } catch (requestError) {
        posterError = `The event was saved, but the poster upload failed: ${requestError.message}`
      }
    }

    try {
      setForm(blankForm)
      setEditingEventId(null)
      setPosterFile(null)
      if (posterInputRef.current) posterInputRef.current.value = ''
      setEditingPosterUrl('')
      if (posterError) setError(posterError)
      else setSuccess(editingEventId ? 'Event details were updated.' : 'The event was created.')
      await refreshData()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsSaving(false)
    }
  }

  function editEvent(event) {
    setEditingEventId(event.id)
    setForm({
      event_code: event.event_code,
      name: event.name,
      description: event.description || '',
      official_url: event.official_url || '',
      venue: event.venue,
      category: event.category,
      event_datetime: toLocalDateTime(event.event_datetime),
      ticket_price: String(event.ticket_price),
      total_seats: String(event.total_seats),
    })
    setPosterFile(null)
    if (posterInputRef.current) posterInputRef.current.value = ''
    setEditingPosterUrl(event.poster_url || '')
    setError('')
    setSuccess('')
  }

  function cancelEdit() {
    setEditingEventId(null)
    setForm(blankForm)
    setPosterFile(null)
    if (posterInputRef.current) posterInputRef.current.value = ''
    setEditingPosterUrl('')
    setError('')
  }

  async function addSeats(event) {
    const value = Number(seatInputs[event.id])
    if (!Number.isInteger(value) || value < 1) {
      setError('Enter a positive whole number of additional seats.')
      return
    }
    setError('')
    setSuccess('')
    try {
      await addEventSeats(event.id, value)
      setSuccess('Additional seats were added.')
      setSeatInputs((current) => ({ ...current, [event.id]: '' }))
      await refreshData()
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  async function removeEvent(event) {
    if (!window.confirm(`Delete “${event.name}”? Events with booking history cannot be deleted.`)) return
    setError('')
    setSuccess('')
    try {
      await deleteEvent(event.id)
      setSuccess('The event was deleted.')
      await refreshData()
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  return (
    <section className="mx-auto max-w-7xl px-5 py-12 sm:px-8 lg:px-10">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-gold-700">{previewMode ? 'Dashboard preview' : 'Manage the calendar'}</p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">Admin dashboard</h1>
          <p className="mt-2 text-slate-600">{previewMode ? 'Read-only preview of the administrator dashboard.' : 'Live event and booking totals from the service.'}</p>
        </div>
        <span className="rounded-full bg-gold-50 px-4 py-2 text-sm font-semibold text-gold-800">{previewMode ? 'Read-only preview' : 'Administrator access'}</span>
      </div>

      {previewMode && <p className="mt-5 rounded-xl border border-gold-200 bg-gold-50 px-4 py-3 text-sm text-gold-900">Preview mode: event information comes from the public catalogue. Booking totals and edit controls require administrator sign-in.</p>}

      <div className="mt-7 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          ['Total events', summary.total_events],
          ['Upcoming events', summary.upcoming_events],
          [previewMode ? 'Total bookings · admin only' : 'Total bookings', summary.total_bookings],
          ['Available seats', summary.available_seats],
        ].map(([label, value]) => (
          <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm" key={label}>
            <p className="text-sm font-semibold text-slate-500">{label}</p>
            <p className="mt-2 text-3xl font-bold tracking-tight text-slate-950"><AnimatedNumber isLoading={isLoading} value={value} /></p>
          </article>
        ))}
      </div>

      <div className="mt-8 space-y-3"><StatusMessage>{error}</StatusMessage><StatusMessage tone="success">{success}</StatusMessage></div>

      {!previewMode && <div className="mt-8 grid gap-8 xl:grid-cols-[0.85fr_1.15fr]">
        <section className="h-fit rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
          <p className="text-sm font-bold uppercase tracking-[0.15em] text-gold-700">Event details</p>
          <h2 className="mt-2 text-2xl font-bold text-slate-950">{editingEventId ? 'Update event' : 'Create event'}</h2>
          <form className="mt-6 space-y-4" onSubmit={submitEvent}>
            <label className="form-label" htmlFor="admin-event-code">Event code
              <input className="form-input" id="admin-event-code" maxLength="50" name="event_code" onChange={updateForm} required value={form.event_code} />
            </label>
            <label className="form-label" htmlFor="admin-event-name">Event name
              <input className="form-input" id="admin-event-name" maxLength="200" name="name" onChange={updateForm} required value={form.name} />
            </label>
            <label className="form-label" htmlFor="admin-event-description">Description
              <textarea className="form-input min-h-24 resize-y" id="admin-event-description" maxLength="5000" name="description" onChange={updateForm} value={form.description} />
            </label>
            <label className="form-label" htmlFor="admin-event-official-url">Official ticket page (optional)
              <input className="form-input" id="admin-event-official-url" maxLength="2048" name="official_url" onChange={updateForm} placeholder="https://tickets.example.com/event" type="url" value={form.official_url} />
            </label>
            <label className="form-label" htmlFor="admin-event-poster">Poster image (JPEG, PNG, or WebP; max 5 MB)
              <input accept="image/jpeg,image/png,image/webp" className="form-input file:mr-4 file:rounded-lg file:border-0 file:bg-gold-50 file:px-3 file:py-2 file:font-semibold file:text-gold-800" id="admin-event-poster" onChange={(changeEvent) => setPosterFile(changeEvent.target.files?.[0] || null)} ref={posterInputRef} type="file" />
            </label>
            {posterPreview && <img alt="Selected event poster preview" className="max-h-64 w-full rounded-xl object-cover" src={posterPreview} />}
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="form-label" htmlFor="admin-event-venue">Venue
                <input className="form-input" id="admin-event-venue" maxLength="255" name="venue" onChange={updateForm} required value={form.venue} />
              </label>
              <label className="form-label" htmlFor="admin-event-category">Category
                <input className="form-input" id="admin-event-category" maxLength="100" name="category" onChange={updateForm} required value={form.category} />
              </label>
            </div>
            <label className="form-label" htmlFor="admin-event-datetime">Event date and time
              <input className="form-input" id="admin-event-datetime" name="event_datetime" onChange={updateForm} required type="datetime-local" value={form.event_datetime} />
              <span className="mt-2 block text-xs font-normal leading-5 text-stone-500">Use a past date to add a completed event to the public history. Completed events cannot be booked.</span>
            </label>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="form-label" htmlFor="admin-event-price">Ticket price (₹)
                <input className="form-input" id="admin-event-price" min="0" name="ticket_price" onChange={updateForm} required step="0.01" type="number" value={form.ticket_price} />
              </label>
              <label className="form-label" htmlFor="admin-event-seats">Total seats
                <input className="form-input" id="admin-event-seats" min="1" name="total_seats" onChange={updateForm} required step="1" type="number" value={form.total_seats} />
              </label>
            </div>
            <div className="flex flex-col gap-3 sm:flex-row">
              <button className="gold-shine flex-1 rounded-xl bg-gradient-to-b from-gold-400 to-gold-600 px-5 py-3 font-semibold text-stone-950 shadow-sm hover:from-gold-300 hover:to-gold-500 disabled:cursor-wait disabled:from-gold-200 disabled:to-gold-200" disabled={isSaving} type="submit">
                {isSaving ? 'Saving…' : editingEventId ? 'Save event changes' : 'Create event'}
              </button>
              {editingEventId && <button className="rounded-xl border border-slate-300 px-5 py-3 font-semibold text-slate-700 hover:bg-slate-50" onClick={cancelEdit} type="button">Cancel edit</button>}
            </div>
          </form>
        </section>

        <section>
          <div className="flex items-end justify-between gap-3">
            <div>
              <p className="text-sm font-bold uppercase tracking-[0.15em] text-gold-700">All records</p>
              <h2 className="mt-2 text-2xl font-bold text-slate-950">Manage events</h2>
            </div>
            <span className="text-sm text-slate-500">{events.length} loaded</span>
          </div>
          {isLoading ? (
            <p className="py-12 text-center text-slate-600" role="status">Loading administrator data…</p>
          ) : events.length === 0 ? (
            <div className="mt-5 rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-slate-600">No events have been created yet.</div>
          ) : (
            <div className="mt-5 space-y-4">
              {events.map((event) => (
                <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm" key={event.id}>
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      {event.poster_url && <img alt={`${event.name} poster`} className="mb-3 h-28 w-48 rounded-lg object-cover" src={resolveApiAssetUrl(event.poster_url)} />}
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-full bg-gold-50 px-3 py-1 text-xs font-bold uppercase tracking-wide text-gold-800">{event.category}</span>
                        <span className={`rounded-full px-3 py-1 text-xs font-bold ${isEventUpcoming(event.event_datetime) ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'}`}>{isEventUpcoming(event.event_datetime) ? 'Upcoming' : 'Past'}</span>
                      </div>
                      <h3 className="mt-3 text-lg font-bold text-slate-950">{event.name}</h3>
                      <p className="mt-1 text-sm text-slate-600">{event.event_code} · {event.venue}</p>
                    </div>
                    <p className="font-bold text-slate-950">{formatCurrency(event.ticket_price)}</p>
                  </div>
                  <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm text-slate-600">
                    <span>{formatEventDate(event.event_datetime)}</span>
                    <span>{event.available_seats} of {event.total_seats} seats available</span>
                  </div>
                  <div className="mt-5 grid gap-3 border-t border-slate-100 pt-4 sm:grid-cols-[1fr_auto_auto_auto] sm:items-end">
                    <label className="form-label" htmlFor={`seats-${event.id}`}>Additional seats for {event.name}
                      <input className="form-input" id={`seats-${event.id}`} min="1" onChange={(changeEvent) => setSeatInputs((current) => ({ ...current, [event.id]: changeEvent.target.value }))} placeholder="Whole number" step="1" type="number" value={seatInputs[event.id] || ''} />
                    </label>
                    <button className="rounded-xl border border-gold-200 px-4 py-3 text-sm font-semibold text-gold-800 hover:bg-gold-50" onClick={() => addSeats(event)} type="button">Add seats to {event.name}</button>
                    <button className="rounded-xl border border-slate-300 px-4 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50" onClick={() => editEvent(event)} type="button">Edit {event.name}</button>
                    <button className="rounded-xl border border-rose-200 px-4 py-3 text-sm font-semibold text-rose-700 hover:bg-rose-50" onClick={() => removeEvent(event)} type="button">Delete {event.name}</button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>}

      {previewMode && <section className="mt-8">
        <div className="flex items-end justify-between gap-3">
          <div><p className="text-sm font-bold uppercase tracking-[0.15em] text-gold-700">Event catalogue</p><h2 className="mt-2 text-2xl font-bold text-slate-950">Manage events</h2></div>
          <span className="text-sm text-slate-500">{events.length} listed</span>
        </div>
        {isLoading ? <p className="py-12 text-center text-slate-600" role="status">Loading event preview…</p> : events.length === 0 ? <div className="mt-5 rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-slate-600">No events are listed yet.</div> : <div className="mt-5 grid gap-4 lg:grid-cols-2">{events.map((event) => <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm" key={event.id}>
          {event.poster_url && <img alt={`${event.name} poster`} className="mb-4 h-40 w-full rounded-lg object-cover" src={resolveApiAssetUrl(event.poster_url)} />}
          <div className="flex flex-wrap items-center gap-2"><span className="rounded-full bg-gold-50 px-3 py-1 text-xs font-bold uppercase tracking-wide text-gold-800">{event.category}</span><span className={`rounded-full px-3 py-1 text-xs font-bold ${isEventUpcoming(event.event_datetime) ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'}`}>{isEventUpcoming(event.event_datetime) ? 'Upcoming' : 'Past'}</span></div>
          <h3 className="mt-3 text-lg font-bold text-slate-950">{event.name}</h3><p className="mt-1 text-sm text-slate-600">{event.event_code} · {event.venue}</p>
          <div className="mt-4 flex flex-wrap justify-between gap-2 text-sm text-slate-600"><span>{formatEventDate(event.event_datetime)}</span><span>{event.available_seats} of {event.total_seats} seats available</span></div>
          <p className="mt-3 font-bold text-slate-950">{formatCurrency(event.ticket_price)}</p>
        </article>)}</div>}
      </section>}
    </section>
  )
}

export function AdminDashboardPreviewPage() {
  return <AdminDashboardPage previewMode />
}
