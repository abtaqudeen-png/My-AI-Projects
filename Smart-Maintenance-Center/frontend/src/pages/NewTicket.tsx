import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Loader2, SearchCheck } from 'lucide-react';
import { PageHead } from '../components/Layout';
import { TicketSummary } from '../components/TicketSummary';
import { useToast } from '../components/ui';
import { api, errorMessage } from '../lib/api';
import type { TicketAnalysis } from '../lib/types';

/**
 * Manual intake: one natural-language description field. The server
 * (system rules, not AI) classifies type/severity/priority and reads
 * building/apartment from the customer's account. The customer
 * reviews the summary and only then confirms sending.
 */
export function NewTicketPage() {
  const navigate = useNavigate();
  const toast = useToast();
  const [description, setDescription] = useState('');
  const [summary, setSummary] = useState<TicketAnalysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const analyze = async (event: FormEvent) => {
    event.preventDefault();
    setError('');
    if (description.trim().length < 5 || description.trim().length > 5000) {
      setError('صف المشكلة بكلماتك (5 أحرف على الأقل).');
      return;
    }
    setBusy(true);
    try {
      setSummary(await api.analyzeTicket(description.trim()));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const confirm = async () => {
    if (!summary) return;
    setBusy(true);
    setError('');
    try {
      const ticket = await api.createTicket({
        description: summary.description,
        confirmed: true,
      });
      toast(
        'success',
        summary.is_emergency
          ? `تم إرسال طلبك رقم ${ticket.id} وصُعّد فورًا إلى الإدارة كحالة حرجة.`
          : ticket.technician_name
            ? `تم إنشاء الطلب رقم ${ticket.id} وإسناده إلى الفني ${ticket.technician_name}.`
            : `تم إنشاء الطلب رقم ${ticket.id} وهو بانتظار إسناد فني متاح.`,
      );
      navigate(`/customer/tickets/${ticket.id}`, { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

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
            busy={busy}
            onEdit={() => setSummary(null)}
            onConfirm={() => void confirm()}
          />
          {error ? (
            <div className="error-banner" role="alert">
              {error}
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
              disabled={busy}
              autoFocus
            />
          </label>
          <p className="empty-hint">
            لا حاجة لاختيار نوع العطل أو الخطورة أو الأولوية، ولا لإدخال رقم
            المبنى أو الشقة؛ كلها تُستخرج تلقائيًا وتراجعها في الملخص قبل
            الإرسال.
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
            <button type="submit" className="btn btn-primary" disabled={busy}>
              {busy ? (
                <Loader2 className="spin" size={17} />
              ) : (
                <SearchCheck size={17} />
              )}
              {busy ? 'جارٍ تحليل الوصف…' : 'تحليل ومراجعة الطلب'}
            </button>
          </div>
        </form>
      )}
    </>
  );
}
