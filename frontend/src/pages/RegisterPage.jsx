import { useCallback, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import AuthShell from '../components/AuthShell.jsx'
import StatusMessage from '../components/StatusMessage.jsx'
import GoogleSignInButton from '../components/GoogleSignInButton.jsx'
import { useAuth } from '../hooks/AuthContext.jsx'
import { registerAccount } from '../services/authService.js'

const inputClassName = 'mt-2 block w-full rounded-xl border border-[#ded6c8] bg-white px-4 py-3 font-normal text-stone-900 shadow-sm placeholder:text-stone-400 focus:border-[#a97818] focus:outline-none focus:ring-2 focus:ring-[#e8c976]/50'

export default function RegisterPage() {
  const { loginWithGoogle } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ name: '', email: '', password: '', confirmPassword: '' })
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  function update(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }))
  }

  async function submit(event) {
    event.preventDefault()
    if (form.password.length < 12) {
      setError('Use a password with at least 12 characters.')
      return
    }
    if (form.password !== form.confirmPassword) {
      setError('Passwords do not match.')
      return
    }
    setIsSubmitting(true)
    setError('')
    try {
      await registerAccount({ name: form.name.trim(), email: form.email.trim(), password: form.password })
      navigate('/login', { replace: true, state: { registered: true, email: form.email.trim() } })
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
      navigate(user.role === 'admin' ? '/admin' : '/', { replace: true })
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsSubmitting(false)
    }
  }, [loginWithGoogle, navigate])

  const showGoogleError = useCallback((message) => setError(message), [])

  return (
    <AuthShell
      eyebrow="Join the community"
      title="Create your account"
      subtitle="Book tickets in a few taps and keep every booking in one place."
    >
      <form className="space-y-4" onSubmit={submit}>
        <label className="block text-sm font-semibold text-stone-700" htmlFor="register-name">
          Name
          <input autoComplete="name" className={inputClassName} id="register-name" maxLength="100" minLength="1" name="name" onChange={update} required value={form.name} />
        </label>
        <label className="block text-sm font-semibold text-stone-700" htmlFor="register-email">
          Email address
          <input autoComplete="email" className={inputClassName} id="register-email" name="email" onChange={update} required type="email" value={form.email} />
        </label>
        <div>
          <label className="block text-sm font-semibold text-stone-700" htmlFor="register-password">
            Password
            <input aria-describedby="register-password-hint" autoComplete="new-password" className={inputClassName} id="register-password" maxLength="128" minLength="12" name="password" onChange={update} required type="password" value={form.password} />
          </label>
          <p className="mt-1 text-xs text-stone-500" id="register-password-hint">Use 12–128 characters.</p>
        </div>
        <label className="block text-sm font-semibold text-stone-700" htmlFor="register-confirm-password">
          Confirm password
          <input autoComplete="new-password" className={inputClassName} id="register-confirm-password" name="confirmPassword" onChange={update} required type="password" value={form.confirmPassword} />
        </label>
        <StatusMessage>{error}</StatusMessage>
        <button
          className="w-full rounded-xl bg-[#9b6a13] px-5 py-3 font-semibold text-white shadow-sm transition hover:bg-[#80540d] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#9b6a13] disabled:cursor-wait disabled:opacity-60"
          disabled={isSubmitting}
          type="submit"
        >
          {isSubmitting ? 'Creating account…' : 'Create account'}
        </button>
      </form>
      <div className="my-6 flex items-center gap-3 text-xs font-medium uppercase tracking-wider text-stone-400">
        <span aria-hidden="true" className="h-px flex-1 bg-[#e9e1d4]" />
        or
        <span aria-hidden="true" className="h-px flex-1 bg-[#e9e1d4]" />
      </div>
      <GoogleSignInButton mode="signup" onCredential={handleGoogleCredential} onError={showGoogleError} />
      <p className="mt-7 text-center text-sm text-stone-600">
        Already have an account?{' '}
        <Link className="font-semibold text-[#8a5c0c] underline-offset-4 hover:underline" to="/login">Sign in</Link>
      </p>
    </AuthShell>
  )
}
