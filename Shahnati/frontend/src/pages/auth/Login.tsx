import { supabase } from '../../lib/supabase'
import '../../App.css'
import { useState } from 'react'
import {
  Mail,
  Phone,
  LockKeyhole,
  Eye,
  EyeOff,
  ArrowLeft,
  ShieldCheck,
  Truck,
} from 'lucide-react'

type LoginMethod = 'email' | 'phone'

type LoginProps = {
  onRegister: () => void
  onLoginSuccess: () => void
}



export default function Login({ onRegister, onLoginSuccess }: LoginProps) {
  const [method, setMethod] = useState<LoginMethod>('email')
  const [showPassword, setShowPassword] = useState(false)
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [loginSuccess, setLoginSuccess] = useState(false)
  const [isLoading, setIsLoading] = useState(false)



async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
  event.preventDefault()
  setMessage('')
  setLoginSuccess(false)

  if (method !== 'email') {
    setMessage('تسجيل الدخول برقم الجوال غير متاح حالياً. استخدم البريد الإلكتروني.')
    return
  }

  const normalizedEmail = email.trim().toLowerCase()

  if (!normalizedEmail || !password) {
    setMessage('يرجى إدخال البريد الإلكتروني وكلمة المرور.')
    return
  }

  try {
    setIsLoading(true)

    const { data, error } = await supabase.auth.signInWithPassword({
      email: normalizedEmail,
      password,
    })

    if (error) {
      if (error.code === 'email_not_confirmed') {
        setMessage('يرجى تأكيد بريدك الإلكتروني أولاً قبل تسجيل الدخول.')
      } else if (
        error.code === 'invalid_credentials' ||
        error.code === 'user_not_found'
      ) {
        setMessage('البريد الإلكتروني أو كلمة المرور غير صحيحة.')
      } else if (error.code === 'too_many_requests') {
        setMessage('محاولات كثيرة. يرجى الانتظار قليلاً ثم المحاولة مجدداً.')
      } else {
        setMessage('تعذر تسجيل الدخول حالياً. يرجى المحاولة لاحقاً.')
      }

      return
    }

    if (!data.user || !data.session) {
      setMessage('لم يتم إنشاء جلسة تسجيل دخول. يرجى المحاولة مجدداً.')
      return
    }

    setLoginSuccess(true)
    onLoginSuccess()

  } catch {
    setMessage('تعذر الاتصال بخدمة تسجيل الدخول. تحقق من اتصالك بالإنترنت.')
  } finally {
    setIsLoading(false)
  }
}


  return (
    <main className="login-page" dir="rtl">
      <section className="login-brand-panel">
        <div className="login-brand">
          <div className="login-brand-icon"><Truck size={27} /></div>
          <div><strong>شحنتي</strong><span>SHAHNATI</span></div>
        </div>

        <div className="login-brand-content">
          <span className="login-overline">منصة الشحن الذكية</span>
          <h1>شحناتك، أعمالك،<br /><span>في مكان واحد.</span></h1>
          <p>أدر شحنات متجرك، قارن شركات الشحن، وتابع عمليات التوصيل بكل سهولة واحترافية.</p>

          <div className="login-feature">
            <div><ShieldCheck size={21} /></div>
            <span><strong>إدارة آمنة لشحناتك</strong><small>بياناتك وعملياتك في مكان واحد</small></span>
          </div>
        </div>

        <div className="login-brand-footer">© 2026 SHAHNATI · جميع الحقوق محفوظة</div>
      </section>

      <section className="login-form-panel">
        <div className="login-form-container">
          <div className="login-mobile-brand">
            <div className="login-brand-icon"><Truck size={24} /></div>
            <strong>شحنتي</strong>
          </div>

          <div className="login-heading">
            <span>مرحباً بعودتك</span>
            <h2>تسجيل الدخول</h2>
            <p>أدخل بيانات حسابك للوصول إلى لوحة التحكم.</p>
          </div>

          <div className="login-methods">
            <button
              type="button"
              className={method === 'email' ? 'selected' : ''}
              onClick={() => setMethod('email')}
            >
              <Mail size={17} /> البريد الإلكتروني
            </button>
            <button
              type="button"
              className={method === 'phone' ? 'selected' : ''}
              onClick={() => setMethod('phone')}
            >
              <Phone size={17} /> رقم الجوال
            </button>
          </div>

          <form className="login-form" onSubmit={handleSubmit}>
            {method === 'email' ? (
              <label className="login-field">
                <span>البريد الإلكتروني</span>
                <div className="login-input-wrap">
                  <Mail size={18} />
                  <input
                    type="email"
                    placeholder="name@example.com"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    autoComplete="email"
                    required
                  />
                </div>
              </label>
            ) : (
              <label className="login-field">
                <span>رقم الجوال</span>
                <div className="login-input-wrap phone-input">
                  <Phone size={18} />
                  <input
                    type="tel"
                    placeholder="5XXXXXXXX"
                    value={phone}
                    onChange={(event) => setPhone(event.target.value)}
                    autoComplete="tel-national"
                    inputMode="numeric"
                    required
                  />
                  <span className="phone-prefix">+966</span>
                </div>
                <small>أدخل رقم الجوال بدون الصفر الأول.</small>
              </label>
            )}

            <label className="login-field">
              <span>كلمة المرور</span>
              <div className="login-input-wrap">
                <LockKeyhole size={18} />
                <input
                  type={showPassword ? 'text' : 'password'}
                  placeholder="أدخل كلمة المرور"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  autoComplete="current-password"
                  required
                />
                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? 'إخفاء كلمة المرور' : 'إظهار كلمة المرور'}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </label>

            <div className="login-options">
              <label><input type="checkbox" /> تذكرني</label>
              <button type="button" className="forgot-password">نسيت كلمة المرور؟</button>
            </div>

            <button
  type="submit"
  className="login-submit"
  disabled={isLoading}
>
  {isLoading ? 'جارٍ تسجيل الدخول...' : 'تسجيل الدخول'}
  {!isLoading && <ArrowLeft size={18} />}
</button>
          </form>





{message && (
  <div
    style={{
      marginTop: '16px',
      padding: '13px',
      borderRadius: '10px',
      textAlign: 'center',
      fontSize: '12px',
      color: loginSuccess ? '#16834a' : '#c0392b',
      background: loginSuccess ? '#eaf8ef' : '#fff0ef',
    }}
  >
    {message}
  </div>
)}
          <div className="login-register">
            ليس لديك حساب؟ <button type="button" onClick={onRegister}>
  إنشاء حساب جديد
</button>
          </div>

          <div className="login-security">
            <ShieldCheck size={16} />
            <span>بياناتك محمية ويتم التعامل معها بأمان</span>
          </div>
        </div>
      </section>
    </main>
  )
}
