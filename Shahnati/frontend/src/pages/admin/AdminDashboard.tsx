
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  LayoutDashboard,
  Users,
  Store,
  Truck,
  CreditCard,
  Settings,
  ShieldCheck,
  LogOut,
} from 'lucide-react'
import { supabase } from '../../lib/supabase'

const sections = [
  { label: 'الرئيسية', icon: LayoutDashboard },
  { label: 'التجار والحسابات', icon: Users },
  { label: 'المتاجر', icon: Store },
  { label: 'شركات الشحن', icon: Truck },
  { label: 'الاشتراكات والمدفوعات', icon: CreditCard },
  { label: 'الإعدادات', icon: Settings },
]

export default function AdminDashboard() {
  const navigate = useNavigate()
  const [isSigningOut, setIsSigningOut] = useState(false)

  async function handleSignOut() {
    setIsSigningOut(true)

    const { error } = await supabase.auth.signOut()

    setIsSigningOut(false)

    if (!error) {
      navigate('/admin/login', { replace: true })
    }
  }

  return (
    <div className="admin-layout" dir="rtl">
      <aside className="admin-sidebar">
        <div className="admin-sidebar-brand">
          <ShieldCheck size={27} />
          <div>
            <strong>شحنتي</strong>
            <span>إدارة منصة شحنتي</span>
          </div>
        </div>

        <nav className="admin-navigation" aria-label="قائمة الإدارة">
          {sections.map(({ label, icon: Icon }, index) => (
            <button
              type="button"
              key={label}
              className={index === 0 ? 'active' : ''}
              disabled={index !== 0}
            >
              <Icon size={19} />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <button
          type="button"
          className="admin-logout"
          onClick={handleSignOut}
          disabled={isSigningOut}
        >
          <LogOut size={18} />
          <span>{isSigningOut ? 'جارٍ الخروج...' : 'تسجيل الخروج'}</span>
        </button>
      </aside>

      <main className="admin-main">
        <header className="admin-topbar">
          <div>
            <span>لوحة التحكم</span>
            <h1>مرحباً بك في إدارة شحنتي</h1>
          </div>
          <span className="admin-role">
            <ShieldCheck size={16} />
            مدير المنصة
          </span>
        </header>

        <section className="admin-welcome">
          <h2>تم الدخول إلى لوحة الإدارة</h2>
          <p>
            تم التحقق من صلاحية مدير المنصة بنجاح.
            سنربط هنا إحصائيات المنصة وبيانات التجار والعمليات.
          </p>
        </section>
      </main>
    </div>
  )
}
