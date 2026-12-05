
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
  Sparkles,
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
        if (
          error.code === 'email_exists' ||
          error.code === 'user_already_exists'
        ) {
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

      const { error } = await supabase.auth.resend({
        type: 'signup',
        email: pendingConfirmationEmail,
      })

      if (error) {
        setMessage(
          error.code === 'over_email_send_rate_limit'
            ? 'تم إرسال رسائل كثيرة مؤخراً. انتظر قليلاً ثم حاول مجدداً.'
            : 'تعذر إعادة إرسال رسالة التأكيد. حاول لاحقاً.'
        )
        return
      }

      setMessage('إذا كان الحساب بحاجة إلى التأكيد، فستصلك رسالة تأكيد جديدة.')
    } catch {
      setMessage('تعذر الاتصال بخدمة البريد الإلكتروني.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <main className="sh-register" dir="rtl">
      <style>{`
        .sh-register {
          --rg-green: #174536;
          --rg-dark: #102e26;
          --rg-gold: #c69a62;
          --rg-ink: #203b30;
          min-height: 100vh;
          display: grid;
          grid-template-columns: .88fr 1.12fr;
          color: var(--rg-ink);
          background: #f5f6f0;
          font-family: inherit;
          overflow: hidden;
        }

        .sh-register * { box-sizing: border-box; }

        .sh-register__visual {
          position: relative;
          min-height: 100vh;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          padding: 42px 48px;
          overflow: hidden;
          color: white;
          background:
            radial-gradient(ellipse at 15% 15%, rgba(77,139,111,.34), transparent 42%),
            radial-gradient(ellipse at 90% 85%, rgba(198,154,98,.18), transparent 38%),
            linear-gradient(145deg, #102e26, #123d32 55%, #0b2922);
        }

        .sh-register__visual::before,
        .sh-register__visual::after {
          content: "";
          position: absolute;
          border: 1px solid rgba(255,255,255,.09);
          border-radius: 50%;
          pointer-events: none;
        }

        .sh-register__visual::before {
          width: 650px;
          height: 650px;
          left: -280px;
          top: 15%;
          box-shadow:
            0 0 0 55px rgba(255,255,255,.018),
            0 0 0 110px rgba(255,255,255,.014);
        }

        .sh-register__visual::after {
          width: 390px;
          height: 390px;
          right: -190px;
          bottom: -100px;
          box-shadow: 0 0 0 45px rgba(255,255,255,.025);
        }

        .sh-register__brand {
          position: relative;
          z-index: 2;
          display: flex;
          align-items: center;
          gap: 13px;
        }

        .sh-register__brand-icon {
          width: 52px;
          height: 52px;
          display: grid;
          place-items: center;
          border: 1px solid rgba(255,255,255,.25);
          border-radius: 17px;
          color: #f2d4a6;
          background: linear-gradient(145deg, rgba(255,255,255,.19), rgba(255,255,255,.04));
          box-shadow: inset 0 1px 1px rgba(255,255,255,.18), 0 12px 30px rgba(0,0,0,.16);
          backdrop-filter: blur(14px);
        }

        .sh-register__brand-name {
          display: flex;
          flex-direction: column;
          gap: 2px;
        }

        .sh-register__brand-name strong {
          font-size: 23px;
          font-weight: 900;
        }

        .sh-register__brand-name span {
          color: #c8b28f;
          font-size: 9px;
          font-weight: 800;
          letter-spacing: 3px;
          direction: ltr;
        }

        .sh-register__visual-content {
          position: relative;
          z-index: 2;
          max-width: 470px;
          margin: 50px auto;
          width: 100%;
          animation: rg-rise .8s ease both;
        }

        .sh-register__eyebrow {
          display: inline-flex;
          align-items: center;
          gap: 9px;
          padding: 9px 15px;
          border: 1px solid rgba(220,195,155,.24);
          border-radius: 30px;
          color: #e5c99e;
          background: rgba(255,255,255,.055);
          font-size: 11px;
          font-weight: 700;
          backdrop-filter: blur(12px);
        }

        .sh-register__eyebrow-dot {
          width: 7px;
          height: 7px;
          border-radius: 50%;
          background: #d5ae75;
          box-shadow: 0 0 12px #d5ae75;
        }

        .sh-register__visual-content h1 {
          margin: 27px 0 18px;
          color: white;
          font-size: clamp(38px, 4vw, 57px);
          line-height: 1.45;
          font-weight: 900;
          letter-spacing: -2px;
        }

        .sh-register__visual-content h1 span {
          color: #d8b783;
          background: linear-gradient(90deg, #f0d9b2, #bd9259);
          -webkit-background-clip: text;
          background-clip: text;
          -webkit-text-fill-color: transparent;
        }

        .sh-register__description {
          max-width: 410px;
          color: rgba(255,255,255,.68);
          font-size: 13px;
          line-height: 2.1;
        }

        .sh-register__feature {
          display: flex;
          align-items: center;
          gap: 14px;
          width: fit-content;
          margin-top: 35px;
          padding: 15px 19px;
          border: 1px solid rgba(255,255,255,.12);
          border-radius: 18px;
          background: rgba(255,255,255,.07);
          backdrop-filter: blur(18px);
          box-shadow: 0 15px 45px rgba(0,0,0,.12);
        }

        .sh-register__feature-icon {
          width: 43px;
          height: 43px;
          display: grid;
          place-items: center;
          border-radius: 13px;
          color: #e8c796;
          background: rgba(213,174,117,.13);
        }

        .sh-register__feature-text {
          display: flex;
          flex-direction: column;
          gap: 5px;
        }

        .sh-register__feature-text strong { font-size: 12px; }
        .sh-register__feature-text small {
          color: rgba(255,255,255,.55);
          font-size: 10px;
        }

        .sh-register__footer {
          position: relative;
          z-index: 2;
          color: rgba(255,255,255,.42);
          font-size: 10px;
        }

        .sh-register__form-panel {
          min-height: 100vh;
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 35px 35px;
          background:
            radial-gradient(ellipse at 90% 10%, rgba(220,228,216,.55), transparent 35%),
            #f7f7f2;
        }

        .sh-register__container {
          width: 100%;
          max-width: 510px;
          padding: 34px 36px;
          border: 1px solid rgba(255,255,255,.85);
          border-radius: 26px;
          background: rgba(255,255,255,.74);
          box-shadow: 0 22px 65px rgba(31,57,42,.075), inset 0 1px 0 white;
          backdrop-filter: blur(20px);
          animation: rg-rise .7s .08s ease both;
        }

        .sh-register__mobile-brand { display: none; }

        .sh-register__heading { margin-bottom: 25px; }

        .sh-register__heading > span {
          display: inline-block;
          margin-bottom: 8px;
          color: #b18451;
          font-size: 11px;
          font-weight: 800;
        }

        .sh-register__heading h2 {
          margin: 0;
          color: #183b30;
          font-size: 29px;
          font-weight: 900;
          letter-spacing: -.7px;
        }

        .sh-register__heading p {
          margin: 9px 0 0;
          color: #89938c;
          font-size: 11px;
          line-height: 1.9;
        }

        .sh-register__form {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 16px 13px;
        }

        .sh-register__field {
          min-width: 0;
          display: flex;
          flex-direction: column;
          gap: 8px;
        }

        .sh-register__field--full { grid-column: 1 / -1; }

        .sh-register__field > span {
          color: #344b40;
          font-size: 10px;
          font-weight: 800;
        }

        .sh-register__input {
          min-width: 0;
          height: 49px;
          display: flex;
          align-items: center;
          gap: 10px;
          padding: 0 12px;
          border: 1px solid #e2e6df;
          border-radius: 13px;
          color: #9aa69e;
          background: rgba(255,255,255,.82);
          transition: border-color .2s ease, box-shadow .2s ease, background .2s ease;
        }

        .sh-register__input:focus-within {
          border-color: #648c77;
          background: #fff;
          box-shadow: 0 0 0 4px rgba(40,105,75,.08);
        }

        .sh-register__input input {
          width: 100%;
          min-width: 0;
          height: 100%;
          padding: 0;
          border: 0;
          outline: 0;
          color: #203c30;
          background: transparent;
          font: inherit;
          font-size: 11px;
          text-align: right;
        }

        .sh-register__input input::placeholder { color: #b0b9b2; }
        .sh-register__input input:focus { outline: 0; box-shadow: none; }

        .sh-register__input .sh-register__ltr {
          direction: ltr;
          text-align: left;
        }

        .sh-register__phone-prefix {
          flex-shrink: 0;
          padding-right: 9px;
          border-right: 1px solid #e3e8e2;
          color: #71847a;
          font-size: 10px;
          font-weight: 800;
          direction: ltr;
        }

        .sh-register__field small {
          color: #9aa59d;
          font-size: 9px;
        }

        .sh-register__toggle {
          flex-shrink: 0;
          display: grid;
          place-items: center;
          padding: 4px;
          border: 0;
          color: #87958c;
          background: transparent;
          cursor: pointer;
        }

        .sh-register__terms {
          grid-column: 1 / -1;
          display: flex;
          align-items: flex-start;
          gap: 9px;
          margin-top: 1px;
          color: #78847c;
          font-size: 10px;
          line-height: 1.8;
          cursor: pointer;
        }

        .sh-register__terms input {
          width: 15px;
          height: 15px;
          flex-shrink: 0;
          margin: 2px 0 0;
          accent-color: #1d5945;
          cursor: pointer;
        }

        .sh-register__submit {
          grid-column: 1 / -1;
          position: relative;
          min-height: 53px;
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 11px;
          margin-top: 1px;
          border: 1px solid rgba(255,255,255,.12);
          border-radius: 14px;
          color: white;
          background: linear-gradient(110deg, #174536, #24634c);
          box-shadow: 0 10px 22px rgba(23,69,54,.16);
          font: inherit;
          font-size: 11px;
          font-weight: 800;
          cursor: pointer;
          overflow: hidden;
          transition: transform .2s ease, box-shadow .2s ease, opacity .2s ease;
        }

        .sh-register__submit::before {
          content: "";
          position: absolute;
          inset: 0;
          background: linear-gradient(110deg, transparent 25%, rgba(255,255,255,.13), transparent 70%);
          transform: translateX(100%);
          transition: transform .6s ease;
        }

        .sh-register__submit:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 14px 27px rgba(23,69,54,.23);
        }

        .sh-register__submit:hover::before { transform: translateX(-100%); }
        .sh-register__submit:disabled { opacity: .65; cursor: wait; }

        .sh-register__submit span,
        .sh-register__submit svg { position: relative; z-index: 1; }

        .sh-register__message {
          grid-column: 1 / -1;
          padding: 12px 14px;
          border: 1px solid #f1d5d1;
          border-radius: 12px;
          color: #a9433e;
          background: #fff3f1;
          text-align: center;
          font-size: 10px;
          line-height: 1.9;
        }

        .sh-register__resend {
          grid-column: 1 / -1;
          justify-self: center;
          padding: 0;
          border: 0;
          color: #a77a47;
          background: transparent;
          font: inherit;
          font-size: 10px;
          font-weight: 800;
          cursor: pointer;
        }

        .sh-register__resend:disabled { opacity: .55; cursor: not-allowed; }

        .sh-register__login {
          margin-top: 22px;
          padding-top: 19px;
          border-top: 1px solid #e8eae4;
          color: #89938c;
          text-align: center;
          font-size: 10px;
        }

        .sh-register__login button {
          margin-right: 5px;
          padding: 0;
          border: 0;
          color: #1b5943;
          background: transparent;
          font: inherit;
          font-weight: 900;
          cursor: pointer;
        }

        .sh-register__security {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          margin-top: 19px;
          color: #9aa49c;
          font-size: 9px;
        }

        .sh-register__security svg { color: #71917c; }

        @keyframes rg-rise {
          from { opacity: 0; transform: translateY(18px); }
          to { opacity: 1; transform: translateY(0); }
        }

        @media (max-width: 1000px) {
          .sh-register { grid-template-columns: .8fr 1.2fr; }
          .sh-register__visual { padding: 35px 28px; }
          .sh-register__form-panel { padding: 25px 20px; }
          .sh-register__container { padding: 28px 24px; }
          .sh-register__visual-content h1 { font-size: 42px; }
        }

        @media (max-width: 720px) {
          .sh-register {
            display: block;
            min-height: 100vh;
            background: #f7f7f2;
          }

          .sh-register__visual { display: none; }

          .sh-register__form-panel {
            min-height: 100vh;
            display: block;
            padding: 22px 15px 35px;
          }

          .sh-register__container {
            max-width: 510px;
            margin: 0 auto;
            padding: 24px 20px;
            border-radius: 22px;
          }

          .sh-register__mobile-brand {
            display: flex;
            align-items: center;
            gap: 11px;
            margin-bottom: 27px;
          }

          .sh-register__mobile-brand .sh-register__brand-icon {
            width: 43px;
            height: 43px;
            border-radius: 14px;
            color: #e7c798;
            background: linear-gradient(145deg, #174536, #0e3026);
            box-shadow: 0 8px 20px rgba(23,69,54,.17);
          }

          .sh-register__mobile-brand strong {
            color: #174536;
            font-size: 20px;
            font-weight: 900;
          }

          .sh-register__heading h2 { font-size: 26px; }
        }

        @media (max-width: 420px) {
          .sh-register__form { grid-template-columns: 1fr; }
          .sh-register__field,
          .sh-register__field--full,
          .sh-register__terms,
          .sh-register__submit,
          .sh-register__message,
          .sh-register__resend {
            grid-column: 1;
          }

          .sh-register__container { padding: 22px 17px; }
        }

        @media (prefers-reduced-motion: reduce) {
          .sh-register *,
          .sh-register *::before,
          .sh-register *::after {
            animation-duration: .01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: .01ms !important;
          }
        }
      `}</style>

      {/* الجانب البصري */}
      <section className="sh-register__visual">
        <div className="sh-register__brand">
          <div className="sh-register__brand-icon">
            <Truck size={26} />
          </div>
          <div className="sh-register__brand-name">
            <strong>شحنتي</strong>
            <span>SHAHNATI</span>
          </div>
        </div>

        <div className="sh-register__visual-content">
          <div className="sh-register__eyebrow">
            <span className="sh-register__eyebrow-dot" />
            <Sparkles size={14} />
            انضم إلى شحنتي
          </div>

          <h1>
            ابدأ رحلتك،
            <br />
            <span>وطوّر تجارتك.</span>
          </h1>

          <p className="sh-register__description">
            أنشئ حسابك وابدأ بإدارة شحنات متجرك ومتابعة عمليات التوصيل
            من مكان واحد. أدوات ذكية تمنح نشاطك التجاري تجربة شحن أكثر سهولة.
          </p>

          <div className="sh-register__feature">
            <div className="sh-register__feature-icon">
              <ShieldCheck size={22} />
            </div>
            <div className="sh-register__feature-text">
              <strong>حسابك التجاري في أمان</strong>
              <small>تجربة سهلة لإدارة عمليات الشحن</small>
            </div>
          </div>
        </div>

        <div className="sh-register__footer">
          © 2026 SHAHNATI · جميع الحقوق محفوظة
        </div>
      </section>

      {/* نموذج التسجيل */}
      <section className="sh-register__form-panel">
        <div className="sh-register__container">
          <div className="sh-register__mobile-brand">
            <div className="sh-register__brand-icon">
              <Truck size={23} />
            </div>
            <strong>شحنتي</strong>
          </div>

          <div className="sh-register__heading">
            <span>خطوة واحدة تفصلك عن البداية</span>
            <h2>إنشاء حساب جديد</h2>
            <p>أدخل بياناتك الأساسية لإنشاء حسابك في شحنتي.</p>
          </div>

          <form className="sh-register__form" onSubmit={handleSubmit}>
            <label className="sh-register__field">
              <span>الاسم الكامل</span>
              <div className="sh-register__input">
                <User size={17} />
                <input
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="أدخل اسمك الكامل"
                  autoComplete="name"
                  required
                />
              </div>
            </label>

            <label className="sh-register__field">
              <span>اسم المتجر أو النشاط التجاري</span>
              <div className="sh-register__input">
                <Store size={17} />
                <input
                  value={store}
                  onChange={(event) => setStore(event.target.value)}
                  placeholder="مثال: متجر الأناقة"
                  required
                />
              </div>
            </label>

            <label className="sh-register__field sh-register__field--full">
              <span>البريد الإلكتروني</span>
              <div className="sh-register__input">
                <Mail size={17} />
                <input
                  className="sh-register__ltr"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="name@example.com"
                  autoComplete="email"
                  required
                />
              </div>
            </label>

            <label className="sh-register__field sh-register__field--full">
              <span>رقم الجوال</span>
              <div className="sh-register__input">
                <Phone size={17} />
                <input
                  className="sh-register__ltr"
                  type="tel"
                  value={phone}
                  onChange={(event) => setPhone(event.target.value)}
                  placeholder="5XXXXXXXX"
                  inputMode="numeric"
                  autoComplete="tel-national"
                  required
                />
                <span className="sh-register__phone-prefix">+966</span>
              </div>
              <small>أدخل رقم الجوال بدون الصفر الأول.</small>
            </label>

            <label className="sh-register__field">
              <span>كلمة المرور</span>
              <div className="sh-register__input">
                <LockKeyhole size={17} />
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
                  className="sh-register__toggle"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label="إظهار أو إخفاء كلمة المرور"
                >
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
            </label>

            <label className="sh-register__field">
              <span>تأكيد كلمة المرور</span>
              <div className="sh-register__input">
                <LockKeyhole size={17} />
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
                  className="sh-register__toggle"
                  onClick={() => setShowConfirm(!showConfirm)}
                  aria-label="إظهار أو إخفاء تأكيد كلمة المرور"
                >
                  {showConfirm ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
            </label>

            <label className="sh-register__terms">
              <input
                type="checkbox"
                checked={accepted}
                onChange={(event) => setAccepted(event.target.checked)}
                required
              />
              <span>أوافق على الشروط والأحكام وسياسة الخصوصية.</span>
            </label>

            {message && (
              <div className="sh-register__message" role="status">
                {message}
              </div>
            )}

            {pendingConfirmationEmail && (
              <button
                type="button"
                className="sh-register__resend"
                onClick={handleResendConfirmation}
                disabled={isLoading}
              >
                إعادة إرسال رسالة تأكيد البريد
              </button>
            )}

            <button
              type="submit"
              className="sh-register__submit"
              disabled={isLoading}
            >
              <span>
                {isLoading ? 'جارٍ إنشاء الحساب...' : 'إنشاء الحساب'}
              </span>
              {!isLoading && <ArrowLeft size={18} />}
            </button>
          </form>

          <div className="sh-register__login">
            لديك حساب بالفعل؟
            <button type="button" onClick={onLogin}>
              تسجيل الدخول
            </button>
          </div>

          <div className="sh-register__security">
            <ShieldCheck size={16} />
            <span>بياناتك محمية ويتم التعامل معها بأمان</span>
          </div>
        </div>
      </section>
    </main>
  )
}
