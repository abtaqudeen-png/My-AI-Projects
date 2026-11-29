
import { useState } from 'react'
import { supabase } from '../../lib/supabase'
import {
  User,
  Store,
  Mail,
  Phone,
  LockKeyhole,
  Eye,
  EyeOff,
  ArrowLeft,
  ShieldCheck,
  Truck,

} from 'lucide-react'
import '../../App.css'

type RegisterProps = {
  onLogin: () => void
}

export default function Register({ onLogin }: RegisterProps) {
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)
  const [name, setName] = useState('')
  const [store, setStore] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [accepted, setAccepted] = useState(false)
  const [message, setMessage] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [pendingConfirmationEmail, setPendingConfirmationEmail] = useState('')



async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
  event.preventDefault()
  setMessage('')

  const normalizedName = name.trim()
  const normalizedStore = store.trim()
  const normalizedEmail = email.trim().toLowerCase()
  const phoneInput = phone.trim()
    .replace(/[٠-٩]/g, d => String('٠١٢٣٤٥٦٧٨٩'.indexOf(d)))
    .replace(/[۰-۹]/g, d => String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d)))
  const phoneDigits = /^[+0-9\s()-]+$/.test(phoneInput)
    ? phoneInput.replace(/\D/g, '')
    : ''
  const normalizedPhone = phoneDigits.startsWith('05')
    ? phoneDigits.slice(1)
    : phoneDigits.startsWith('9665')
      ? phoneDigits.slice(3)
      : phoneDigits
  setPendingConfirmationEmail('')

  if (!normalizedName || !normalizedStore) {
    setMessage('يرجى إدخال الاسم الكامل واسم المتجر.')
    return
  }

  if (!/^5[0-9]{8}$/.test(normalizedPhone)) {
    setMessage('رقم الجوال غير صحيح. أدخل رقماً سعودياً يبدأ بـ 05 ويتكون من 10 أرقام، أو 5XXXXXXXX.')
    return
  }

  if (password.length < 6) {
    setMessage('كلمة المرور يجب أن تتكون من 6 أحرف على الأقل.')
    return
  }

  if (password !== confirmPassword) {
    setMessage('كلمتا المرور غير متطابقتين.')
    return
  }

  if (!accepted) {
    setMessage('يرجى الموافقة على الشروط والأحكام.')
    return
  }

  try {
    setIsLoading(true)

    const { data, error } = await supabase.auth.signUp({
      email: normalizedEmail,
      password,
      options: {
        data: {
          full_name: normalizedName,
          store_name: normalizedStore,
          phone: `+966${normalizedPhone}`,
        },
      },
    })

    if (error) {
      if (error.code === 'email_exists' || error.code === 'user_already_exists') {
        setMessage('تعذر إنشاء الحساب بهذه البيانات. تحقق من البريد الإلكتروني أو استخدم بريداً آخر.')
      } else if (error.code === 'weak_password') {
        setMessage('كلمة المرور ضعيفة. اختر كلمة مرور أقوى.')
      } else if (error.code === 'over_email_send_rate_limit') {
        setMessage('تم إرسال رسائل كثيرة مؤخراً. يرجى الانتظار قبل المحاولة مجدداً.')
      } else {
        setMessage('تعذر إنشاء الحساب حالياً. يرجى مراجعة البيانات والمحاولة لاحقاً.')
      }
      return
    }

    if (!data.user) {
      setMessage('لم يكتمل إنشاء الحساب. يرجى المحاولة مجدداً.')
      return
    }

    if (!data.session) {
      setPendingConfirmationEmail(normalizedEmail)
      setMessage('تم استلام طلب إنشاء الحساب. إذا كان البريد جديداً، فستصلك رسالة تأكيد؛ افتحها واضغط رابط التأكيد، ثم عد إلى صفحة تسجيل الدخول.')
      return
    }
    setMessage('تم إنشاء الحساب بنجاح.')
  } catch {
    setMessage('تعذر الاتصال بخدمة التسجيل. تحقق من اتصالك بالإنترنت.')
  } finally {
    setIsLoading(false)
  }
}



async function handleResendConfirmation() {
  if (!pendingConfirmationEmail) return
  try {
    setIsLoading(true)
    const { error } = await supabase.auth.resend({ type: 'signup', email: pendingConfirmationEmail })
    if (error) { setMessage(error.code === 'over_email_send_rate_limit' ? 'تم إرسال رسائل كثيرة مؤخراً. انتظر قليلاً ثم حاول مجدداً.' : 'تعذر إعادة إرسال رسالة التأكيد. حاول لاحقاً.'); return }
    setMessage('إذا كان الحساب بحاجة إلى التأكيد، فستصلك رسالة تأكيد جديدة.')
  } catch { setMessage('تعذر الاتصال بخدمة البريد الإلكتروني.') }
  finally { setIsLoading(false) }
}

  return (
    <main className="login-page" dir="rtl">
      <section className="login-brand-panel">
        <div className="login-brand">
          <div className="login-brand-icon"><Truck size={27} /></div>
          <div><strong>شحنتي</strong><span>SHAHNATI</span></div>
        </div>

        <div className="login-brand-content">
          <span className="login-overline">انضم إلى شحنتي</span>
          <h1>ابدأ رحلتك،<br /><span>وطوّر تجارتك.</span></h1>
          <p>أنشئ حسابك وابدأ بإدارة شحنات متجرك ومتابعة عمليات التوصيل من مكان واحد.</p>

          <div className="login-feature">
            <div><ShieldCheck size={21} /></div>
            <span>
              <strong>حسابك التجاري في أمان</strong>
              <small>تجربة سهلة لإدارة عمليات الشحن</small>
            </span>
          </div>
        </div>

        <div className="login-brand-footer">© 2026 SHAHNATI · جميع الحقوق محفوظة</div>
      </section>

      <section className="login-form-panel register-panel">
        <div className="login-form-container register-container">
          <div className="login-mobile-brand">
            <div className="login-brand-icon"><Truck size={24} /></div>
            <strong>شحنتي</strong>
          </div>

          <div className="login-heading">
            <span>خطوة واحدة تفصلك عن البداية</span>
            <h2>إنشاء حساب جديد </h2>
            <p>أدخل بياناتك الأساسية لإنشاء حسابك في شحنتي.</p>
          </div>

          <form className="login-form register-form" onSubmit={handleSubmit}>
            <label className="login-field">
              <span>الاسم الكامل</span>
              <div className="login-input-wrap">
                <User size={18} />
                <input
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="أدخل اسمك الكامل"
                  autoComplete="name"
                  required
                />
              </div>
            </label>

            <label className="login-field">
              <span>اسم المتجر أو النشاط التجاري</span>
              <div className="login-input-wrap">
                <Store size={18} />
                <input
                  value={store}
                  onChange={(event) => setStore(event.target.value)}
                  placeholder="مثال: متجر الأناقة"
                  required
                />
              </div>
            </label>

            <label className="login-field">
              <span>البريد الإلكتروني</span>
              <div className="login-input-wrap">
                <Mail size={18} />
                <input
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="name@example.com"
                  autoComplete="email"
                  required
                />
              </div>
            </label>

            <label className="login-field">
              <span>رقم الجوال</span>
              <div className="login-input-wrap phone-input">
                <Phone size={18} />
                <input
                  type="tel"
                  value={phone}
                  onChange={(event) => setPhone(event.target.value)}
                  placeholder="5XXXXXXXX"
                  inputMode="numeric"
                  autoComplete="tel-national"
                  required
                />
                <span className="phone-prefix">+966</span>
              </div>
              <small>أدخل رقم الجوال بدون الصفر الأول.</small>
            </label>

            <label className="login-field">
              <span>كلمة المرور</span>
              <div className="login-input-wrap">
                <LockKeyhole size={18} />
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="6 أحرف على الأقل"
                  autoComplete="new-password"
                  required
                />
                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label="إظهار أو إخفاء كلمة المرور"
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </label>

            <label className="login-field">
              <span>تأكيد كلمة المرور</span>
              <div className="login-input-wrap">
                <LockKeyhole size={18} />
                <input
                  type={showConfirm ? 'text' : 'password'}
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  placeholder="أعد إدخال كلمة المرور"
                  autoComplete="new-password"
                  required
                />
                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowConfirm(!showConfirm)}
                  aria-label="إظهار أو إخفاء تأكيد كلمة المرور"
                >
                  {showConfirm ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </label>

            <label className="register-terms">
              <input
                type="checkbox"
                checked={accepted}
                onChange={(event) => setAccepted(event.target.checked)}
                required
              />
              <span>أوافق على الشروط والأحكام وسياسة الخصوصية.</span>
            </label>

            {message && <div className="register-message" role="status">{message}</div>}
            {pendingConfirmationEmail && <button type="button" className="forgot-password" onClick={handleResendConfirmation} disabled={isLoading}>إعادة إرسال رسالة تأكيد البريد</button>}

            <button
  type="submit"
  className="login-submit"
  disabled={isLoading}
>
  {isLoading ? 'جارٍ إنشاء الحساب...' : 'إنشاء الحساب'}
  {!isLoading && <ArrowLeft size={18} />}
</button>
          </form>

          <div className="login-register">
  لديك حساب بالفعل؟
  <button type="button" onClick={onLogin}>
    تسجيل الدخول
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
