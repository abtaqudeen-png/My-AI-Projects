import { useEffect, useState } from 'react'
import type { Session } from '@supabase/supabase-js'
import { supabase } from './lib/supabase'
import Login from './pages/auth/Login'
import Register from './pages/auth/Register'
import ResetPassword from './pages/auth/ResetPassword'
import Dashboard from './pages/dashboard/Dashboard'

function App() {
  const [session, setSession] = useState<Session | null>(null)
  const [authReady, setAuthReady] = useState(false)
  const [recoveryMode, setRecoveryMode] = useState(false)
  const [page, setPage] = useState<'login' | 'register'>('login')
  useEffect(() => {
    const { data: { subscription } } = supabase.auth.onAuthStateChange((event, newSession) => {
      if (event === 'PASSWORD_RECOVERY') setRecoveryMode(true)
      setSession(newSession); setAuthReady(true)
    })
    return () => subscription.unsubscribe()
  }, [])
  if (!authReady) return <div dir="rtl" style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#071D32', color: '#DDBB82', fontFamily: 'Alexandria, sans-serif' }}>جارٍ التحقق من جلسة الدخول...</div>
  if (recoveryMode) return <ResetPassword onComplete={() => { setRecoveryMode(false); setPage('login') }} />
  if (session) return <Dashboard />
  return <>{page === 'login' && <Login onRegister={() => setPage('register')} onLoginSuccess={() => {}} />}{page === 'register' && <Register onLogin={() => setPage('login')} />}</>
}
export default App
