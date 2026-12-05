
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
  Download,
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
  { title: 'قيد التنفيذ', value: '0', icon: Clock, color: '#668B70' },
  { title: 'في الانتظار', value: '0', icon: AlertCircle, color: '#B4774C' },
  { title: 'في الطريق', value: '0', icon: Truck, color: '#3F7967' },
  { title: 'الشحنة معلقة', value: '0', icon: Package, color: '#C18A54' },
  { title: 'تم التسليم', value: '0', icon: CheckCircle2, color: '#4D8967' },
  { title: 'مُرتجع', value: '0', icon: RotateCcw, color: '#B4774C' },
  { title: 'ملغي', value: '0', icon: Ban, color: '#B96858' },
  { title: 'جميع الطلبات', value: '0', icon: PackageCheck, color: '#B4774C' },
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
  'w-full rounded-xl border border-[#E4DED1] bg-[#FFFEFA] px-3 py-3 text-sm text-[#25352E] outline-none transition placeholder:text-[#929A91] focus:border-[#668B70] focus:ring-2 focus:ring-[#DCE7DF]'

const labelClass = 'mb-2 block text-xs font-semibold text-[#34483D]'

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

  const [installPrompt, setInstallPrompt] = useState<any>(null)
  const [showIOSInstall, setShowIOSInstall] = useState(false)
  const [isAppInstalled, setIsAppInstalled] = useState(false)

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
  
    useEffect(() => {
    const isStandalone =
      window.matchMedia('(display-mode: standalone)').matches ||
      ('standalone' in navigator &&
        (navigator as Navigator & { standalone?: boolean }).standalone === true)

    setIsAppInstalled(isStandalone)

    const handleBeforeInstall = (event: Event) => {
      event.preventDefault()
      setInstallPrompt(event)
    }

    const handleInstalled = () => {
      setIsAppInstalled(true)
      setInstallPrompt(null)
      setShowIOSInstall(false)
    }

    const isIOS = /iphone|ipad|ipod/i.test(navigator.userAgent)

    if (isIOS && !isStandalone) {
      setShowIOSInstall(true)
    }

    window.addEventListener('beforeinstallprompt', handleBeforeInstall)
    window.addEventListener('appinstalled', handleInstalled)

    return () => {
      window.removeEventListener('beforeinstallprompt', handleBeforeInstall)
      window.removeEventListener('appinstalled', handleInstalled)
    }
  }, [])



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

  async function handleInstallApp() {
    if (installPrompt) {
      await installPrompt.prompt()

      const result = await installPrompt.userChoice

      if (result.outcome === 'accepted') {
        setInstallPrompt(null)
      }

      return
    }

    if (showIOSInstall) {
      alert('لتثبيت شحنتي على iPhone: اضغط على زر المشاركة في Safari، ثم اختر "إضافة إلى الشاشة الرئيسية".')
    }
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
      className="sf-shell min-h-screen bg-[#F4F2EB] text-[#25352E] antialiased"
      style={{ fontFamily: 'Alexandria, sans-serif' }}
    >

      <style>{`
        .sf-shell {
          --sf-forest: #174b3f;
          --sf-copper: #b4774c;
          --sf-line: rgba(23, 75, 63, .11);
          background:
            radial-gradient(ellipse at 8% 8%, rgba(180,119,76,.10), transparent 28rem),
            radial-gradient(ellipse at 92% 30%, rgba(23,75,63,.08), transparent 34rem),
            #f4f2eb;
          min-height: 100vh;
        }
        .sf-page { background: transparent !important; }
        .sf-header {
          background: rgba(250,249,244,.78) !important;
          border-color: rgba(23,75,63,.10) !important;
          box-shadow: 0 8px 32px rgba(27,48,39,.045);
          -webkit-backdrop-filter: blur(22px) saturate(145%);
          backdrop-filter: blur(22px) saturate(145%);
        }
        .sf-main { width: min(100%, 1600px); }
        .sf-nav-item { min-height: 40px; white-space: nowrap; }
        .sf-hero {
          isolation: isolate;
          background:
            radial-gradient(circle at 12% 15%, rgba(255,255,255,.16), transparent 18rem),
            linear-gradient(118deg, #123d34 0%, #174b3f 52%, #286454 100%) !important;
          border: 1px solid rgba(255,255,255,.18) !important;
          box-shadow: 0 22px 55px rgba(23,75,63,.17), inset 0 1px 0 rgba(255,255,255,.16);
        }
        .sf-hero:after {
          content: "";
          position: absolute;
          z-index: -1;
          width: 22rem; height: 22rem;
          left: -7rem; top: -13rem;
          border: 1px solid rgba(255,255,255,.13);
          border-radius: 50%;
          box-shadow: 0 0 0 2.5rem rgba(255,255,255,.025), 0 0 0 5rem rgba(255,255,255,.02);
          pointer-events: none;
        }
        .sf-surface {
          background: rgba(255,254,250,.76) !important;
          border-color: rgba(23,75,63,.12) !important;
          box-shadow: 0 12px 32px rgba(34,51,42,.045), inset 0 1px 0 rgba(255,255,255,.85);
          -webkit-backdrop-filter: blur(18px) saturate(130%);
          backdrop-filter: blur(18px) saturate(130%);
          transition: transform .28s ease, box-shadow .28s ease, border-color .28s ease;
        }
        .sf-surface:hover {
          transform: translateY(-3px);
          border-color: rgba(23,75,63,.24) !important;
          box-shadow: 0 18px 42px rgba(34,51,42,.085), inset 0 1px 0 rgba(255,255,255,.95);
        }
        .sf-action-grid > button,
        .sf-status-grid > div,
        .sf-support-grid > div,
        .sf-guide {
          position: relative;
          isolation: isolate;
          overflow: hidden;
          border-color: rgba(23,75,63,.12) !important;
          background: rgba(255,254,250,.78) !important;
          box-shadow: 0 10px 28px rgba(34,51,42,.045), inset 0 1px 0 rgba(255,255,255,.9);
          transition: transform .28s ease, box-shadow .28s ease, border-color .28s ease, background .28s ease;
        }
        .sf-action-grid > button:before,
        .sf-status-grid > div:before,
        .sf-support-grid > div:before {
          content: "";
          position: absolute;
          inset: 0;
          z-index: -1;
          background: linear-gradient(125deg, rgba(255,255,255,.45), transparent 52%);
          opacity: .7;
          pointer-events: none;
        }
        .sf-action-grid > button:not(:disabled):hover,
        .sf-status-grid > div:hover,
        .sf-support-grid > div:hover,
        .sf-guide:hover {
          transform: translateY(-4px);
          border-color: rgba(23,75,63,.24) !important;
          box-shadow: 0 20px 42px rgba(34,51,42,.09);
        }
        .sf-action-grid > button:disabled { opacity: 1; }
        .sf-wallet-grid { align-items: stretch; }
        .sf-modal-overlay { animation: sf-fade .2s ease both; }
        .sf-modal {
          position: relative;
          background: linear-gradient(135deg, rgba(248,252,248,.88), rgba(235,244,237,.76)) !important;
          border: 1px solid rgba(255,255,255,.72) !important;
          box-shadow: 0 30px 100px rgba(8,31,24,.34), inset 0 1px 0 rgba(255,255,255,.85);
          -webkit-backdrop-filter: blur(34px) saturate(165%);
          backdrop-filter: blur(34px) saturate(165%);
          animation: sf-rise .32s cubic-bezier(.2,.75,.25,1) both;
        }
        .sf-modal:before {
          content: "";
          position: absolute; inset: 0 0 auto; height: 1px;
          background: linear-gradient(90deg, transparent, rgba(255,255,255,.95), transparent);
          pointer-events: none;
        }
        .sf-modal-overlay {
          background: rgba(7,30,24,.62) !important;
          -webkit-backdrop-filter: blur(18px) saturate(125%);
          backdrop-filter: blur(18px) saturate(125%);
        }
        .sf-modal-body input, .sf-modal-body select, .sf-modal-body textarea {
          background: rgba(255,255,255,.58) !important;
          border-color: rgba(23,75,63,.16);
          -webkit-backdrop-filter: blur(10px);
          backdrop-filter: blur(10px);
        }
        .sf-network {
          position: relative; isolation: isolate; overflow: hidden;
          border: 1px solid rgba(255,255,255,.13);
          background:
            radial-gradient(ellipse at 18% 12%, rgba(65,133,105,.28), transparent 38%),
            radial-gradient(ellipse at 85% 85%, rgba(180,119,76,.13), transparent 34%),
            linear-gradient(125deg,#102f29,#17483d 58%,#12372f);
          box-shadow: 0 24px 60px rgba(12,48,38,.17), inset 0 1px 0 rgba(255,255,255,.10);
        }
        .sf-network-grid {
          background-image: linear-gradient(rgba(220,240,225,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(220,240,225,.045) 1px,transparent 1px);
          background-size: 32px 32px;
          mask-image: linear-gradient(90deg,transparent,#000 12%,#000 88%,transparent);
        }
        .sf-route { stroke-dasharray: 9 12; animation: sf-route-flow 18s linear infinite; }
        .sf-route-alt { animation-duration: 24s; animation-direction: reverse; }
        .sf-node { animation: sf-node-pulse 2.8s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
        .sf-node:nth-of-type(2n) { animation-delay: .8s; }
        .sf-moving-dot { filter: drop-shadow(0 0 7px rgba(232,190,137,.9)); }
        @keyframes sf-route-flow { to { stroke-dashoffset: -210; } }
        @keyframes sf-node-pulse { 0%,100% { opacity:.72; transform:scale(.88); } 50% { opacity:1; transform:scale(1.18); } }

        .sf-modal-body { min-height: 0; flex: 1 1 auto; overscroll-behavior: contain; }
        .sf-modal-body input, .sf-modal-body select, .sf-modal-body textarea {
          min-width: 0;
          max-width: 100%;
          color: #25352e;
          background-color: rgba(255,254,250,.92);
          border-color: rgba(23,75,63,.17);
          transition: border-color .2s ease, box-shadow .2s ease, background .2s ease;
        }
        .sf-modal-body input:focus, .sf-modal-body select:focus, .sf-modal-body textarea:focus {
          border-color: #668b70;
          box-shadow: 0 0 0 3px rgba(102,139,112,.13);
        }
        .sf-modal-body label { min-width: 0; }
        .sf-modal-body .text-amber-100\\/80 { color: #8b6335 !important; }
        .sf-modal-body .bg-amber-300\\/5 { background: rgba(196,145,72,.09) !important; }
        .sf-modal-body .border-amber-300\\/15 { border-color: rgba(196,145,72,.22) !important; }
        .sf-modal-body .text-rose-300 { color: #b64f4f !important; }
        .sf-modal-body .border-rose-400\\/80 { border-color: rgba(190,75,75,.7) !important; }
        .sf-modal-body .bg-\\[\\#F8F6EF\\] { background: rgba(244,242,235,.72) !important; }
        .sf-modal button, .sf-header button { -webkit-tap-highlight-color: transparent; }
        .sf-shell button:focus-visible { outline: 3px solid rgba(180,119,76,.38); outline-offset: 3px; }
        .sf-shell svg { flex-shrink: 0; }
        @keyframes sf-fade { from { opacity: 0; } to { opacity: 1; } }
        @keyframes sf-rise { from { opacity: 0; transform: translateY(14px) scale(.985); } to { opacity: 1; transform: translateY(0) scale(1); } }
        @media (max-width: 640px) {
          .sf-main { padding-left: 1rem; padding-right: 1rem; }
          .sf-hero { border-radius: 1.5rem !important; padding: 1.35rem !important; }
          .sf-action-grid > button, .sf-status-grid > div { min-width: 0; }
          .sf-modal-overlay { padding: .5rem !important; align-items: center; }
          .sf-modal { max-height: 96dvh !important; border-radius: 1.15rem !important; }
          .sf-modal-body { padding: 1rem !important; }
          .sf-modal-body .grid { min-width: 0; }
        }
        @media (prefers-reduced-motion: reduce) {
          .sf-shell *, .sf-shell *:before, .sf-shell *:after {
            animation-duration: .01ms !important;
            animation-iteration-count: 1 !important;
            scroll-behavior: auto !important;
            transition-duration: .01ms !important;
          }
        }
      `}</style>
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
              <p className="mt-1 text-xs leading-6 text-[#68736C]">{formNotice}</p>
            </div>
            <button
              type="button"
              onClick={() => setFormNotice('')}
              className="rounded-lg p-1.5 text-[#25352E]/55 transition hover:bg-[#ECE9DF] hover:text-[#25352E]"
              aria-label="إغلاق التنبيه"
            >
              <X size={17} />
            </button>
          </div>
        </div>
      )}
      <div className="sf-page min-h-screen bg-[#F4F2EB]">
        {/* شريط التنقل العلوي — هوية FLOW */}
        <header className="sf-header sticky top-0 z-40 border-b border-[#E6E1D6] bg-[#F4F2EB]/95 backdrop-blur-xl">
          <div className="mx-auto flex max-w-[1600px] items-center justify-between gap-4 px-4 py-3 md:px-8">
            <div className="flex shrink-0 items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#174B3F] text-[#F4F2EB] shadow-lg shadow-[#174B3F]/15">
                <Truck size={23} />
              </div>
              <div>
                <h1 className="text-xl font-black tracking-tight text-[#174B3F]">شحنتي</h1>
                <p className="text-[9px] font-bold tracking-[0.28em] text-[#B4774C]">SHAHNATI FLOW</p>
              </div>
            </div>

            <nav className="hidden items-center gap-1 xl:flex" aria-label="التنقل الرئيسي">
              {navigation.map((item) => {
                const Icon = item.icon
                return (
                  <div
                    key={item.title}
                    className={`sf-nav-item flex min-w-0 cursor-default items-center gap-2 rounded-full px-3 py-2 text-xs transition-all duration-300 ${
                      item.active
                        ? 'bg-[#174B3F] font-bold text-[#F8F6EF] shadow-md shadow-[#174B3F]/15'
                        : 'text-[#68736C] hover:bg-[#FFFEFA] hover:text-[#174B3F]'
                    }`}
                  >
                    <Icon size={15} />
                    <span>{item.title}</span>
                  </div>
                )
              })}
            </nav>

            <div className="flex shrink-0 items-center gap-2">
              <button
                type="button"
                onClick={() => setMobileMenuOpen((open) => !open)}
                className="rounded-xl border border-[#DED9CD] bg-[#FFFEFA] p-2.5 text-[#174B3F] xl:hidden"
                aria-label="فتح القائمة"
                aria-expanded={mobileMenuOpen}
              >
                {mobileMenuOpen ? <X size={19} /> : <Menu size={19} />}
              </button>
              <button
                type="button"
                className="hidden h-10 items-center gap-2 rounded-full border border-[#DED9CD] bg-[#FFFEFA] px-4 text-xs text-[#68736C] transition hover:border-[#174B3F]/30 sm:flex"
              >
                <Search size={15} />
                بحث
              </button>
              <button
                type="button"
                className="relative flex h-10 w-10 items-center justify-center rounded-full border border-[#DED9CD] bg-[#FFFEFA] text-[#174B3F]"
                aria-label="الإشعارات"
              >
                <Bell size={18} />
                <span className="absolute left-2 top-2 h-2 w-2 rounded-full bg-[#B4774C]" />
              </button>

                                          {!isAppInstalled && (installPrompt || showIOSInstall) && (
                <button
                  type="button"
                  onClick={handleInstallApp}
                  className="flex h-9 shrink-0 items-center justify-center gap-1.5 rounded-full border border-[#B4774C]/30 bg-[#F8F0E7] px-2.5 text-[11px] font-bold text-[#174B3F] shadow-sm transition-all hover:bg-[#F2E5D7] sm:h-10 sm:gap-2 sm:px-4 sm:text-xs"
                >
                  <Download size={15} />
                  <span>تثبيت</span>
                </button>
              )}

              <div className="hidden min-w-0 max-w-40 text-right sm:block">
                <p className="truncate text-xs font-bold text-[#25352E]">{displayName}</p>
                <p className="truncate text-[10px] text-[#7C877F]">{storeName || user?.email || 'حساب شحنتي'}</p>
              </div>
              <div
                title={displayName}
                aria-label={`المستخدم: ${displayName}`}
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#DCE7DF] font-black text-[#174B3F]"
              >
                {avatarInitial}
              </div>
              <button
                type="button"
                onClick={handleLogout}
                disabled={isLoggingOut}
                className="flex h-10 items-center justify-center gap-2 rounded-full border border-[#E8D8D0] bg-[#FBF5F1] px-3 text-xs font-semibold text-[#9A5943] transition hover:bg-[#F4E8E1] disabled:cursor-not-allowed disabled:opacity-50 sm:px-4"
                aria-label="تسجيل الخروج"
              >
                <LogOut size={16} />
                <span className="hidden sm:inline">{isLoggingOut ? 'جارٍ الخروج...' : 'خروج'}</span>
              </button>
            </div>
          </div>

          {mobileMenuOpen && (
            <div className="border-t border-[#E6E1D6] bg-[#FBFAF6] px-4 py-3 shadow-xl xl:hidden">
              <nav className="mx-auto grid max-w-[1600px] grid-cols-2 gap-2 sm:grid-cols-3" aria-label="قائمة الجوال">
                {navigation.map((item) => {
                  const Icon = item.icon
                  return (
                    <div
                      key={item.title}
                      className={`flex min-w-0 items-center gap-2 rounded-xl px-3 py-3 text-xs ${
                        item.active ? 'bg-[#174B3F] font-bold text-white' : 'bg-[#FFFEFA] text-[#68736C]'
                      }`}
                    >
                      <Icon size={16} />
                      <span>{item.title}</span>
                    </div>
                  )
                })}
                <div className="flex items-center gap-2 rounded-xl bg-[#FFFEFA] px-3 py-3 text-xs text-[#68736C]">
                  <Settings size={16} />
                  <span>الإعدادات</span>
                </div>
              </nav>
            </div>
          )}
        </header>

        <main className="sf-main mx-auto min-w-0 max-w-[1600px] px-4 py-6 md:px-8 md:py-9">
          {/* عنوان مساحة العمل */}
          <div className="mb-8 flex flex-col justify-between gap-3 border-b border-[#DED9CD] pb-5 sm:flex-row sm:items-end">
            <div>
              <p className="mb-2 text-[11px] font-bold tracking-[0.18em] text-[#B4774C]">مساحة العمل / OVERVIEW</p>
              <h2 className="text-2xl font-black tracking-tight text-[#20382F] md:text-3xl">الرئيسية</h2>
              <p className="mt-2 text-sm text-[#78827A]">أهلاً بك، {displayName}</p>
            </div>
            <div className="flex items-center gap-2 text-xs text-[#78827A]">
              <span className="h-2 w-2 rounded-full bg-[#668B70]" />
              مساحة التاجر جاهزة للعمل
            </div>
          </div>

          {/* بيانات التاجر */}
          <section className="sf-hero relative mb-8 flex flex-col justify-between gap-4 overflow-hidden rounded-[2rem] border border-[#174B3F]/10 bg-[#174B3F] p-6 text-[#F8F6EF] shadow-xl shadow-[#174B3F]/10 md:flex-row md:items-center md:p-9">
            <div>
              <p className="mb-2 text-sm font-semibold text-[#D9B58D]">
                مرحباً بك في شحنتي
              </p>

              <h2 className="mb-3 text-xl font-bold md:text-2xl">
                أهلاً بك في رحلتك مع شحنتي
              </h2>

              <p className="max-w-xl text-sm leading-7 text-[#E2E9E1]">
                شحن سلس في لمحة واحدة — تابع عملياتك وأدر شحناتك
                وحسّن تجربة التوصيل من مكان واحد.
              </p>
            </div>

            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl border border-white/15 bg-white/10 text-[#F4F2EB]">
              <Truck size={30} />
            </div>
          </section>

          {/* شبكة النقل البصرية المجردة */}
          <section className="sf-network mb-8 rounded-[1.8rem] p-5 text-white md:p-7">
            <div className="relative z-10 mb-4 flex flex-wrap items-end justify-between gap-3">
              <div>
                <p className="mb-2 text-[10px] font-bold tracking-[.22em] text-[#D9B58D]">SHAHNATI • LOGISTICS INTELLIGENCE</p>
                <h3 className="text-lg font-bold md:text-xl">منظومة الربط اللوجستي</h3>
                <p className="mt-1 text-xs text-white/55">شبكة بصرية ديناميكية — كل نقطة ومسار جزء من منظومة واحدة</p>
              </div>
              <div className="flex items-center gap-2 rounded-full border border-white/15 bg-white/[.08] px-3 py-2 text-[10px] text-white/75 backdrop-blur-xl">
                <span className="h-2 w-2 animate-pulse rounded-full bg-[#D9B58D]" />
                LIVE NETWORK
              </div>
            </div>
            <div className="sf-network-grid absolute inset-0 opacity-70" />
            <div className="relative z-10 overflow-hidden rounded-2xl border border-white/10 bg-[#061F1B]/45 px-1 py-2 shadow-[inset_0_0_55px_rgba(0,0,0,.28)] backdrop-blur-md">
              <svg viewBox="0 0 1000 390" role="img" aria-label="تصور تجريدي متحرك لشبكة لوجستية مترابطة دون أسماء أو تسميات" className="h-auto w-full">
                <defs>
                  <linearGradient id="sf-route-gradient" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stopColor="#D9B58D" stopOpacity=".12" />
                    <stop offset="48%" stopColor="#9DDDB8" stopOpacity=".9" />
                    <stop offset="100%" stopColor="#D9B58D" stopOpacity=".22" />
                  </linearGradient>
                  <linearGradient id="sf-route-hot" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#F1C99E" stopOpacity="0" />
                    <stop offset="50%" stopColor="#F1C99E" stopOpacity="1" />
                    <stop offset="100%" stopColor="#F1C99E" stopOpacity="0" />
                  </linearGradient>
                  <radialGradient id="sf-node-glow">
                    <stop offset="0%" stopColor="#F7D8B5" stopOpacity="1" />
                    <stop offset="45%" stopColor="#9DDDB8" stopOpacity=".45" />
                    <stop offset="100%" stopColor="#9DDDB8" stopOpacity="0" />
                  </radialGradient>
                  <filter id="sf-blur-glow" x="-200%" y="-200%" width="400%" height="400%">
                    <feGaussianBlur stdDeviation="5" />
                  </filter>
                </defs>

                {/* طبقات التضاريس والمسارات الثانوية */}
                <g fill="none" stroke="#9BCDB1" strokeOpacity=".12">
                  <path d="M-20 290 C120 190 145 55 315 65 S520 180 660 80 890 20 1030 105" strokeWidth="1.2"/>
                  <path d="M-30 330 C130 220 190 115 330 125 S530 235 690 135 875 75 1030 165" strokeWidth="1"/>
                  <path d="M-20 235 C120 140 210 15 365 35 S565 145 710 55 900 5 1020 65" strokeWidth=".8"/>
                  <path d="M20 390 C180 270 250 220 390 245 S600 345 760 250 920 210 1020 260" strokeWidth="1"/>
                  <path d="M85 -20 C170 100 240 150 370 175 S590 160 720 265 900 340 980 410" strokeWidth=".8"/>
                </g>

                {/* شبكة الربط الأساسية */}
                <g fill="none" stroke="url(#sf-route-gradient)" strokeLinecap="round">
                  <path d="M55 230 Q145 80 260 135 T475 95 T700 145 T945 70" strokeWidth="2.5" className="sf-route"/>
                  <path d="M70 335 Q190 250 260 135 T500 275 T730 225 T945 70" strokeWidth="2" className="sf-route sf-route-alt"/>
                  <path d="M55 230 Q170 315 330 330 T570 300 T790 340 T945 70" strokeWidth="1.7" className="sf-route"/>
                  <path d="M260 135 Q350 25 475 95 T700 145 Q820 175 945 70" strokeWidth="1.4" className="sf-route sf-route-alt"/>
                  <path d="M145 70 Q250 205 390 205 T610 185 T850 275" strokeWidth="1.5" className="sf-route"/>
                  <path d="M145 70 Q235 25 350 45 T570 65 T790 30" strokeWidth="1.1" className="sf-route sf-route-alt"/>
                  <path d="M330 330 Q370 210 475 95 M500 275 Q535 180 700 145 M610 185 Q690 265 850 275 M390 205 Q450 315 570 300" strokeWidth="1.1" opacity=".7"/>
                </g>

                {/* مسارات ضوئية دقيقة */}
                <g fill="none" stroke="#D8B58E" strokeWidth="1" strokeOpacity=".65">
                  <path d="M55 230 Q145 80 260 135 T475 95 T700 145 T945 70" strokeDasharray="2 18" className="sf-route"/>
                  <path d="M70 335 Q190 250 260 135 T500 275 T730 225 T945 70" strokeDasharray="1 15" className="sf-route sf-route-alt"/>
                </g>

                {/* نقاط الشبكة — بلا تسميات */}
                {[
                  [55,230,8],[145,70,5],[175,285,4],[260,135,10],[330,330,6],
                  [390,205,5],[475,95,9],[500,275,6],[570,300,4],[610,185,7],
                  [700,145,11],[730,225,5],[790,30,4],[850,275,7],[945,70,9],
                  [905,190,4],[105,155,3],[350,45,4],[430,350,3],[650,55,4],
                  [810,115,4],[920,330,3],[225,350,3],[545,35,3],[760,350,4]
                ].map(([x,y,r],i) => (
                  <g key={`node-${i}`}>
                    <circle cx={x} cy={y} r={r*3.1} fill="url(#sf-node-glow)" opacity=".65" filter="url(#sf-blur-glow)" />
                    <circle cx={x} cy={y} r={r} fill={i%4===0 ? "#F1C99E" : "#A8D9B8"} className="sf-node"/>
                    <circle cx={x} cy={y} r={r+6} fill="none" stroke={i%4===0 ? "#F1C99E" : "#A8D9B8"} strokeOpacity=".28" />
                    {r>=8 && <circle cx={x} cy={y} r={r+13} fill="none" stroke="#D9B58D" strokeOpacity=".18" strokeDasharray="2 5" />}
                  </g>
                ))}

                {/* نبضات متحركة على عدة مسارات */}
                <circle r="4.5" fill="#FFF0D9" className="sf-moving-dot">
                  <animateMotion dur="7s" repeatCount="indefinite" path="M55 230 Q145 80 260 135 T475 95 T700 145 T945 70"/>
                </circle>
                <circle r="3.5" fill="#9FE0B6" className="sf-moving-dot">
                  <animateMotion dur="10s" begin="-3s" repeatCount="indefinite" path="M70 335 Q190 250 260 135 T500 275 T730 225 T945 70"/>
                </circle>
                <circle r="3" fill="#F1C99E" className="sf-moving-dot">
                  <animateMotion dur="12s" begin="-6s" repeatCount="indefinite" path="M145 70 Q250 205 390 205 T610 185 T850 275"/>
                </circle>
                <circle r="2.5" fill="#C5F1D2" className="sf-moving-dot">
                  <animateMotion dur="8.5s" begin="-2s" repeatCount="indefinite" path="M330 330 Q370 210 475 95 T700 145 Q820 175 945 70"/>
                </circle>
              </svg>
            </div>
            <div className="relative z-10 mt-3 flex flex-wrap items-center justify-between gap-2 text-[10px] text-white/50">
              <span>تصور بصري تجريدي لحركة البيانات والشحنات</span>
              <span className="flex items-center gap-2"><span className="h-1.5 w-1.5 rounded-full bg-[#F1C99E]" /> نقاط ومسارات مترابطة</span>
            </div>
          </section>

          {/* نقاط الولاء والمحفظة */}
          <section className="sf-wallet-grid mb-8 grid grid-cols-1 gap-4 xl:grid-cols-2">

            <div className="sf-surface relative overflow-hidden rounded-2xl border border-[#E4DED1] bg-[#FFFEFA] p-5 md:p-6">
              <div className="absolute -left-8 -top-8 h-32 w-32 rounded-full bg-[#174B3F]/5" />

              <div className="relative flex items-start justify-between gap-3">
                <div>
                  <div className="mb-3 flex items-center gap-2 text-[#174B3F]">
                    <Gift size={20} />
                    <span className="text-sm font-semibold">
                      نقاط الولاء
                    </span>
                  </div>

                  <h3 className="mb-2 text-lg font-bold">
                    اكسب نقاط XP مع شحنتي
                  </h3>

                  <p className="text-xs leading-6 text-[#7C877F]">
                    اجمع النقاط واستفد منها في المكافآت والعروض.
                  </p>
                </div>

                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-[#174B3F]/10 text-[#174B3F]">
                  <Sparkles size={24} />
                </div>
              </div>

              <div className="relative mt-5 flex items-end justify-between border-t border-[#E4DED1] pt-4">
                <div>
                  <p className="mb-1 text-xs text-[#7C877F]">
                    رصيد نقاطك
                  </p>
                  <p className="text-3xl font-bold text-[#174B3F]" dir="ltr">
                    0 <span className="text-sm">XP</span>
                  </p>
                </div>

                <span className="rounded-lg bg-[#ECE9DF] px-3 py-2 text-xs text-[#7C877F]">
                  المكافآت قريباً
                </span>
              </div>
            </div>

            <div className="sf-surface rounded-2xl border border-[#E4DED1] bg-[#FFFEFA] p-5 md:p-6">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="mb-3 flex items-center gap-2 text-[#174B3F]">
                    <Wallet size={20} />
                    <span className="text-sm font-semibold">
                      المحفظة المالية
                    </span>
                  </div>

                  <p className="mb-2 text-sm text-[#7C877F]">
                    رصيد المحفظة
                  </p>

                  <h3 className="text-3xl font-bold" dir="ltr">
                    0.00 <span className="text-base text-[#68736C]">ر.س</span>
                  </h3>
                </div>

                <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#174B3F]/10 text-[#174B3F]">
                  <CreditCard size={24} />
                </div>
              </div>

              <div className="mt-5 flex items-center justify-between border-t border-[#E4DED1] pt-4">
                <p className="text-xs text-[#7C877F]">
                  رصيدك المتاح لإدارة عمليات الشحن
                </p>

                <button
                  type="button"
                  className="flex items-center gap-2 rounded-xl bg-[#174B3F] px-4 py-2.5 text-xs font-bold text-[#F8F6EF] transition hover:bg-[#103A31]"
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
                <p className="mt-2 text-xs text-[#7C877F]">
                  اختصارات تساعدك على بدء العمل
                </p>
              </div>
            </div>

            <div className="sf-action-grid grid grid-cols-1 gap-4 md:grid-cols-3">
              {quickActions.map((action) => {
                const Icon = action.icon

                return (
                  <button
                    type="button"
                    key={action.title}
                    onClick={action.title === 'إنشاء شحنة' ? openShipmentModal : undefined}
                    disabled={action.title !== 'إنشاء شحنة'}
                    className="group w-full rounded-2xl border border-[#E4DED1] bg-[#FFFEFA] p-5 text-right transition hover:border-indigo-100/40 hover:bg-[#EEF2EC] disabled:cursor-default"
                    aria-label={action.title}
                  >
                    <div className="mb-5 flex items-center justify-between">
                      <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#174B3F]/10 text-[#174B3F]">
                        <Icon size={24} />
                      </div>

                      <ChevronLeft
                        size={19}
                        className="text-[#929A91] transition group-hover:-translate-x-1 group-hover:text-[#174B3F]"
                      />
                    </div>

                    <h4 className="mb-2 font-bold">
                      {action.title}
                    </h4>

                    <p className="text-xs leading-6 text-[#7C877F]">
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
                <p className="mt-2 text-xs text-[#7C877F]">
                  تابع حالة جميع طلباتك وشحناتك
                </p>
              </div>

              <div className="rounded-lg border border-[#E4DED1] bg-[#ECE9DF] px-3 py-2 text-xs text-[#68736C]">
                الفترة الحالية
              </div>
            </div>

            <div className="sf-status-grid grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
              {shipmentStatuses.map((status) => {
                const Icon = status.icon

                return (
                  <div
                    key={status.title}
                    className="rounded-[1.5rem] border border-[#E4DED1] bg-[#FFFEFA] p-5 shadow-sm transition duration-300 hover:-translate-y-1 hover:border-[#B8C8BA] hover:shadow-lg"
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

                    <div className="flex items-center justify-between border-t border-[#E4DED1] pt-3">
                      <span className="text-xs text-[#7C877F]">
                        عرض التفاصيل
                      </span>

                      <ArrowLeft size={15} className="text-[#174B3F]" />
                    </div>
                  </div>
                )
              })}
            </div>
          </section>

          {/* الدعم وحجز الموعد */}
          <section className="sf-support-grid mb-8 grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-2xl border border-[#E4DED1] bg-[#FFFEFA] p-5 md:p-6">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-[#174B3F]/10 text-[#174B3F]">
                <Headphones size={24} />
              </div>

              <h3 className="mb-2 font-bold">تحتاج إلى مساعدة؟</h3>

              <p className="mb-5 text-xs leading-6 text-[#7C877F]">
                تواصل مع فريق دعم شحنتي لمساعدتك والإجابة عن استفساراتك.
              </p>

              <button
                type="button"
                className="flex items-center gap-2 text-sm font-semibold text-[#174B3F]"
              >
                تواصل مع الدعم
                <ArrowLeft size={16} />
              </button>
            </div>

            <div className="rounded-2xl border border-[#E4DED1] bg-[#FFFEFA] p-5 md:p-6">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-[#174B3F]/10 text-[#174B3F]">
                <CalendarDays size={24} />
              </div>

              <h3 className="mb-2 font-bold">احجز موعداً</h3>

              <p className="mb-5 text-xs leading-6 text-[#7C877F]">
                احجز موعداً مع فريقنا للحصول على الإعداد والتدريب.
              </p>

              <button
                type="button"
                className="flex items-center gap-2 text-sm font-semibold text-[#174B3F]"
              >
                احجز موعداً
                <ArrowLeft size={16} />
              </button>
            </div>
          </section>

          {/* دليل الاستخدام */}
          <section className="sf-guide mb-6 flex flex-col justify-between gap-4 rounded-2xl border border-[#E4DED1] bg-gradient-to-l from-white to-slate-50 p-5 md:flex-row md:items-center md:p-6">
            <div className="flex items-center gap-4">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-[#174B3F]/10 text-[#174B3F]">
                <BookOpen size={24} />
              </div>

              <div>
                <h3 className="mb-2 font-bold">
                  تعرّف على شحنتي
                </h3>
                <p className="text-xs leading-6 text-[#7C877F]">
                  اطلع على دليل الاستخدام وتعرّف على خدمات المنصة.
                </p>
              </div>
            </div>

            <button
              type="button"
              className="flex items-center justify-center gap-2 rounded-xl border border-[#D8E2D9] px-5 py-3 text-xs font-semibold text-[#174B3F]"
            >
              دليل الاستخدام
              <ArrowLeft size={16} />
            </button>
          </section>

          {/* التذييل */}
          <footer className="border-t border-[#E4DED1] pt-5 text-center text-[11px] text-[#929A91]">
            © 2026 SHAHNATI — جميع الحقوق محفوظة
          </footer>
        </main>
      </div>

      {shipmentModalOpen && (
        <div
          className="sf-modal-overlay fixed inset-0 z-[100] flex items-center justify-center bg-[#20382F]/55 p-3 backdrop-blur-md md:p-6"
          role="dialog"
          aria-modal="true"
          aria-labelledby="shipment-modal-title"
        >
          <div className="sf-modal flex max-h-[94vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-[#E4DED1] bg-[#FFFEFA] shadow-2xl">
            <div className="flex items-center justify-between border-b border-[#E4DED1] px-5 py-4 md:px-7">
              <div>
                <h2 id="shipment-modal-title" className="text-lg font-bold text-[#174B3F]">
                  إنشاء شحنة جديدة
                </h2>
                <p className="mt-1 text-xs text-[#7C877F]">
                  الخطوة {shipmentStep} من 2 — {shipmentStep === 1 ? 'معلومات المستلم' : 'معلومات الطلب'}
                </p>
              </div>
              <button
                type="button"
                onClick={closeShipmentModal}
                className="rounded-lg p-2 text-[#68736C] transition hover:bg-[#ECE9DF] hover:text-[#25352E]"
                aria-label="إغلاق نافذة إنشاء الشحنة"
              >
                <X size={21} />
              </button>
            </div>

            <div className="flex gap-2 px-5 pt-4 md:px-7">
              <div className={`h-1.5 flex-1 rounded-full ${shipmentStep >= 1 ? 'bg-[#174B3F]' : 'bg-[#FFFEFA]/10'}`} />
              <div className={`h-1.5 flex-1 rounded-full ${shipmentStep === 2 ? 'bg-[#174B3F]' : 'bg-[#FFFEFA]/10'}`} />
            </div>

            <div className="sf-modal-body overflow-y-auto px-5 py-5 md:px-7">
                      {shipmentStep === 1 ? (
                <div className="space-y-5">
                  <div>
                    <h3 className="mb-1 font-bold">معلومات المستلم</h3>
                    <p className="text-xs text-[#7C877F]">أدخل بيانات الشخص الذي ستصل إليه الشحنة.</p>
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
                        <span className="flex shrink-0 items-center rounded-xl border border-[#E4DED1] bg-[#ECE9DF] px-3 text-sm text-[#25352E]/70" dir="ltr">🇸🇦 +966</span>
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

                  <div className="rounded-xl border border-[#E4DED1] bg-[#F8F6EF] p-4">
                    <div className="mb-3 flex items-center justify-between gap-3">
                      <div>
                        <p className="text-sm font-semibold">العنوان من الخريطة</p>
                        <p className="mt-1 text-xs text-[#7C877F]">ابحث بالعنوان أو حدّد نقطة على الخريطة</p>
                      </div>
                      <button type="button" onClick={() => setMapVisible((v) => !v)} className="flex shrink-0 items-center gap-2 rounded-lg border border-[#D8E2D9] px-3 py-2 text-xs font-semibold text-[#174B3F]">
                        <MapPin size={15} /> {mapVisible ? 'إخفاء الخريطة' : 'إظهار الخريطة'}
                      </button>
                    </div>
                    {mapVisible && (
                      <div className="flex min-h-36 items-center justify-center rounded-lg border border-dashed border-[#E4DED1] bg-[#F8F6EF] p-4 text-center text-xs text-[#7C877F]">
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
                          <button type="button" onClick={() => setOrderNumber(`SH-${Date.now().toString().slice(-8)}`)} className="shrink-0 rounded-xl bg-[#174B3F] px-3 text-xs font-bold text-[#F8F6EF]">توليد</button>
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
                      <button type="button" onClick={addProduct} className="flex items-center gap-1 rounded-lg border border-[#D8E2D9] px-3 py-2 text-xs text-[#174B3F]"><Plus size={14} /> إضافة عنصر</button>
                    </div>
                    <div className="space-y-3">
                      {products.map((product, index) => (
                        <div key={product.id} className="rounded-xl border border-[#E4DED1] bg-[#F8F6EF] p-4">
                          <div className="mb-3 flex items-center justify-between">
                            <span className="text-xs font-semibold text-[#174B3F]">المنتج {index + 1}</span>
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
                          <p className="mt-3 text-left text-xs text-[#7C877F]" dir="ltr">
                            الإجمالي: {(Math.max(0, Number(product.quantity) || 0) * Math.max(0, Number(product.price) || 0)).toFixed(2)} ر.س
                          </p>
                        </div>
                      ))}
                    </div>
                  </section>

                  <section>
                    <div className="mb-3 flex items-center justify-between">
                      <h3 className="font-bold">الطرود</h3>
                      <button type="button" onClick={addParcel} className="flex items-center gap-1 rounded-lg border border-[#D8E2D9] px-3 py-2 text-xs text-[#174B3F]"><Plus size={14} /> إضافة طرد</button>
                    </div>
                    <p className="mb-3 rounded-lg border border-amber-300/15 bg-amber-300/5 p-3 text-xs leading-6 text-amber-100/80">
                      يرجى التأكد من أبعاد ووزن الطرد بدقة؛ قد يؤدي إدخال بيانات غير صحيحة إلى رسوم إضافية من شركة الشحن.
                    </p>
                    <div className="space-y-3">
                      {parcels.map((parcel, index) => (
                        <div key={parcel.id} className="rounded-xl border border-[#E4DED1] bg-[#F8F6EF] p-4">
                          <div className="mb-3 flex items-center justify-between">
                            <span className="text-xs font-semibold text-[#174B3F]">الطرد {index + 1}</span>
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
                      <button type="button" onClick={() => showFormNotice('ستتمكن من إضافة مستودعاتك وإدارتها بعد ربط بيانات المستودعات.', 'warning')} className="flex items-center gap-1 text-xs text-[#174B3F]"><Plus size={14} /> أضف مستودع</button>
                    </div>
                    <select className={fieldClass} value={warehouse} onChange={(e) => setWarehouse(e.target.value)}>
                      <option value="">اختر المستودع</option>
                      <option value="default">المستودع الافتراضي (مؤقت للواجهة)</option>
                    </select>
                    <p className="mt-2 text-[11px] text-[#929A91]">قائمة المستودعات الفعلية ستظهر بعد ربطها بقاعدة البيانات.</p>
                  </section>
                </div>
              )}
            </div>

            <div className="flex flex-col-reverse gap-3 border-t border-[#E4DED1] px-5 py-4 sm:flex-row sm:items-center sm:justify-between md:px-7">
              <button type="button" onClick={closeShipmentModal} className="rounded-xl border border-[#E4DED1] px-5 py-3 text-sm text-[#68736C] transition hover:bg-[#ECE9DF]">
                إلغاء
              </button>
              <div className="flex flex-col-reverse gap-3 sm:flex-row">
                {shipmentStep === 2 && (
                  <button type="button" onClick={() => { setShipmentStep(1); setFormNotice('') }} className="flex items-center justify-center gap-2 rounded-xl border border-[#E4DED1] px-5 py-3 text-sm text-[#68736C] transition hover:bg-[#ECE9DF]">
                    <ChevronRight size={16} /> الخطوة السابقة
                  </button>
                )}
                {shipmentStep === 1 ? (
                  <button type="button" onClick={goToOrderStep} className="flex items-center justify-center gap-2 rounded-xl bg-[#174B3F] px-6 py-3 text-sm font-bold text-[#F8F6EF] transition hover:bg-[#103A31]">
                    الخطوة التالية <ChevronLeft size={16} />
                  </button>
                ) : (
                  <button type="button" onClick={prepareOrder} disabled={isSavingOrder} className="rounded-xl bg-[#174B3F] px-6 py-3 text-sm font-bold text-[#F8F6EF] transition hover:bg-[#103A31] disabled:cursor-not-allowed disabled:opacity-60">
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
