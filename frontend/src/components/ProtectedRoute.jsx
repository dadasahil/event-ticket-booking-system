import { Navigate, useLocation } from 'react-router'
import { useAuth } from '../hooks/AuthContext.jsx'

export default function ProtectedRoute({ children }) {
  const { isAuthenticated, isLoading } = useAuth()
  const location = useLocation()

  if (isLoading) return <p className="mx-auto max-w-6xl px-6 py-20 text-center text-slate-600">Checking your session…</p>
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return children
}
