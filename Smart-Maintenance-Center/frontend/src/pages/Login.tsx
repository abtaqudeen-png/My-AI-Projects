import { useEffect, useState, type FormEvent, type JSX } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Eye,
  EyeOff,
  Loader2,
  ShieldCheck,
  UserRound,
  Wrench,
} from 'lucide-react';
import { SESSION_MESSAGE_KEY, api, errorMessage } from '../lib/api';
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

interface DemoAccount {
  username: string;
  full_name: string;
  role: Role;
  password: string;
}

export function LoginPage() {
  const { user, loading, login, logout } = useAuth();
  const navigate = useNavigate();
  const [role, setRole] = useState<Role | null>(null);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [demoAccounts, setDemoAccounts] = useState<DemoAccount[]>([]);

  useEffect(() => {
    const message = sessionStorage.getItem(SESSION_MESSAGE_KEY);
    if (message) {
      setNotice(message);
      sessionStorage.removeItem(SESSION_MESSAGE_KEY);
    }
    // One-click demo logins appear only when the backend is in demo
    // mode; a real deployment never exposes them.
    api
      .demoAccounts()
      .then((result) => {
        if (result.enabled) setDemoAccounts(result.accounts);
      })
      .catch(() => undefined);
  }, []);

  // In demo mode the visitor/recruiter should not have to hunt for
  // credentials: picking a role shows its easy demo username/password
  // as field hints and pre-fills both fields. Real deployments return
  // no demo accounts, so nothing is hinted or pre-filled there.
  const selectedDemo = role
    ? demoAccounts.find((account) => account.role === role)
    : undefined;

  const selectRole = (nextRole: Role) => {
    setRole(nextRole);
    setError('');
    const demo = demoAccounts.find((account) => account.role === nextRole);
    if (demo) {
      setUsername(demo.username);
      setPassword(demo.password);
    }
  };

  const quickLogin = async (account: DemoAccount) => {
    setError('');
    setNotice('');
    setBusy(true);
    try {
      const loggedIn = await login(account.username, account.password, account.role);
      navigate(homePathForRole(loggedIn.role), { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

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

        {!loading && user ? (
          <div className="notice-banner" role="status">
            أنت مسجل الدخول حاليًا باسم {user.full_name} ({user.username}).
            <div className="form-actions">
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => navigate(homePathForRole(user.role))}
              >
                المتابعة إلى لوحة التحكم
              </button>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={logout}
              >
                تسجيل الخروج وتبديل الحساب
              </button>
            </div>
          </div>
        ) : null}

        {demoAccounts.length > 0 ? (
          <div className="card form-card">
            <strong>حسابات العرض التجريبي — دخول بنقرة واحدة</strong>
            <p className="empty-hint">
              جرّب الدورة كاملة: ادخل كعميل وأنشئ بلاغًا، ثم بدّل إلى الفني
              لقبوله وتنفيذه، ثم إلى المدير لمتابعة حالته. كلمة المرور
              موحدة وسهلة لكل الأدوار: <code dir="ltr">12345678</code>،
              وأسماء المستخدم: <code dir="ltr">customer</code> للعميل،{' '}
              <code dir="ltr">technician</code> للفني،{' '}
              <code dir="ltr">admin</code> للمدير. بيانات العرض مؤقتة وقد
              تُصفّر عند إعادة تشغيل الخادم.
            </p>
            <div className="form-actions">
              {demoAccounts.map((account) => (
                <button
                  key={account.username}
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={busy}
                  onClick={() => void quickLogin(account)}
                >
                  {account.role === 'admin'
                    ? 'الدخول كمدير'
                    : account.role === 'technician'
                      ? 'الدخول كفني'
                      : 'الدخول كعميل'}
                </button>
              ))}
            </div>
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
                  onClick={() => selectRole(option.role)}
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
              placeholder={
                selectedDemo
                  ? `للتجربة اكتب: ${selectedDemo.username}`
                  : 'أدخل اسم المستخدم'
              }
              onChange={(event) => setUsername(event.target.value)}
              disabled={busy}
            />
            {selectedDemo ? (
              <small className="field-hint">
                اسم مستخدم التجربة: <code dir="ltr">{selectedDemo.username}</code>
              </small>
            ) : null}
          </label>

          <label className="field">
            <span>كلمة المرور *</span>
            <span className="password-wrap">
              <input
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                value={password}
                maxLength={128}
                placeholder={
                  selectedDemo
                    ? `للتجربة اكتب: ${selectedDemo.password}`
                    : 'أدخل كلمة المرور'
                }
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
            {selectedDemo ? (
              <small className="field-hint">
                كلمة مرور التجربة الموحدة لكل الأدوار:{' '}
                <code dir="ltr">{selectedDemo.password}</code>
              </small>
            ) : null}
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
