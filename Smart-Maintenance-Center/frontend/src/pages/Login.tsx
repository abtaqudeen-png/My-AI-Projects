import { useEffect, useState, type FormEvent, type JSX } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import {
  Eye,
  EyeOff,
  Loader2,
  ShieldCheck,
  UserRound,
  Wrench,
} from 'lucide-react';
import { SESSION_MESSAGE_KEY, errorMessage } from '../lib/api';
import { homePathForRole, useAuth } from '../lib/auth';
import type { Role } from '../lib/types';

const roleOptions: { role: Role; label: string; hint: string; icon: JSX.Element }[] = [
  {
    role: 'customer',
    label: 'الدخول كعميل',
    hint: 'إنشاء البلاغات ومتابعتها',
    icon: <UserRound size={26} />,
  },
  {
    role: 'technician',
    label: 'الدخول كفني',
    hint: 'تنفيذ البلاغات المسندة إليك',
    icon: <Wrench size={26} />,
  },
  {
    role: 'admin',
    label: 'الدخول كمدير',
    hint: 'إدارة النظام والمتابعة الشاملة',
    icon: <ShieldCheck size={26} />,
  },
];

export function LoginPage() {
  const { user, loading, login } = useAuth();
  const navigate = useNavigate();
  const [role, setRole] = useState<Role | null>(null);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    const message = sessionStorage.getItem(SESSION_MESSAGE_KEY);
    if (message) {
      setNotice(message);
      sessionStorage.removeItem(SESSION_MESSAGE_KEY);
    }
  }, []);

  if (!loading && user) {
    return <Navigate to={homePathForRole(user.role)} replace />;
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError('');
    setNotice('');
    if (!role) {
      setError('يرجى تحديد نوع الدخول أولًا: عميل أو فني أو مدير.');
      return;
    }
    if (username.trim().length < 3) {
      setError('اسم المستخدم يجب أن يكون 3 أحرف على الأقل.');
      return;
    }
    if (password.length < 8) {
      setError('كلمة المرور يجب أن تكون 8 أحرف على الأقل.');
      return;
    }
    setBusy(true);
    try {
      const loggedIn = await login(username.trim(), password, role);
      navigate(homePathForRole(loggedIn.role), { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-brand">
          <span className="brand-mark brand-mark-lg">
            <Wrench size={30} />
          </span>
          <h1>تسجيل الدخول إلى مركز الصيانة الذكي</h1>
          <p>اختر نوع الدخول ثم أدخل بيانات حسابك للمتابعة.</p>
        </div>

        {notice ? (
          <div className="notice-banner" role="status">
            {notice}
          </div>
        ) : null}

        <form onSubmit={submit} noValidate>
          <fieldset className="role-fieldset">
            <legend>نوع الدخول *</legend>
            <div className="role-options" role="radiogroup" aria-label="نوع الدخول">
              {roleOptions.map((option) => (
                <button
                  key={option.role}
                  type="button"
                  role="radio"
                  aria-checked={role === option.role}
                  className={`role-option${role === option.role ? ' selected' : ''}`}
                  onClick={() => {
                    setRole(option.role);
                    setError('');
                  }}
                  disabled={busy}
                >
                  {option.icon}
                  <strong>{option.label}</strong>
                  <small>{option.hint}</small>
                </button>
              ))}
            </div>
          </fieldset>

          <label className="field">
            <span>اسم المستخدم *</span>
            <input
              type="text"
              autoComplete="username"
              value={username}
              maxLength={50}
              placeholder="أدخل اسم المستخدم"
              onChange={(event) => setUsername(event.target.value)}
              disabled={busy}
            />
          </label>

          <label className="field">
            <span>كلمة المرور *</span>
            <span className="password-wrap">
              <input
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                value={password}
                maxLength={128}
                placeholder="أدخل كلمة المرور"
                onChange={(event) => setPassword(event.target.value)}
                disabled={busy}
              />
              <button
                type="button"
                className="password-toggle"
                aria-label={showPassword ? 'إخفاء كلمة المرور' : 'إظهار كلمة المرور'}
                onClick={() => setShowPassword((value) => !value)}
                disabled={busy}
              >
                {showPassword ? <EyeOff size={19} /> : <Eye size={19} />}
              </button>
            </span>
          </label>

          {error ? (
            <div className="error-banner" role="alert">
              {error}
            </div>
          ) : null}

          <button
            type="submit"
            className="btn btn-primary btn-block btn-lg"
            disabled={busy}
          >
            {busy ? <Loader2 className="spin" size={19} /> : null}
            {busy ? 'جارٍ تسجيل الدخول…' : 'تسجيل الدخول'}
          </button>
        </form>

        <p className="login-foot">
          الحسابات تُنشأ من إدارة المركز. إن نسيت بيانات الدخول تواصل مع الإدارة
          لإعادة تعيين كلمة المرور.
        </p>
      </div>
    </div>
  );
}
