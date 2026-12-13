import { Link } from 'react-router'

const AUTH_IMAGE = 'https://images.unsplash.com/photo-1514525253161-7a46d19cd819?auto=format&fit=crop&w=1400&q=70'

export default function AuthShell({ eyebrow, title, subtitle, children }) {
  return (
    <main className="min-h-screen bg-[#fbfaf7] text-[#211f1b]">
      <div className="grid min-h-screen lg:grid-cols-2">
        <aside className="relative isolate flex min-h-[250px] flex-col overflow-hidden bg-[#201b14] px-6 py-7 text-white sm:px-10 sm:py-9 lg:min-h-screen lg:px-14 lg:py-12">
          <img alt="" aria-hidden="true" className="absolute inset-0 -z-10 h-full w-full object-cover opacity-80" onError={(event) => { event.currentTarget.style.display = 'none' }} src={AUTH_IMAGE} />
          <div aria-hidden="true" className="absolute inset-0 -z-10 bg-gradient-to-br from-[#17120d]/30 via-[#20160c]/35 to-[#17120d]/80" />
          <div aria-hidden="true" className="absolute -right-24 top-[18%] -z-10 h-72 w-72 rounded-full border border-amber-200/15 shadow-[0_0_0_32px_rgba(255,255,255,0.025),0_0_0_68px_rgba(255,255,255,0.02)]" />
          <div aria-hidden="true" className="absolute bottom-0 left-0 -z-10 h-36 w-full bg-[radial-gradient(ellipse_at_50%_110%,rgba(232,185,35,0.26),transparent_70%)]" />

          <Link aria-label="Event Ticketing home" className="flex w-fit items-center gap-3 rounded-xl focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-amber-300" to="/">
            <span aria-hidden="true" className="grid h-11 w-11 place-items-center rounded-xl border border-amber-200/40 bg-amber-200/10 text-sm font-extrabold tracking-wide text-amber-200">ET</span>
            <span className="text-base font-semibold tracking-tight text-white">Event Ticketing</span>
          </Link>

          <div className="relative mt-12 max-w-lg pb-2 lg:mt-auto lg:pb-10">
            <p className="text-xs font-bold uppercase tracking-[0.24em] text-amber-200">Discover · Experience · Remember</p>
            <h2 className="mt-5 max-w-md text-4xl font-semibold leading-[1.08] tracking-tight text-white sm:text-5xl">Your next live moment is waiting.</h2>
            <p className="mt-5 max-w-md text-sm leading-7 text-stone-300 sm:text-base">Find the events you love, keep your tickets together, and make room for a great night out.</p>
            <div className="mt-8 flex items-center gap-3 text-xs font-medium text-stone-300 sm:text-sm">
              <span aria-hidden="true" className="h-px w-10 bg-amber-300/70" />
              Plans worth looking forward to
            </div>
          </div>
        </aside>

        <section className="flex min-h-[calc(100vh-250px)] items-center justify-center px-5 py-12 sm:px-9 lg:min-h-screen lg:px-12">
          <div className="w-full max-w-md">
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#9a6a12]">{eyebrow}</p>
            <h1 className="mt-3 text-3xl font-semibold tracking-tight text-[#211f1b] sm:text-4xl">{title}</h1>
            <p className="mt-3 text-sm leading-6 text-stone-600 sm:text-base">{subtitle}</p>
            <div className="mt-8">{children}</div>
          </div>
        </section>
      </div>
    </main>
  )
}
