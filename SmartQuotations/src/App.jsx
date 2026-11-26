
import { useEffect, useState } from 'react'
import { supabase } from './lib/supabase'
import { useCompany } from './hooks/useCompany'
import AppLayout from './layouts/AppLayout'
import HomePage from './pages/HomePage'
import ProductsPage from './pages/ProductsPage'
import AuthPage from './pages/AuthPage'
import SettingsPage from './pages/SettingsPage'
import NewQuotationPage from './pages/NewQuotationPage'
import CreateCompanyPage from './pages/CreateCompanyPage'
import QuotationsPage from './pages/QuotationsPage'


function AuthenticatedApp({ session }) {
  const { company, loading, error } = useCompany()
  const [activePage, setActivePage] = useState('home')

  const userName =
    session?.user?.user_metadata?.full_name ||
    session?.user?.email ||
    'المستخدم'

  async function handleLogout() {
    const { error } = await supabase.auth.signOut()

    if (error) {
      console.error('Logout error:', error)
      alert('تعذر تسجيل الخروج. حاول مرة أخرى.')
    }
  }

  if (loading) return <p>جارٍ تحميل بيانات نشاطك...</p>

  if (error === 'لم يتم العثور على نشاط مرتبط بحسابك') {
    return (
      <CreateCompanyPage
        onCreated={() => window.location.reload()}
      />
    )
  }

  if (error) return <p>تعذر تحميل النشاط: {error}</p>

  if (!company) return <p>تعذر العثور على بيانات النشاط.</p>

  return (
    <AppLayout
      activePage={activePage}
      onNavigate={setActivePage}
      companyName={company.name}
      userName={userName}
      onLogout={handleLogout}
    >
      {activePage === 'home' && (
        <HomePage onNavigate={setActivePage} />
      )}
      
      {activePage === 'quotations' && (
        <QuotationsPage company={company} />
      )}

      {activePage === 'products' && (
        <ProductsPage company={company} />
      )}

      {activePage === 'settings' && (
        <SettingsPage company={company} />
      )}

      {activePage === 'new-quotation' && (
        <NewQuotationPage company={company} />
      )}
    </AppLayout>
  )
}

function App() {
  const [session, setSession] = useState(null)
  const [checking, setChecking] = useState(true)

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session)
      setChecking(false)
    })

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      setSession(session)
    })

    return () => subscription.unsubscribe()
  }, [])

  if (checking) return <p>جارٍ التحقق من الدخول...</p>

  return session
    ? <AuthenticatedApp session={session} />
    : <AuthPage onSuccess={setSession} />
}

export default App
