import { Navigate, Route, Routes } from 'react-router'
import ProtectedRoute from './components/ProtectedRoute.jsx'
import SiteLayout from './components/SiteLayout.jsx'
import AdminDashboardPage from './pages/AdminDashboardPage.jsx'
import { AdminDashboardPreviewPage } from './pages/AdminDashboardPage.jsx'
import EventDetailsPage from './pages/EventDetailsPage.jsx'
import ExploreEventsPage from './pages/ExploreEventsPage.jsx'
import HomePage from './pages/HomePage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import LogoutPage from './pages/LogoutPage.jsx'
import MyBookingsPage from './pages/MyBookingsPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import { useAuth } from './hooks/AuthContext.jsx'

function AdminDashboardRoute() {
  const { user, isAuthenticated, isLoading } = useAuth()
  if (isLoading) return <p className="mx-auto max-w-6xl px-6 py-20 text-center text-slate-600">Loading dashboard…</p>
  if (!isAuthenticated) return <AdminDashboardPreviewPage />
  if (user.role !== 'admin') return <Navigate replace to="/" />
  return <AdminDashboardPage />
}

export default function App() {
  return (
    <Routes>
      <Route element={<SiteLayout />}>
        <Route index element={<HomePage />} />
        <Route path="events" element={<ExploreEventsPage />} />
        <Route path="events/:eventId" element={<EventDetailsPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="logout" element={<LogoutPage />} />
        <Route path="bookings" element={<ProtectedRoute><MyBookingsPage /></ProtectedRoute>} />
        <Route path="admin" element={<AdminDashboardRoute />} />
        <Route path="admin/preview" element={<AdminDashboardPreviewPage />} />
        <Route path="*" element={<Navigate replace to="/" />} />
      </Route>
    </Routes>
  )
}
