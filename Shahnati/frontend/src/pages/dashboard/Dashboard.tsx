
import { useEffect, useState } from 'react'
import type { User } from '@supabase/supabase-js'
import {
  LayoutDashboard,
  Package,
  Calculator,
  BarChart3,
  Store,
  Truck,
  Warehouse,
  Workflow,
  Wallet,
  Ticket,
  BookOpen,
  Settings,
  Bell,
  Plus,
  ArrowLeft,
  Gift,
  Menu,
  X,
  Headphones,
  CalendarDays,
  Search,
  ChevronLeft,
  Clock,
  CheckCircle2,
  AlertCircle,
  PackageCheck,
  RotateCcw,
  Ban,
  Sparkles,
  CreditCard,
  LogOut,
} from 'lucide-react'

import { supabase } from '../../lib/supabase'

const navigation = [
  { title: 'الرئيسية', icon: LayoutDashboard, active: true },
  { title: 'الشحنات', icon: Package },
  { title: 'حاسبة الأسعار', icon: Calculator },
  { title: 'التقارير', icon: BarChart3 },
  { title: 'قنوات البيع', icon: Store },
  { title: 'شركاء الشحن', icon: Truck },
  { title: 'المستودعات', icon: Warehouse },
  { title: 'الأتمتة', icon: Workflow },
  { title: 'المالية', icon: Wallet },
  { title: 'التذاكر', icon: Ticket },
  { title: 'دليل الاستخدام', icon: BookOpen },
]

const shipmentStatuses = [
  { title: 'قيد التنفيذ', value: '0', icon: Clock, color: '#60A5FA' },
  { title: 'في الانتظار', value: '0', icon: AlertCircle, color: '#DDBB82' },
  { title: 'في الطريق', value: '0', icon: Truck, color: '#A78BFA' },
  { title: 'الشحنة معلقة', value: '0', icon: Package, color: '#FBBF24' },
  { title: 'تم التسليم', value: '0', icon: CheckCircle2, color: '#4ADE80' },
  { title: 'مُرتجع', value: '0', icon: RotateCcw, color: '#FB923C' },
  { title: 'ملغي', value: '0', icon: Ban, color: '#F87171' },
  { title: 'جميع الطلبات', value: '0', icon: PackageCheck, color: '#DDBB82' },
]

const quickActions = [
  {
    title: 'إنشاء شحنة',
    description: 'ابدأ شحنة جديدة بسرعة وكفاءة.',
    icon: Package,
  },
  {
    title: 'ربط متجرك',
    description: 'اربط متجرك لإدارة طلباتك وشحناتك.',
    icon: Store,
  },
  {
    title: 'أسعار الشحن والعروض',
    description: 'قارن الأسعار وابحث عن أفضل العروض.',
    icon: Calculator,
  },
]

export default function Dashboard() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [isLoggingOut, setIsLoggingOut] = useState(false)
  const [logoutError, setLogoutError] = useState('')
  const [user, setUser] = useState<User | null>(null)

  useEffect(() => {
    let isMounted = true

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      if (isMounted) {
        setUser(session?.user ?? null)
      }
    })

    async function loadUser() {
      const { data, error } = await supabase.auth.getUser()

      if (isMounted && !error) {
        setUser(data.user)
      }
    }

    void loadUser()

    return () => {
      isMounted = false
      subscription.unsubscribe()
    }
  }, [])

  const fullName =
    typeof user?.user_metadata?.full_name === 'string'
      ? user.user_metadata.full_name.trim()
      : ''

  const storeName =
    typeof user?.user_metadata?.store_name === 'string'
      ? user.user_metadata.store_name.trim()
      : ''

  const displayName = fullName || user?.email || 'مستخدم شحنتي'
  const avatarInitial = Array.from(displayName)[0] || 'م'

  async function handleLogout() {
    if (isLoggingOut) return

    setIsLoggingOut(true)
    setLogoutError('')

    try {
      const { error } = await supabase.auth.signOut()

      if (error) {
        throw error
      }
    } catch {
      setLogoutError('تعذّر تسجيل الخروج. يرجى المحاولة مرة أخرى.')
      setIsLoggingOut(false)
    }
  }

  return (
    <div
      dir="rtl"
      className="min-h-screen bg-[#071D32] text-white"
      style={{ fontFamily: 'Alexandria, sans-serif' }}
    >
      <div className="flex min-h-screen">

        {/* القائمة الجانبية */}
        <aside
          className={`fixed inset-y-0 right-0 z-50 flex w-72 flex-col border-l border-white/10 bg-[#091F35] p-5 transition-transform duration-300 lg:static lg:translate-x-0 ${
            mobileMenuOpen ? 'translate-x-0' : 'translate-x-full'
          }`}
        >
          <div className="mb-8 flex items-center justify-between px-2">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#DDBB82] text-[#071D32]">
                <Truck size={25} />
              </div>

              <div>
                <h1 className="text-xl font-bold text-[#DDBB82]">شحنتي</h1>
                <p className="text-[10px] tracking-widest text-white/50">
                  SHAHNATI
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={() => setMobileMenuOpen(false)}
              className="text-white/60 lg:hidden"
              aria-label="إغلاق القائمة"
            >
              <X size={22} />
            </button>
          </div>

          <p className="mb-3 px-3 text-xs text-white/40">
            القائمة الرئيسية
          </p>

          <nav className="flex-1 space-y-1 overflow-y-auto">
            {navigation.map((item) => {
              const Icon = item.icon

              return (
                <div
                  key={item.title}
                  className={`flex cursor-default items-center gap-3 rounded-xl px-4 py-3 text-sm transition ${
                    item.active
                      ? 'border border-[#DDBB82]/20 bg-[#DDBB82]/15 font-semibold text-[#DDBB82]'
                      : 'text-white/65 hover:bg-white/5 hover:text-white'
                  }`}
                >
                  <Icon size={19} />
                  <span>{item.title}</span>
                  {item.active && (
                    <span className="mr-auto h-1.5 w-1.5 rounded-full bg-[#DDBB82]" />
                  )}
                </div>
              )
            })}

            <div className="my-4 border-t border-white/10" />

            <p className="mb-3 px-3 text-xs text-white/40">
              الحساب
            </p>

            <div className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm text-white/65">
              <Settings size={19} />
              <span>الإعدادات</span>
            </div>
          </nav>

          {/* بطاقة الدعم */}
          <div className="mt-5 rounded-2xl border border-[#DDBB82]/20 bg-[#DDBB82]/5 p-4">
            <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-[#DDBB82]/10 text-[#DDBB82]">
              <Headphones size={21} />
            </div>

            <p className="mb-1 text-sm font-semibold">
              تحتاج إلى مساعدة؟
            </p>

            <p className="text-xs leading-6 text-white/50">
              فريق شحنتي هنا لمساعدتك في إدارة شحناتك.
            </p>
          </div>
        </aside>

        {/* خلفية القائمة على الجوال */}
        {mobileMenuOpen && (
          <button
            type="button"
            aria-label="إغلاق القائمة"
            onClick={() => setMobileMenuOpen(false)}
            className="fixed inset-0 z-40 bg-black/60 lg:hidden"
          />
        )}

        {/* محتوى الصفحة */}
        <main className="min-w-0 flex-1 p-4 md:p-7 lg:p-9">

          {/* الشريط العلوي */}
          <header className="mb-8 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileMenuOpen(true)}
                className="rounded-xl border border-white/10 bg-white/5 p-2.5 text-white/80 lg:hidden"
                aria-label="فتح القائمة"
              >
                <Menu size={21} />
              </button>

              <div>
                <h2 className="text-xl font-bold md:text-2xl">
                  الرئيسية
                </h2>
                <p className="mt-2 text-xs text-white/45 md:text-sm">
                  أهلاً بك، {displayName}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <button
                type="button"
                className="hidden items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 py-2.5 text-xs text-white/50 sm:flex"
              >
                <Search size={16} />
                بحث
              </button>

              <button
                type="button"
                className="relative flex h-10 w-10 items-center justify-center rounded-xl border border-white/10 bg-white/5"
                aria-label="الإشعارات"
              >
                <Bell size={19} />
                <span className="absolute left-2 top-2 h-2 w-2 rounded-full bg-[#DDBB82]" />
              </button>

              <div className="hidden min-w-0 max-w-44 text-right sm:block">
                <p className="truncate text-xs font-semibold text-white">
                  {displayName}
                </p>
                <p className="truncate text-[10px] text-white/45">
                  {storeName || user?.email || 'حساب شحنتي'}
                </p>
              </div>

              <div
                title={displayName}
                aria-label={`المستخدم: ${displayName}`}
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#DDBB82] font-bold text-[#071D32]"
              >
                {avatarInitial}
              </div>

              {/* زر تسجيل الخروج */}
              <button
                type="button"
                onClick={handleLogout}
                disabled={isLoggingOut}
                className="flex h-10 items-center justify-center gap-2 rounded-xl border border-red-400/20 bg-red-400/10 px-3 text-xs font-semibold text-red-300 transition hover:bg-red-400/20 disabled:cursor-not-allowed disabled:opacity-50 sm:px-4"
                aria-label="تسجيل الخروج"
              >
                <LogOut size={17} />
                <span>
                  {isLoggingOut ? 'جارٍ الخروج...' : 'تسجيل الخروج'}
                </span>
              </button>
            </div>
          </header>

          {/* رسالة خطأ تسجيل الخروج */}
          {logoutError && (
            <div
              role="alert"
              className="mb-6 rounded-xl border border-red-400/20 bg-red-400/10 px-4 py-3 text-sm text-red-300"
            >
              {logoutError}
            </div>
          )}

          {/* بيانات التاجر */}
          <section className="mb-6 flex flex-col justify-between gap-4 rounded-2xl border border-[#DDBB82]/20 bg-gradient-to-l from-[#123653] to-[#0B263F] p-5 md:flex-row md:items-center md:p-7">
            <div>
              <p className="mb-2 text-sm text-[#DDBB82]">
                مرحباً بك في شحنتي
              </p>

              <h2 className="mb-3 text-xl font-bold md:text-2xl">
                أهلاً بك في رحلتك مع شحنتي
              </h2>

              <p className="max-w-xl text-sm leading-7 text-white/60">
                شحن سلس في لمحة واحدة — تابع عملياتك وأدر شحناتك
                وحسّن تجربة التوصيل من مكان واحد.
              </p>
            </div>

            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl border border-[#DDBB82]/20 bg-[#DDBB82]/10 text-[#DDBB82]">
              <Truck size={30} />
            </div>
          </section>

          {/* نقاط الولاء والمحفظة */}
          <section className="mb-8 grid grid-cols-1 gap-4 xl:grid-cols-2">

            <div className="relative overflow-hidden rounded-2xl border border-[#DDBB82]/20 bg-[#102B44] p-5 md:p-6">
              <div className="absolute -left-8 -top-8 h-32 w-32 rounded-full bg-[#DDBB82]/5" />

              <div className="relative flex items-start justify-between gap-3">
                <div>
                  <div className="mb-3 flex items-center gap-2 text-[#DDBB82]">
                    <Gift size={20} />
                    <span className="text-sm font-semibold">
                      نقاط الولاء
                    </span>
                  </div>

                  <h3 className="mb-2 text-lg font-bold">
                    اكسب نقاط XP مع شحنتي
                  </h3>

                  <p className="text-xs leading-6 text-white/50">
                    اجمع النقاط واستفد منها في المكافآت والعروض.
                  </p>
                </div>

                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-[#DDBB82]/10 text-[#DDBB82]">
                  <Sparkles size={24} />
                </div>
              </div>

              <div className="relative mt-5 flex items-end justify-between border-t border-white/10 pt-4">
                <div>
                  <p className="mb-1 text-xs text-white/45">
                    رصيد نقاطك
                  </p>
                  <p className="text-3xl font-bold text-[#DDBB82]" dir="ltr">
                    0 <span className="text-sm">XP</span>
                  </p>
                </div>

                <span className="rounded-lg bg-white/5 px-3 py-2 text-xs text-white/50">
                  المكافآت قريباً
                </span>
              </div>
            </div>

            <div className="rounded-2xl border border-white/10 bg-[#102B44] p-5 md:p-6">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="mb-3 flex items-center gap-2 text-[#DDBB82]">
                    <Wallet size={20} />
                    <span className="text-sm font-semibold">
                      المحفظة المالية
                    </span>
                  </div>

                  <p className="mb-2 text-sm text-white/50">
                    رصيد المحفظة
                  </p>

                  <h3 className="text-3xl font-bold" dir="ltr">
                    0.00 <span className="text-base text-white/60">ر.س</span>
                  </h3>
                </div>

                <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#DDBB82]/10 text-[#DDBB82]">
                  <CreditCard size={24} />
                </div>
              </div>

              <div className="mt-5 flex items-center justify-between border-t border-white/10 pt-4">
                <p className="text-xs text-white/45">
                  رصيدك المتاح لإدارة عمليات الشحن
                </p>

                <button
                  type="button"
                  className="flex items-center gap-2 rounded-xl bg-[#DDBB82] px-4 py-2.5 text-xs font-bold text-[#071D32] transition hover:bg-[#E8C997]"
                >
                  <Plus size={15} />
                  شحن الحساب
                </button>
              </div>
            </div>
          </section>

          {/* الإجراءات السريعة */}
          <section className="mb-8">
            <div className="mb-5 flex items-center justify-between">
              <div>
                <h3 className="font-bold">ابدأ من هنا</h3>
                <p className="mt-2 text-xs text-white/45">
                  اختصارات تساعدك على بدء العمل
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              {quickActions.map((action) => {
                const Icon = action.icon

                return (
                  <div
                    key={action.title}
                    className="group rounded-2xl border border-white/10 bg-[#102B44] p-5 transition hover:border-[#DDBB82]/40 hover:bg-[#123653]"
                  >
                    <div className="mb-5 flex items-center justify-between">
                      <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#DDBB82]/10 text-[#DDBB82]">
                        <Icon size={24} />
                      </div>

                      <ChevronLeft
                        size={19}
                        className="text-white/30 transition group-hover:-translate-x-1 group-hover:text-[#DDBB82]"
                      />
                    </div>

                    <h4 className="mb-2 font-bold">
                      {action.title}
                    </h4>

                    <p className="text-xs leading-6 text-white/50">
                      {action.description}
                    </p>
                  </div>
                )
              })}
            </div>
          </section>

          {/* عرض سريع لحالات الشحنات */}
          <section className="mb-8">
            <div className="mb-5 flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
              <div>
                <h3 className="font-bold">عرض سريع للشحنات</h3>
                <p className="mt-2 text-xs text-white/45">
                  تابع حالة جميع طلباتك وشحناتك
                </p>
              </div>

              <div className="rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-xs text-white/60">
                الفترة الحالية
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
              {shipmentStatuses.map((status) => {
                const Icon = status.icon

                return (
                  <div
                    key={status.title}
                    className="rounded-2xl border border-white/10 bg-[#102B44] p-5 transition hover:border-white/20"
                  >
                    <div className="mb-5 flex items-center justify-between">
                      <div
                        className="flex h-10 w-10 items-center justify-center rounded-xl"
                        style={{
                          color: status.color,
                          backgroundColor: `${status.color}15`,
                        }}
                      >
                        <Icon size={21} />
                      </div>

                      <span className="text-2xl font-bold" dir="ltr">
                        {status.value}
                      </span>
                    </div>

                    <p className="mb-3 text-sm font-semibold">
                      {status.title}
                    </p>

                    <div className="flex items-center justify-between border-t border-white/10 pt-3">
                      <span className="text-xs text-white/40">
                        عرض التفاصيل
                      </span>

                      <ArrowLeft size={15} className="text-[#DDBB82]" />
                    </div>
                  </div>
                )
              })}
            </div>
          </section>

          {/* الدعم وحجز الموعد */}
          <section className="mb-8 grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-2xl border border-white/10 bg-[#102B44] p-5 md:p-6">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-[#DDBB82]/10 text-[#DDBB82]">
                <Headphones size={24} />
              </div>

              <h3 className="mb-2 font-bold">تحتاج إلى مساعدة؟</h3>

              <p className="mb-5 text-xs leading-6 text-white/50">
                تواصل مع فريق دعم شحنتي لمساعدتك والإجابة عن استفساراتك.
              </p>

              <button
                type="button"
                className="flex items-center gap-2 text-sm font-semibold text-[#DDBB82]"
              >
                تواصل مع الدعم
                <ArrowLeft size={16} />
              </button>
            </div>

            <div className="rounded-2xl border border-white/10 bg-[#102B44] p-5 md:p-6">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-[#DDBB82]/10 text-[#DDBB82]">
                <CalendarDays size={24} />
              </div>

              <h3 className="mb-2 font-bold">احجز موعداً</h3>

              <p className="mb-5 text-xs leading-6 text-white/50">
                احجز موعداً مع فريقنا للحصول على الإعداد والتدريب.
              </p>

              <button
                type="button"
                className="flex items-center gap-2 text-sm font-semibold text-[#DDBB82]"
              >
                احجز موعداً
                <ArrowLeft size={16} />
              </button>
            </div>
          </section>

          {/* دليل الاستخدام */}
          <section className="mb-6 flex flex-col justify-between gap-4 rounded-2xl border border-[#DDBB82]/20 bg-gradient-to-l from-[#123653] to-[#0B263F] p-5 md:flex-row md:items-center md:p-6">
            <div className="flex items-center gap-4">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-[#DDBB82]/10 text-[#DDBB82]">
                <BookOpen size={24} />
              </div>

              <div>
                <h3 className="mb-2 font-bold">
                  تعرّف على شحنتي
                </h3>
                <p className="text-xs leading-6 text-white/50">
                  اطلع على دليل الاستخدام وتعرّف على خدمات المنصة.
                </p>
              </div>
            </div>

            <button
              type="button"
              className="flex items-center justify-center gap-2 rounded-xl border border-[#DDBB82]/30 px-5 py-3 text-xs font-semibold text-[#DDBB82]"
            >
              دليل الاستخدام
              <ArrowLeft size={16} />
            </button>
          </section>

          {/* التذييل */}
          <footer className="border-t border-white/10 pt-5 text-center text-[11px] text-white/35">
            © 2026 SHAHNATI — جميع الحقوق محفوظة
          </footer>
        </main>
      </div>
    </div>
  )
}
