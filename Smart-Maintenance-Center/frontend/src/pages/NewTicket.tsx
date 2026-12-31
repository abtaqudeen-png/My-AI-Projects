import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Loader2, SearchCheck } from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  CreationExtras,
  CreationStatus,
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

  // Arriving from the assistant with complete information: analyze
  // at once so the customer only reviews and presses send.
  const autoAnalyzedRef = useRef(false);
  useEffect(() => {
    if (!fromDraft || autoAnalyzedRef.current) return;
    if (description.trim().length < 5) return;
    autoAnalyzedRef.current = true;
    setAnalyzing(true);
    api
      .analyzeTicket(description.trim())
      .then(setSummary)
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setAnalyzing(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fromDraft]);

  const busyLabel =
    creation.phase === 'checking'
      ? 'جارٍ التحقق من بلاغات مشابهة…'
      : creation.phase === 'uploading'
        ? 'جارٍ رفع الصور…'
        : 'جارٍ إرسال الطلب…';

  return (
    <>
      <PageHead
        title="بلاغ جديد"
        actions={
          <Link to="/customer/assistant" className="btn btn-ghost">
            المساعد الذكي
          </Link>
        }
      />
      {fromDraft && !summary ? (
        <p className="muted-note">اكتملت المعلومات، راجع بلاغك وأرسله.</p>
      ) : null}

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
              {analyzing ? 'جارٍ التجهيز…' : 'مراجعة وإرسال'}
            </button>
          </div>
        </form>
      )}
    </>
  );
}
