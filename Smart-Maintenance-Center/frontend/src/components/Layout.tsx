import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  Bell,
  Bot,
  BrainCircuit,
  Building2,
  BarChart3,
  CalendarClock,
  CheckCircle2,
  ClipboardList,
  History,
  LayoutDashboard,
  LogOut,
  PlusCircle,
  ScrollText,
  UserRound,
  Users,
  Wrench,
} from 'lucide-react';
import { api } from '../lib/api';
import { homePathForRole, useAuth } from '../lib/auth';
import { roleLabels } from '../lib/labels';
import type { SystemStatus } from '../lib/types';

export function Layout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [unread, setUnread] = useState(0);
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .systemStatus()
      .then((status) => {
        if (!cancelled) setSystemStatus(status);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  const refreshUnread = useCallback(() => {
    if (document.visibilityState !== 'visible') return;
    api
      .unreadCount()
      .then((result) => setUnread(result.unread_count))
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    api.unreadCount().then((r) => setUnread(r.unread_count)).catch(() => undefined);
    const timer = window.setInterval(refreshUnread, 30000);
    window.addEventListener('smc:notifications-changed', refreshUnread);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener('smc:notifications-changed', refreshUnread);
    };
  }, [refreshUnread]);

  if (!user) return null;
  const home = homePathForRole(user.role);

  const links: { to: string; label: string; short?: string; icon: ReactNode; end?: boolean }[] = [
    { to: home, label: 'لوحة التحكم', short: 'الرئيسية', icon: <LayoutDashboard size={19} />, end: true },
    {
      to: `${home}/tickets`,
      label:
        user.role === 'admin'
          ? 'كل البلاغات'
          : user.role === 'technician'
            ? 'بلاغاتي المسندة'
            : 'بلاغاتي',
      icon: <ClipboardList size={19} />,
    },
  ];
  if (user.role === 'customer') {
    links.push(
      {
        to: `${home}/tickets/new`,
        label: 'بلاغ جديد',
        icon: <PlusCircle size={19} />,
      },
      {
        to: `${home}/assistant`,
        label: 'المساعد الذكي',
        short: 'المساعد',
        icon: <Bot size={19} />,
      },
      {
        to: `${home}/preventive`,
        label: 'زياراتي الدورية',
        short: 'زياراتي',
        icon: <CalendarClock size={19} />,
      },
    );
  }
  if (user.role === 'technician') {
    links.push({
      to: `${home}/schedule`,
      label: 'جدولي وتوفري',
      icon: <CalendarClock size={19} />,
    });
  }
  if (user.role === 'admin') {
    links.push(
      { to: `${home}/users`, label: 'إدارة المستخدمين', icon: <Users size={19} /> },
      {
        to: `${home}/buildings`,
        label: 'المباني والوحدات',
        icon: <Building2 size={19} />,
      },
      {
        to: `${home}/reports`,
        label: 'تقارير الأداء',
        icon: <BarChart3 size={19} />,
      },
      {
        to: `${home}/preventive`,
        label: 'الصيانة الدورية',
        icon: <CalendarClock size={19} />,
      },
      {
        to: `${home}/ml-review`,
        label: 'مراجعة ML',
        icon: <BrainCircuit size={19} />,
      },
      {
        to: `${home}/assignments`,
        label: 'سجل الإسنادات',
        icon: <History size={19} />,
      },
      {
        to: `${home}/completed?status=completed`,
        label: 'سجل الإنجازات',
        short: 'الإنجازات',
        icon: <CheckCircle2 size={19} />,
      },
      {
        to: `${home}/audit`,
        label: 'سجل التدقيق',
        icon: <ScrollText size={19} />,
      },
    );
  }
  links.push(
    {
      to: `${home}/notifications`,
      label: 'الإشعارات',
      icon: <Bell size={19} />,
    },
    {
      to: `${home}/account`,
      label: 'حسابي',
      icon: <UserRound size={19} />,
    },
  );

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">
            <Wrench size={22} />
          </span>
          <span className="brand-text">
            <strong>مركز الصيانة الذكي</strong>
            <small>إدارة بلاغات الصيانة</small>
          </span>
        </div>

        <nav className="side-nav" aria-label="التنقل الرئيسي">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.end}
              className={({ isActive }) =>
                `side-link${
                  isActive &&
                  !(
                    link.to.endsWith('/tickets') &&
                    location.pathname.endsWith('/tickets/new')
                  )
                    ? ' active'
                    : ''
                }`
              }
            >
              {link.icon}
              <span>{link.label}</span>
              {link.label === 'الإشعارات' && unread > 0 ? (
                <span className="nav-badge">{unread > 99 ? '99+' : unread}</span>
              ) : null}
            </NavLink>
          ))}
        </nav>

        <div className="side-user">
          <span className="avatar" aria-hidden="true">
            {user.full_name.trim().charAt(0) || '؟'}
          </span>
          <span className="side-user-text">
            <strong title={user.full_name}>{user.full_name}</strong>
            <small>
              {roleLabels[user.role]} · {user.username}
            </small>
          </span>
          <button
            type="button"
            className="icon-btn side-logout"
            onClick={logout}
            aria-label="تسجيل الخروج"
            title="تسجيل الخروج"
          >
            <LogOut size={18} />
            <span>تسجيل الخروج</span>
          </button>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <span className="topbar-brand">
            <Building2 size={19} />
            مركز الصيانة الذكي
          </span>
          <span
            className="topbar-user"
            title={`${user.full_name} (${roleLabels[user.role]})`}
          >
            {user.full_name} ({roleLabels[user.role]})
          </span>
          <button type="button" className="btn btn-ghost btn-sm" onClick={logout}>
            <LogOut size={16} />
            خروج
          </button>
        </header>
        <main className="content">
          {systemStatus && !systemStatus.storage_persistent ? (
            <p className="demo-warning" role="alert">
              حفظ مؤقت تجريبي: قد تُفقد البلاغات عند إعادة تشغيل الخادم
              حتى تُربط قاعدة بيانات دائمة، فلا تعتمد عليه لعمل حقيقي.
            </p>
          ) : null}
          <Outlet />
        </main>
        <nav className="bottom-nav" aria-label="التنقل الرئيسي">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.end}
              className={({ isActive }) =>
                `bottom-link${
                  isActive &&
                  !(
                    link.to.endsWith('/tickets') &&
                    location.pathname.endsWith('/tickets/new')
                  )
                    ? ' active'
                    : ''
                }`
              }
            >
              <span className="bottom-icon">
                {link.icon}
                {link.label === 'الإشعارات' && unread > 0 ? (
                  <span className="nav-badge nav-badge-float">
                    {unread > 99 ? '99+' : unread}
                  </span>
                ) : null}
              </span>
              <span>{link.short ?? link.label}</span>
            </NavLink>
          ))}
        </nav>
      </div>
    </div>
  );
}

export function PageHead({
  title,
  subtitle,
  actions,
}: {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="page-head">
      <div>
        <h1>{title}</h1>
        {subtitle ? <p>{subtitle}</p> : null}
      </div>
      {actions ? <div className="page-head-actions">{actions}</div> : null}
    </div>
  );
}
