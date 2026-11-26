
import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import { Plus, Pencil, X, Package } from 'lucide-react'
import './ProductsPage.css'
import { getCurrencySymbol } from '../lib/config'

const emptyForm = {
  name: '',
  description: '',
  category: '',
  unit: 'قطعة',
  selling_price: '',
}

const unitGroups = [
  {
    label: 'العدد',
    units: ['قطعة', 'حبة', 'وحدة', 'طقم', 'مجموعة'],
  },
  {
    label: 'الزمن',
    units: ['ساعة', 'يوم', 'أسبوع', 'شهر', 'سنة'],
  },
  {
    label: 'القياسات',
    units: ['متر', 'متر مربع', 'متر مكعب', 'كيلومتر'],
  },
  {
    label: 'الوزن',
    units: ['جرام', 'كيلوجرام', 'طن'],
  },
  {
    label: 'السوائل',
    units: ['مل', 'لتر'],
  },
  {
    label: 'التعبئة',
    units: ['علبة', 'صندوق', 'كرتون', 'عبوة', 'باقة'],
  },
  {
    label: 'الخدمات',
    units: ['خدمة', 'زيارة', 'رحلة', 'مشروع', 'اشتراك'],
  },
]

export default function ProductsPage({ company }) {
  const [products, setProducts] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [editingId, setEditingId] = useState(null)
  const [showForm, setShowForm] = useState(false)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [currency, setCurrency] = useState('SAR')
  const currencySymbol = getCurrencySymbol(currency)



  async function loadProducts() {
    setLoading(true)
    setError('')

    const { data, error } = await supabase
      .from('products')
      .select('*')
      .eq('company_id', company.company_id)
      .eq('is_active', true)
      .order('created_at', { ascending: false })

    if (error) {
      console.error('Products loading error:', error)
      setError('تعذر تحميل المنتجات. حاول تحديث الصفحة.')
    } else {
      setProducts(data || [])
    }

    setLoading(false)
  }

useEffect(() => {
  async function loadCurrency() {
    const { data, error } = await supabase
      .from('company_settings')
      .select('currency')
      .eq('company_id', company.company_id)
      .maybeSingle()

    if (!error && data?.currency) {
      setCurrency(data.currency)
    }
  }

  loadCurrency()
}, [company.company_id])


  useEffect(() => {
    loadProducts()
  }, [company.company_id])

  function openForm(product = null) {
    setEditingId(product?.id || null)

    setForm(product ? {
      name: product.name,
      description: product.description || '',
      category: product.category || '',
      unit: product.unit || 'قطعة',
      selling_price: product.selling_price,
    } : { ...emptyForm })

    setError('')
    setShowForm(true)
  }

  async function handleSave(e) {
    e.preventDefault()
    setSaving(true)
    setError('')

    const payload = {
      ...form,
      name: form.name.trim(),
      selling_price: Number(form.selling_price),
      company_id: company.company_id,
    }

    const result = editingId
      ? await supabase
          .from('products')
          .update(payload)
          .eq('id', editingId)
          .eq('company_id', company.company_id)
      : await supabase
          .from('products')
          .insert(payload)

    if (result.error) {
      console.error('Product saving error:', result.error)
      setError('تعذر حفظ المنتج. تحقق من البيانات والصلاحيات.')
    } else {
      setShowForm(false)
      setForm({ ...emptyForm })
      setEditingId(null)
      await loadProducts()
    }

    setSaving(false)
  }

  async function deactivateProduct(id) {
    if (!window.confirm('هل تريد إيقاف هذا المنتج؟')) return

    const { error } = await supabase
      .from('products')
      .update({ is_active: false })
      .eq('id', id)
      .eq('company_id', company.company_id)

    if (error) {
      console.error('Product deactivation error:', error)
      setError('تعذر إيقاف المنتج.')
    } else {
      await loadProducts()
    }
  }

  return (
    <div className="products-page">
      <div className="products-heading">
        <div>
          <h1>منتجاتي</h1>
          <p>إدارة المنتجات والخدمات والأسعار الخاصة بنشاطك.</p>
        </div>

        <button onClick={() => openForm()}>
          <Plus size={18} />
          إضافة منتج
        </button>
      </div>

      {error && <p className="products-error">{error}</p>}

      {showForm && (
        <form className="product-form" onSubmit={handleSave}>
          <h2>{editingId ? 'تعديل المنتج' : 'إضافة منتج جديد'}</h2>

          <label>
            اسم المنتج أو الخدمة *
            <input
              required
              value={form.name}
              onChange={e =>
                setForm({ ...form, name: e.target.value })
              }
              placeholder="مثال: تصميم شعار"
            />
          </label>

          <label>
            التصنيف
            <input
              value={form.category}
              onChange={e =>
                setForm({ ...form, category: e.target.value })
              }
              placeholder="مثال: خدمات تصميم"
            />
          </label>

          <label>
            الوصف
            <textarea
              value={form.description}
              onChange={e =>
                setForm({ ...form, description: e.target.value })
              }
              placeholder="وصف مختصر للمنتج أو الخدمة"
            />
          </label>

          <label>
            الوحدة *
            <select
              required
              value={form.unit}
              onChange={e =>
                setForm({ ...form, unit: e.target.value })
              }
            >
              {unitGroups.map(group => (
                <optgroup key={group.label} label={group.label}>
                  {group.units.map(unit => (
                    <option key={unit} value={unit}>
                      {unit}
                    </option>
                  ))}
                </optgroup>
              ))}
            </select>
          </label>

          <label>
           سعر الوحدة ({currencySymbol}) *
            <input
              type="number"
              min="0"
              step="0.01"
              required
              value={form.selling_price}
              onChange={e =>
                setForm({ ...form, selling_price: e.target.value })
              }
              placeholder="0.00"
            />
          </label>

          <div className="product-form-actions">
            <button type="submit" disabled={saving}>
              {saving ? 'جارٍ الحفظ...' : 'حفظ المنتج'}
            </button>

            <button
              type="button"
              onClick={() => {
                setShowForm(false)
                setForm({ ...emptyForm })
                setEditingId(null)
                setError('')
              }}
            >
              إلغاء
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <p>جارٍ تحميل المنتجات...</p>
      ) : products.length === 0 ? (
        <div className="products-empty">
          <Package size={38} />
          <h3>لا توجد منتجات بعد</h3>
          <p>أضف منتجات نشاطك لتستخدمها في عروض الأسعار.</p>
        </div>
      ) : (
        <div className="products-list">
          {products.map(product => (
            <article className="product-card" key={product.id}>
              <div>
                <h3>{product.name}</h3>
                <p>{product.category || 'بدون تصنيف'}</p>
                <strong>
                  {Number(product.selling_price).toFixed(2)} {currencySymbol} / {product.unit}
                </strong>
              </div>

              <div className="product-actions">
                <button
                  onClick={() => openForm(product)}
                  aria-label="تعديل"
                  title="تعديل"
                >
                  <Pencil size={18} />
                </button>

                <button
                  onClick={() => deactivateProduct(product.id)}
                  aria-label="إيقاف المنتج"
                  title="إيقاف المنتج"
                >
                  <X size={18} />
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
