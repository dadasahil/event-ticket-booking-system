import { Link, Outlet, useLocation } from 'react-router'
import { useLayoutEffect, useState } from 'react'
import BackgroundDecor from './BackgroundDecor.jsx'
import { useAuth } from '../hooks/AuthContext.jsx'

function Navigation() {
  const { user } = useAuth()
  const { pathname } = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)
  const navLink = (active) => `relative px-2 py-2 text-[15px] font-medium transition ${active ? 'text-stone-950 after:absolute after:inset-x-2 after:-bottom-1 after:h-0.5 after:bg-gold-600' : 'text-stone-500 hover:text-stone-900'}`

  return (
    <header className="sticky top-0 z-30 border-b border-stone-200/80 bg-white/95 shadow-[0_5px_24px_-18px_rgba(80,60,20,0.3)] backdrop-blur-xl">
      <nav aria-label="Main navigation" className="relative mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-3.5 sm:px-8 lg:px-10">
        <Link className="flex items-center gap-3 text-xl font-bold tracking-tight text-stone-900" to="/">
          <span aria-hidden="true" className="grid h-10 w-10 place-items-center rounded-full bg-gradient-to-br from-gold-300 to-gold-600 text-xs font-black tracking-tight text-stone-950 shadow-sm ring-2 ring-gold-200/70">ET</span>
          <span>Event Ticketing</span>
        </Link>
        <button aria-expanded={menuOpen} aria-label={menuOpen ? 'Close menu' : 'Open menu'} className="grid h-10 w-10 place-items-center rounded-lg border border-stone-300 text-xl text-stone-700 sm:hidden" onClick={() => setMenuOpen((open) => !open)} type="button">{menuOpen ? '×' : '☰'}</button>
        <div className="hidden items-center gap-5 sm:flex">
          <Link className={navLink(pathname === '/')} to="/">Home</Link>
          <Link className={navLink(pathname === '/events')} to="/events">Explore Events</Link>
          <Link className={navLink(false)} to="/events">Categories</Link>
          {user && <Link className={navLink(pathname === '/bookings')} to="/bookings">My Bookings</Link>}
          {user?.role === 'admin' && <Link className={navLink(pathname === '/admin')} to="/admin">Admin</Link>}
          {user ? (
            <Link className="ml-2 flex items-center gap-2 rounded-2xl border border-stone-200 bg-stone-50 px-4 py-3 text-sm text-stone-800 transition hover:border-gold-400 hover:bg-gold-50" to={user.role === 'admin' ? '/admin' : '/bookings'}><span className="max-w-32 truncate">{user.name}</span><span aria-hidden="true" className="text-stone-500">⌄</span></Link>
          ) : <Link className="ml-2 flex items-center gap-2 rounded-2xl border border-stone-200 bg-stone-50 px-4 py-3 text-sm text-stone-800 transition hover:border-gold-400 hover:bg-gold-50" to="/login">Sign in</Link>}
        </div>
        {menuOpen && <div className="absolute left-0 right-0 top-full z-30 grid gap-1 border-b border-stone-200 bg-white px-5 py-3 text-sm font-semibold shadow-lg sm:hidden">
          <Link className="rounded-lg px-3 py-3 text-stone-700 hover:bg-stone-50" onClick={() => setMenuOpen(false)} to="/">Home</Link>
          <Link className="rounded-lg px-3 py-3 text-stone-700 hover:bg-stone-50" onClick={() => setMenuOpen(false)} to="/events">Explore Events</Link>
          <Link className="rounded-lg px-3 py-3 text-stone-700 hover:bg-stone-50" onClick={() => setMenuOpen(false)} to="/events">Categories</Link>
          {user && <Link className="rounded-lg px-3 py-3 text-stone-700 hover:bg-stone-50" onClick={() => setMenuOpen(false)} to="/bookings">My Bookings</Link>}
          {user?.role === 'admin' && <Link className="rounded-lg px-3 py-3 text-stone-700 hover:bg-stone-50" onClick={() => setMenuOpen(false)} to="/admin">Admin dashboard</Link>}
          {user ? <Link className="rounded-lg px-3 py-3 text-stone-700 hover:bg-stone-50" onClick={() => setMenuOpen(false)} to="/logout">Sign out</Link> : <Link className="rounded-lg px-3 py-3 text-stone-700 hover:bg-stone-50" onClick={() => setMenuOpen(false)} to="/register">Create account</Link>}
        </div>}
      </nav>
    </header>
  )
}

export default function SiteLayout() {
  const { pathname } = useLocation()
  const { user } = useAuth()
  const isAuthPage = ['/login', '/register', '/logout'].includes(pathname)

  useLayoutEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])

  return (
    <div className="relative isolate flex min-h-screen flex-col bg-transparent">
      <BackgroundDecor />
      {!isAuthPage && <Navigation />}
      {isAuthPage ? <div className="relative z-10 flex-1"><Outlet /></div> : <main className="relative z-10 flex-1"><Outlet /></main>}
      {!isAuthPage && <footer className="relative z-10 border-t border-gold-100 bg-white/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl flex-col gap-5 px-5 py-8 sm:flex-row sm:items-center sm:justify-between sm:px-8 lg:px-10">
          <div><p className="font-display text-lg font-semibold text-stone-900">Event Ticketing</p><p className="mt-1 text-sm text-stone-500">Discover. Experience. Remember.</p></div>
          <nav aria-label="Footer navigation" className="flex flex-wrap gap-x-5 gap-y-2 text-sm font-medium text-stone-600"><Link className="hover:text-gold-800" to="/events">Explore events</Link><Link className="hover:text-gold-800" to="/events">Categories</Link>{user ? <Link className="hover:text-gold-800" to="/logout">Sign out</Link> : <Link className="hover:text-gold-800" to="/login">Sign in</Link>}</nav>
        </div>
      </footer>}
    </div>
  )
}
