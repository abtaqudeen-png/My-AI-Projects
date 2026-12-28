import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CalendarClock,
  CalendarPlus,
  CheckCircle2,
  ChevronDown,
  Loader2,
  UserRound,
} from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  EmptyState,
  ErrorBanner,
  Modal,
  SkeletonList,
  useToast,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import {
  dueStateLabels,
  formatDateTime,
  frequencyLabels,
  occurrenceStatusLabels,
  toLocalInputValue,
} from '../lib/labels';
import type { CustomerPreventiveVisit } from '../lib/types';

export function CustomerPreventivePage() {
  const toast = useToast();
  const [visits, setVisits] = useState<CustomerPreventiveVisit[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [busyId, setBusyId] = useState<number | 'ics' | null>(null);
  const [rescheduleVisit, setRescheduleVisit] =
    useState<CustomerPreventiveVisit | null>(null);
  const [preferredAt, setPreferredAt] = useState('');
  const [note, setNote] = useState('');
  const [rescheduleError, setRescheduleError] = useState('');
  const [rescheduleBusy, setRescheduleBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const result = await api.customerPreventiveVisits();
      setVisits(result.visits);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const replaceVisit = (updated: CustomerPreventiveVisit) => {
    setVisits((current) =>
      current.map((visit) =>
        visit.plan_id === updated.plan_id ? updated : visit,
      ),
    );
  };

  const confirm = async (visit: CustomerPreventiveVisit) => {
    setBusyId(visit.plan_id);
    try {
      replaceVisit(await api.confirmPreventiveVisit(visit.plan_id));
      toast('success', 'تم تأكيد حضورك للزيارة، وأُبلغت الإدارة.');
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const downloadIcs = async (visit: CustomerPreventiveVisit) => {
    setBusyId('ics');
    try {
      await api.downloadPreventiveVisitIcs(visit.plan_id);
      toast('success', 'تم تنزيل ملف التقويم؛ افتحه لإضافة الزيارة إلى تقويمك.');
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const submitReschedule = async () => {
    if (!rescheduleVisit) return;
    if (!preferredAt) {
      setRescheduleError('اختر الموعد المفضل أولًا.');
      return;
    }
    const when = new Date(preferredAt);
    if (Number.isNaN(when.getTime()) || when.getTime() <= Date.now()) {
      setRescheduleError('الموعد المفضل يجب أن يكون في المستقبل.');
      return;
    }
    setRescheduleBusy(true);
    setRescheduleError('');
    try {
      replaceVisit(
        await api.reschedulePreventiveVisit(
          rescheduleVisit.plan_id,
          when.toISOString(),
          note,
        ),
      );
      setRescheduleVisit(null);
      toast(
        'success',
        'وصل طلب تغيير الموعد إلى الإدارة؛ يبقى الموعد الحالي كما هو حتى تقرر الإدارة.',
      );
    } catch (err) {
      setRescheduleError(errorMessage(err));
    } finally {
      setRescheduleBusy(false);
    }
  };

  return (
    <>
      <PageHead
        title="زياراتي الدورية"
        subtitle="زيارات الصيانة الدورية المجدولة لوحدتك: أكّد حضورك أو اطلب موعدًا آخر أو أضف الزيارة إلى تقويمك."
      />

      {loading ? (
        <SkeletonList />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : visits.length === 0 ? (
        <EmptyState
          title="لا توجد زيارات دورية مجدولة لوحدتك"
          hint="عندما تجدول الإدارة زيارة صيانة دورية لمبناك وشقتك ستظهر هنا."
          action={
            <Link to="/customer/tickets/new" className="btn btn-primary">
              بلاغ جديد
            </Link>
          }
        />
      ) : (
        <ul className="preventive-list">
          {visits.map((visit) => {
            const expanded = expandedId === visit.plan_id;
            const confirmed = Boolean(visit.customer_confirmed_at);
            const rescheduleRequested = Boolean(
              visit.customer_reschedule_preferred_at,
            );
            return (
              <li key={visit.plan_id} className="card preventive-card">
                <div className="preventive-head">
                  <span className="stat-icon tone-blue">
                    <CalendarClock size={21} />
                  </span>
                  <span className="preventive-title">
                    <strong>{visit.title}</strong>
                    <small>
                      {visit.type} ·{' '}
                      {visit.frequency_kind === 'custom' && visit.interval_days
                        ? `كل ${visit.interval_days} يوم`
                        : (frequencyLabels[visit.frequency_kind] ??
                          visit.frequency_kind)}
                    </small>
                  </span>
                  <span
                    className={`badge ${
                      visit.due_state === 'overdue'
                        ? 'badge-alert'
                        : visit.due_state === 'due'
                          ? 'badge-warn'
                          : 'badge-plain'
                    }`}
                  >
                    {dueStateLabels[visit.due_state] ?? visit.due_state}
                  </span>
                </div>

                <p className="preventive-when">
                  الموعد القادم: <strong>{formatDateTime(visit.next_due_at)}</strong>
                </p>
                <p className="muted-note">
                  مبنى {visit.building}
                  {visit.apartment ? ` · شقة ${visit.apartment}` : ''}
                  {visit.technician_name
                    ? ` · الفني: ${visit.technician_name}`
                    : ''}
                </p>
                {confirmed ? (
                  <p className="confirmed-note">
                    <CheckCircle2 size={16} /> أكّدت حضورك في{' '}
                    {formatDateTime(visit.customer_confirmed_at)}
                  </p>
                ) : null}
                {rescheduleRequested ? (
                  <p className="muted-note">
                    طلبت موعدًا بديلًا:{' '}
                    {formatDateTime(visit.customer_reschedule_preferred_at)}
                    {visit.customer_reschedule_note
                      ? ` — ${visit.customer_reschedule_note}`
                      : ''}
                    . يبقى الموعد الحالي كما هو حتى تقرر الإدارة.
                  </p>
                ) : null}

                <div className="preventive-actions">
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={busyId !== null || confirmed}
                    onClick={() => void confirm(visit)}
                  >
                    {busyId === visit.plan_id ? (
                      <Loader2 className="spin" size={15} />
                    ) : (
                      <CheckCircle2 size={15} />
                    )}
                    {confirmed ? 'تم تأكيد الحضور' : 'تأكيد الحضور'}
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={busyId !== null}
                    onClick={() => {
                      setRescheduleVisit(visit);
                      setPreferredAt('');
                      setNote('');
                      setRescheduleError('');
                    }}
                  >
                    <CalendarClock size={15} /> طلب تغيير الموعد
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    disabled={busyId !== null}
                    onClick={() => void downloadIcs(visit)}
                  >
                    {busyId === 'ics' ? (
                      <Loader2 className="spin" size={15} />
                    ) : (
                      <CalendarPlus size={15} />
                    )}
                    إضافة إلى التقويم
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    aria-expanded={expanded}
                    onClick={() =>
                      setExpandedId(expanded ? null : visit.plan_id)
                    }
                  >
                    <ChevronDown
                      size={15}
                      className={expanded ? 'chevron-open' : ''}
                    />
                    التفاصيل
                  </button>
                </div>

                {expanded ? (
                  <dl className="info-grid preventive-details">
                    <div>
                      <dt>نوع الصيانة</dt>
                      <dd>{visit.type}</dd>
                    </div>
                    <div>
                      <dt>حالة الدورة الحالية</dt>
                      <dd>
                        {occurrenceStatusLabels[visit.occurrence_status] ??
                          visit.occurrence_status}
                      </dd>
                    </div>
                    <div>
                      <dt>الفني المفضل</dt>
                      <dd>
                        {visit.technician_name ? (
                          <>
                            <UserRound size={14} /> {visit.technician_name}
                          </>
                        ) : (
                          'يُحدد عند إنشاء بلاغ الزيارة'
                        )}
                      </dd>
                    </div>
                    <div>
                      <dt>بلاغ الزيارة</dt>
                      <dd>
                        {visit.ticket_id ? (
                          <Link
                            to={`/customer/tickets/${visit.ticket_id}`}
                            className="text-link"
                          >
                            عرض البلاغ #{visit.ticket_id}
                          </Link>
                        ) : (
                          'لم يُنشأ بعد؛ يُنشأ عند استحقاق الزيارة'
                        )}
                      </dd>
                    </div>
                    {visit.checklist ? (
                      <div className="info-wide">
                        <dt>قائمة الفحص</dt>
                        <dd className="pre-wrap">{visit.checklist}</dd>
                      </div>
                    ) : null}
                  </dl>
                ) : null}
              </li>
            );
          })}
        </ul>
      )}

      {rescheduleVisit ? (
        <Modal
          title="طلب تغيير موعد الزيارة"
          onClose={() => setRescheduleVisit(null)}
        >
          <p className="modal-desc">
            اختر الموعد الذي يناسبك لزيارة «{rescheduleVisit.title}»
            (الموعد الحالي: {formatDateTime(rescheduleVisit.next_due_at)}).
            طلبك يصل إلى الإدارة لاتخاذ القرار، و<strong>لا يتغير موعد
            الزيارة</strong> حتى توافق الإدارة.
          </p>
          <label className="field">
            <span>الموعد المفضل *</span>
            <input
              type="datetime-local"
              value={preferredAt}
              min={toLocalInputValue(new Date())}
              disabled={rescheduleBusy}
              onChange={(event) => {
                setPreferredAt(event.target.value);
                setRescheduleError('');
              }}
            />
          </label>
          <label className="field">
            <span>ملاحظة (اختياري)</span>
            <textarea
              rows={3}
              value={note}
              maxLength={500}
              disabled={rescheduleBusy}
              placeholder="مثال: سأكون خارج المنزل في الموعد الحالي"
              onChange={(event) => setNote(event.target.value)}
            />
          </label>
          {rescheduleError ? (
            <p className="field-error">{rescheduleError}</p>
          ) : null}
          <div className="modal-actions">
            <button
              type="button"
              className="btn btn-ghost"
              disabled={rescheduleBusy}
              onClick={() => setRescheduleVisit(null)}
            >
              تراجع
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={rescheduleBusy}
              onClick={() => void submitReschedule()}
            >
              {rescheduleBusy ? <Loader2 className="spin" size={16} /> : null}
              إرسال الطلب إلى الإدارة
            </button>
          </div>
        </Modal>
      ) : null}
    </>
  );
}
