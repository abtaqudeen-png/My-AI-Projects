
import {
  Home,
  FileText,
  Package,
  Settings,
  Plus,
  Bell,
  UserRound,
  Building2,
  LogOut,
} from 'lucide-react'

import './AppLayout.css'

const navigation = [
  { id: 'home', label: 'الرئيسية', icon: Home },
  { id: 'quotations', label: 'عروض الأسعار', icon: FileText },
  { id: 'products', label: 'منتجاتي', icon: Package },
  { id: 'settings', label: 'الإعدادات', icon: Settings },
]

export default function AppLayout({
  children,
  activePage = 'home',
  onNavigate,
  companyName,
  userName,
  onLogout,
}) {
  return (
    <div className="app-layout" dir="rtl">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">SQ</div>
          <span>SmartQuotations</span>
        </div>

        <button
          className="new-quotation"
          onClick={() => onNavigate?.('new-quotation')}
        >
          <Plus size={19} />
          عرض سعر جديد
        </button>

        <nav className="navigation">
          {navigation.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              className={`nav-item ${activePage === id ? 'active' : ''}`}
              onClick={() => onNavigate?.(id)}
            >
              <Icon size={19} />
              {label}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button
            className="logout-button"
            onClick={onLogout}
            title="تسجيل الخروج"
          >
            <LogOut size={19} />
            <span>تسجيل الخروج</span>
          </button>

          <small>نظام عروض الأسعار الذكي</small>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-title">
            <span>مساحة العمل</span>
            <small>
              <Building2 size={15} />
              {companyName}
            </small>
          </div>

          <div className="topbar-user">
            <div className="user-avatar">
              <UserRound size={19} />
            </div>

            <div className="user-details">
              <strong>{userName}</strong>
              <span>المستخدم</span>
            </div>

            <button className="notification" aria-label="الإشعارات">
              <Bell size={20} />
            </button>
          </div>
        </header>

        <section className="page-content">
          {children}
        </section>
      </main>
    </div>
  )
}
