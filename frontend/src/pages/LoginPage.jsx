import { useCallback, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import AuthShell from '../components/AuthShell.jsx'
import StatusMessage from '../components/StatusMessage.jsx'
import GoogleSignInButton from '../components/GoogleSignInButton.jsx'
import { useAuth } from '../hooks/AuthContext.jsx'

export default function LoginPage() {
  const { login, loginWithGoogle } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [email, setEmail] = useState(location.state?.email || '')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError('')
    setIsSubmitting(true)
    try {
      const user = await login({ email: email.trim(), password })
      const destination = location.state?.from || (user.role === 'admin' ? '/admin' : '/')
      navigate(destination, { replace: true })
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleGoogleCredential = useCallback(async (credential) => {
    setError('')
    setIsSubmitting(true)
    try {
      const user = await loginWithGoogle(credential)
      const destination = location.state?.from || (user.role === 'admin' ? '/admin' : '/')
      navigate(destination, { replace: true })
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsSubmitting(false)
    }
  }, [loginWithGoogle, location.state, navigate])

  const showGoogleError = useCallback((message) => setError(message), [])

  return (
    <AuthShell
      eyebrow="Account access"
      title="Welcome back"
      subtitle="Customers sign in to book and manage tickets. Administrators sign in here to manage events and upload posters. Access is based on your account role."
    >
      {location.state?.registered && (
        <StatusMessage tone="success">Your account has been created. Please sign in.</StatusMessage>
      )}
      {location.state?.from && !location.state?.registered && (
        <p className="mb-5 rounded-xl border border-[#e8ddc7] bg-[#f7f2e8] px-4 py-3 text-sm text-[#5d513b]" role="status">
          Sign in to continue to the page you requested.
        </p>
      )}
      <form className="space-y-5" onSubmit={submit}>
        <label className="block text-sm font-semibold text-stone-700" htmlFor="login-email">
          Email address
          <input
            autoComplete="email"
            className="mt-2 block w-full rounded-xl border border-[#ded6c8] bg-white px-4 py-3 font-normal text-stone-900 shadow-sm placeholder:text-stone-400 focus:border-[#a97818] focus:outline-none focus:ring-2 focus:ring-[#e8c976]/50"
            id="login-email"
            name="email"
            onChange={(event) => setEmail(event.target.value)}
            required
            type="email"
            value={email}
          />
        </label>
        <label className="block text-sm font-semibold text-stone-700" htmlFor="login-password">
          Password
          <input
            autoComplete="current-password"
            className="mt-2 block w-full rounded-xl border border-[#ded6c8] bg-white px-4 py-3 font-normal text-stone-900 shadow-sm placeholder:text-stone-400 focus:border-[#a97818] focus:outline-none focus:ring-2 focus:ring-[#e8c976]/50"
            id="login-password"
            name="password"
            onChange={(event) => setPassword(event.target.value)}
            required
            type="password"
            value={password}
          />
        </label>
        <StatusMessage>{error}</StatusMessage>
        <button
          className="w-full rounded-xl bg-[#9b6a13] px-5 py-3 font-semibold text-white shadow-sm transition hover:bg-[#80540d] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#9b6a13] disabled:cursor-wait disabled:opacity-60"
          disabled={isSubmitting}
          type="submit"
        >
          {isSubmitting ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
      <div className="my-6 flex items-center gap-3 text-xs font-medium uppercase tracking-wider text-stone-400">
        <span aria-hidden="true" className="h-px flex-1 bg-[#e9e1d4]" />
        or
        <span aria-hidden="true" className="h-px flex-1 bg-[#e9e1d4]" />
      </div>
      <GoogleSignInButton onCredential={handleGoogleCredential} onError={showGoogleError} />
      <p className="mt-7 text-center text-sm text-stone-600">
        New to Event Ticketing?{' '}
        <Link className="font-semibold text-[#8a5c0c] underline-offset-4 hover:underline" to="/register">
          Create an account
        </Link>
      </p>
    </AuthShell>
  )
}
