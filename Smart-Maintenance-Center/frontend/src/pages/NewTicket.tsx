import { useState, type FormEvent } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ArrowRight, Loader2, SearchCheck } from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  CreationExtras,
  CreationStatus,
  IntakeChoice,
  useTicketCreation,
} from '../components/TicketCreation';
import { TicketSummary } from '../components/TicketSummary';
import { api, errorMessage } from '../lib/api';
import type { TicketAnalysis } from '../lib/types';

/**
 * Direct intake: one natural-language description field. The server
 * (system rules) classifies type/severity/priority and reads
 * building/apartment from the customer's account. The customer
 * reviews the summary, may add a preferred visit time and photos,
 * and only then confirms sending (duplicate warning first when a
 * similar open ticket exists).
 */
export function NewTicketPage() {
  const creation = useTicketCreation();
  const location = useLocation();
  // Draft bridge from the AI assistant: description arrives prefilled
  // via navigation state, with a one-shot sessionStorage fallback so
  // a refresh/back does not lose it. Consumed once, never persisted.
  const [fromDraft] = useState<boolean>(() => {
    const state = location.state as { draftDescription?: string } | null;
    if (state?.draftDescription) return true;
    try {
      return Boolean(sessionStorage.getItem('ai-ticket-draft'));
    } catch {
      return false;
    }
  });
  const [description, setDescription] = useState<string>(() => {
    const state = location.state as { draftDescription?: string } | null;
    if (state?.draftDescription) {
      try {
        sessionStorage.removeItem('ai-ticket-draft');
      } catch {
        // Ignore: state already carries the draft.
      }
      return state.draftDescription;
    }
    try {
      const stored = sessionStorage.getItem('ai-ticket-draft');
      if (stored) {
        sessionStorage.removeItem('ai-ticket-draft');
        return stored;
      }
    } catch {
      // Ignore: start with an empty description.
    }
    return '';
  });
  const [summary, setSummary] = useState<TicketAnalysis | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');

  const analyze = async (event: FormEvent) => {
    event.preventDefault();
    setError('');
    if (description.trim().length < 5 || description.trim().length > 5000) {
      setError('صف المشكلة بكلماتك (5 أحرف على الأقل).');
      return;
    }
    setAnalyzing(true);
    try {
      setSummary(await api.analyzeTicket(description.trim()));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setAnalyzing(false);
    }
  };

  const busyLabel =
    creation.phase === 'checking'
      ? 'جارٍ التحقق من بلاغات مشابهة…'
      : creation.phase === 'uploading'
        ? 'جارٍ رفع الصور…'
        : 'جارٍ إرسال الطلب…';

  return (
    <>
      <PageHead
        title="إنشاء طلب صيانة جديد"
        subtitle="اكتب وصف المشكلة فقط؛ يحدد النظام نوع العطل والخطورة والأولوية، ويأخذ رقم المبنى والشقة من حسابك."
        actions={
          <Link to="/customer/tickets" className="btn btn-ghost">
            <ArrowRight size={16} /> العودة إلى بلاغاتي
          </Link>
        }
      />

      <IntakeChoice active="direct" />

      {summary ? (
        <>
          {summary.clarifying_question ? (
            <div className="notice-banner" role="status">
              {summary.clarifying_question} يمكنك تعديل الوصف وإضافة التفاصيل
              قبل الإرسال.
            </div>
          ) : null}
          <TicketSummary
            summary={summary}
            busy={creation.busy || creation.phase === 'partial'}
            busyLabel={busyLabel}
            onEdit={() => setSummary(null)}
            onConfirm={() => void creation.submit(summary)}
          >
            <CreationExtras
              creation={creation}
              disabled={creation.busy || creation.phase === 'partial'}
            />
          </TicketSummary>
          <CreationStatus creation={creation} />
          {creation.error ? (
            <div className="error-banner" role="alert">
              {creation.error}
            </div>
          ) : null}
        </>
      ) : (
        <form className="card form-card" onSubmit={analyze} noValidate>
          {fromDraft ? (
            <div className="notice-banner" role="status">
              هذا الوصف من مسودة المساعد الذكي؛ راجعه وحرّره إن شئت، ثم
              اضغط «تحليل ومراجعة الطلب» لعرض الملخص قبل التأكيد. لن
              يُرسل أي بلاغ قبل تأكيدك.
            </div>
          ) : null}
          <label className="field">
            <span>وصف المشكلة *</span>
            <textarea
              rows={5}
              value={description}
              maxLength={5000}
              placeholder="مثال: يوجد تسرب ماء من سقف الحمام منذ الصباح…"
              onChange={(event) => setDescription(event.target.value)}
              disabled={analyzing}
              autoFocus
            />
          </label>
          <p className="empty-hint">
            لا حاجة لاختيار نوع العطل أو الخطورة أو الأولوية، ولا لإدخال رقم
            المبنى أو الشقة؛ كلها تُستخرج تلقائيًا وتراجعها في الملخص قبل
            الإرسال. وفي الملخص يمكنك إضافة صور وموعد زيارة مفضل.
          </p>

          {error ? (
            <div className="error-banner" role="alert">
              {error}
            </div>
          ) : null}

          <div className="form-actions">
            <Link to="/customer/tickets" className="btn btn-ghost">
              إلغاء
            </Link>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={analyzing}
            >
              {analyzing ? (
                <Loader2 className="spin" size={17} />
              ) : (
                <SearchCheck size={17} />
              )}
              {analyzing ? 'جارٍ تحليل الوصف…' : 'تحليل ومراجعة الطلب'}
            </button>
          </div>
        </form>
      )}
    </>
  );
}
