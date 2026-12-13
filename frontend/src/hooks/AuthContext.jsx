import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { getCurrentUser, signIn, signInWithGoogle } from '../services/authService.js'

const AuthContext = createContext(null)

function readStoredUser() {
  try {
    return JSON.parse(window.sessionStorage.getItem('current_user') || 'null')
  } catch {
    window.sessionStorage.removeItem('current_user')
    return null
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(readStoredUser)
  const [isLoading, setIsLoading] = useState(() => Boolean(window.sessionStorage.getItem('access_token')))

  const logout = useCallback(() => {
    window.sessionStorage.removeItem('access_token')
    window.sessionStorage.removeItem('current_user')
    setUser(null)
    setIsLoading(false)
  }, [])

  useEffect(() => {
    if (!window.sessionStorage.getItem('access_token')) return
    let active = true
    getCurrentUser()
      .then((currentUser) => {
        if (!active) return
        window.sessionStorage.setItem('current_user', JSON.stringify(currentUser))
        setUser(currentUser)
      })
      .catch(() => {
        if (active) logout()
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => {
      active = false
    }
  }, [logout])

  useEffect(() => {
    const expireSession = () => logout()
    window.addEventListener('auth:expired', expireSession)
    return () => window.removeEventListener('auth:expired', expireSession)
  }, [logout])

  const login = useCallback(async (credentials) => {
    const result = await signIn(credentials)
    window.sessionStorage.setItem('access_token', result.access_token)
    window.sessionStorage.setItem('current_user', JSON.stringify(result.user))
    setUser(result.user)
    setIsLoading(false)
    return result.user
  }, [])

  const loginWithGoogle = useCallback(async (credential) => {
    const result = await signInWithGoogle(credential)
    window.sessionStorage.setItem('access_token', result.access_token)
    window.sessionStorage.setItem('current_user', JSON.stringify(result.user))
    setUser(result.user)
    setIsLoading(false)
    return result.user
  }, [])

  const value = useMemo(
      () => ({ user, isLoading, isAuthenticated: Boolean(user), login, loginWithGoogle, logout }),
    [user, isLoading, login, loginWithGoogle, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}
