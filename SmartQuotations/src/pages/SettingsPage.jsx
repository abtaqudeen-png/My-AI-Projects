
import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import {
  SUPPORTED_CURRENCIES,
  DEFAULT_CURRENCY,
  DEFAULT_TAX_RATE,
} from '../lib/config'

export default function SettingsPage({ company }) {
  const [currency, setCurrency] = useState(DEFAULT_CURRENCY)
  const [taxRate, setTaxRate] = useState(DEFAULT_TAX_RATE)
  const [logoPath, setLogoPath] = useState('')
  const [logoPreview, setLogoPreview] = useState('')
  const [logoFile, setLogoFile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [message, setMessage] = useState('')

  useEffect(() => {
    async function loadSettings() {
      try {
        const { data: settings, error } = await supabase
          .from('company_settings')
          .select('currency, tax_rate')
          .eq('company_id', company.company_id)
          .maybeSingle()

        if (error) throw error

        if (settings) {
          setCurrency(settings.currency || DEFAULT_CURRENCY)
          setTaxRate(Number(settings.tax_rate ?? DEFAULT_TAX_RATE))
        }

        const { data: companyData, error: companyError } = await supabase
          .from('companies')
          .select('logo_url')
          .eq('id', company.company_id)
          .single()

        if (companyError) throw companyError

        if (companyData?.logo_url) {
          setLogoPath(companyData.logo_url)

          const { data, error: urlError } = await supabase.storage
            .from('company-documents')
            .createSignedUrl(companyData.logo_url, 60 * 60)

          if (!urlError) setLogoPreview(data.signedUrl)
        }
      } catch (error) {
        setMessage('تعذر تحميل الإعدادات: ' + error.message)
      } finally {
        setLoading(false)
      }
    }

    loadSettings()
  }, [company.company_id])

  function handleLogoChange(e) {
    const file = e.target.files?.[0]
    if (!file) return

    if (!['image/png', 'image/jpeg'].includes(file.type)) {
      setMessage('يرجى اختيار صورة PNG أو JPG.')
      return
    }

    if (file.size > 5 * 1024 * 1024) {
      setMessage('حجم الشعار يجب ألا يتجاوز 5 ميجابايت.')
      return
    }

    setLogoFile(file)
    setLogoPreview(URL.createObjectURL(file))
    setMessage('')
  }

  async function handleSave(e) {
    e.preventDefault()
    setSaving(true)
    setMessage('')

    let uploadedPath = ''

    try {
      if (logoFile) {
        setUploading(true)

        const extension = logoFile.type === 'image/png' ? 'png' : 'jpg'
        uploadedPath =
          `${company.company_id}/logos/${Date.now()}.${extension}`

        const { error: uploadError } = await supabase.storage
          .from('company-documents')
          .upload(uploadedPath, logoFile, {
            contentType: logoFile.type,
          })

        if (uploadError) throw uploadError

        const { error: companyError } = await supabase
          .from('companies')
          .update({ logo_url: uploadedPath })
          .eq('id', company.company_id)

        if (companyError) throw companyError

        if (logoPath) {
          await supabase.storage
            .from('company-documents')
            .remove([logoPath])
        }

        setLogoPath(uploadedPath)
        setLogoFile(null)
      }

      const { data: existing, error: readError } = await supabase
        .from('company_settings')
        .select('company_id')
        .eq('company_id', company.company_id)
        .maybeSingle()

      if (readError) throw readError

      const values = {
        company_id: company.company_id,
        currency,
        tax_rate: Number(taxRate),
      }

      const result = existing
        ? await supabase
            .from('company_settings')
            .update(values)
            .eq('company_id', company.company_id)
        : await supabase
            .from('company_settings')
            .insert(values)

      if (result.error) throw result.error

      if (uploadedPath) {
        const { data } = await supabase.storage
          .from('company-documents')
          .createSignedUrl(uploadedPath, 60 * 60)

        if (data) setLogoPreview(data.signedUrl)
      }

      setMessage('تم حفظ الإعدادات والشعار بنجاح.')
    } catch (error) {
      console.error(error)
      setMessage('تعذر حفظ الإعدادات: ' + error.message)
    } finally {
      setSaving(false)
      setUploading(false)
    }
  }

  if (loading) return <p>جارٍ تحميل الإعدادات...</p>

  return (
    <div className="settings-page" dir="rtl">
      <h1>إعدادات النشاط</h1>
      <p>إدارة بيانات النشاط والشعار والعملة والضريبة.</p>

      <form onSubmit={handleSave}>
        <section>
          <h3>شعار النشاط التجاري</h3>
          <p>سيظهر الشعار في منتصف ترويسة عروض الأسعار.</p>

          {logoPreview && (
            <div style={{ margin: '15px 0' }}>
              <img
                src={logoPreview}
                alt="شعار النشاط"
                style={{
                  width: 140,
                  height: 100,
                  objectFit: 'contain',
                  border: '1px solid #ddd',
                  borderRadius: 8,
                  padding: 8,
                }}
              />
            </div>
          )}

          <input
            type="file"
            accept="image/png,image/jpeg"
            onChange={handleLogoChange}
          />
        </section>

        <hr />

        <label>العملة الافتراضية</label>
        <select
          value={currency}
          onChange={e => setCurrency(e.target.value)}
        >
          {SUPPORTED_CURRENCIES.map(item => (
            <option key={item.code} value={item.code}>
              {item.name} ({item.code})
            </option>
          ))}
        </select>

        <label>نسبة الضريبة (%)</label>
        <input
          type="number"
          min="0"
          max="100"
          step="0.01"
          value={taxRate}
          onChange={e => setTaxRate(e.target.value)}
          required
        />

        <button type="submit" disabled={saving}>
          {saving
            ? uploading
              ? 'جارٍ رفع الشعار...'
              : 'جارٍ الحفظ...'
            : 'حفظ الإعدادات'}
        </button>
      </form>

      {message && <p role="status">{message}</p>}
    </div>
  )
}
