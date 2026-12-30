import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  Loader2,
  MessageSquare,
  PencilLine,
  PlayCircle,
  Printer,
  RefreshCw,
  Repeat2,
  UserCheck,
  XCircle,
} from 'lucide-react';
import { PageHead } from '../components/Layout';
import { TicketCosts } from '../components/TicketCosts';
import { TicketInteractions } from '../components/TicketInteractions';
import {
  AssignmentStatusBadge,
  ConfirmModal,
  EmptyState,
  ErrorBanner,
  Modal,
  PriorityBadge,
  ReasonModal,
  SeverityBadge,
  SkeletonDetail,
  TicketStatusBadge,
  useToast,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import { homePathForRole, useAuth } from '../lib/auth';
import {
  availabilityLabels,
  eventLabels,
  formatClock,
  formatDateTime,
  formatPercent,
  maintenanceTypes,
  priorities,
  priorityLabels,
  severities,
  severityLabels,
  slaStateLabels,
  ticketStatusLabels,
  toLocalInputValue,
} from '../lib/labels';
import type {
  Assignment,
  Priority,
  Severity,
  Ticket,
  TicketHistoryEntry,
  User,
} from '../lib/types';

type Dialog =
  | 'reject'
  | 'withdraw'
  | 'cancel'
  | 'reassign'
  | 'accept'
  | 'start'
  | 'complete'
  | 'assign'
  | 'manual-assign'
  | 'arrival'
  | 'edit'
  | 'reopen'
  | 'reschedule'
  | null;

export function TicketDetailPage() {
  const { id } = useParams();
  const ticketId = Number(id);
  const { user } = useAuth();
  const toast = useToast();
  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [history, setHistory] = useState<TicketHistoryEntry[]>([]);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [dialog, setDialog] = useState<Dialog>(null);
  const [busy, setBusy] = useState(false);
  const [arrival, setArrival] = useState('');
  const [arrivalError, setArrivalError] = useState('');
  const [editType, setEditType] = useState('');
  const [editSeverity, setEditSeverity] = useState<Severity>('medium');
  const [editPriority, setEditPriority] = useState<Priority>('normal');
  const [editReason, setEditReason] = useState('');
  const [editError, setEditError] = useState('');
  const [technicians, setTechnicians] = useState<User[]>([]);
  const [manualTechId, setManualTechId] = useState('');
  const [manualReason, setManualReason] = useState('');
  const [manualWarning, setManualWarning] = useState('');
  const [manualConfirm, setManualConfirm] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [rescheduleAt, setRescheduleAt] = useState('');
  const [rescheduleNote, setRescheduleNote] = useState('');
  const [rescheduleError, setRescheduleError] = useState('');

  const load = useCallback(
    async (silent = false) => {
      if (!Number.isInteger(ticketId) || ticketId <= 0) {
        setError('رقم البلاغ غير صالح.');
        setLoading(false);
        return;
      }
      if (!silent) setLoading(true);
      if (!silent) setError('');
      try {
        const [ticketData, historyData, assignmentData] = await Promise.all([
          api.getTicket(ticketId),
          api.ticketHistory(ticketId),
          api.ticketAssignments(ticketId),
        ]);
        setTicket(ticketData);
        setHistory(historyData);
        setAssignments(assignmentData);
        setLastUpdated(new Date());
      } catch (err) {
        if (!silent) setError(errorMessage(err));
      } finally {
        if (!silent) setLoading(false);
      }
    },
    [ticketId],
  );

  useEffect(() => {
    void load();
  }, [load]);


  // Gentle auto-refresh for the customer view (visible tab only).
  const isCustomer = user?.role === 'customer';
  useEffect(() => {
    if (!isCustomer) return;
    const timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') void load(true);
    }, 30000);
    return () => window.clearInterval(timer);
  }, [isCustomer, load]);

  if (!user) return null;
  const home = homePathForRole(user.role);

  const run = async (
    action: () => Promise<Ticket>,
    successText: (updated: Ticket) => string,
  ) => {
    setBusy(true);
    try {
      const updated = await action();
      setTicket(updated);
      setDialog(null);
      toast('success', successText(updated));
      window.dispatchEvent(new Event('smc:notifications-changed'));
      const [historyData, assignmentData] = await Promise.all([
        api.ticketHistory(ticketId).catch(() => history),
        api.ticketAssignments(ticketId).catch(() => assignments),
      ]);
      setHistory(historyData);
      setAssignments(assignmentData);
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const refreshHistory = useCallback(async () => {
    const [historyData, assignmentData] = await Promise.all([
      api.ticketHistory(ticketId).catch(() => null),
      api.ticketAssignments(ticketId).catch(() => null),
    ]);
    if (historyData) setHistory(historyData);
    if (assignmentData) setAssignments(assignmentData);
  }, [ticketId]);

  const submitArrival = () => {
    if (!arrival) {
      setArrivalError('يرجى اختيار موعد الوصول.');
      return;
    }
    const when = new Date(arrival);
    if (Number.isNaN(when.getTime()) || when.getTime() <= Date.now()) {
      setArrivalError('موعد الوصول يجب أن يكون في المستقبل.');
      return;
    }
    void run(
      () => api.setArrival(ticketId, when.toISOString()),
      (updated) =>
        `تم تحديد موعد الوصول: ${formatDateTime(updated.arrival_at)}.`,
    );
  };

  if (loading) return <SkeletonDetail />;
  if (error || !ticket) {
    return (
      <>
        <PageHead title="تفاصيل البلاغ" />
        <ErrorBanner
          message={error || 'البلاغ غير موجود أو لا تملك صلاحية عرضه.'}
          onRetry={() => void load()}
        />
        <p>
          <Link to={`${home}/tickets`} className="btn btn-ghost">
            <ArrowRight size={16} /> العودة إلى البلاغات
          </Link>
        </p>
      </>
    );
  }

  const isOpen = ticket.status !== 'completed' && ticket.status !== 'cancelled';
  const canCancel =
    isOpen && (user.role === 'admin' || user.role === 'customer');
  const canReassign =
    user.role === 'admin' &&
    ticket.technician_id !== null &&
    ['assigned', 'accepted', 'in_progress'].includes(ticket.status);
  const reopenDeadline = ticket.completed_at
    ? new Date(ticket.completed_at).getTime() + 14 * 24 * 60 * 60 * 1000
    : null;
  const customerReopenOpen =
    reopenDeadline !== null && Date.now() <= reopenDeadline;
  const canReopen =
    ticket.status === 'completed' &&
    (user.role === 'admin' ||
      (user.role === 'customer' && customerReopenOpen));

  return (
    <>
      <PageHead
        title={`بلاغ #${ticket.id}: ${ticket.title}`}
        subtitle={`أُنشئ في ${formatDateTime(ticket.created_at)} · آخر تحديث ${formatDateTime(ticket.updated_at)}${
          user.role === 'customer' && lastUpdated
            ? ` · آخر تحديث للصفحة ${formatClock(lastUpdated)}`
            : ''
        }`}
        actions={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => void load()}>
              <RefreshCw size={16} /> تحديث
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => window.print()}
            >
              <Printer size={16} /> طباعة
            </button>
            <Link to={`${home}/tickets`} className="btn btn-ghost">
              <ArrowRight size={16} /> كل البلاغات
            </Link>
          </>
        }
      />

      <section className="card detail-card">
        <div className="detail-badges">
          <TicketStatusBadge status={ticket.status} />
          <SeverityBadge severity={ticket.severity} />
          <PriorityBadge priority={ticket.priority} />
          {ticket.is_overdue ? (
            <span className="badge badge-alert">
              {user.role === 'customer'
                ? 'تأخر عن الموعد المتوقع'
                : `متأخر SLA (مستوى ${ticket.escalation_level})`}
            </span>
          ) : null}
          {ticket.source === 'preventive' ? (
            <span className="badge badge-plain">صيانة دورية</span>
          ) : null}
        </div>
        <p className="detail-desc">{ticket.description}</p>

        {user.role === 'customer' ? (
          <>
            <div className="expected-banner" role="status">
              {ticket.status === 'completed'
                ? 'اكتمل بلاغك. يمكنك تقييم الخدمة بالأسفل، وإعادة فتح البلاغ خلال 14 يومًا إن عادت المشكلة.'
                : ticket.status === 'cancelled'
                  ? 'هذا البلاغ ملغى. يمكنك إنشاء بلاغ جديد عند الحاجة.'
                  : ticket.arrival_at
                    ? `موعد وصول الفني المتوقع: ${formatDateTime(ticket.arrival_at)}${ticket.technician_name ? ` · الفني: ${ticket.technician_name}` : ''}`
                    : ticket.response_due_at
                      ? `سنرد عليك قبل: ${formatDateTime(ticket.response_due_at)}${ticket.technician_name ? ` · الفني المسند: ${ticket.technician_name}` : ' · نبحث لك عن فني متاح'}`
                      : 'استلمنا بلاغك وسنحدّثك هنا عند أي جديد.'}
            </div>
            {ticket.status !== 'cancelled' ? (
              <ol className="stage-progress" aria-label="مراحل البلاغ">
                {(
                  [
                    ['new', 'تم الاستلام'],
                    ['assigned', 'إسناد الفني'],
                    ['accepted', 'قبول الفني'],
                    ['in_progress', 'قيد التنفيذ'],
                    ['completed', 'مكتمل'],
                  ] as const
                ).map(([stage, label], index, stages) => {
                  const currentIndex = stages.findIndex(
                    ([value]) => value === ticket.status,
                  );
                  return (
                    <li
                      key={stage}
                      className={
                        index < currentIndex
                          ? 'stage-done'
                          : index === currentIndex
                            ? 'stage-current'
                            : ''
                      }
                      aria-current={index === currentIndex ? 'step' : undefined}
                    >
                      <span className="stage-dot" aria-hidden="true" />
                      <span>{label}</span>
                    </li>
                  );
                })}
              </ol>
            ) : null}
          </>
        ) : null}
        <dl className="info-grid">
          <div>
            <dt>نوع الصيانة</dt>
            <dd>{ticket.maintenance_type}</dd>
          </div>
          <div>
            <dt>الموقع</dt>
            <dd>
              مبنى {ticket.building_number} · شقة {ticket.apartment_number}
            </dd>
          </div>
          {ticket.fault_location ? (
            <div>
              <dt>موقع العطل</dt>
              <dd>
                {ticket.fault_location}
                {ticket.started_since ? ` · ${ticket.started_since}` : ''}
              </dd>
            </div>
          ) : null}
          <div>
            <dt>العميل</dt>
            <dd>{ticket.customer_name ?? `#${ticket.customer_id}`}</dd>
          </div>
          <div>
            <dt>الفني المسند</dt>
            <dd>
              {ticket.technician_name ??
                (ticket.status === 'new'
                  ? 'بانتظار إسناد فني متاح'
                  : 'لا يوجد فني مسند حاليًا')}
            </dd>
          </div>
          {ticket.preferred_visit_at ? (
            <div>
              <dt>
                {user.role === 'customer'
                  ? 'موعد الزيارة المفضل لديك'
                  : 'موعد الزيارة المفضل للعميل'}
              </dt>
              <dd>
                {formatDateTime(ticket.preferred_visit_at)}
                {ticket.preferred_visit_note
                  ? ` — ${ticket.preferred_visit_note}`
                  : ''}
              </dd>
            </div>
          ) : null}
          {ticket.status === 'new' && ticket.waiting_reason ? (
            <div>
              <dt>سبب الانتظار</dt>
              <dd>{ticket.waiting_reason}</dd>
            </div>
          ) : null}
          <div>
            <dt>موعد الوصول</dt>
            <dd>{formatDateTime(ticket.arrival_at)}</dd>
          </div>
          <div>
            <dt>بدء العمل</dt>
            <dd>{formatDateTime(ticket.started_at)}</dd>
          </div>
          <div>
            <dt>الإنهاء</dt>
            <dd>{formatDateTime(ticket.completed_at)}</dd>
          </div>
          {user.role !== 'customer' ? (
            <>
              <div>
                <dt>مهلة الاستجابة SLA</dt>
                <dd>{formatDateTime(ticket.response_due_at)}</dd>
              </div>
              <div>
                <dt>مهلة الإصلاح SLA</dt>
                <dd>{formatDateTime(ticket.resolution_due_at)}</dd>
              </div>
              <div>
                <dt>حالة SLA</dt>
                <dd>{slaStateLabels[ticket.sla_state] ?? ticket.sla_state}</dd>
              </div>
            </>
          ) : ticket.response_due_at && isOpen ? (
            <div>
              <dt>الرد المتوقع</dt>
              <dd>سنرد عليك قبل: {formatDateTime(ticket.response_due_at)}</dd>
            </div>
          ) : null}
          {user.role === 'admin' ? (
            <div>
              <dt>حد السلامة / مصدر التصنيف</dt>
              <dd>
                {severityLabels[ticket.severity_floor]} /{' '}
                {ticket.classification_source === 'admin'
                  ? 'تعديل إدارة'
                  : 'قواعد النظام'}
              </dd>
            </div>
          ) : null}
          {user.role === 'admin' &&
          (ticket.ml_category || ticket.rules_category) ? (
            <div>
              <dt>اقتراح ML التجريبي مقابل القواعد</dt>
              <dd>
                ML: {ticket.ml_category_ar ?? ticket.ml_category ?? '—'}
                {ticket.ml_confidence !== null
                  ? ` (الثقة ${formatPercent(ticket.ml_confidence)}${ticket.ml_low_confidence ? ' · منخفضة' : ''})`
                  : ''}
                {' · القواعد: '}
                {ticket.rules_category ?? ticket.maintenance_type}
                {ticket.ml_final_label
                  ? ` · التصنيف النهائي المعتمد: ${ticket.ml_final_label}`
                  : ' · لم يُراجع بشريًا بعد'}
              </dd>
            </div>
          ) : null}
          {ticket.reopen_count > 0 ? (
            <div>
              <dt>إعادة الفتح</dt>
              <dd>
                {ticket.reopen_count} مرة
                {ticket.reopened_at
                  ? ` · آخرها ${formatDateTime(ticket.reopened_at)}`
                  : ''}
                {ticket.last_reopen_reason
                  ? ` · السبب: ${ticket.last_reopen_reason}`
                  : ''}
              </dd>
            </div>
          ) : null}
          {ticket.status === 'cancelled' ? (
            <div>
              <dt>سبب الإلغاء</dt>
              <dd>
                {ticket.cancellation_reason ?? '—'}
                {ticket.cancelled_at
                  ? ` (${formatDateTime(ticket.cancelled_at)})`
                  : ''}
              </dd>
            </div>
          ) : null}
        </dl>

        {/* ---- Actions by role and status (backend enforces the same) ---- */}
        <div className="action-bar">
          {user.role === 'customer' && ticket.status !== 'cancelled' ? (
            <>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() =>
                  document
                    .getElementById('ticket-comments')
                    ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
                }
              >
                <MessageSquare size={17} /> مراسلة الفني/الإدارة
              </button>
              {isOpen ? (
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={busy}
                  onClick={() => {
                    setRescheduleAt(
                      ticket.preferred_visit_at
                        ? toLocalInputValue(
                            new Date(ticket.preferred_visit_at),
                          )
                        : '',
                    );
                    setRescheduleNote(ticket.preferred_visit_note ?? '');
                    setRescheduleError('');
                    setDialog('reschedule');
                  }}
                >
                  <CalendarClock size={17} /> طلب تغيير موعد الزيارة
                </button>
              ) : null}
            </>
          ) : null}
          {user.role === 'technician' && ticket.status === 'assigned' ? (
            <>
              <button
                type="button"
                className="btn btn-primary"
                disabled={busy}
                onClick={() => setDialog('accept')}
              >
                <UserCheck size={17} /> قبول البلاغ
              </button>
              <button
                type="button"
                className="btn btn-danger-outline"
                disabled={busy}
                onClick={() => setDialog('reject')}
              >
                <XCircle size={17} /> رفض مع سبب
              </button>
            </>
          ) : null}

          {user.role === 'technician' &&
          (ticket.status === 'accepted' || ticket.status === 'in_progress') ? (
            <>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={busy}
                onClick={() => {
                  setArrival(
                    toLocalInputValue(new Date(Date.now() + 60 * 60 * 1000)),
                  );
                  setArrivalError('');
                  setDialog('arrival');
                }}
              >
                <CalendarClock size={17} />
                {ticket.arrival_at ? 'تعديل موعد الوصول' : 'تحديد موعد الوصول'}
              </button>
              {ticket.status === 'accepted' ? (
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={busy}
                  onClick={() => setDialog('start')}
                >
                  <PlayCircle size={17} /> بدء العمل
                </button>
              ) : (
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={busy}
                  onClick={() => setDialog('complete')}
                >
                  <CheckCircle2 size={17} /> إنهاء البلاغ
                </button>
              )}
              <button
                type="button"
                className="btn btn-danger-outline"
                disabled={busy}
                onClick={() => setDialog('withdraw')}
              >
                <XCircle size={17} /> اعتذار مع سبب
              </button>
            </>
          ) : null}

          {user.role === 'admin' && ticket.status === 'new' ? (
            <>
              <button
                type="button"
                className="btn btn-primary"
                disabled={busy}
                onClick={() => setDialog('assign')}
              >
                <UserCheck size={17} /> إسناد تلقائي الآن
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={busy}
                onClick={() => {
                  setManualWarning('');
                  setManualConfirm(false);
                  setManualReason('');
                  setManualTechId('');
                  api
                    .adminListUsers('technician')
                    .then(setTechnicians)
                    .catch(() => setTechnicians([]));
                  setDialog('manual-assign');
                }}
              >
                <UserCheck size={17} /> إسناد يدوي لفني بعينه
              </button>
            </>
          ) : null}
          {canReassign ? (
            <button
              type="button"
              className="btn btn-secondary"
              disabled={busy}
              onClick={() => setDialog('reassign')}
            >
              <Repeat2 size={17} /> إعادة إسناد لفني آخر
            </button>
          ) : null}

          {user.role === 'admin' && isOpen ? (
            <button
              type="button"
              className="btn btn-secondary"
              disabled={busy}
              onClick={() => {
                setEditType(ticket.maintenance_type);
                setEditSeverity(ticket.severity);
                setEditPriority(ticket.priority);
                setEditReason('');
                setEditError('');
                setDialog('edit');
              }}
            >
              <PencilLine size={17} /> تعديل التصنيف
            </button>
          ) : null}
          {canCancel ? (
            <button
              type="button"
              className="btn btn-danger-outline"
              disabled={busy}
              onClick={() => setDialog('cancel')}
            >
              <XCircle size={17} /> إلغاء البلاغ مع سبب
            </button>
          ) : null}

          {canReopen ? (
            <button
              type="button"
              className="btn btn-secondary"
              disabled={busy}
              onClick={() => setDialog('reopen')}
            >
              <RefreshCw size={17} /> إعادة فتح البلاغ مع سبب
            </button>
          ) : null}
          {ticket.status === 'completed' &&
          user.role === 'customer' &&
          !customerReopenOpen ? (
            <p className="muted-note">
              انتهت مهلة إعادة الفتح (14 يومًا من الإنهاء)؛ تواصل مع
              الإدارة أو أنشئ بلاغًا جديدًا. ما زال بإمكانك التعليق
              والتقييم بالأسفل.
            </p>
          ) : null}
          {ticket.status === 'cancelled' ? (
            <p className="muted-note">
              هذا البلاغ ملغى ولا يمكن إعادة فتحه.
            </p>
          ) : null}
          {user.role === 'customer' && isOpen ? (
            <p className="muted-note">
              بعد اكتمال البلاغ ستتمكن من تقييم الخدمة، وإن عادت المشكلة
              يمكنك إعادة فتح البلاغ خلال 14 يومًا من الإنهاء.
            </p>
          ) : null}
        </div>
      </section>

      <TicketCosts ticket={ticket} user={user} onTicketChanged={setTicket} />

      <TicketInteractions
        ticket={ticket}
        user={user}
        onChanged={() => void refreshHistory()}
      />

      <div className="two-columns">
        <section className="card">
          <h2 className="section-title">سجل حالات البلاغ</h2>
          {history.length === 0 ? (
            <EmptyState title="لا يوجد سجل بعد" />
          ) : (
            <ol className="timeline">
              {history.map((entry) => (
                <li key={entry.id}>
                  <span className="timeline-dot" aria-hidden="true" />
                  <div>
                    <strong>{eventLabels[entry.event_type] ?? entry.event_type}</strong>
                    <small>
                      {formatDateTime(entry.created_at)}
                      {entry.actor_name ? ` · بواسطة ${entry.actor_name}` : ''}
                      {entry.from_status || entry.to_status
                        ? ` · ${entry.from_status ? ticketStatusLabels[entry.from_status] : '—'} ← ${entry.to_status ? ticketStatusLabels[entry.to_status] : '—'}`
                        : ''}
                    </small>
                    {entry.details ? <p>{entry.details}</p> : null}
                  </div>
                </li>
              ))}
            </ol>
          )}
        </section>

        <section className="card">
          <h2 className="section-title">سجل الإسنادات</h2>
          {assignments.length === 0 ? (
            <EmptyState
              title="لم يُسند البلاغ إلى أي فني بعد"
              hint="سيظهر هنا كل إسناد وردّ الفني عليه."
            />
          ) : (
            <ul className="assignment-list">
              {assignments.map((assignment) => (
                <li key={assignment.id}>
                  <div className="assignment-head">
                    <strong>
                      {assignment.technician_name ??
                        `فني #${assignment.technician_id}`}
                    </strong>
                    <AssignmentStatusBadge status={assignment.status} />
                  </div>
                  <small>أُسند في {formatDateTime(assignment.assigned_at)}</small>
                  {assignment.responded_at ? (
                    <small>الرد في {formatDateTime(assignment.responded_at)}</small>
                  ) : null}
                  {assignment.closed_at ? (
                    <small>أُغلق في {formatDateTime(assignment.closed_at)}</small>
                  ) : null}
                  {assignment.response_reason ? (
                    <p>السبب: {assignment.response_reason}</p>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      {/* ---- Dialogs ---- */}
      {dialog === 'accept' ? (
        <ConfirmModal
          title="قبول البلاغ"
          description={`هل تؤكد قبول البلاغ «${ticket.title}» والالتزام بتنفيذه؟`}
          submitLabel="نعم، قبول البلاغ"
          busy={busy}
          onCancel={() => setDialog(null)}
          onConfirm={() =>
            void run(
              () => api.acceptTicket(ticketId),
              () => 'تم قبول البلاغ. حدّد موعد الوصول ثم ابدأ العمل.',
            )
          }
        />
      ) : null}
      {dialog === 'start' ? (
        <ConfirmModal
          title="بدء العمل"
          description="سيتحول البلاغ إلى «قيد التنفيذ» وسيُبلَّغ العميل ببدء العمل."
          submitLabel="بدء العمل الآن"
          busy={busy}
          onCancel={() => setDialog(null)}
          onConfirm={() =>
            void run(
              () => api.startTicket(ticketId),
              () => 'بدأ العمل على البلاغ بنجاح.',
            )
          }
        />
      ) : null}
      {dialog === 'complete' ? (
        <ConfirmModal
          title="إنهاء البلاغ"
          description="هل أُنجزت الصيانة بالكامل؟ سيتحول البلاغ إلى «مكتمل» وسيُبلَّغ العميل."
          submitLabel="نعم، إنهاء البلاغ"
          busy={busy}
          onCancel={() => setDialog(null)}
          onConfirm={() =>
            void run(
              () => api.completeTicket(ticketId),
              () => 'تم إنهاء البلاغ بنجاح. شكرًا لك.',
            )
          }
        />
      ) : null}
      {dialog === 'assign' ? (
        <ConfirmModal
          title="إسناد البلاغ"
          description="سيُسند البلاغ تلقائيًا إلى الفني المؤهل الأقل عبئًا حاليًا إن وُجد."
          submitLabel="إسناد الآن"
          busy={busy}
          onCancel={() => setDialog(null)}
          onConfirm={() =>
            void run(
              () => api.assignTicket(ticketId),
              (updated) =>
                updated.technician_name
                  ? `تم إسناد البلاغ إلى الفني ${updated.technician_name}.`
                  : 'تم تنفيذ طلب الإسناد.',
            )
          }
        />
      ) : null}
      {dialog === 'manual-assign' ? (
        <Modal title="إسناد يدوي لفني بعينه" onClose={() => setDialog(null)}>
          <p className="modal-desc">
            اختر الفني واذكر السبب. إن وُجد عدم تطابق (تخصص/منطقة/دوام/
            إجازة/حد أقصى) سيظهر تحذير ولن يتم الإسناد إلا بتأكيدك
            التجاوز، ويُسجَّل كل ذلك في سجل التدقيق.
          </p>
          <label className="field">
            <span>الفني *</span>
            <select
              value={manualTechId}
              disabled={busy}
              onChange={(event) => {
                setManualTechId(event.target.value);
                setManualWarning('');
                setManualConfirm(false);
              }}
            >
              <option value="">اختر فنيًا…</option>
              {technicians.map((tech) => (
                <option key={tech.id} value={tech.id}>
                  {tech.full_name} ({tech.username}) ·{' '}
                  {availabilityLabels[tech.availability ?? 'available']}
                  {tech.specialties?.length
                    ? ` · ${tech.specialties.join('، ')}`
                    : ' · فني عام'}
                  {tech.is_active ? '' : ' · معطّل'}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>سبب الإسناد اليدوي *</span>
            <textarea
              value={manualReason}
              rows={3}
              maxLength={1000}
              disabled={busy}
              onChange={(event) => setManualReason(event.target.value)}
              placeholder="مثال: لا يوجد متخصص متاح اليوم والعميل بلا ماء"
            />
          </label>
          {manualWarning ? (
            <>
              <div className="error-banner" role="alert">
                {manualWarning}
              </div>
              <label className="chip-check">
                <input
                  type="checkbox"
                  checked={manualConfirm}
                  disabled={busy}
                  onChange={(event) =>
                    setManualConfirm(event.target.checked)
                  }
                />
                أؤكد الإسناد رغم عدم التطابق
              </label>
            </>
          ) : null}
          <div className="modal-actions">
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => setDialog(null)}
            >
              تراجع
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={
                busy ||
                !manualTechId ||
                manualReason.trim().length < 3 ||
                (Boolean(manualWarning) && !manualConfirm)
              }
              onClick={() => {
                setBusy(true);
                api
                  .adminAssignTechnician(ticketId, {
                    technician_id: Number(manualTechId),
                    reason: manualReason.trim(),
                    confirm_mismatch: manualConfirm,
                  })
                  .then(async (updated) => {
                    setTicket(updated);
                    setDialog(null);
                    toast(
                      'success',
                      `تم إسناد البلاغ يدويًا إلى ${updated.technician_name ?? 'الفني'}.`,
                    );
                    window.dispatchEvent(
                      new Event('smc:notifications-changed'),
                    );
                    await refreshHistory();
                  })
                  .catch((err) => {
                    const message = errorMessage(err);
                    if (message.includes('عدم تطابق')) {
                      setManualWarning(message);
                    } else {
                      toast('error', message);
                    }
                  })
                  .finally(() => setBusy(false));
              }}
            >
              {busy ? <Loader2 className="spin" size={17} /> : null}
              إسناد يدوي
            </button>
          </div>
        </Modal>
      ) : null}
      {dialog === 'reject' ? (
        <ReasonModal
          title="رفض البلاغ"
          description="سيُسند البلاغ تلقائيًا إلى فني آخر إن توفر، وسيصل سبب الرفض إلى الإدارة."
          submitLabel="تأكيد الرفض"
          danger
          busy={busy}
          onCancel={() => setDialog(null)}
          onSubmit={(reason) =>
            void run(
              () => api.rejectTicket(ticketId, reason),
              (updated) =>
                updated.technician_name
                  ? `تم رفض البلاغ وإعادة إسناده إلى ${updated.technician_name}.`
                  : 'تم رفض البلاغ وهو بانتظار إسناد فني آخر.',
            )
          }
        />
      ) : null}
      {dialog === 'withdraw' ? (
        <ReasonModal
          title="الاعتذار عن البلاغ"
          description="الاعتذار متاح حتى بعد بدء العمل. سيُسند البلاغ إلى فني آخر إن توفر، وسيصل السبب إلى الإدارة والعميل."
          submitLabel="تأكيد الاعتذار"
          danger
          busy={busy}
          onCancel={() => setDialog(null)}
          onSubmit={(reason) =>
            void run(
              () => api.withdrawTicket(ticketId, reason),
              (updated) =>
                updated.technician_name
                  ? `تم تسجيل الاعتذار وإعادة إسناد البلاغ إلى ${updated.technician_name}.`
                  : 'تم تسجيل الاعتذار والبلاغ بانتظار إسناد فني آخر.',
            )
          }
        />
      ) : null}
      {dialog === 'cancel' ? (
        <ReasonModal
          title="إلغاء البلاغ"
          description="لا يمكن التراجع عن الإلغاء. سيُبلَّغ الفني المسند إن وُجد."
          submitLabel="تأكيد إلغاء البلاغ"
          danger
          busy={busy}
          onCancel={() => setDialog(null)}
          onSubmit={(reason) =>
            void run(
              () => api.cancelTicket(ticketId, reason),
              () => 'تم إلغاء البلاغ بنجاح.',
            )
          }
        />
      ) : null}
      {dialog === 'reassign' ? (
        <ReasonModal
          title="إعادة إسناد البلاغ"
          description="سيُسحب البلاغ من الفني الحالي ويُسند تلقائيًا إلى فني آخر مؤهل إن توفر."
          submitLabel="تأكيد إعادة الإسناد"
          busy={busy}
          onCancel={() => setDialog(null)}
          onSubmit={(reason) =>
            void run(
              () => api.reassignTicket(ticketId, reason),
              (updated) =>
                updated.technician_name
                  ? `أُعيد إسناد البلاغ إلى الفني ${updated.technician_name}.`
                  : 'سُحب البلاغ من الفني الحالي وهو بانتظار فني متاح.',
            )
          }
        />
      ) : null}
      {dialog === 'reopen' ? (
        <ReasonModal
          title="إعادة فتح البلاغ"
          description={
            'سيعود البلاغ إلى دورة العمل ويُعاد إسناده تلقائيًا وفق ' +
            'قواعد الإسناد المعتادة (قد يعود إلى الفني السابق أو غيره)، ' +
            (user.role === 'customer'
              ? 'وسنرد عليك بموعد جديد بعد إعادة الفتح. '
              : 'وتُحسب مهل SLA من لحظة إعادة الفتح. ') +
            'تقييمك السابق يبقى محفوظًا وموسومًا «قبل إعادة الفتح».' +
            (user.role === 'customer'
              ? ' إعادة الفتح متاحة خلال 14 يومًا من الإنهاء.'
              : '')
          }
          submitLabel="تأكيد إعادة الفتح"
          busy={busy}
          onCancel={() => setDialog(null)}
          onSubmit={(reason) =>
            void run(
              () => api.reopenTicket(ticketId, reason),
              (updated) =>
                updated.technician_name
                  ? `أُعيد فتح البلاغ وأُسند إلى الفني ${updated.technician_name}.`
                  : 'أُعيد فتح البلاغ وهو بانتظار إسناد فني متاح.',
            )
          }
        />
      ) : null}
      {dialog === 'edit' ? (
        <Modal title="تعديل تصنيف البلاغ" onClose={() => setDialog(null)}>
          <p className="modal-desc">
            لا يمكن تخفيض الخطورة دون حد السلامة الذي حددته قواعد النظام
            ({severityLabels[ticket.severity_floor]}). يُسجَّل التعديل وسببه
            في سجل البلاغ وسجل التدقيق، ويُبلَّغ العميل والفني.
          </p>
          <div className="form-grid">
            <label className="field">
              <span>نوع الصيانة</span>
              <select
                value={editType}
                onChange={(e) => setEditType(e.target.value)}
              >
                {maintenanceTypes.map((value) => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>الخطورة</span>
              <select
                value={editSeverity}
                onChange={(e) => setEditSeverity(e.target.value as Severity)}
              >
                {severities.map((value) => (
                  <option key={value} value={value}>
                    {severityLabels[value]}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>الأولوية</span>
              <select
                value={editPriority}
                onChange={(e) => setEditPriority(e.target.value as Priority)}
              >
                {priorities.map((value) => (
                  <option key={value} value={value}>
                    {priorityLabels[value]}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label className="field">
            <span>سبب التعديل *</span>
            <textarea
              value={editReason}
              maxLength={1000}
              rows={3}
              onChange={(e) => {
                setEditReason(e.target.value);
                setEditError('');
              }}
              placeholder="اكتب سبب تعديل التصنيف…"
            />
          </label>
          {editError ? <p className="field-error">{editError}</p> : null}
          <div className="modal-actions">
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => setDialog(null)}
            >
              تراجع
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy}
              onClick={() => {
                if (editReason.trim().length < 3) {
                  setEditError('سبب التعديل إلزامي (3 أحرف على الأقل).');
                  return;
                }
                void run(
                  () =>
                    api.adminUpdateClassification(ticketId, {
                      maintenance_type: editType,
                      severity: editSeverity,
                      priority: editPriority,
                      reason: editReason.trim(),
                    }),
                  () => 'تم تعديل تصنيف البلاغ وتسجيله في التدقيق.',
                );
              }}
            >
              {busy ? <Loader2 className="spin" size={17} /> : null}
              حفظ التصنيف
            </button>
          </div>
        </Modal>
      ) : null}
      {dialog === 'reschedule' ? (
        <Modal title="طلب تغيير موعد الزيارة" onClose={() => setDialog(null)}>
          <p className="modal-desc">
            اختر الموعد الذي يناسبك؛ سيصل طلبك إلى الإدارة والفني المسند
            كتعليق على البلاغ، وسنحاول مراعاته. هذا لا يغيّر أولوية البلاغ
            أو موعد الرد المتوقع.
          </p>
          <label className="field">
            <span>الموعد المفضل *</span>
            <input
              type="datetime-local"
              value={rescheduleAt}
              min={toLocalInputValue(new Date())}
              disabled={busy}
              onChange={(event) => {
                setRescheduleAt(event.target.value);
                setRescheduleError('');
              }}
            />
          </label>
          <label className="field">
            <span>ملاحظة (اختياري)</span>
            <textarea
              rows={3}
              value={rescheduleNote}
              maxLength={500}
              disabled={busy}
              placeholder="مثال: أفضل الفترة المسائية"
              onChange={(event) => setRescheduleNote(event.target.value)}
            />
          </label>
          {rescheduleError ? (
            <p className="field-error">{rescheduleError}</p>
          ) : null}
          <div className="modal-actions">
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => setDialog(null)}
            >
              تراجع
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy}
              onClick={() => {
                if (!rescheduleAt) {
                  setRescheduleError('اختر الموعد المفضل أولًا.');
                  return;
                }
                const when = new Date(rescheduleAt);
                if (
                  Number.isNaN(when.getTime()) ||
                  when.getTime() <= Date.now()
                ) {
                  setRescheduleError('الموعد المفضل يجب أن يكون في المستقبل.');
                  return;
                }
                void run(
                  () =>
                    api.rescheduleTicket(
                      ticketId,
                      when.toISOString(),
                      rescheduleNote,
                    ),
                  (updated) =>
                    `وصل طلب تغيير الموعد إلى الإدارة والفني. موعدك المفضل الآن: ${formatDateTime(updated.preferred_visit_at)}.`,
                );
              }}
            >
              {busy ? <Loader2 className="spin" size={17} /> : null}
              إرسال طلب تغيير الموعد
            </button>
          </div>
        </Modal>
      ) : null}
      {dialog === 'arrival' ? (
        <Modal title="تحديد موعد الوصول" onClose={() => setDialog(null)}>
          <p className="modal-desc">
            اختر موعد وصولك المتوقع إلى موقع البلاغ؛ سيُبلَّغ العميل به.
          </p>
          <label className="field">
            <span>موعد الوصول *</span>
            <input
              type="datetime-local"
              value={arrival}
              min={toLocalInputValue(new Date())}
              onChange={(event) => {
                setArrival(event.target.value);
                setArrivalError('');
              }}
            />
          </label>
          {arrivalError ? <p className="field-error">{arrivalError}</p> : null}
          <div className="modal-actions">
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => setDialog(null)}
            >
              تراجع
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy}
              onClick={submitArrival}
            >
              {busy ? <Loader2 className="spin" size={17} /> : null}
              حفظ موعد الوصول
            </button>
          </div>
        </Modal>
      ) : null}
    </>
  );
}
