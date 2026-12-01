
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
  MapPin,
  ChevronRight,
  Trash2,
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


type RecipientForm = {
  firstName: string
  lastName: string
  phone: string
  country: string
  email: string
  shortAddress: string
  address: string
  city: string
  district: string
  street: string
  building: string
  postalCode: string
}

type ProductRow = {
  id: number
  name: string
  customsCode: string
  sku: string
  weight: string
  quantity: string
  price: string
}

type ParcelRow = {
  id: number
  packageType: string
  parcelType: string
  length: string
  width: string
  height: string
  weight: string
}

const fieldClass =
  'w-full rounded-xl border border-white/15 bg-[#0A2238] px-3 py-3 text-sm text-white outline-none transition placeholder:text-white/30 focus:border-[#DDBB82] focus:ring-1 focus:ring-[#DDBB82]/30'

const labelClass = 'mb-2 block text-xs font-semibold text-white/75'

const initialRecipient: RecipientForm = {
  firstName: '',
  lastName: '',
  phone: '',
  country: 'المملكة العربية السعودية',
  email: '',
  shortAddress: '',
  address: '',
  city: '',
  district: '',
  street: '',
  building: '',
  postalCode: '',
}

export default function Dashboard() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [isLoggingOut, setIsLoggingOut] = useState(false)
  const [isSavingOrder, setIsSavingOrder] = useState(false)
  const [user, setUser] = useState<User | null>(null)

  const [shipmentModalOpen, setShipmentModalOpen] = useState(false)
  const [shipmentStep, setShipmentStep] = useState<1 | 2>(1)
  const [recipient, setRecipient] = useState<RecipientForm>(initialRecipient)
  const [orderNumber, setOrderNumber] = useState('')
  const [orderValue, setOrderValue] = useState('')
  const [paymentMethod, setPaymentMethod] = useState('')
  const [orderDescription, setOrderDescription] = useState('')
  const [products, setProducts] = useState<ProductRow[]>([
    { id: 1, name: '', customsCode: '', sku: '', weight: '', quantity: '1', price: '' },
  ])
  const [parcels, setParcels] = useState<ParcelRow[]>([
    { id: 1, packageType: '', parcelType: '', length: '', width: '', height: '', weight: '' },
  ])
  const [warehouse, setWarehouse] = useState('')
  const [formNotice, setFormNotice] = useState('')
  const [formNoticeType, setFormNoticeType] = useState<'warning' | 'success' | 'error'>('warning')
  const [showRecipientErrors, setShowRecipientErrors] = useState(false)
  const [mapVisible, setMapVisible] = useState(false)

  function showFormNotice(message: string, type: 'warning' | 'success' | 'error' = 'warning') {
    setFormNoticeType(type)
    setFormNotice(message)
  }

  useEffect(() => {
    if (!formNotice) return
    const timeoutId = window.setTimeout(() => setFormNotice(''), 5000)
    return () => window.clearTimeout(timeoutId)
  }, [formNotice])

  function openShipmentModal() {
    setShipmentStep(1)
    setFormNotice('')
    setShowRecipientErrors(false)
    setShipmentModalOpen(true)
  }

  function closeShipmentModal() {
    setShipmentModalOpen(false)
    setFormNotice('')
  }

  function updateRecipient<K extends keyof RecipientForm>(
    key: K,
    value: RecipientForm[K],
  ) {
    setRecipient((current) => ({ ...current, [key]: value }))
  }

  function recipientIsValid() {
    return Boolean(
      recipient.firstName.trim() &&
      recipient.lastName.trim() &&
      recipient.phone.trim() &&
      recipient.shortAddress.trim() &&
      recipient.address.trim() &&
      recipient.city.trim(),
    )
  }

  function addProduct() {
    setProducts((rows) => [
      ...rows,
      {
        id: Date.now(),
        name: '',
        customsCode: '',
        sku: '',
        weight: '',
        quantity: '1',
        price: '',
      },
    ])
  }

  function updateProduct(id: number, key: keyof ProductRow, value: string) {
    setProducts((rows) =>
      rows.map((row) => (row.id === id ? { ...row, [key]: value } : row)),
    )
  }

  function removeProduct(id: number) {
    setProducts((rows) => rows.filter((row) => row.id !== id))
  }

  function addParcel() {
    setParcels((rows) => [
      ...rows,
      {
        id: Date.now(),
        packageType: '',
        parcelType: '',
        length: '',
        width: '',
        height: '',
        weight: '',
      },
    ])
  }

  function updateParcel(id: number, key: keyof ParcelRow, value: string) {
    setParcels((rows) =>
      rows.map((row) => (row.id === id ? { ...row, [key]: value } : row)),
    )
  }

  function removeParcel(id: number) {
    setParcels((rows) => rows.filter((row) => row.id !== id))
  }

  function goToOrderStep() {
    if (!recipientIsValid()) {
      setShowRecipientErrors(true)
      showFormNotice('يرجى مراجعة الحقول المطلوبة وإكمال بيانات المستلم قبل المتابعة.', 'warning')
      return
    }
    setFormNotice('')
    setShowRecipientErrors(false)
    setShipmentStep(2)
  }

  async function prepareOrder() {
    if (isSavingOrder) return

    if (!orderNumber.trim() || !orderValue.trim() || !paymentMethod) {
      showFormNotice('أكمل رقم الطلب وقيمته وطريقة الدفع قبل الحفظ.', 'warning')
      return
    }
    if (products.length === 0 || products.some((p) => !p.name.trim() || !p.quantity || Number(p.quantity) <= 0 || p.price === '' || Number(p.price) < 0)) {
      showFormNotice('أكمل بيانات منتج واحد على الأقل، بما في ذلك الاسم والكمية والسعر الصحيح.', 'warning')
      return
    }
    if (parcels.length === 0 || parcels.some((p) => !p.weight.trim() || Number(p.weight) <= 0)) {
      showFormNotice('أضف طرداً واحداً على الأقل وحدد وزنه بالكيلوجرام.', 'warning')
      return
    }

    const total = Number(orderValue)
    if (!Number.isFinite(total) || total < 0) {
      showFormNotice('قيمة الطلب غير صحيحة.', 'warning')
      return
    }

    setIsSavingOrder(true)
    try {
      const { data: { session }, error: sessionError } = await supabase.auth.getSession()
      if (sessionError || !session?.access_token) {
        throw new Error('انتهت جلسة الدخول. سجّل الدخول مرة أخرى ثم حاول الحفظ.')
      }

      const apiBaseUrl = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')
      const productItems = products.map((product) => {
        const quantity = Number(product.quantity)
        const unitPrice = Number(product.price)
        return {
          title: product.name.trim(),
          sku: product.sku.trim() || null,
          customs_code: product.customsCode.trim() || null,
          quantity,
          unit_price: unitPrice,
          line_total: Number((quantity * unitPrice).toFixed(2)),
          weight_grams: product.weight.trim() ? Math.round(Number(product.weight) * 1000) : null,
        }
      })
      const subtotal = Number(productItems.reduce((sum, item) => sum + item.line_total, 0).toFixed(2))

      const payload = {
        order: {
          order_number: orderNumber.trim(),
          customer_first_name: recipient.firstName.trim(),
          customer_last_name: recipient.lastName.trim(),
          customer_phone: recipient.phone.trim(),
          customer_email: recipient.email.trim() || null,
          shipping_address: {
            country: recipient.country,
            short_address: recipient.shortAddress.trim(),
            address: recipient.address.trim(),
            city: recipient.city.trim(),
            district: recipient.district.trim() || null,
            street: recipient.street.trim() || null,
            building: recipient.building.trim() || null,
            postal_code: recipient.postalCode.trim() || null,
          },
          currency: 'SAR',
          subtotal,
          total_amount: total,
          cod_amount: paymentMethod === 'cod' ? total : 0,
          payment_method: paymentMethod,
          payment_status: 'pending',
          notes: orderDescription.trim() || null,
        },
        items: productItems,
        parcels: parcels.map((parcel) => ({
          package_type: parcel.packageType || null,
          parcel_type: parcel.parcelType || null,
          length: parcel.length ? Number(parcel.length) : null,
          width: parcel.width ? Number(parcel.width) : null,
          height: parcel.height ? Number(parcel.height) : null,
          weight_grams: Math.round(Number(parcel.weight) * 1000),
          quantity: 1,
        })),
      }

      const response = await fetch(`${apiBaseUrl}/api/v1/merchant/orders`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${session.access_token}`,
        },
        body: JSON.stringify(payload),
      })
      const result = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(typeof result.detail === 'string' ? result.detail : 'تعذر حفظ الطلب. راجع البيانات والصلاحيات ثم حاول مرة أخرى.')
      }

      const savedOrderId = typeof result.order_id === 'string' ? result.order_id : ''
      setShipmentModalOpen(false)
      setShipmentStep(1)
      setFormNotice(savedOrderId
        ? `تم حفظ الطلب بنجاح. رقم الطلب الداخلي: ${savedOrderId}. الطلب الآن بانتظار إعداد الشحنة.`
        : 'تم حفظ الطلب بنجاح، وهو الآن بانتظار إعداد الشحنة.')
      setOrderNumber('')
      setOrderValue('')
      setPaymentMethod('')
      setOrderDescription('')
      setProducts([{ id: Date.now(), name: '', customsCode: '', sku: '', weight: '', quantity: '1', price: '' }])
      setParcels([{ id: Date.now() + 1, packageType: '', parcelType: '', length: '', width: '', height: '', weight: '' }])
      setRecipient(initialRecipient)
      setWarehouse('')
    } catch (error) {
      showFormNotice(error instanceof Error ? error.message : 'حدث خطأ غير متوقع أثناء حفظ الطلب.', 'error')
    } finally {
      setIsSavingOrder(false)
    }
  }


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

    try {
      const { error } = await supabase.auth.signOut()

      if (error) {
        throw error
      }
    } catch {
      showFormNotice('تعذّر تسجيل الخروج. يرجى المحاولة مرة أخرى.', 'error')
      setIsLoggingOut(false)
    }
  }

  return (
    <div
      dir="rtl"
      className="min-h-screen bg-[#071D32] text-white"
      style={{ fontFamily: 'Alexandria, sans-serif' }}
    >
      {formNotice && (
        <div
          className="fixed inset-x-4 top-4 z-[200] mx-auto w-auto max-w-lg sm:inset-x-auto sm:right-6 sm:w-full"
          role={formNoticeType === 'error' ? 'alert' : 'status'}
          aria-live="polite"
        >
          <div className={`flex items-start gap-3 rounded-2xl border px-4 py-3.5 shadow-2xl backdrop-blur-xl ${
            formNoticeType === 'success'
              ? 'border-emerald-300/25 bg-[#0D302D]/95 text-emerald-50'
              : formNoticeType === 'error'
                ? 'border-rose-300/25 bg-[#351D2A]/95 text-rose-50'
                : 'border-amber-200/25 bg-[#352B1D]/95 text-amber-50'
          }`}>
            <span className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
              formNoticeType === 'success'
                ? 'bg-emerald-300/10 text-emerald-300'
                : formNoticeType === 'error'
                  ? 'bg-rose-300/10 text-rose-300'
                  : 'bg-amber-200/10 text-amber-200'
            }`}>
              {formNoticeType === 'success' ? <CheckCircle2 size={19} /> : <AlertCircle size={19} />}
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-bold">
                {formNoticeType === 'success' ? 'تم بنجاح' : formNoticeType === 'error' ? 'تعذّر إكمال العملية' : 'نحتاج إلى انتباهك'}
              </p>
              <p className="mt-1 text-xs leading-6 text-white/75">{formNotice}</p>
            </div>
            <button
              type="button"
              onClick={() => setFormNotice('')}
              className="rounded-lg p-1.5 text-white/55 transition hover:bg-white/10 hover:text-white"
              aria-label="إغلاق التنبيه"
            >
              <X size={17} />
            </button>
          </div>
        </div>
      )}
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
                  <button
                    type="button"
                    key={action.title}
                    onClick={action.title === 'إنشاء شحنة' ? openShipmentModal : undefined}
                    disabled={action.title !== 'إنشاء شحنة'}
                    className="group w-full rounded-2xl border border-white/10 bg-[#102B44] p-5 text-right transition hover:border-[#DDBB82]/40 hover:bg-[#123653] disabled:cursor-default"
                    aria-label={action.title}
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
                  </button>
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

      {shipmentModalOpen && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-black/75 p-3 backdrop-blur-sm md:p-6"
          role="dialog"
          aria-modal="true"
          aria-labelledby="shipment-modal-title"
        >
          <div className="flex max-h-[94vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-[#DDBB82]/20 bg-[#091F35] shadow-2xl">
            <div className="flex items-center justify-between border-b border-white/10 px-5 py-4 md:px-7">
              <div>
                <h2 id="shipment-modal-title" className="text-lg font-bold text-[#DDBB82]">
                  إنشاء شحنة جديدة
                </h2>
                <p className="mt-1 text-xs text-white/45">
                  الخطوة {shipmentStep} من 2 — {shipmentStep === 1 ? 'معلومات المستلم' : 'معلومات الطلب'}
                </p>
              </div>
              <button
                type="button"
                onClick={closeShipmentModal}
                className="rounded-lg p-2 text-white/60 transition hover:bg-white/10 hover:text-white"
                aria-label="إغلاق نافذة إنشاء الشحنة"
              >
                <X size={21} />
              </button>
            </div>

            <div className="flex gap-2 px-5 pt-4 md:px-7">
              <div className={`h-1.5 flex-1 rounded-full ${shipmentStep >= 1 ? 'bg-[#DDBB82]' : 'bg-white/10'}`} />
              <div className={`h-1.5 flex-1 rounded-full ${shipmentStep === 2 ? 'bg-[#DDBB82]' : 'bg-white/10'}`} />
            </div>

            <div className="overflow-y-auto px-5 py-5 md:px-7">
                      {shipmentStep === 1 ? (
                <div className="space-y-5">
                  <div>
                    <h3 className="mb-1 font-bold">معلومات المستلم</h3>
                    <p className="text-xs text-white/45">أدخل بيانات الشخص الذي ستصل إليه الشحنة.</p>
                  </div>

                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <label>
                      <span className={labelClass}>اسم العميل *</span>
                      <input className={`${fieldClass} ${showRecipientErrors && !recipient.firstName.trim() ? 'border-rose-400/80 focus:border-rose-300 focus:ring-rose-300/20' : ''}`} aria-invalid={showRecipientErrors && !recipient.firstName.trim()} value={recipient.firstName} onChange={(e) => updateRecipient('firstName', e.target.value)} placeholder="الاسم الأول" />
                      {showRecipientErrors && !recipient.firstName.trim() && <span className="mt-1.5 block text-[11px] text-rose-300">يرجى إدخال الاسم الأول.</span>}
                    </label>
                    <label>
                      <span className={labelClass}>لقب العميل *</span>
                      <input className={`${fieldClass} ${showRecipientErrors && !recipient.lastName.trim() ? 'border-rose-400/80 focus:border-rose-300 focus:ring-rose-300/20' : ''}`} aria-invalid={showRecipientErrors && !recipient.lastName.trim()} value={recipient.lastName} onChange={(e) => updateRecipient('lastName', e.target.value)} placeholder="اسم العائلة" />
                      {showRecipientErrors && !recipient.lastName.trim() && <span className="mt-1.5 block text-[11px] text-rose-300">يرجى إدخال اسم العائلة.</span>}
                    </label>
                    <label>
                      <span className={labelClass}>رقم الجوال *</span>
                      <div className="flex gap-2">
                        <span className="flex shrink-0 items-center rounded-xl border border-white/15 bg-white/5 px-3 text-sm text-white/70" dir="ltr">🇸🇦 +966</span>
                        <input className={`${fieldClass} ${showRecipientErrors && !recipient.phone.trim() ? 'border-rose-400/80 focus:border-rose-300 focus:ring-rose-300/20' : ''}`} aria-invalid={showRecipientErrors && !recipient.phone.trim()} dir="ltr" value={recipient.phone} onChange={(e) => updateRecipient('phone', e.target.value)} placeholder="51 234 5678" />
                      </div>
                      {showRecipientErrors && !recipient.phone.trim() && <span className="mt-1.5 block text-[11px] text-rose-300">يرجى إدخال رقم الجوال.</span>}
                    </label>
                    <label>
                      <span className={labelClass}>الدولة / اختر الدولة</span>
                      <select className={fieldClass} value={recipient.country} onChange={(e) => updateRecipient('country', e.target.value)}>
                        <option>المملكة العربية السعودية</option>
                        <option>الإمارات العربية المتحدة</option>
                        <option>الكويت</option>
                        <option>البحرين</option>
                        <option>قطر</option>
                        <option>عمان</option>
                      </select>
                    </label>
                    <label>
                      <span className={labelClass}>البريد الإلكتروني</span>
                      <input type="email" className={fieldClass} dir="ltr" value={recipient.email} onChange={(e) => updateRecipient('email', e.target.value)} placeholder="name@example.com" />
                    </label>
                    <label>
                      <span className={labelClass}>رمز العنوان المختصر *</span>
                      <input className={`${fieldClass} ${showRecipientErrors && !recipient.shortAddress.trim() ? 'border-rose-400/80 focus:border-rose-300 focus:ring-rose-300/20' : ''}`} aria-invalid={showRecipientErrors && !recipient.shortAddress.trim()} value={recipient.shortAddress} onChange={(e) => updateRecipient('shortAddress', e.target.value)} placeholder="مثال: RRRD1234" />
                      {showRecipientErrors && !recipient.shortAddress.trim() && <span className="mt-1.5 block text-[11px] text-rose-300">يرجى إدخال رمز العنوان المختصر.</span>}
                    </label>
                    <label className="md:col-span-2">
                      <span className={labelClass}>العنوان بالتفصيل *</span>
                      <textarea className={`${fieldClass} ${showRecipientErrors && !recipient.address.trim() ? 'border-rose-400/80 focus:border-rose-300 focus:ring-rose-300/20' : ''}`} aria-invalid={showRecipientErrors && !recipient.address.trim()} rows={2} value={recipient.address} onChange={(e) => updateRecipient('address', e.target.value)} placeholder="رقم المنزل، اسم الشارع، وأي تفاصيل تساعد في الوصول..." />
                      {showRecipientErrors && !recipient.address.trim() && <span className="mt-1.5 block text-[11px] text-rose-300">يرجى كتابة العنوان بالتفصيل.</span>}
                    </label>
                  </div>

                  <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                    <div className="mb-3 flex items-center justify-between gap-3">
                      <div>
                        <p className="text-sm font-semibold">العنوان من الخريطة</p>
                        <p className="mt-1 text-xs text-white/40">ابحث بالعنوان أو حدّد نقطة على الخريطة</p>
                      </div>
                      <button type="button" onClick={() => setMapVisible((v) => !v)} className="flex shrink-0 items-center gap-2 rounded-lg border border-[#DDBB82]/30 px-3 py-2 text-xs font-semibold text-[#DDBB82]">
                        <MapPin size={15} /> {mapVisible ? 'إخفاء الخريطة' : 'إظهار الخريطة'}
                      </button>
                    </div>
                    {mapVisible && (
                      <div className="flex min-h-36 items-center justify-center rounded-lg border border-dashed border-white/15 bg-[#0A2238] p-4 text-center text-xs text-white/45">
                        سيتم ربط الخريطة وخدمة تحديد الموقع في مرحلة التكامل.
                      </div>
                    )}
                  </div>

                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <label>
                      <span className={labelClass}>الدولة *</span>
                      <select className={fieldClass} value={recipient.country} onChange={(e) => updateRecipient('country', e.target.value)}>
                        <option>المملكة العربية السعودية</option>
                        <option>الإمارات العربية المتحدة</option>
                        <option>الكويت</option>
                        <option>البحرين</option>
                        <option>قطر</option>
                        <option>عمان</option>
                      </select>
                    </label>
                    <label>
                      <span className={labelClass}>المدينة *</span>
                      <input className={`${fieldClass} ${showRecipientErrors && !recipient.city.trim() ? 'border-rose-400/80 focus:border-rose-300 focus:ring-rose-300/20' : ''}`} aria-invalid={showRecipientErrors && !recipient.city.trim()} value={recipient.city} onChange={(e) => updateRecipient('city', e.target.value)} placeholder="مثال: الدمام" />
                      {showRecipientErrors && !recipient.city.trim() && <span className="mt-1.5 block text-[11px] text-rose-300">يرجى إدخال المدينة.</span>}
                    </label>
                    <label>
                      <span className={labelClass}>اسم الحي</span>
                      <input className={fieldClass} value={recipient.district} onChange={(e) => updateRecipient('district', e.target.value)} placeholder="اسم الحي" />
                    </label>
                    <label>
                      <span className={labelClass}>اسم الشارع</span>
                      <input className={fieldClass} value={recipient.street} onChange={(e) => updateRecipient('street', e.target.value)} placeholder="اسم الشارع" />
                    </label>
                    <label>
                      <span className={labelClass}>اسم / رقم العمارة</span>
                      <input className={fieldClass} value={recipient.building} onChange={(e) => updateRecipient('building', e.target.value)} placeholder="رقم أو اسم العمارة" />
                    </label>
                    <label>
                      <span className={labelClass}>الرمز البريدي</span>
                      <input className={fieldClass} value={recipient.postalCode} onChange={(e) => updateRecipient('postalCode', e.target.value)} placeholder="الرمز البريدي" />
                    </label>
                  </div>
                </div>
              ) : (
                <div className="space-y-6">
                  <section>
                    <h3 className="mb-4 font-bold">معلومات الطلب</h3>
                    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                      <label>
                        <span className={labelClass}>رقم الطلب *</span>
                        <div className="flex gap-2">
                          <input className={fieldClass} value={orderNumber} onChange={(e) => setOrderNumber(e.target.value)} placeholder="رقم الطلب" />
                          <button type="button" onClick={() => setOrderNumber(`SH-${Date.now().toString().slice(-8)}`)} className="shrink-0 rounded-xl bg-[#DDBB82] px-3 text-xs font-bold text-[#071D32]">توليد</button>
                        </div>
                      </label>
                      <label>
                        <span className={labelClass}>تاريخ الطلب</span>
                        <input className={`${fieldClass} opacity-70`} readOnly value={new Intl.DateTimeFormat('ar-SA', { dateStyle: 'long', timeStyle: 'short' }).format(new Date())} />
                      </label>
                      <label>
                        <span className={labelClass}>قيمة الطلب (ر.س) *</span>
                        <input type="number" min="0" step="0.01" className={fieldClass} value={orderValue} onChange={(e) => setOrderValue(e.target.value)} placeholder="0.00" />
                      </label>
                      <label>
                        <span className={labelClass}>طريقة الدفع *</span>
                        <select className={fieldClass} value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
                          <option value="">اختر طريقة الدفع</option>
                          <option value="prepaid">مدفوع مسبقاً</option>
                          <option value="cod">الدفع عند الاستلام</option>
                          <option value="bank_transfer">تحويل بنكي</option>
                        </select>
                      </label>
                    </div>
                    <label className="mt-4 block">
                      <span className={labelClass}>الوصف</span>
                      <textarea className={fieldClass} rows={2} value={orderDescription} onChange={(e) => setOrderDescription(e.target.value)} placeholder="وصف محتويات الطلب..." />
                    </label>
                    <p className="mt-2 rounded-lg border border-amber-300/15 bg-amber-300/5 p-3 text-xs leading-6 text-amber-100/80">
                      <strong>تنبيه مهم:</strong> يرجى كتابة وصف دقيق لضمان التخزين المناسب وحفظ حقك في التعويض.
                    </p>
                  </section>

                  <section>
                    <div className="mb-3 flex items-center justify-between">
                      <h3 className="font-bold">المنتجات</h3>
                      <button type="button" onClick={addProduct} className="flex items-center gap-1 rounded-lg border border-[#DDBB82]/30 px-3 py-2 text-xs text-[#DDBB82]"><Plus size={14} /> إضافة عنصر</button>
                    </div>
                    <div className="space-y-3">
                      {products.map((product, index) => (
                        <div key={product.id} className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                          <div className="mb-3 flex items-center justify-between">
                            <span className="text-xs font-semibold text-[#DDBB82]">المنتج {index + 1}</span>
                            {products.length > 1 && <button type="button" onClick={() => removeProduct(product.id)} className="text-red-300" aria-label="حذف المنتج"><Trash2 size={16} /></button>}
                          </div>
                          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                            <label><span className={labelClass}>اسم المنتج *</span><input className={fieldClass} value={product.name} onChange={(e) => updateProduct(product.id, 'name', e.target.value)} placeholder="اسم المنتج" /></label>
                            <label><span className={labelClass}>الرمز الجمركي / الوصف</span><input className={fieldClass} value={product.customsCode} onChange={(e) => updateProduct(product.id, 'customsCode', e.target.value)} placeholder="الرمز أو الوصف" /></label>
                            <label><span className={labelClass}>SKU</span><input className={fieldClass} value={product.sku} onChange={(e) => updateProduct(product.id, 'sku', e.target.value)} placeholder="SKU" /></label>
                            <label><span className={labelClass}>الوزن (كجم)</span><input type="number" min="0" className={fieldClass} value={product.weight} onChange={(e) => updateProduct(product.id, 'weight', e.target.value)} placeholder="0.00" /></label>
                            <label><span className={labelClass}>الكمية *</span><input type="number" min="1" className={fieldClass} value={product.quantity} onChange={(e) => updateProduct(product.id, 'quantity', e.target.value)} /></label>
                            <label><span className={labelClass}>السعر (ر.س) *</span><input type="number" min="0" step="0.01" className={fieldClass} value={product.price} onChange={(e) => updateProduct(product.id, 'price', e.target.value)} placeholder="0.00" /></label>
                          </div>
                          <p className="mt-3 text-left text-xs text-white/50" dir="ltr">
                            الإجمالي: {(Math.max(0, Number(product.quantity) || 0) * Math.max(0, Number(product.price) || 0)).toFixed(2)} ر.س
                          </p>
                        </div>
                      ))}
                    </div>
                  </section>

                  <section>
                    <div className="mb-3 flex items-center justify-between">
                      <h3 className="font-bold">الطرود</h3>
                      <button type="button" onClick={addParcel} className="flex items-center gap-1 rounded-lg border border-[#DDBB82]/30 px-3 py-2 text-xs text-[#DDBB82]"><Plus size={14} /> إضافة طرد</button>
                    </div>
                    <p className="mb-3 rounded-lg border border-amber-300/15 bg-amber-300/5 p-3 text-xs leading-6 text-amber-100/80">
                      يرجى التأكد من أبعاد ووزن الطرد بدقة؛ قد يؤدي إدخال بيانات غير صحيحة إلى رسوم إضافية من شركة الشحن.
                    </p>
                    <div className="space-y-3">
                      {parcels.map((parcel, index) => (
                        <div key={parcel.id} className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                          <div className="mb-3 flex items-center justify-between">
                            <span className="text-xs font-semibold text-[#DDBB82]">الطرد {index + 1}</span>
                            {parcels.length > 1 && <button type="button" onClick={() => removeParcel(parcel.id)} className="text-red-300" aria-label="حذف الطرد"><Trash2 size={16} /></button>}
                          </div>
                          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                            <label><span className={labelClass}>نوع التغليف</span><select className={fieldClass} value={parcel.packageType} onChange={(e) => updateParcel(parcel.id, 'packageType', e.target.value)}><option value="">اختر نوع التغليف</option><option value="box">صندوق</option><option value="envelope">ظرف</option><option value="bag">كيس</option></select></label>
                            <label><span className={labelClass}>نوع الطرد</span><select className={fieldClass} value={parcel.parcelType} onChange={(e) => updateParcel(parcel.id, 'parcelType', e.target.value)}><option value="">اختر نوع الطرد</option><option value="regular">عادي</option><option value="fragile">قابل للكسر</option><option value="document">مستندات</option></select></label>
                            <label><span className={labelClass}>الطول (سم)</span><input type="number" min="0" className={fieldClass} value={parcel.length} onChange={(e) => updateParcel(parcel.id, 'length', e.target.value)} placeholder="0" /></label>
                            <label><span className={labelClass}>العرض (سم)</span><input type="number" min="0" className={fieldClass} value={parcel.width} onChange={(e) => updateParcel(parcel.id, 'width', e.target.value)} placeholder="0" /></label>
                            <label><span className={labelClass}>الارتفاع (سم)</span><input type="number" min="0" className={fieldClass} value={parcel.height} onChange={(e) => updateParcel(parcel.id, 'height', e.target.value)} placeholder="0" /></label>
                            <label><span className={labelClass}>الوزن (كجم) *</span><input type="number" min="0.01" step="0.01" className={fieldClass} value={parcel.weight} onChange={(e) => updateParcel(parcel.id, 'weight', e.target.value)} placeholder="0.00" /></label>
                          </div>
                        </div>
                      ))}
                    </div>
                  </section>

                  <section>
                    <div className="mb-3 flex items-center justify-between">
                      <h3 className="font-bold">المستودع (اختياري حالياً)</h3>
                      <button type="button" onClick={() => showFormNotice('ستتمكن من إضافة مستودعاتك وإدارتها بعد ربط بيانات المستودعات.', 'warning')} className="flex items-center gap-1 text-xs text-[#DDBB82]"><Plus size={14} /> أضف مستودع</button>
                    </div>
                    <select className={fieldClass} value={warehouse} onChange={(e) => setWarehouse(e.target.value)}>
                      <option value="">اختر المستودع</option>
                      <option value="default">المستودع الافتراضي (مؤقت للواجهة)</option>
                    </select>
                    <p className="mt-2 text-[11px] text-white/35">قائمة المستودعات الفعلية ستظهر بعد ربطها بقاعدة البيانات.</p>
                  </section>
                </div>
              )}
            </div>

            <div className="flex flex-col-reverse gap-3 border-t border-white/10 px-5 py-4 sm:flex-row sm:items-center sm:justify-between md:px-7">
              <button type="button" onClick={closeShipmentModal} className="rounded-xl border border-white/15 px-5 py-3 text-sm text-white/65 transition hover:bg-white/5">
                إلغاء
              </button>
              <div className="flex flex-col-reverse gap-3 sm:flex-row">
                {shipmentStep === 2 && (
                  <button type="button" onClick={() => { setShipmentStep(1); setFormNotice('') }} className="flex items-center justify-center gap-2 rounded-xl border border-white/15 px-5 py-3 text-sm text-white/75 transition hover:bg-white/5">
                    <ChevronRight size={16} /> الخطوة السابقة
                  </button>
                )}
                {shipmentStep === 1 ? (
                  <button type="button" onClick={goToOrderStep} className="flex items-center justify-center gap-2 rounded-xl bg-[#DDBB82] px-6 py-3 text-sm font-bold text-[#071D32] transition hover:bg-[#E8C997]">
                    الخطوة التالية <ChevronLeft size={16} />
                  </button>
                ) : (
                  <button type="button" onClick={prepareOrder} disabled={isSavingOrder} className="rounded-xl bg-[#DDBB82] px-6 py-3 text-sm font-bold text-[#071D32] transition hover:bg-[#E8C997] disabled:cursor-not-allowed disabled:opacity-60">
                    {isSavingOrder ? 'جارٍ حفظ الطلب...' : 'حفظ الطلب'}
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
