
import { setRememberSession, supabase } from '../../lib/supabase'
import '../../App.css'
import { useState } from 'react'
import {
  Mail,
  Phone,
  LockKeyhole,
  Eye,
  EyeOff,

  ShieldCheck,
  Truck,
  Sparkles,
  ArrowUpLeft,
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
  const [rememberMe, setRememberMe] = useState(true)
  const [forgotMode, setForgotMode] = useState(false)
  const [canResendConfirmation, setCanResendConfirmation] = useState(false)

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setMessage('')
    setLoginSuccess(false)
    setCanResendConfirmation(false)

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
      setRememberSession(rememberMe)

      const { data, error } = await supabase.auth.signInWithPassword({
        email: normalizedEmail,
        password,
      })

      if (error) {
        if (error.code === 'email_not_confirmed') {
          setMessage('يرجى تأكيد بريدك الإلكتروني أولاً قبل تسجيل الدخول.')
          setCanResendConfirmation(true)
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

  async function handleForgotPassword(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setMessage('')

    const normalizedEmail = email.trim().toLowerCase()

    if (!normalizedEmail) {
      setMessage('أدخل بريدك الإلكتروني أولاً.')
      return
    }

    try {
      setIsLoading(true)

      const { error } = await supabase.auth.resetPasswordForEmail(
        normalizedEmail,
        { redirectTo: window.location.origin }
      )

      if (error) {
        setMessage(
          error.code === 'over_email_send_rate_limit'
            ? 'تم إرسال طلبات كثيرة مؤخراً. انتظر قليلاً ثم حاول مجدداً.'
            : 'تعذر إرسال رابط الاستعادة. تحقق من البريد وحاول لاحقاً.'
        )
        return
      }

      setMessage(
        'إذا كان البريد مسجلاً لدينا، فستصلك رسالة تحتوي على رابط استعادة كلمة المرور.'
      )
    } catch {
      setMessage('تعذر الاتصال بخدمة الاستعادة. تحقق من اتصالك بالإنترنت.')
    } finally {
      setIsLoading(false)
    }
  }

  async function handleResendConfirmation() {
    const normalizedEmail = email.trim().toLowerCase()

    if (!normalizedEmail) {
      setMessage('أدخل البريد الإلكتروني الذي سجلت به أولاً.')
      return
    }

    try {
      setIsLoading(true)

      const { error } = await supabase.auth.resend({
        type: 'signup',
        email: normalizedEmail,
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
      setCanResendConfirmation(false)
    } catch {
      setMessage('تعذر الاتصال بخدمة البريد الإلكتروني.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <main className="sh-login" dir="rtl">
      <style>{`
        .sh-login {
          --sh-green: #123d32;
          --sh-green-light: #1c5948;
          --sh-gold: #c69a62;
          --sh-ink: #172c25;
          --sh-muted: #829089;
          min-height: 100vh;
          display: grid;
          grid-template-columns: 1fr 1fr;
          background: #f5f5ef;
          color: var(--sh-ink);
          overflow: hidden;
          font-family: inherit;
        }

        .sh-login * { box-sizing: border-box; }

        .sh-login__visual {
          position: relative;
          min-height: 100vh;
          overflow: hidden;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          padding: 42px 54px;
          color: white;
          background:
            radial-gradient(ellipse at 15% 15%, rgba(77,139,111,.34), transparent 42%),
            radial-gradient(ellipse at 90% 85%, rgba(198,154,98,.18), transparent 38%),
            linear-gradient(145deg, #102e26 0%, #123d32 52%, #0b2922 100%);
        }

        .sh-login__visual::before,
        .sh-login__visual::after {
          content: "";
          position: absolute;
          pointer-events: none;
          border: 1px solid rgba(255,255,255,.09);
          border-radius: 50%;
        }

        .sh-login__visual::before {
          width: 650px;
          height: 650px;
          left: -260px;
          top: 18%;
          box-shadow:
            0 0 0 55px rgba(255,255,255,.018),
            0 0 0 110px rgba(255,255,255,.014);
        }

        .sh-login__visual::after {
          width: 400px;
          height: 400px;
          right: -180px;
          bottom: -120px;
          box-shadow: 0 0 0 45px rgba(255,255,255,.025);
        }

        .sh-login__brand {
          position: relative;
          z-index: 2;
          display: flex;
          align-items: center;
          gap: 13px;
          width: fit-content;
        }

        .sh-login__brand-icon {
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

        .sh-login__brand-name {
          display: flex;
          flex-direction: column;
          gap: 2px;
        }

        .sh-login__brand-name strong {
          font-size: 23px;
          font-weight: 900;
          letter-spacing: -.8px;
        }

        .sh-login__brand-name span {
          color: #c8b28f;
          font-size: 9px;
          font-weight: 800;
          letter-spacing: 3px;
          direction: ltr;
        }

        .sh-login__visual-content {
          position: relative;
          z-index: 2;
          max-width: 530px;
          margin: 50px auto;
          width: 100%;
          animation: sh-login-rise .8s ease both;
        }

        .sh-login__eyebrow {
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

        .sh-login__eyebrow-dot {
          width: 7px;
          height: 7px;
          border-radius: 50%;
          background: #d5ae75;
          box-shadow: 0 0 12px #d5ae75;
        }

        .sh-login__visual-content h1 {
          margin: 27px 0 18px;
          font-size: clamp(38px, 4.3vw, 62px);
          line-height: 1.45;
          font-weight: 900;
          letter-spacing: -2px;
          color: #fff;
        }

        .sh-login__visual-content h1 span {
          color: #d8b783;
          background: linear-gradient(90deg, #f0d9b2, #bd9259);
          -webkit-background-clip: text;
          background-clip: text;
          -webkit-text-fill-color: transparent;
        }

        .sh-login__description {
          max-width: 420px;
          color: rgba(255,255,255,.68);
          font-size: 14px;
          line-height: 2.1;
        }

        .sh-login__feature {
          display: flex;
          align-items: center;
          gap: 14px;
          width: fit-content;
          margin-top: 38px;
          padding: 15px 19px;
          border: 1px solid rgba(255,255,255,.12);
          border-radius: 18px;
          background: rgba(255,255,255,.07);
          backdrop-filter: blur(18px);
          box-shadow: 0 15px 45px rgba(0,0,0,.12);
        }

        .sh-login__feature-icon {
          width: 43px;
          height: 43px;
          display: grid;
          place-items: center;
          border-radius: 13px;
          color: #e8c796;
          background: rgba(213,174,117,.13);
        }

        .sh-login__feature-text {
          display: flex;
          flex-direction: column;
          gap: 5px;
        }

        .sh-login__feature-text strong { font-size: 12px; }
        .sh-login__feature-text small {
          color: rgba(255,255,255,.55);
          font-size: 10px;
        }

        .sh-login__visual-footer {
          position: relative;
          z-index: 2;
          color: rgba(255,255,255,.42);
          font-size: 10px;
        }

        .sh-login__form-panel {
          min-height: 100vh;
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 55px 35px;
          background:
            radial-gradient(ellipse at 90% 10%, rgba(220,228,216,.55), transparent 35%),
            #f7f7f2;
        }

        .sh-login__container {
          width: 100%;
          max-width: 430px;
          animation: sh-login-rise .7s .08s ease both;
        }

        .sh-login__mobile-brand { display: none; }

        .sh-login__heading { margin-bottom: 30px; }

        .sh-login__heading > span {
          display: inline-block;
          margin-bottom: 10px;
          color: #b18451;
          font-size: 12px;
          font-weight: 800;
        }

        .sh-login__heading h2 {
          margin: 0;
          color: #183b30;
          font-size: 32px;
          font-weight: 900;
          letter-spacing: -.8px;
        }

        .sh-login__heading p {
          margin: 11px 0 0;
          color: #89938c;
          font-size: 12px;
          line-height: 1.9;
        }

        .sh-login__methods {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 7px;
          padding: 6px;
          margin-bottom: 25px;
          border: 1px solid #e7e9e1;
          border-radius: 15px;
          background: #eeefe9;
        }

        .sh-login__methods button {
          min-height: 45px;
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 9px;
          border: 0;
          border-radius: 11px;
          color: #78847c;
          background: transparent;
          font: inherit;
          font-size: 11px;
          font-weight: 700;
          cursor: pointer;
          transition: .25s ease;
        }

        .sh-login__methods button.selected {
          color: #174536;
          background: #fff;
          box-shadow: 0 3px 12px rgba(29,57,43,.08);
        }

        .sh-login__form {
          display: flex;
          flex-direction: column;
          gap: 19px;
        }

        .sh-login__field {
          display: flex;
          flex-direction: column;
          gap: 9px;
          min-width: 0;
        }

        .sh-login__field > span {
          color: #344b40;
          font-size: 11px;
          font-weight: 800;
        }

        .sh-login__input {
          min-width: 0;
          height: 55px;
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 0 16px;
          border: 1px solid #e2e6df;
          border-radius: 14px;
          color: #9aa69e;
          background: rgba(255,255,255,.78);
          transition: border-color .2s ease, box-shadow .2s ease, background .2s ease;
        }

        .sh-login__input:focus-within {
          border-color: #648c77;
          background: #fff;
          box-shadow: 0 0 0 4px rgba(40,105,75,.08);
        }

        .sh-login__input input {
          width: 100%;
          min-width: 0;
          height: 100%;
          padding: 0;
          border: 0;
          outline: 0;
          color: #203c30;
          background: transparent;
          font: inherit;
          font-size: 12px;
          text-align: right;
        }

        .sh-login__input input::placeholder { color: #b0b9b2; }
        .sh-login__input input:focus { outline: 0; box-shadow: none; }

        .sh-login__input .sh-login__ltr {
          direction: ltr;
          text-align: left;
        }

        .sh-login__phone-prefix {
          flex-shrink: 0;
          padding-right: 12px;
          border-right: 1px solid #e3e8e2;
          color: #71847a;
          font-size: 11px;
          font-weight: 800;
          direction: ltr;
        }

        .sh-login__field small {
          color: #9aa59d;
          font-size: 10px;
        }

        .sh-login__password-toggle {
          flex-shrink: 0;
          display: grid;
          place-items: center;
          padding: 5px;
          border: 0;
          color: #87958c;
          background: transparent;
          cursor: pointer;
        }

        .sh-login__options {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          margin-top: -2px;
        }

        .sh-login__remember {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          color: #78847c;
          font-size: 11px;
          cursor: pointer;
        }

        .sh-login__remember input {
          width: 15px;
          height: 15px;
          margin: 0;
          accent-color: #1d5945;
          cursor: pointer;
        }

        .sh-login__text-button {
          padding: 0;
          border: 0;
          color: #a77a47;
          background: transparent;
          font: inherit;
          font-size: 11px;
          font-weight: 800;
          cursor: pointer;
          transition: color .2s ease;
        }

        .sh-login__text-button:hover { color: #174536; }
        .sh-login__text-button:disabled { opacity: .55; cursor: not-allowed; }

        .sh-login__submit {
          position: relative;
          min-height: 56px;
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 12px;
          margin-top: 5px;
          border: 1px solid rgba(255,255,255,.12);
          border-radius: 15px;
          color: #fff;
          background: linear-gradient(110deg, #174536, #24634c);
          box-shadow: 0 10px 22px rgba(23,69,54,.16);
          font: inherit;
          font-size: 12px;
          font-weight: 800;
          cursor: pointer;
          overflow: hidden;
          transition: transform .2s ease, box-shadow .2s ease, opacity .2s ease;
        }

        .sh-login__submit::before {
          content: "";
          position: absolute;
          inset: 0;
          background: linear-gradient(110deg, transparent 25%, rgba(255,255,255,.13), transparent 70%);
          transform: translateX(100%);
          transition: transform .6s ease;
        }

        .sh-login__submit:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 14px 27px rgba(23,69,54,.23);
        }

        .sh-login__submit:hover::before { transform: translateX(-100%); }
        .sh-login__submit:disabled { opacity: .65; cursor: wait; }

        .sh-login__submit span,
        .sh-login__submit svg { position: relative; z-index: 1; }

        .sh-login__back {
          align-self: center;
          margin-top: 3px;
        }

        .sh-login__message {
          margin-top: 17px;
          padding: 13px 15px;
          border: 1px solid;
          border-radius: 13px;
          text-align: center;
          font-size: 11px;
          line-height: 1.9;
        }

        .sh-login__message.error {
          color: #a9433e;
          border-color: #f1d5d1;
          background: #fff3f1;
        }

        .sh-login__message.success {
          color: #24724b;
          border-color: #cce8d5;
          background: #effaf2;
        }

        .sh-login__register {
          margin-top: 27px;
          padding-top: 23px;
          border-top: 1px solid #e8eae4;
          color: #89938c;
          text-align: center;
          font-size: 11px;
        }

        .sh-login__register button {
          margin-right: 5px;
          padding: 0;
          border: 0;
          color: #1b5943;
          background: transparent;
          font: inherit;
          font-weight: 900;
          cursor: pointer;
        }

        .sh-login__security {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          margin-top: 26px;
          color: #9aa49c;
          font-size: 10px;
        }

        .sh-login__security svg { color: #71917c; }

        @keyframes sh-login-rise {
          from { opacity: 0; transform: translateY(18px); }
          to { opacity: 1; transform: translateY(0); }
        }

        @media (max-width: 900px) {
          .sh-login { grid-template-columns: .85fr 1.15fr; }
          .sh-login__visual { padding: 35px 30px; }
          .sh-login__form-panel { padding: 40px 25px; }
          .sh-login__visual-content h1 { font-size: 43px; }
        }

        @media (max-width: 680px) {
          .sh-login {
            display: block;
            min-height: 100vh;
            background: #f7f7f2;
          }

          .sh-login__visual { display: none; }

          .sh-login__form-panel {
            min-height: 100vh;
            padding: 30px 22px 38px;
            align-items: flex-start;
          }

          .sh-login__container {
            max-width: 440px;
            margin: 0 auto;
            padding-top: 12px;
          }

          .sh-login__mobile-brand {
            display: flex;
            align-items: center;
            gap: 11px;
            margin-bottom: 45px;
          }

          .sh-login__mobile-brand .sh-login__brand-icon {
            width: 44px;
            height: 44px;
            border-radius: 14px;
            color: #e7c798;
            background: linear-gradient(145deg, #174536, #0e3026);
            box-shadow: 0 8px 20px rgba(23,69,54,.17);
          }

          .sh-login__mobile-brand strong {
            color: #174536;
            font-size: 21px;
            font-weight: 900;
          }

          .sh-login__heading h2 { font-size: 29px; }
          .sh-login__heading { margin-bottom: 25px; }
        }

        @media (prefers-reduced-motion: reduce) {
          .sh-login *,
          .sh-login *::before,
          .sh-login *::after {
            animation-duration: .01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: .01ms !important;
          }
        }
      `}</style>

      {/* الجانب البصري */}
      <section className="sh-login__visual">
        <div className="sh-login__brand">
          <div className="sh-login__brand-icon">
            <Truck size={26} />
          </div>
          <div className="sh-login__brand-name">
            <strong>شحنتي</strong>
            <span>SHAHNATI</span>
          </div>
        </div>

        <div className="sh-login__visual-content">
          <div className="sh-login__eyebrow">
            <span className="sh-login__eyebrow-dot" />
            <Sparkles size={14} />
            منصة الشحن الذكية
          </div>

          <h1>
            شحناتك، أعمالك،
            <br />
            <span>في مكان واحد.</span>
          </h1>

          <p className="sh-login__description">
            أدر شحنات متجرك، قارن شركات الشحن، وتابع عمليات التوصيل
            بكل سهولة واحترافية. تجربة موحدة تمنحك رؤية أوضح وتحكماً أكبر.
          </p>

          <div className="sh-login__feature">
            <div className="sh-login__feature-icon">
              <ShieldCheck size={22} />
            </div>
            <div className="sh-login__feature-text">
              <strong>إدارة آمنة لشحناتك</strong>
              <small>بياناتك وعملياتك في مكان واحد</small>
            </div>
          </div>
        </div>

        <div className="sh-login__visual-footer">
          © 2026 SHAHNATI · جميع الحقوق محفوظة
        </div>
      </section>

      {/* نموذج تسجيل الدخول */}
      <section className="sh-login__form-panel">
        <div className="sh-login__container">
          <div className="sh-login__mobile-brand">
            <div className="sh-login__brand-icon">
              <Truck size={23} />
            </div>
            <strong>شحنتي</strong>
          </div>

          <div className="sh-login__heading">
            <span>
              {forgotMode ? 'استعادة الوصول إلى حسابك' : 'سررنا بعودتك'}
            </span>
            <h2>
              {forgotMode ? 'نسيت كلمة المرور؟' : 'تسجيل الدخول'}
            </h2>
            <p>
              {forgotMode
                ? 'أدخل بريدك الإلكتروني وسنرسل لك رابطاً آمناً لتعيين كلمة مرور جديدة.'
                : 'أستخدم بريدك أو رقم الهاتف للبدء باستخدام منصتنا'}
            </p>
          </div>

          {!forgotMode && (
            <div className="sh-login__methods">
              <button
                type="button"
                className={method === 'email' ? 'selected' : ''}
                onClick={() => setMethod('email')}
              >
                <Mail size={17} />
                البريد الإلكتروني
              </button>

              <button
                type="button"
                className={method === 'phone' ? 'selected' : ''}
                onClick={() => setMethod('phone')}
              >
                <Phone size={17} />
                رقم الجوال
              </button>
            </div>
          )}

          <form
            className="sh-login__form"
            onSubmit={forgotMode ? handleForgotPassword : handleSubmit}
          >
            {forgotMode ? (
              <label className="sh-login__field">
                <span>البريد الإلكتروني</span>
                <div className="sh-login__input">
                  <Mail size={18} />
                  <input
                    className="sh-login__ltr"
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
              <>
                {method === 'email' ? (
                  <label className="sh-login__field">
                    <span>البريد الإلكتروني</span>
                    <div className="sh-login__input">
                      <Mail size={18} />
                      <input
                        className="sh-login__ltr"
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
                  <label className="sh-login__field">
                    <span>رقم الجوال</span>
                    <div className="sh-login__input">
                      <Phone size={18} />
                      <input
                        className="sh-login__ltr"
                        type="tel"
                        placeholder="5XXXXXXXX"
                        value={phone}
                        onChange={(event) => setPhone(event.target.value)}
                        autoComplete="tel-national"
                        inputMode="numeric"
                        required
                      />
                      <span className="sh-login__phone-prefix">+966</span>
                    </div>
                    <small>أدخل رقم الجوال بدون الصفر الأول.</small>
                  </label>
                )}

                <label className="sh-login__field">
                  <span>كلمة المرور</span>
                  <div className="sh-login__input">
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
                      className="sh-login__password-toggle"
                      onClick={() => setShowPassword(!showPassword)}
                      aria-label={
                        showPassword
                          ? 'إخفاء كلمة المرور'
                          : 'إظهار كلمة المرور'
                      }
                    >
                      {showPassword ? (
                        <EyeOff size={18} />
                      ) : (
                        <Eye size={18} />
                      )}
                    </button>
                  </div>
                </label>

                <div className="sh-login__options">
                  <label className="sh-login__remember">
                    <input
                      type="checkbox"
                      checked={rememberMe}
                      onChange={(event) => setRememberMe(event.target.checked)}
                    />
                    تذكرني
                  </label>

                  <button
                    type="button"
                    className="sh-login__text-button"
                    onClick={() => {
                      setMessage('')
                      setCanResendConfirmation(false)
                      setForgotMode(true)
                    }}
                  >
                    نسيت كلمة المرور؟
                  </button>
                </div>
              </>
            )}

            <button
              type="submit"
              className="sh-login__submit"
              disabled={isLoading}
            >
              <span>
                {isLoading
                  ? forgotMode
                    ? 'جارٍ إرسال الرابط...'
                    : 'جارٍ تسجيل الدخول...'
                  : forgotMode
                    ? 'إرسال رابط الاستعادة'
                    : 'تسجيل الدخول'}
              </span>
              {!isLoading && <ArrowUpLeft size={19} />}
            </button>

            {forgotMode && (
              <button
                type="button"
                className="sh-login__text-button sh-login__back"
                onClick={() => {
                  setForgotMode(false)
                  setMessage('')
                }}
              >
                العودة إلى تسجيل الدخول
              </button>
            )}
          </form>

          {message && (
            <div
              className={`sh-login__message ${
                loginSuccess ? 'success' : 'error'
              }`}
              role="status"
            >
              {message}
            </div>
          )}

          {canResendConfirmation && (
            <div style={{ marginTop: 13, textAlign: 'center' }}>
              <button
                type="button"
                className="sh-login__text-button"
                onClick={handleResendConfirmation}
                disabled={isLoading}
              >
                إعادة إرسال رسالة تأكيد البريد
              </button>
            </div>
          )}

          {!forgotMode && (
            <div className="sh-login__register">
              ليس لديك حساب؟
              <button type="button" onClick={onRegister}>
                إنشاء حساب جديد
              </button>
            </div>
          )}

          <div className="sh-login__security">
            <ShieldCheck size={16} />
            <span>بياناتك محمية ويتم التعامل معها بأمان</span>
          </div>
        </div>
      </section>
    </main>
  )
}
