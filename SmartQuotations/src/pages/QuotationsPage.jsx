
import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import {
  FileText,
  Eye,
  Download,
  Share2,
} from 'lucide-react'
import './QuotationsPage.css'

const BUCKET = 'quotation-pdfs'

export default function QuotationsPage({ company }) {
  const [quotations, setQuotations] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [actionLoading, setActionLoading] = useState(null)
  const [message, setMessage] = useState('')

  useEffect(() => {
    async function loadQuotations() {
      setLoading(true)
      setError('')

      const { data, error } = await supabase
        .from('quotations')
        .select(`
          id,
          quotation_number,
          customer_name,
          total,
          currency,
          created_at,
          pdf_path
        `)
        .eq('company_id', company.company_id)
        .order('created_at', { ascending: false })
        .limit(5)

      if (error) {
        setError(error.message)
      } else {
        setQuotations(data || [])
      }

      setLoading(false)
    }

    loadQuotations()
  }, [company.company_id])

  async function getPdfUrl(item, download = false) {
    if (!item.pdf_path) {
      throw new Error('ملف PDF غير متوفر لهذا العرض')
    }

    const { data, error } = await supabase.storage
      .from(BUCKET)
      .createSignedUrl(
        item.pdf_path,
        60 * 60 * 24 * 7,
        download
          ? { download: `${item.quotation_number || 'quotation'}.pdf` }
          : {}
      )

    if (error) throw error

    return data.signedUrl
  }

  async function handleOpen(item) {
    setActionLoading(item.id)
    setMessage('')

    try {
      const url = await getPdfUrl(item)
      window.open(url, '_blank', 'noopener,noreferrer')
    } catch (error) {
      setMessage(error.message)
    } finally {
      setActionLoading(null)
    }
  }

  async function handleDownload(item) {
    setActionLoading(item.id)
    setMessage('')

    try {
      const url = await getPdfUrl(item, true)
      window.location.assign(url)
    } catch (error) {
      setMessage(error.message)
    } finally {
      setActionLoading(null)
    }
  }

  async function handleShare(item) {
    setActionLoading(item.id)
    setMessage('')

    try {
      const url = await getPdfUrl(item)

      if (navigator.share) {
        await navigator.share({
          title: `عرض السعر ${item.quotation_number || ''}`,
          text: `عرض السعر المقدم إلى ${item.customer_name || 'العميل'}`,
          url,
        })
      } else if (navigator.clipboard) {
        await navigator.clipboard.writeText(url)
        setMessage('تم نسخ رابط العرض. يمكنك إرساله عبر واتساب أو غيره.')
      } else {
        window.prompt('انسخ رابط العرض:', url)
      }
    } catch (error) {
      if (error.name !== 'AbortError') {
        setMessage(error.message)
      }
    } finally {
      setActionLoading(null)
    }
  }

  if (loading) return <p>جارٍ تحميل عروض الأسعار...</p>

  if (error) {
    return <p className="quotations-error">تعذر تحميل العروض: {error}</p>
  }

  return (
    <div className="quotations-page" dir="rtl">
      <div className="quotations-heading">
        <div>
          <h1>عروض الأسعار</h1>
          <p>أحدث خمسة عروض أسعار لنشاطك.</p>
        </div>
      </div>

      {message && (
        <p className="quotations-message" role="status">
          {message}
        </p>
      )}

      {quotations.length === 0 ? (
        <div className="quotations-empty">
          <FileText size={38} />
          <p>لا توجد عروض أسعار حتى الآن.</p>
        </div>
      ) : (
        <div className="quotations-list">
          {quotations.map(item => (
            <div className="quotation-card" key={item.id}>
              <div className="quotation-info">
                <h3>{item.quotation_number || 'عرض سعر'}</h3>

                <p>العميل: {item.customer_name || 'غير محدد'}</p>

                <p>
                  الإجمالي: {Number(item.total || 0).toLocaleString('ar-SA')}
                  {' '}{item.currency || 'SAR'}
                </p>

                <p>
                  التاريخ: {new Date(item.created_at).toLocaleDateString('ar-SA')}
                </p>
              </div>

              <div className="quotation-actions">
                <button
                  type="button"
                  onClick={() => handleOpen(item)}
                  disabled={actionLoading === item.id || !item.pdf_path}
                >
                  <Eye size={17} />
                  فتح العرض
                </button>

                <button
                  type="button"
                  onClick={() => handleDownload(item)}
                  disabled={actionLoading === item.id || !item.pdf_path}
                >
                  <Download size={17} />
                  تحميل PDF
                </button>

                <button
                  type="button"
                  onClick={() => handleShare(item)}
                  disabled={actionLoading === item.id || !item.pdf_path}
                >
                  <Share2 size={17} />
                  مشاركة
                </button>
              </div>

              {!item.pdf_path && (
                <p className="quotations-error">
                  ملف PDF غير متوفر لهذا العرض.
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
