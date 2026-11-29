import { useState } from 'react'
import Login from './pages/auth/Login'
import Register from './pages/auth/Register'
import Dashboard from './pages/dashboard/Dashboard'

function App() {
  const [page, setPage] = useState<'login' | 'register' | 'dashboard'>('login')

  return (
    <>
      {page === 'login' && (
        <Login
          onRegister={() => setPage('register')}
          onLoginSuccess={() => setPage('dashboard')}
        />
      )}

      {page === 'register' && (
        <Register onLogin={() => setPage('login')} />
      )}

      {page === 'dashboard' && <Dashboard />}
    </>
  )
}

export default App