import { useState } from 'react'
import { supabase } from '../lib/supabase'
import './AuthPage.css'

export default function AuthPage({ onSuccess }) {
  const [isLogin, setIsLogin] = useState(true)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError('')

    try {
      const result = isLogin
        ? await supabase.auth.signInWithPassword({ email, password })
        : await supabase.auth.signUp({
            email,
            password,
            options: { data: { full_name: name } },
          })

      if (result.error) throw result.error

      if (result.data.session) {
        onSuccess?.(result.data.session)
      } else {
        setError('تحقق من بريدك الإلكتروني لإكمال التسجيل.')
      }
    } catch (err) {
      setError(err.message || 'حدث خطأ، حاول مرة أخرى.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page" dir="rtl">
      <form className="auth-card" onSubmit={handleSubmit}>
        <div className="auth-logo">SQ</div>

        <h1>SmartQuotations</h1>
        <p>{isLogin ? 'مرحباً بعودتك' : 'أنشئ حسابك الجديد'}</p>

        {!isLogin && (
          <label>
            الاسم الكامل
            <input
              value={name}
              onChange={e => setName(e.target.value)}
              required
              placeholder="أدخل اسمك"
            />
          </label>
        )}

        <label>
          البريد الإلكتروني
          <input
            type="email"
            value={email}
            onChange={e => setEmail(e.target.value)}
            required
            placeholder="name@example.com"
          />
        </label>

        <label>
          كلمة المرور
          <input
            type="password"
            value={password}
            onChange={e => setPassword(e.target.value)}
            required
            minLength={6}
            placeholder="6 أحرف على الأقل"
          />
        </label>

        {error && <div className="auth-error">{error}</div>}

        <button type="submit" disabled={loading}>
          {loading ? 'يرجى الانتظار...' : isLogin ? 'تسجيل الدخول' : 'إنشاء الحساب'}
        </button>

        <div className="auth-switch">
          {isLogin ? 'ليس لديك حساب؟' : 'لديك حساب بالفعل؟'}
          <button type="button" onClick={() => {
            setIsLogin(!isLogin)
            setError('')
          }}>
            {isLogin ? 'إنشاء حساب' : 'تسجيل الدخول'}
          </button>
        </div>
      </form>
    </div>
  )
}