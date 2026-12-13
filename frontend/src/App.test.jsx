import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App.jsx'
import { AuthProvider } from './hooks/AuthContext.jsx'
import { resolveApiAssetUrl } from './services/api.js'

const event = {
  id: 11,
  event_code: 'EVT-JAZZ',
  name: 'Evening Jazz',
  description: 'Live music by the river.',
  venue: 'Riverside Hall',
  category: 'Music',
  event_datetime: '2027-02-15T18:30:00+05:30',
  ticket_price: '1200.00',
  total_seats: 90,
  available_seats: 24,
  poster_url: '/demo-posters/evening-jazz.svg',
  official_url: 'https://tickets.example.com/evening-jazz',
}

const sampleEvent = {
  ...event,
  id: 21,
  event_code: 'DEMO-ANIRUDH-RHYTHM',
  name: 'Anirudh: Rhythm Rewired',
  description: 'Fictional upcoming demo listing.',
  event_datetime: '2027-04-21T19:00:00+05:30',
  available_seats: 3200,
  poster_url: '/demo-posters/sample-anirudh-rhythm-rewired.jpg',
  official_url: null,
}

const user = {
  id: 2,
  name: 'Sahil',
  email: 'sahil@example.com',
  role: 'user',
}

function jsonResponse(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  }
}

function renderApp(path = '/') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
}

function signInSession(role = 'user') {
  window.sessionStorage.setItem('access_token', 'test-access-token')
  window.sessionStorage.setItem(
    'current_user',
    JSON.stringify({ ...user, role }),
  )
}

describe('event ticket booking application', () => {
  beforeEach(() => {
    window.sessionStorage.clear()
    vi.stubGlobal('fetch', vi.fn())
  })

  it('loads real upcoming events and displays an empty-state message when there are none', async () => {
    let upcomingRequests = 0
    fetch.mockImplementation((url) => Promise.resolve(jsonResponse(
      url.includes('/events/past')
        ? { items: [], total: 0, limit: 20, offset: 0 }
        : upcomingRequests++ === 0
          ? { items: [event], total: 1, limit: 20, offset: 0 }
          : { items: [], total: 0, limit: 20, offset: 0 },
    )))
    renderApp()

    expect(await screen.findByRole('heading', { name: 'Evening Jazz' })).toBeInTheDocument()
    expect(screen.getByText('Riverside Hall')).toBeInTheDocument()
    expect(screen.getByText(/only 24 left/i)).toBeInTheDocument()
    expect(screen.getAllByRole('img', { name: 'Evening Jazz poster' })[0]).toHaveAttribute(
      'src',
      resolveApiAssetUrl('/demo-posters/evening-jazz.svg'),
    )
    await userEvent.click(screen.getByRole('button', { name: 'Clear filters' }))
    expect(await screen.findByText(/no upcoming events/i)).toBeInTheDocument()
  })

  it('shows a fictional upcoming event with a photo poster and booking action', async () => {
    fetch.mockResolvedValueOnce(jsonResponse({ items: [sampleEvent], total: 1, limit: 20, offset: 0 }))
    renderApp()

    expect(await screen.findByRole('heading', { name: 'Anirudh: Rhythm Rewired' })).toBeInTheDocument()
    expect(screen.getAllByRole('img', { name: 'Anirudh: Rhythm Rewired poster' })).toHaveLength(2)
    expect(screen.getAllByRole('img', { name: 'Anirudh: Rhythm Rewired poster' })[0]).toHaveAttribute(
      'src',
      resolveApiAssetUrl('/demo-posters/sample-anirudh-rhythm-rewired.jpg'),
    )
    expect(screen.getByRole('button', { name: 'Book tickets' })).toBeEnabled()
    expect(screen.getByText(/fictional sample event/i)).toBeInTheDocument()
  })

  it('shows the event poster and official ticket link on event details', async () => {
    fetch.mockResolvedValueOnce(jsonResponse(event))
    renderApp('/events/11')

    expect(await screen.findByRole('heading', { name: 'Evening Jazz' })).toBeInTheDocument()
    expect(screen.getByRole('img', { name: 'Evening Jazz poster' })).toHaveAttribute(
      'src',
      resolveApiAssetUrl('/demo-posters/evening-jazz.svg'),
    )
    expect(screen.getByRole('link', { name: /View official ticket page/ })).toHaveAttribute(
      'href',
      event.official_url,
    )
  })

  it('opens Explore Events with the selected category already checked', async () => {
    fetch.mockResolvedValue(jsonResponse({ items: [event], total: 1, limit: 20, offset: 0 }))
    renderApp('/events?category=Concert')

    expect(await screen.findByRole('heading', { name: 'Evening Jazz' })).toBeInTheDocument()
    expect(screen.getByRole('checkbox', { name: /Concert/ })).toBeChecked()
    expect(screen.getByText(/Concert selected/)).toBeInTheDocument()
  })

  it('shows seat totals and booking controls for a signed-in event detail page', async () => {
    signInSession()
    fetch.mockImplementation((url) => Promise.resolve(jsonResponse(url.endsWith('/auth/me') ? user : event)))
    renderApp('/events/11')

    expect(await screen.findByRole('heading', { name: 'Evening Jazz' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Seat availability' })).toBeInTheDocument()
    expect(screen.getByText('90')).toBeInTheDocument()
    expect(screen.getByText('66')).toBeInTheDocument()
    expect(within(screen.getByRole('region', { name: 'Seat availability' })).getByText('24')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Book Tickets' })).toBeEnabled()
  })

  it('sends event-name and venue filters to the search endpoint', async () => {
    fetch.mockImplementation((url) => Promise.resolve(jsonResponse(
      url.includes('/events/past')
        ? { items: [], total: 0, limit: 20, offset: 0 }
        : { items: [event], total: 1, limit: 20, offset: 0 },
    )))
    renderApp()
    await screen.findByRole('heading', { name: 'Evening Jazz' })

    await userEvent.type(screen.getByLabelText('Event name'), 'jazz')
    await userEvent.type(screen.getByLabelText('Venue'), 'river')
    await userEvent.click(screen.getAllByRole('button', { name: 'Search events' }).at(-1))

    await waitFor(() => {
      expect(fetch).toHaveBeenLastCalledWith(
        expect.stringContaining('/events/search?'),
        expect.objectContaining({ method: 'GET' }),
      )
    })
    expect(fetch.mock.calls.at(-1)[0]).toContain('name=jazz')
    expect(fetch.mock.calls.at(-1)[0]).toContain('venue=river')
  })

  it('registers an account without sending a client-selected role', async () => {
    fetch
      .mockResolvedValueOnce(jsonResponse({ ...user, id: 7 }))
    renderApp('/register')

    await userEvent.type(screen.getByLabelText('Name'), 'New User')
    await userEvent.type(screen.getByLabelText('Email address'), 'new@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'StrongPassword123')
    await userEvent.type(screen.getByLabelText('Confirm password'), 'StrongPassword123')
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }))

    expect(await screen.findByText(/account has been created/i)).toBeInTheDocument()
    const [url, options] = fetch.mock.calls[0]
    expect(url).toContain('/auth/register')
    expect(JSON.parse(options.body)).toEqual({
      name: 'New User',
      email: 'new@example.com',
      password: 'StrongPassword123',
    })
  })

  it('rejects mismatched registration passwords before calling the API', async () => {
    renderApp('/register')
    await userEvent.type(screen.getByLabelText('Name'), 'New User')
    await userEvent.type(screen.getByLabelText('Email address'), 'new@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'StrongPassword123')
    await userEvent.type(screen.getByLabelText('Confirm password'), 'DifferentPassword123')
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }))

    expect(await screen.findByText(/passwords do not match/i)).toBeInTheDocument()
    expect(fetch).not.toHaveBeenCalled()
  })

  it('uses the event-focused split account screen for sign-in', () => {
    renderApp('/login')

    expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(screen.getByText(/Your next live moment is waiting/i)).toBeInTheDocument()
    expect(screen.queryByRole('navigation', { name: 'Main navigation' })).not.toBeInTheDocument()
  })

  it('logs in, stores the short-lived token for the tab, and loads events', async () => {
    fetch
      .mockResolvedValueOnce(jsonResponse({ access_token: 'signed-token', user, token_type: 'bearer' }))
      .mockResolvedValueOnce(jsonResponse({ items: [event], total: 1, limit: 20, offset: 0 }))
    renderApp('/login')

    await userEvent.type(screen.getByLabelText('Email address'), user.email)
    await userEvent.type(screen.getByLabelText('Password'), 'StrongPassword123')
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('heading', { name: 'Evening Jazz' })).toBeInTheDocument()
    expect(window.sessionStorage.getItem('access_token')).toBe('signed-token')
    expect(screen.getByRole('link', { name: /My bookings/i })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Admin dashboard' })).not.toBeInTheDocument()
  })

  it('sends an administrator to the dashboard after sign-in', async () => {
    const adminUser = { ...user, role: 'admin' }
    fetch.mockImplementation((url) => {
      if (url.endsWith('/auth/login')) return Promise.resolve(jsonResponse({ access_token: 'admin-token', user: adminUser, token_type: 'bearer' }))
      if (url.endsWith('/admin/dashboard')) return Promise.resolve(jsonResponse({ total_events: 0, upcoming_events: 0, total_bookings: 0, available_seats: 0 }))
      if (url.includes('/admin/events?')) return Promise.resolve(jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }))
      return Promise.resolve(jsonResponse({ detail: 'Unexpected request' }, 404))
    })
    renderApp('/login')

    await userEvent.type(screen.getByLabelText('Email address'), user.email)
    await userEvent.type(screen.getByLabelText('Password'), 'StrongPassword123')
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))

    await waitFor(() => expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/auth/login'),
      expect.objectContaining({ method: 'POST' }),
    ))
    expect(await screen.findByRole('heading', { name: 'Admin dashboard' })).toBeInTheDocument()
  })

  it('opens event details and books the requested number of tickets', async () => {
    signInSession()
    fetch.mockImplementation((url, options = {}) => {
      if (url.endsWith('/auth/me')) return Promise.resolve(jsonResponse(user))
      if (url.includes('/events/past')) return Promise.resolve(jsonResponse({ items: [], total: 0, limit: 20, offset: 0 }))
      if (url.endsWith('/events/11') && (options.method || 'GET') === 'GET') return Promise.resolve(jsonResponse(event))
      if (url.endsWith('/events/11/book')) return Promise.resolve(jsonResponse({ id: 4, status: 'confirmed', tickets: 2, total_price: '2400.00' }, 201))
      if (url.includes('/bookings/me')) return Promise.resolve(jsonResponse({ items: [{ id: 4, event_id: event.id, tickets: 2, total_price: '2400.00', status: 'confirmed', booked_at: '2026-12-12T10:00:00+05:30', event }], total: 1, limit: 20, offset: 0 }))
      return Promise.resolve(jsonResponse({ items: [event], total: 1, limit: 20, offset: 0 }))
    })
    renderApp()
    await screen.findByRole('heading', { name: 'Evening Jazz' })
    await userEvent.click(screen.getByRole('button', { name: 'Book tickets' }))

    const ticketField = await screen.findByRole('spinbutton', { name: 'Number of tickets' })
    fireEvent.change(ticketField, { target: { value: '2' } })
    expect(ticketField).toHaveValue(2)
    expect(screen.getByText('Total price').parentElement.parentElement).toHaveTextContent('2,400')
    await userEvent.click(screen.getByRole('button', { name: 'Book Tickets' }))

    expect(await screen.findByRole('heading', { name: 'My bookings' })).toBeInTheDocument()
    const bookingRequest = fetch.mock.calls.find(([url]) => url.endsWith('/events/11/book'))
    expect(JSON.parse(bookingRequest[1].body)).toEqual({ tickets: 2 })
    expect(bookingRequest[1].headers.Authorization).toBe('Bearer test-access-token')
    expect(await screen.findByRole('heading', { name: 'Evening Jazz' })).toBeInTheDocument()
  })

  it('redirects unauthenticated users away from their bookings', async () => {
    fetch.mockResolvedValueOnce(jsonResponse({ items: [event], total: 1, limit: 20, offset: 0 }))
    renderApp('/bookings')

    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
  })

  it('lists the current user bookings and confirms cancellation before restoring inventory', async () => {
    signInSession()
    const booking = {
      id: 12,
      user_id: 2,
      event_id: event.id,
      tickets: 2,
      total_price: '2400.00',
      status: 'confirmed',
      booked_at: '2026-12-11T10:00:00+05:30',
      event,
    }
    fetch
      .mockResolvedValueOnce(jsonResponse(user))
      .mockResolvedValueOnce(jsonResponse({ items: [booking], total: 1, limit: 20, offset: 0 }))
      .mockResolvedValueOnce(jsonResponse({ ...booking, status: 'cancelled' }))
      .mockResolvedValueOnce(jsonResponse({ items: [{ ...booking, status: 'cancelled' }], total: 1, limit: 20, offset: 0 }))
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    renderApp('/bookings')

    expect(await screen.findByRole('heading', { name: 'Evening Jazz' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Cancel booking' }))

    expect(window.confirm).toHaveBeenCalled()
    expect(await screen.findByText('cancelled', { exact: true })).toBeInTheDocument()
    expect(fetch.mock.calls[2][0]).toContain('/bookings/12/cancel')
    expect(fetch.mock.calls[2][1].method).toBe('POST')
  })

  it('clears an expired session when a protected request returns 401', async () => {
    signInSession()
    fetch
      .mockResolvedValueOnce(jsonResponse(user))
      .mockResolvedValueOnce(jsonResponse({ detail: 'Invalid or expired access token' }, 401))
    renderApp('/bookings')

    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(window.sessionStorage.getItem('access_token')).toBeNull()
    expect(window.sessionStorage.getItem('current_user')).toBeNull()
  })

  it('shows a signed-out page and clears the current tab session', async () => {
    signInSession()
    renderApp('/logout')

    expect(await screen.findByRole('heading', { name: 'You are signed out' })).toBeInTheDocument()
    expect(window.sessionStorage.getItem('access_token')).toBeNull()
    expect(window.sessionStorage.getItem('current_user')).toBeNull()
    expect(screen.getByRole('link', { name: 'Sign in again' })).toHaveAttribute('href', '/login')
  })

  it('shows the administrator sign-out confirmation and clears the admin session', async () => {
    signInSession('admin')
    renderApp('/logout')

    expect(await screen.findByRole('heading', { name: 'Administrator signed out' })).toBeInTheDocument()
    expect(screen.getByText(/administrator account has been signed out/i)).toBeInTheDocument()
    expect(window.sessionStorage.getItem('access_token')).toBeNull()
  })

  it('opens the logout page when an authenticated user chooses Sign out', async () => {
    signInSession()
    fetch.mockImplementation((url) => {
      if (url.endsWith('/auth/me')) return Promise.resolve(jsonResponse(user))
      return Promise.resolve(jsonResponse({ items: [], total: 0, limit: 20, offset: 0 }))
    })
    renderApp()

    await screen.findByRole('heading', { name: 'Discover Experiences Worth Remembering.' })
    await userEvent.click(within(screen.getByRole('navigation', { name: 'Footer navigation' })).getByRole('link', { name: 'Sign out' }))

    expect(await screen.findByRole('heading', { name: 'You are signed out' })).toBeInTheDocument()
    expect(window.sessionStorage.getItem('access_token')).toBeNull()
  })

  it('shows administrator statistics and all event records from admin endpoints', async () => {
    signInSession('admin')
    const adminUser = { ...user, role: 'admin' }
    fetch.mockImplementation((url) => {
      if (url.endsWith('/auth/me')) return Promise.resolve(jsonResponse(adminUser))
      if (url.endsWith('/admin/dashboard')) return Promise.resolve(jsonResponse({ total_events: 3, upcoming_events: 2, total_bookings: 5, available_seats: 47 }))
      if (url.includes('/admin/events?')) return Promise.resolve(jsonResponse({ items: [event], total: 1, limit: 100, offset: 0 }))
      return Promise.resolve(jsonResponse({ detail: 'Unexpected request' }, 404))
    })
    renderApp('/admin')

    expect(await screen.findByRole('heading', { name: 'Admin dashboard' })).toBeInTheDocument()
    expect(screen.getByText('Total events')).toBeInTheDocument()
    expect(await screen.findByText('47')).toBeInTheDocument()
    expect(await screen.findByRole('heading', { name: 'Evening Jazz' })).toBeInTheDocument()
  })

  it('does not show the admin dashboard to an authenticated regular user', async () => {
    signInSession()
    fetch.mockImplementation((url) => {
      if (url.endsWith('/auth/me')) return Promise.resolve(jsonResponse(user))
      if (url.includes('/events?')) return Promise.resolve(jsonResponse({ items: [], total: 0, limit: 20, offset: 0 }))
      return Promise.resolve(jsonResponse({ detail: 'Unexpected request' }, 404))
    })
    renderApp('/admin')

    expect(await screen.findByRole('heading', { name: 'Discover Experiences Worth Remembering.' })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Admin dashboard' })).not.toBeInTheDocument()
  })

  it('creates, edits, adds seats to, and safely deletes an event from the admin UI', async () => {
    signInSession('admin')
    const adminUser = { ...user, role: 'admin' }
    let managedEvents = [{ ...event }]
    fetch.mockImplementation((url, options = {}) => {
      const method = options.method || 'GET'
      if (url.endsWith('/auth/me')) return Promise.resolve(jsonResponse(adminUser))
      if (url.endsWith('/admin/dashboard')) return Promise.resolve(jsonResponse({ total_events: managedEvents.length, upcoming_events: managedEvents.length, total_bookings: 0, available_seats: managedEvents.reduce((sum, item) => sum + item.available_seats, 0) }))
      if (url.includes('/admin/events?')) return Promise.resolve(jsonResponse({ items: managedEvents, total: managedEvents.length, limit: 100, offset: 0 }))
      if (url.endsWith('/events') && method === 'POST') {
        const body = JSON.parse(options.body)
        const created = { ...event, id: 12, ...body, available_seats: body.total_seats }
        managedEvents = [...managedEvents, created]
        return Promise.resolve(jsonResponse(created, 201))
      }
      if (url.endsWith('/events/12/poster') && method === 'PUT') {
        const created = managedEvents.find((item) => item.id === 12)
        created.poster_url = '/uploads/test-poster.png'
        return Promise.resolve(jsonResponse(created))
      }
      if (url.endsWith('/events/11') && method === 'PUT') {
        managedEvents = managedEvents.map((item) => item.id === 11 ? { ...item, ...JSON.parse(options.body) } : item)
        return Promise.resolve(jsonResponse(managedEvents.find((item) => item.id === 11)))
      }
      if (url.endsWith('/events/11/add-seats')) {
        managedEvents = managedEvents.map((item) => item.id === 11 ? { ...item, total_seats: item.total_seats + 8, available_seats: item.available_seats + 8 } : item)
        return Promise.resolve(jsonResponse(managedEvents.find((item) => item.id === 11)))
      }
      if (url.endsWith('/events/11') && method === 'DELETE') {
        managedEvents = managedEvents.filter((item) => item.id !== 11)
        return Promise.resolve({ ok: true, status: 204 })
      }
      return Promise.resolve(jsonResponse({ detail: 'Unexpected request' }, 404))
    })
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    renderApp('/admin')
    await screen.findByRole('heading', { name: 'Admin dashboard' })

    await userEvent.type(screen.getByLabelText('Event code'), 'EVT-NEW')
    await userEvent.type(screen.getByLabelText('Event name'), 'New Showcase')
    await userEvent.type(screen.getByLabelText('Description'), 'An evening showcase.')
    await userEvent.type(screen.getByLabelText('Venue'), 'Grand Hall')
    await userEvent.type(screen.getByLabelText('Category'), 'Theatre')
    await userEvent.type(screen.getByLabelText(/Event date and time/), '2025-05-01T18:00')
    await userEvent.type(screen.getByLabelText('Ticket price (₹)'), '750')
    await userEvent.type(screen.getByLabelText('Total seats'), '50')
    const posterFile = new File(['poster bytes'], 'showcase.png', { type: 'image/png' })
    await userEvent.upload(screen.getByLabelText(/Poster image/), posterFile)
    expect(screen.getByAltText('Selected event poster preview')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Create event' }))
    expect(await screen.findByRole('heading', { name: 'New Showcase' })).toBeInTheDocument()
    expect(JSON.parse(fetch.mock.calls.find(([, options]) => options.method === 'POST' && options.body.includes('EVT-NEW'))[1].body).total_seats).toBe(50)
    await waitFor(() => expect(fetch.mock.calls.some(([, options]) => options.method === 'PUT' && options.body instanceof FormData)).toBe(true))
    expect(fetch.mock.calls.find(([url]) => url.endsWith('/events/12/poster'))[1].body.get('image')).toBe(posterFile)

    await userEvent.click(screen.getByRole('button', { name: 'Edit Evening Jazz' }))
    const nameInput = screen.getByLabelText('Event name')
    await userEvent.clear(nameInput)
    await userEvent.type(nameInput, 'Evening Jazz Updated')
    await userEvent.click(screen.getByRole('button', { name: 'Save event changes' }))
    expect(await screen.findByRole('heading', { name: 'Evening Jazz Updated' })).toBeInTheDocument()

    await userEvent.type(screen.getByLabelText('Additional seats for Evening Jazz Updated'), '8')
    await userEvent.click(screen.getByRole('button', { name: 'Add seats to Evening Jazz Updated' }))
    expect(await screen.findByText(/additional seats were added/i)).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Delete Evening Jazz Updated' }))
    expect(window.confirm).toHaveBeenCalled()
    await waitFor(() => expect(screen.queryByRole('heading', { name: 'Evening Jazz Updated' })).not.toBeInTheDocument())
  }, 15000)
})
