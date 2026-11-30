
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ShieldCheck, LockKeyhole, UserRound } from 'lucide-react'
import { supabase } from '../../lib/supabase'

export default function AdminLogin() {
  const navigate = useNavigate()
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setMessage('')

    const normalizedIdentifier = identifier.trim()

    if (!normalizedIdentifier || !password) {
      setMessage('يرجى إدخال اسم المستخدم أو البريد الإلكتروني وكلمة المرور.')
      return
    }

    setIsLoading(true)

    try {
      const apiUrl = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

      const response = await fetch(`${apiUrl}/api/v1/admin/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          identifier: normalizedIdentifier,
          password,
        }),
      })

      const result = await response.json()

      if (!response.ok) {
        setMessage(result.detail || 'تعذر تسجيل الدخول. تحقق من بيانات الحساب.')
        return
      }

      const { error: sessionError } = await supabase.auth.setSession({
        access_token: result.access_token,
        refresh_token: result.refresh_token,
      })

      if (sessionError) {
        setMessage('تعذر إنشاء جلسة الدخول. حاول مرة أخرى.')
        return
      }

      navigate('/admin/dashboard', { replace: true })
    } catch {
      setMessage('تعذر الاتصال بالخادم المحلي. تأكد من تشغيل Backend.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <main className="admin-login-page" dir="rtl">
      <section className="admin-login-card">
        <div className="admin-login-icon">
          <ShieldCheck size={32} />
        </div>

        <span className="admin-login-overline">SHAHNATI PLATFORM</span>
        <h1>إدارة منصة شحنتي</h1>
        <p className="admin-login-description">
          تسجيل دخول مخصص لمدير المنصة والمخولين بإدارتها.
        </p>

        <form onSubmit={handleSubmit} className="admin-login-form">
          <label>
            <span>اسم المستخدم أو البريد الإلكتروني</span>
            <div className="admin-input-wrap">
              <UserRound size={18} />
              <input
                type="text"
                value={identifier}
                onChange={(event) => setIdentifier(event.target.value)}
                placeholder="اسم المستخدم أو البريد الإلكتروني"
                autoComplete="username"
                required
              />
            </div>
          </label>

          <label>
            <span>كلمة المرور</span>
            <div className="admin-input-wrap">
              <LockKeyhole size={18} />
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="كلمة المرور"
                autoComplete="current-password"
                required
              />
            </div>
          </label>

          {message && (
            <p className="admin-login-message" role="alert">
              {message}
            </p>
          )}

          <button type="submit" disabled={isLoading}>
            {isLoading ? 'جارٍ التحقق...' : 'دخول لوحة الإدارة'}
          </button>
        </form>

        <div className="admin-login-footer">
          <ShieldCheck size={15} />
          <span>دخول محمي بصلاحيات مدير المنصة</span>
        </div>
      </section>
    </main>
  )
}
