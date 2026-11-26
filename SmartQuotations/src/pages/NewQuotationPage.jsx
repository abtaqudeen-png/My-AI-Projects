
import { useState, useEffect, useRef } from 'react'
import { FileText, Upload, Sparkles, X } from 'lucide-react'
import './NewQuotationPage.css'
import QuotationItemsTable from '../components/QuotationItemsTable'
import QuotationDocument from '../components/QuotationDocument'
import { supabase } from '../lib/supabase'

import html2pdf from 'html2pdf.js'

import { calculateQuotation } from '../services/quotationCalculator'
import {
  SUPPORTED_CURRENCIES,
  DEFAULT_CURRENCY,
  DEFAULT_TAX_RATE,
} from '../lib/config'

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

export default function NewQuotationPage({ company }) {
  const [request, setRequest] = useState('')
  const [file, setFile] = useState(null)
  const [customerName, setCustomerName] = useState('')

  const [pdfGenerating, setPdfGenerating] = useState(false)
  const [pdfError, setPdfError] = useState('')
  const [pdfReady, setPdfReady] = useState(false)
  const pdfGenerationStarted = useRef(null)

  const [products, setProducts] = useState([])
  const [items, setItems] = useState([])
  const [productsLoading, setProductsLoading] = useState(true)

  const [currency, setCurrency] = useState(DEFAULT_CURRENCY)
  const [taxRate, setTaxRate] = useState(DEFAULT_TAX_RATE)
  const [discountAmount, setDiscountAmount] = useState(0)

  const [analyzing, setAnalyzing] = useState(false)
  const [analysisError, setAnalysisError] = useState('')
  const [analysisMessage, setAnalysisMessage] = useState('')
  const [needsReview, setNeedsReview] = useState(false)
  const [pdfPath, setPdfPath] = useState('')
  const [pdfRetryCount, setPdfRetryCount] = useState(0)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [savedQuotation, setSavedQuotation] = useState(null)
  const [savedItems, setSavedItems] = useState([])

  const documentRef = useRef(null)
  const [companyLogoUrl, setCompanyLogoUrl] = useState('')
  const [logoLoading, setLogoLoading] = useState(true)

  useEffect(() => {
    if (!company?.company_id) {
      setProductsLoading(false)
      return
    }

    async function loadData() {
      const [productsResult, settingsResult] = await Promise.all([
        supabase
          .from('products')
          .select('*')
          .eq('company_id', company.company_id)
          .eq('is_active', true)
          .order('name'),

        supabase
          .from('company_settings')
          .select('currency, tax_rate, default_discount')
          .eq('company_id', company.company_id)
          .maybeSingle(),
      ])

      if (productsResult.error) {
        console.error('Products loading error:', productsResult.error)
      } else {
        setProducts(productsResult.data || [])
      }

      if (settingsResult.error) {
        console.error('Settings loading error:', settingsResult.error)
      } else if (settingsResult.data) {
        setCurrency(settingsResult.data.currency || DEFAULT_CURRENCY)
        setTaxRate(Number(settingsResult.data.tax_rate ?? DEFAULT_TAX_RATE))
        setDiscountAmount(Number(settingsResult.data.default_discount ?? 0))
      }

      setProductsLoading(false)
    }

    loadData()
  }, [company?.company_id])

  // تحميل شعار النشاط
  useEffect(() => {
    let active = true

    async function loadCompanyLogo() {
      setLogoLoading(true)

      try {
        const { data, error } = await supabase
          .from('companies')
          .select('logo_url')
          .eq('id', company.company_id)
          .single()

        if (error) throw error

        if (data?.logo_url) {
          const { data: signedData, error: signedError } =
            await supabase.storage
              .from('company-documents')
              .createSignedUrl(data.logo_url, 60 * 60)

          if (signedError) throw signedError

          if (active) setCompanyLogoUrl(signedData.signedUrl)
        } else if (active) {
          setCompanyLogoUrl('')
        }
      } catch (error) {
        console.error('Company logo loading error:', error)
        if (active) setCompanyLogoUrl('')
      } finally {
        if (active) setLogoLoading(false)
      }
    }

    if (company?.company_id) {
      loadCompanyLogo()
    } else {
      setLogoLoading(false)
    }

    return () => {
      active = false
    }
  }, [company?.company_id])

  // إنشاء PDF بعد تحميل الشعار والمستند
  useEffect(() => {
    if (
      !savedQuotation?.id ||
      !documentRef.current ||
      !company?.company_id ||
      logoLoading
    ) {
      return
    }

    if (pdfGenerationStarted.current === savedQuotation.id) return
    pdfGenerationStarted.current = savedQuotation.id

    async function generateAndUploadPDF() {
      setPdfGenerating(true)
      setPdfError('')
      setPdfReady(false)

      const filePath =
        `${company.company_id}/${savedQuotation.id}/${Date.now()}-${savedQuotation.quotation_number}.pdf`

      try {
        // التأكد من تحميل جميع الصور قبل إنشاء PDF
        const images = Array.from(
          documentRef.current.querySelectorAll('img')
        )

        await Promise.all(
          images.map(image => {
            if (image.complete && image.naturalWidth > 0) {
              return Promise.resolve()
            }

            return new Promise(resolve => {
              image.onload = resolve
              image.onerror = resolve
            })
          })
        )

        const blob = await html2pdf()
          .set({
            margin: [10, 10, 10, 10],
            filename: `${savedQuotation.quotation_number}.pdf`,
            image: { type: 'jpeg', quality: 0.98 },
            html2canvas: {
              scale: 2,
              useCORS: true,
              backgroundColor: '#ffffff',
            },
            jsPDF: {
              unit: 'mm',
              format: 'a4',
              orientation: 'portrait',
            },
          })
          .from(documentRef.current)
          .outputPdf('blob')

        const { error: uploadError } = await supabase.storage
          .from('quotation-pdfs')
          .upload(filePath, blob, {
            contentType: 'application/pdf',
          })

        if (uploadError) throw uploadError

        const { error: updateError } = await supabase
          .from('quotations')
          .update({
            pdf_path: filePath,
            pdf_generated_at: new Date().toISOString(),
          })
          .eq('id', savedQuotation.id)
          .eq('company_id', company.company_id)

        if (updateError) throw updateError

        setPdfPath(filePath)
        setPdfReady(true)

      } catch (error) {
        console.error('PDF generation error:', error)
        setPdfError(error.message || 'تعذر إنشاء ملف PDF')
        pdfGenerationStarted.current = null

      } finally {
        setPdfGenerating(false)
      }
    }

    generateAndUploadPDF()
  }, [
    savedQuotation?.id,
    company?.company_id,
    pdfRetryCount,
    logoLoading,
  ])

  const quotation = calculateQuotation({
    items,
    discountAmount,
    taxRate,
  })

  const canApprove =
    customerName.trim() !== '' &&
    items.length > 0 &&
    quotation.canApprove &&
    items.every(item => item.product_id)

  async function analyzeRequest() {
    if (!request.trim() || analyzing || !company?.company_id) return

    setAnalyzing(true)
    setAnalysisError('')
    setAnalysisMessage('')
    setSaveError('')

    try {
      const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession()

      if (sessionError) throw sessionError

      const accessToken = sessionData?.session?.access_token

      if (!accessToken) {
        throw new Error('انتهت جلسة الدخول. يرجى تسجيل الدخول مجدداً.')
      }

      const response = await fetch(`${API_BASE_URL}/smart-quotations`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          access_token: accessToken,
          company_id: company.company_id,
          customer_request: request.trim(),
          customer_name: customerName.trim(),
        }),
      })

      const result = await response.json()

      if (!response.ok || !result.success) {
        throw new Error(
          result.message || 'تعذر تحليل طلب العميل.'
        )
      }

      const extractedItems = (result.items || []).map(item => ({
        product_id: item.product_id || null,
        item_name: item.item_name || '',
        unit: item.unit || '',
        quantity: item.quantity ?? '',
        unit_price: item.unit_price ?? '',
        pricing_status: item.pricing_status || 'unpriced',
        price_source: item.price_source || null,
        specifications: item.specifications || null,
        needs_review: Boolean(item.needs_review),
      }))

      setItems(extractedItems)
      setNeedsReview(Boolean(result.needs_review))
      setAnalysisMessage(
        result.message || 'تم تحليل الطلب بنجاح.'
      )
    } catch (error) {
      console.error('AI analysis error:', error)
      setAnalysisError(
        error.message || 'حدث خطأ أثناء تحليل الطلب.'
      )
    } finally {
      setAnalyzing(false)
    }
  }

  async function approveQuotation() {
    if (!canApprove || saving || !company?.company_id) return

    setSaving(true)
    setSaveError('')

    try {
      const { data, error } = await supabase.rpc(
        'create_approved_quotation',
        {
          p_company_id: company.company_id,
          p_customer_name: customerName.trim(),
          p_currency: currency,
          p_items: items.map(item => ({
            product_id: item.product_id,
            item_name: item.item_name,
            unit: item.unit,
            quantity: Number(item.quantity),
            unit_price: Number(item.unit_price),
          })),
        }
      )

      if (error) throw error

      if (!data?.success || !data?.quotation) {
        throw new Error('لم يتم إرجاع بيانات العرض بعد الحفظ.')
      }

      setSavedQuotation(data.quotation)
      setSavedItems(quotation.items)
    } catch (error) {
      console.error('Quotation approval error:', error)
      setSaveError(error.message || 'تعذر حفظ عرض السعر.')
    } finally {
      setSaving(false)
    }
  }

  function resetQuotation() {
    setSavedQuotation(null)
    setSavedItems([])
    setCustomerName('')
    setRequest('')
    setFile(null)
    setItems([])
    setAnalysisError('')
    setAnalysisMessage('')
    setSaveError('')
    setNeedsReview(false)

    // إعادة ضبط حالات PDF
    setPdfPath('')
    setPdfReady(false)
    setPdfError('')
    pdfGenerationStarted.current = null
  }

  if (savedQuotation) {
    async function getSavedPdfUrl(download = false) {
      if (!pdfPath) {
        throw new Error('ملف PDF غير جاهز')
      }

      const { data, error } = await supabase.storage
        .from('quotation-pdfs')
        .createSignedUrl(
          pdfPath,
          60 * 60 * 24 * 7,
          download
            ? { download: `${savedQuotation.quotation_number}.pdf` }
            : {}
        )

      if (error) throw error
      return data.signedUrl
    }

    async function downloadPdf() {
      try {
        const url = await getSavedPdfUrl(true)
        window.location.assign(url)
      } catch (error) {
        setPdfError(error.message || 'تعذر تحميل PDF')
      }
    }

    async function sharePdf() {
      try {
        const url = await getSavedPdfUrl()

        if (navigator.share) {
          await navigator.share({
            title: `عرض السعر ${savedQuotation.quotation_number}`,
            url,
          })
        } else {
          await navigator.clipboard.writeText(url)
          setPdfError('تم نسخ رابط PDF للمشاركة.')
        }
      } catch (error) {
        if (error.name !== 'AbortError') {
          setPdfError(error.message || 'تعذرت مشاركة PDF')
        }
      }
    }

    return (
      <div className="new-quotation-page">
        <div className="quotation-heading">
          <div>
            <h1>تم إنشاء عرض السعر</h1>
            <p>رقم العرض: {savedQuotation.quotation_number}</p>
          </div>
          <FileText size={28} />
        </div>

        {pdfGenerating && (
          <p role="status">جارٍ إنشاء ملف PDF وحفظه...</p>
        )}

        {pdfReady && (
          <p role="status">تم إنشاء ملف PDF وحفظه بنجاح.</p>
        )}

        {pdfError && (
          <p role="alert" style={{ color: '#dc2626' }}>
            {pdfError}
          </p>
        )}

        {pdfReady && pdfPath && (
          <div className="quotation-actions">
            <button type="button" onClick={downloadPdf}>
              تحميل PDF
            </button>
            <button type="button" onClick={sharePdf}>
              مشاركة PDF
            </button>
          </div>
        )}

        <QuotationDocument
          documentRef={documentRef}
          logoUrl={companyLogoUrl}
          quotation={savedQuotation}
          items={savedItems}
          companyName={company?.name || 'اسم النشاط'}
          companyAddress={company?.address || ''}
          companyPhone={company?.phone || ''}
          companyTaxNumber={company?.tax_number || ''}
        />

        <button
          type="button"
          className="approve-quotation-button"
          onClick={resetQuotation}
          disabled={pdfGenerating}
        >
          إنشاء عرض جديد
        </button>
      </div>
    )
  }

  return (
    <div className="new-quotation-page">
      <div className="quotation-heading">
        <div>
          <h1>إنشاء عرض سعر جديد</h1>
          <p>أدخل طلب العميل وسنساعدك في تحويله إلى عرض سعر.</p>
        </div>
        <FileText size={28} />
      </div>

      <div className="quotation-section">
        <h2>بيانات الطلب</h2>

        <label>اسم العميل</label>
        <input
          type="text"
          value={customerName}
          onChange={e => setCustomerName(e.target.value)}
          placeholder="أدخل اسم العميل"
          required
        />

        <label>عملة عرض السعر</label>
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

        <label>طلب العميل</label>
        <textarea
          value={request}
          onChange={e => setRequest(e.target.value)}
          placeholder="مثال: أحتاج 10 أجهزة كمبيوتر محمولة بمواصفات..."
          rows={6}
        />

        <div className="upload-area">
          <Upload size={25} />
          <strong>أرفق ملف طلب العميل</strong>
          <span>PDF أو صورة</span>

          <input
            type="file"
            accept=".pdf,image/*"
            onChange={e => setFile(e.target.files?.[0] || null)}
          />
        </div>

        {file && (
          <div className="selected-file">
            <span>{file.name}</span>
            <button type="button" onClick={() => setFile(null)}>
              <X size={17} />
            </button>
          </div>
        )}

        {file && (
          <p role="status">
            تحليل الملفات غير مفعّل حالياً. يرجى إدخال نص الطلب لتحليله.
          </p>
        )}

        <div className="ai-notice">
          <Sparkles size={20} />
          <span>
            سيقوم الذكاء الاصطناعي بتحليل الطلب ومطابقته مع منتجات نشاطك.
          </span>
        </div>

        {analysisError && (
          <p role="alert" style={{ color: '#dc2626' }}>
            {analysisError}
          </p>
        )}

        {analysisMessage && (
          <p role="status">
            {analysisMessage}
          </p>
        )}

        <button
          className="analyze-button"
          disabled={!request.trim() || analyzing || productsLoading}
          type="button"
          onClick={analyzeRequest}
        >
          <Sparkles size={18} />
          {analyzing ? 'جارٍ تحليل الطلب...' : 'تحليل الطلب بالذكاء الاصطناعي'}
        </button>
      </div>

      <div className="quotation-section">
        {productsLoading ? (
          <p>جارٍ تحميل منتجات النشاط...</p>
        ) : (
          <>
            <QuotationItemsTable
              items={items}
              products={products}
              onChange={setItems}
            />

            {needsReview && items.length > 0 && (
              <p role="status">
                توجد بنود تحتاج إلى مراجعة قبل اعتماد العرض.
              </p>
            )}

            {saveError && (
              <p role="alert" style={{ color: '#dc2626' }}>
                {saveError}
              </p>
            )}

            <button
              type="button"
              className="approve-quotation-button"
              disabled={!canApprove || saving}
              onClick={approveQuotation}
            >
              {saving ? 'جارٍ إنشاء عرض السعر...' : 'اعتماد وإنشاء عرض السعر'}
            </button>
          </>
        )}
      </div>
    </div>
  )
}
