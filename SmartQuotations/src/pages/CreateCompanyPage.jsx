
import { useState } from 'react'
import { supabase } from '../lib/supabase'

export default function CreateCompanyPage({ onCreated }) {
  const [name, setName] = useState('')
  const [businessType, setBusinessType] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError('')

    try {
      const { data, error } = await supabase.rpc(
        'create_company_for_current_user',
        {
          p_name: name.trim(),
          p_business_type: businessType || null,
        }
      )

      if (error) throw error

      onCreated?.(data)
    } catch (err) {
      setError(err.message || 'تعذر إنشاء النشاط')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div dir="rtl" className="create-company-page">
      <form onSubmit={handleSubmit}>
        <h2>إنشاء نشاطك التجاري</h2>
        <p>أدخل بيانات نشاطك للبدء باستخدام النظام.</p>

        <label>اسم النشاط التجاري</label>
        <input
          value={name}
          onChange={e => setName(e.target.value)}
          required
          placeholder="مثال: مؤسسة الأعمال الحديثة"
        />

        <label>نوع النشاط (اختياري)</label>
        <input
          value={businessType}
          onChange={e => setBusinessType(e.target.value)}
          placeholder="مثال: تجارة، خدمات، مقاولات"
        />

        {error && <p className="auth-error">{error}</p>}

        <button type="submit" disabled={loading}>
          {loading ? 'جارٍ الإنشاء...' : 'إنشاء النشاط والبدء'}
        </button>
      </form>
    </div>
  )
}
