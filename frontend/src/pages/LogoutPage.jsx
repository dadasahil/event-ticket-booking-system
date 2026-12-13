import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import AuthShell from '../components/AuthShell.jsx'
import StatusMessage from '../components/StatusMessage.jsx'
import { useAuth } from '../hooks/AuthContext.jsx'

export default function LogoutPage() {
  const { logout, user } = useAuth()
  const [wasAdmin] = useState(() => user?.role === 'admin')

  useEffect(() => {
    logout()
  }, [logout])

  return (
    <AuthShell
      eyebrow="Session ended"
      title={wasAdmin ? 'Administrator signed out' : 'You are signed out'}
      subtitle={wasAdmin ? 'The administrator session has been cleared from this browser tab.' : 'Your account session has been cleared from this browser tab.'}
    >
      <StatusMessage tone="success">{wasAdmin ? 'The administrator account has been signed out successfully.' : 'You have been signed out successfully.'}</StatusMessage>
      <div className="mt-6 grid gap-3 sm:grid-cols-2">
        <Link className="inline-flex min-h-12 items-center justify-center rounded-xl bg-[#9b6a13] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#80540d] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#9b6a13]" to="/">
          Browse events
        </Link>
        <Link className="inline-flex min-h-12 items-center justify-center rounded-xl border border-[#ded6c8] bg-white px-5 py-3 text-sm font-semibold text-stone-700 transition hover:bg-[#f7f2e8] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#9b6a13]" to="/login">
          Sign in again
        </Link>
      </div>
    </AuthShell>
  )
}
