import type { ReactNode } from 'react';
import { AlertTriangle, Loader2, Pencil, SendHorizonal } from 'lucide-react';
import { priorityLabels, severityLabels } from '../lib/labels';
import type { TicketAnalysis } from '../lib/types';

/**
 * Unified pre-send summary for both intake paths (manual + guided
 * conversation). Classification comes from system rules on the
 * server; building/apartment are shown read-only from the account.
 */
export function TicketSummary({
  summary,
  busy,
  busyLabel,
  onEdit,
  onConfirm,
  children,
}: {
  summary: TicketAnalysis;
  busy: boolean;
  busyLabel?: string;
  onEdit: () => void;
  onConfirm: () => void;
  children?: ReactNode;
}) {
  return (
    <section className="card form-card" aria-label="ملخص طلب الصيانة">
      <h2>ملخص طلب الصيانة</h2>
      <p className="empty-hint">
        هذا تصنيف النظام لنوع العطل والخطورة والأولوية بناءً على وصفك.
        راجع الملخص قبل الإرسال.
      </p>

      {summary.is_emergency ? (
        <div className="error-banner" role="alert">
          <strong>
            <AlertTriangle size={16} /> حالة سلامة حرجة — صُعّدت فورًا إلى
            الإدارة.
          </strong>
          <ul>
            {summary.safety_instructions.map((instruction) => (
              <li key={instruction}>{instruction}</li>
            ))}
          </ul>
        </div>
      ) : null}

      <dl className="info-grid">
        <div>
          <dt>وصف المشكلة</dt>
          <dd>{summary.description}</dd>
        </div>
        <div>
          <dt>نوع العطل (تصنيف النظام)</dt>
          <dd>{summary.maintenance_type}</dd>
        </div>
        <div>
          <dt>موقع العطل</dt>
          <dd>{summary.fault_location ?? 'غير مذكور'}</dd>
        </div>
        {summary.started_since ? (
          <div>
            <dt>وقت البداية</dt>
            <dd>{summary.started_since}</dd>
          </div>
        ) : null}
        <div>
          <dt>المبنى والشقة (من حسابك)</dt>
          <dd>
            {summary.building_number || summary.apartment_number
              ? `مبنى ${summary.building_number ?? '—'} · شقة ${summary.apartment_number ?? '—'}`
              : 'غير مسجلة في حسابك — تواصل مع الإدارة لتسجيلها'}
          </dd>
        </div>
        <div>
          <dt>مستوى الخطورة</dt>
          <dd>{severityLabels[summary.severity]}</dd>
        </div>
        <div>
          <dt>مستوى الأولوية</dt>
          <dd>{priorityLabels[summary.priority]}</dd>
        </div>
      </dl>

      {children}

      <div className="form-actions">
        <button
          type="button"
          className="btn btn-ghost"
          onClick={onEdit}
          disabled={busy}
        >
          <Pencil size={16} /> تعديل الوصف
        </button>
        <button
          type="button"
          className="btn btn-primary"
          onClick={onConfirm}
          disabled={busy}
        >
          {busy ? (
            <Loader2 className="spin" size={17} />
          ) : (
            <SendHorizonal size={17} />
          )}
          {busy ? (busyLabel ?? 'جارٍ إرسال الطلب…') : 'إرسال طلب الصيانة'}
        </button>
      </div>
    </section>
  );
}
