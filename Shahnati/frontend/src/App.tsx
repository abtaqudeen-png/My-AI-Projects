
import { useEffect, useState } from 'react'
import type { Session } from '@supabase/supabase-js'
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useNavigate,
} from 'react-router-dom'

import { supabase } from './lib/supabase'

import Login from './pages/auth/Login'
import Register from './pages/auth/Register'
import ResetPassword from './pages/auth/ResetPassword'
import Dashboard from './pages/dashboard/Dashboard'

import AdminLogin from './pages/admin/AdminLogin'
import AdminGuard from './pages/admin/AdminGuard'
import AdminDashboard from './pages/admin/AdminDashboard'

function AppContent() {
  const navigate = useNavigate()

  const [session, setSession] = useState<Session | null>(null)
  const [authReady, setAuthReady] = useState(false)
  const [recoveryMode, setRecoveryMode] = useState(false)

  useEffect(() => {
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, newSession) => {
      if (event === 'PASSWORD_RECOVERY') {
        setRecoveryMode(true)
      }

      setSession(newSession)
      setAuthReady(true)
    })

    return () => subscription.unsubscribe()
  }, [])

  if (!authReady) {
    return (
      <div
        dir="rtl"
        style={{
          minHeight: '100vh',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          background: '#071D32',
          color: '#DDBB82',
          fontFamily: 'Alexandria, sans-serif',
        }}
      >
        جارٍ التحقق من جلسة الدخول...
      </div>
    )
  }

  if (recoveryMode) {
    return (
      <ResetPassword
        onComplete={() => {
          setRecoveryMode(false)
          navigate('/login', { replace: true })
        }}
      />
    )
  }

  return (
    <Routes>
      <Route
        path="/"
        element={
          <Navigate
            to={session ? '/dashboard' : '/login'}
            replace
          />
        }
      />

      <Route
        path="/login"
        element={
          session ? (
            <Navigate to="/dashboard" replace />
          ) : (
            <Login
              onRegister={() => navigate('/register')}
              onLoginSuccess={() => navigate('/dashboard')}
            />
          )
        }
      />

      <Route
        path="/register"
        element={
          session ? (
            <Navigate to="/dashboard" replace />
          ) : (
            <Register onLogin={() => navigate('/login')} />
          )
        }
      />

      <Route
        path="/dashboard"
        element={
          session ? (
            <Dashboard />
          ) : (
            <Navigate to="/login" replace />
          )
        }
      />

      <Route
        path="/admin/login"
        element={<AdminLogin />}
      />

      <Route
        path="/admin/dashboard"
        element={
          <AdminGuard session={session} authReady={authReady}>
            <AdminDashboard />
          </AdminGuard>
        }
      />

      <Route
        path="*"
        element={<Navigate to="/" replace />}
      />
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  )
}
