import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CalendarClock,
  ChevronDown,
  ChevronUp,
  Loader2,
  Pause,
  Pencil,
  Play,
  Plus,
  RefreshCw,
  SkipForward,
  Trash2,
  WandSparkles,
} from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  ConfirmModal,
  EmptyState,
  ErrorBanner,
  Modal,
  ReasonModal,
  Spinner,
  useToast,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import {
  dueStateLabels,
  formatDateTime,
  frequencyLabels,
  maintenanceTypes,
  occurrenceStatusLabels,
} from '../lib/labels';
import type {
  FrequencyKind,
  PreventiveOccurrence,
  PreventivePlan,
  PreventivePlanInput,
  User,
} from '../lib/types';

function toLocalInputValue(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

interface PlanForm {
  title: string;
  maintenanceType: string;
  buildingNumber: string;
  buildingWide: boolean;
  apartmentNumber: string;
  customerId: string;
  frequencyKind: FrequencyKind;
  intervalDays: string;
  nextDueAt: string;
  technicianId: string;
  checklist: string;
  notes: string;
  isActive: boolean;
}

function emptyForm(): PlanForm {
  return {
    title: '',
    maintenanceType: maintenanceTypes[0],
    buildingNumber: '',
    buildingWide: true,
    apartmentNumber: '',
    customerId: '',
    frequencyKind: 'monthly',
    intervalDays: '30',
    nextDueAt: toLocalInputValue(new Date(Date.now() + 24 * 60 * 60 * 1000)),
    technicianId: '',
    checklist: '',
    notes: '',
    isActive: true,
  };
}

function formFromPlan(plan: PreventivePlan): PlanForm {
  return {
    title: plan.title,
    maintenanceType: plan.maintenance_type,
    buildingNumber: plan.building_number,
    buildingWide: !plan.apartment_number,
    apartmentNumber: plan.apartment_number ?? '',
    customerId: plan.customer_id ? String(plan.customer_id) : '',
    frequencyKind: plan.frequency_kind,
    intervalDays: plan.interval_days ? String(plan.interval_days) : '30',
    nextDueAt: toLocalInputValue(new Date(plan.next_due_at)),
    technicianId: plan.preferred_technician_id
      ? String(plan.preferred_technician_id)
      : '',
    checklist: plan.checklist ?? '',
    notes: plan.notes ?? '',
    isActive: plan.is_active,
  };
}

function frequencyText(plan: PreventivePlan): string {
  if (plan.frequency_kind === 'custom') {
    return plan.interval_days
      ? `كل ${plan.interval_days} يوم`
      : 'مخصصة';
  }
  return frequencyLabels[plan.frequency_kind] ?? plan.frequency_kind;
}

function dueBadgeClass(plan: PreventivePlan): string {
  if (plan.due_state === 'overdue') return 'badge badge-alert';
  if (plan.due_state === 'due') return 'badge badge-warn';
  if (plan.due_state === 'paused') return 'badge badge-inactive';
  return 'badge badge-plain';
}

export function AdminPreventivePage() {
  const toast = useToast();
  const [plans, setPlans] = useState<PreventivePlan[]>([]);
  const [dueCount, setDueCount] = useState(0);
  const [overdueCount, setOverdueCount] = useState(0);
  const [customers, setCustomers] = useState<User[]>([]);
  const [technicians, setTechnicians] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<PreventivePlan | null>(null);
  const [form, setForm] = useState<PlanForm>(emptyForm);
  const [formError, setFormError] = useState('');
  const [skipping, setSkipping] = useState<PreventivePlan | null>(null);
  const [postponing, setPostponing] = useState<PreventivePlan | null>(null);
  const [postponeDate, setPostponeDate] = useState('');
  const [postponeReason, setPostponeReason] = useState('');
  const [postponeError, setPostponeError] = useState('');
  const [deleting, setDeleting] = useState<PreventivePlan | null>(null);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [occurrences, setOccurrences] = useState<
    Record<number, PreventiveOccurrence[]>
  >({});

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [list, customerList, technicianList] = await Promise.all([
        api.adminPreventivePlans(),
        api.adminListUsers('customer').catch(() => [] as User[]),
        api.adminListUsers('technician').catch(() => [] as User[]),
      ]);
      setPlans(list.plans);
      setDueCount(list.due_count);
      setOverdueCount(list.overdue_count);
      setCustomers(customerList.filter((user) => user.is_active));
      setTechnicians(technicianList.filter((user) => user.is_active));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const runCheck = async () => {
    setBusy(true);
    try {
      const result = await api.adminPreventiveCheck();
      toast(
        'success',
        result.generated > 0
          ? `وُلّد ${result.generated} بلاغ صيانة دورية مستحق.`
          : 'لا خطط مستحقة الآن؛ لم يُولَّد أي بلاغ.',
      );
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const generateNow = async (plan: PreventivePlan) => {
    setBusy(true);
    try {
      const result = await api.adminGeneratePreventivePlan(plan.id);
      toast(
        'success',
        result.generated
          ? `وُلّد بلاغ الصيانة الدورية${result.ticket_id ? ` #${result.ticket_id}` : ''} من خطة «${plan.title}».`
          : 'لم يُولَّد بلاغ جديد (ربما وُلّد مسبقًا لهذا الاستحقاق).',
      );
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const togglePause = async (plan: PreventivePlan) => {
    setBusy(true);
    try {
      if (plan.is_active) {
        await api.adminPausePreventivePlan(plan.id);
        toast('success', `أُوقفت خطة «${plan.title}» مؤقتًا.`);
      } else {
        await api.adminResumePreventivePlan(plan.id);
        toast('success', `استُؤنفت خطة «${plan.title}».`);
      }
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const submitSkip = async (reason: string) => {
    if (!skipping) return;
    setBusy(true);
    try {
      await api.adminSkipPreventivePlan(skipping.id, reason);
      toast('success', 'تُخطّي الاستحقاق الحالي وانتقلت الخطة للموعد التالي.');
      setSkipping(null);
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const submitPostpone = async () => {
    if (!postponing) return;
    const when = new Date(postponeDate);
    if (!postponeDate || Number.isNaN(when.getTime())) {
      setPostponeError('يرجى اختيار موعد الاستحقاق الجديد.');
      return;
    }
    if (postponeReason.trim().length < 3) {
      setPostponeError('يرجى كتابة سبب التأجيل (3 أحرف على الأقل).');
      return;
    }
    setBusy(true);
    try {
      await api.adminPostponePreventivePlan(
        postponing.id,
        when.toISOString(),
        postponeReason.trim(),
      );
      toast('success', 'أُجّلت الخطة إلى الموعد الجديد.');
      setPostponing(null);
      await load();
    } catch (err) {
      setPostponeError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleting) return;
    setBusy(true);
    try {
      await api.adminDeletePreventivePlan(deleting.id);
      toast('success', `حُذفت خطة «${deleting.title}».`);
      setDeleting(null);
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const toggleOccurrences = async (plan: PreventivePlan) => {
    if (expandedId === plan.id) {
      setExpandedId(null);
      return;
    }
    setExpandedId(plan.id);
    if (!occurrences[plan.id]) {
      try {
        const list = await api.adminPreventiveOccurrences(plan.id);
        setOccurrences((current) => ({ ...current, [plan.id]: list }));
      } catch (err) {
        toast('error', errorMessage(err));
        setOccurrences((current) => ({ ...current, [plan.id]: [] }));
      }
    }
  };

  const submitForm = async () => {
    const due = new Date(form.nextDueAt);
    if (!form.title.trim()) {
      setFormError('يرجى كتابة عنوان الخطة.');
      return;
    }
    if (!form.buildingNumber.trim()) {
      setFormError('يرجى كتابة رقم المبنى.');
      return;
    }
    if (!form.buildingWide && !form.apartmentNumber.trim()) {
      setFormError('يرجى كتابة رقم الشقة أو تفعيل «للمبنى كله».');
      return;
    }
    if (!form.nextDueAt || Number.isNaN(due.getTime())) {
      setFormError('يرجى اختيار موعد الاستحقاق التالي.');
      return;
    }
    let intervalDays: number | null = null;
    if (form.frequencyKind === 'custom') {
      intervalDays = Number(form.intervalDays);
      if (!Number.isInteger(intervalDays) || intervalDays < 1) {
        setFormError('الفاصل المخصص يجب أن يكون عدد أيام صحيحًا (1 على الأقل).');
        return;
      }
    }
    const input: PreventivePlanInput = {
      title: form.title.trim(),
      maintenance_type: form.maintenanceType,
      building_number: form.buildingNumber.trim(),
      apartment_number: form.buildingWide
        ? null
        : form.apartmentNumber.trim(),
      customer_id: form.customerId ? Number(form.customerId) : null,
      frequency_kind: form.frequencyKind,
      interval_days: intervalDays,
      next_due_at: due.toISOString(),
      preferred_technician_id: form.technicianId
        ? Number(form.technicianId)
        : null,
      checklist: form.checklist.trim() || null,
      notes: form.notes.trim() || null,
      is_active: form.isActive,
    };
    setBusy(true);
    try {
      if (editing) {
        await api.adminUpdatePreventivePlan(editing.id, input);
        toast('success', 'تم تحديث خطة الصيانة الدورية.');
      } else {
        await api.adminCreatePreventivePlan(input);
        toast('success', 'أُنشئت خطة الصيانة الدورية.');
      }
      setFormOpen(false);
      await load();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHead
        title="الصيانة الدورية الوقائية"
        subtitle="خطط صيانة متكررة تُولّد بلاغات عند استحقاقها. تنبيه صادق: لا يوجد مجدول يعمل في الخلفية على الخادم؛ توليد البلاغات المستحقة يحدث عند فتح هذه الصفحة والضغط على «فحص المستحقة الآن» أو «توليد الآن» لكل خطة."
        actions={
          <>
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => void runCheck()}
            >
              <WandSparkles size={16} /> فحص المستحقة الآن
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => void load()}
            >
              <RefreshCw size={16} /> تحديث
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                setEditing(null);
                setForm(emptyForm());
                setFormError('');
                setFormOpen(true);
              }}
            >
              <Plus size={16} /> خطة جديدة
            </button>
          </>
        }
      />

      {loading ? (
        <Spinner label="جارٍ تحميل خطط الصيانة الدورية…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : (
        <>
          <section className="kpi-grid">
            <article className="card kpi-card">
              <small>كل الخطط</small>
              <strong>{plans.length}</strong>
            </article>
            <article className="card kpi-card">
              <small>مستحقة الآن</small>
              <strong>{dueCount}</strong>
            </article>
            <article className="card kpi-card">
              <small>متأخرة عن موعدها</small>
              <strong>{overdueCount}</strong>
            </article>
            <article className="card kpi-card">
              <small>موقوفة مؤقتًا</small>
              <strong>{plans.filter((plan) => !plan.is_active).length}</strong>
            </article>
          </section>

          {plans.length === 0 ? (
            <EmptyState
              title="لا خطط صيانة دورية بعد"
              hint="أنشئ أول خطة (مثال: فحص تكييف شهري لمبنى) وستُولّد بلاغًا عند استحقاقها."
            />
          ) : (
            <div className="plan-grid">
              {plans.map((plan) => (
                <article key={plan.id} className="card plan-card">
                  <div className="plan-head">
                    <strong>{plan.title}</strong>
                    <span className={dueBadgeClass(plan)}>
                      {dueStateLabels[plan.due_state] ?? plan.due_state}
                    </span>
                  </div>
                  <dl className="plan-meta">
                    <div>
                      <dt>النوع / التكرار</dt>
                      <dd>
                        {plan.maintenance_type} · {frequencyText(plan)}
                      </dd>
                    </div>
                    <div>
                      <dt>الموقع</dt>
                      <dd>
                        مبنى {plan.building_number}
                        {plan.apartment_number
                          ? ` · شقة ${plan.apartment_number}`
                          : ' · المبنى كله'}
                      </dd>
                    </div>
                    <div>
                      <dt>الاستحقاق التالي</dt>
                      <dd>{formatDateTime(plan.next_due_at)}</dd>
                    </div>
                    <div>
                      <dt>العميل / الفني المفضل</dt>
                      <dd>
                        {plan.customer_name ?? 'غير محدد'} /{' '}
                        {plan.preferred_technician_name ?? 'غير محدد'}
                      </dd>
                    </div>
                    <div>
                      <dt>مرات التوليد</dt>
                      <dd>
                        {plan.occurrences_count}
                        {plan.last_generated_at
                          ? ` · آخرها ${formatDateTime(plan.last_generated_at)}`
                          : ''}
                        {plan.last_ticket_id ? (
                          <>
                            {' · '}
                            <Link
                              to={`/admin/tickets/${plan.last_ticket_id}`}
                              className="text-link"
                            >
                              آخر بلاغ #{plan.last_ticket_id}
                            </Link>
                          </>
                        ) : null}
                      </dd>
                    </div>
                  </dl>
                  {plan.checklist ? (
                    <p className="plan-text">
                      <strong>قائمة الفحص:</strong> {plan.checklist}
                    </p>
                  ) : null}
                  {plan.notes ? (
                    <p className="plan-text">
                      <strong>ملاحظات:</strong> {plan.notes}
                    </p>
                  ) : null}

                  <div className="row-actions plan-actions">
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={busy || !plan.is_active}
                      onClick={() => void generateNow(plan)}
                    >
                      <CalendarClock size={15} /> توليد بلاغ الآن
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      disabled={busy}
                      onClick={() => {
                        setEditing(plan);
                        setForm(formFromPlan(plan));
                        setFormError('');
                        setFormOpen(true);
                      }}
                    >
                      <Pencil size={15} /> تعديل
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      disabled={busy || !plan.is_active}
                      onClick={() => setSkipping(plan)}
                    >
                      <SkipForward size={15} /> تخطي
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      disabled={busy || !plan.is_active}
                      onClick={() => {
                        setPostponing(plan);
                        setPostponeDate(
                          toLocalInputValue(
                            new Date(
                              Math.max(
                                Date.now(),
                                new Date(plan.next_due_at).getTime(),
                              ) +
                                7 * 24 * 60 * 60 * 1000,
                            ),
                          ),
                        );
                        setPostponeReason('');
                        setPostponeError('');
                      }}
                    >
                      <CalendarClock size={15} /> تأجيل
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      disabled={busy}
                      onClick={() => void togglePause(plan)}
                    >
                      {plan.is_active ? (
                        <Pause size={15} />
                      ) : (
                        <Play size={15} />
                      )}
                      {plan.is_active ? 'إيقاف مؤقت' : 'استئناف'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger-outline btn-sm"
                      disabled={busy}
                      onClick={() => setDeleting(plan)}
                    >
                      <Trash2 size={15} /> حذف
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => void toggleOccurrences(plan)}
                      aria-expanded={expandedId === plan.id}
                    >
                      {expandedId === plan.id ? (
                        <ChevronUp size={15} />
                      ) : (
                        <ChevronDown size={15} />
                      )}
                      سجل الاستحقاقات
                    </button>
                  </div>

                  {expandedId === plan.id ? (
                    occurrences[plan.id] === undefined ? (
                      <p className="muted-note">جارٍ تحميل السجل…</p>
                    ) : occurrences[plan.id].length === 0 ? (
                      <p className="muted-note">
                        لا استحقاقات مسجلة لهذه الخطة بعد.
                      </p>
                    ) : (
                      <ul className="occurrence-list">
                        {occurrences[plan.id].map((occurrence) => (
                          <li key={occurrence.id}>
                            <span
                              className={`badge ${
                                occurrence.status === 'completed'
                                  ? 'badge-active'
                                  : occurrence.status === 'skipped'
                                    ? 'badge-inactive'
                                    : 'badge-plain'
                              }`}
                            >
                              {occurrenceStatusLabels[occurrence.status] ??
                                occurrence.status}
                            </span>
                            <span>
                              استحقاق {formatDateTime(occurrence.due_at)}
                              {occurrence.ticket_id ? (
                                <>
                                  {' · '}
                                  <Link
                                    to={`/admin/tickets/${occurrence.ticket_id}`}
                                    className="text-link"
                                  >
                                    بلاغ #{occurrence.ticket_id}
                                  </Link>
                                </>
                              ) : null}
                              {occurrence.skip_reason
                                ? ` · السبب: ${occurrence.skip_reason}`
                                : ''}
                              {occurrence.completed_at
                                ? ` · اكتمل ${formatDateTime(occurrence.completed_at)}`
                                : ''}
                            </span>
                          </li>
                        ))}
                      </ul>
                    )
                  ) : null}
                </article>
              ))}
            </div>
          )}
        </>
      )}

      {formOpen ? (
        <Modal
          title={editing ? 'تعديل خطة صيانة دورية' : 'خطة صيانة دورية جديدة'}
          onClose={() => setFormOpen(false)}
        >
          <label className="field">
            <span>عنوان الخطة *</span>
            <input
              value={form.title}
              disabled={busy}
              maxLength={200}
              placeholder="مثال: فحص تكييف شهري"
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  title: event.target.value,
                }))
              }
            />
          </label>
          <div className="form-grid">
            <label className="field">
              <span>نوع الصيانة *</span>
              <select
                value={form.maintenanceType}
                disabled={busy}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    maintenanceType: event.target.value,
                  }))
                }
              >
                {maintenanceTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>رقم المبنى *</span>
              <input
                value={form.buildingNumber}
                disabled={busy}
                maxLength={50}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    buildingNumber: event.target.value,
                  }))
                }
              />
            </label>
          </div>
          <label className="check-field">
            <input
              type="checkbox"
              checked={form.buildingWide}
              disabled={busy}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  buildingWide: event.target.checked,
                }))
              }
            />
            الخطة للمبنى كله (بدون شقة محددة)
          </label>
          {!form.buildingWide ? (
            <label className="field">
              <span>رقم الشقة *</span>
              <input
                value={form.apartmentNumber}
                disabled={busy}
                maxLength={50}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    apartmentNumber: event.target.value,
                  }))
                }
              />
            </label>
          ) : null}
          <div className="form-grid">
            <label className="field">
              <span>العميل (اختياري)</span>
              <select
                value={form.customerId}
                disabled={busy}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    customerId: event.target.value,
                  }))
                }
              >
                <option value="">بدون عميل محدد</option>
                {customers.map((customer) => (
                  <option key={customer.id} value={customer.id}>
                    {customer.full_name} ({customer.username})
                    {customer.building_number
                      ? ` · مبنى ${customer.building_number}`
                      : ''}
                    {customer.apartment_number
                      ? ` شقة ${customer.apartment_number}`
                      : ''}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>الفني المفضل (اختياري)</span>
              <select
                value={form.technicianId}
                disabled={busy}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    technicianId: event.target.value,
                  }))
                }
              >
                <option value="">إسناد تلقائي</option>
                {technicians.map((technician) => (
                  <option key={technician.id} value={technician.id}>
                    {technician.full_name} ({technician.username})
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="form-grid">
            <label className="field">
              <span>التكرار *</span>
              <select
                value={form.frequencyKind}
                disabled={busy}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    frequencyKind: event.target.value as FrequencyKind,
                  }))
                }
              >
                <option value="weekly">أسبوعية</option>
                <option value="monthly">شهرية</option>
                <option value="quarterly">ربع سنوية</option>
                <option value="custom">مخصصة (كل عدد أيام)</option>
              </select>
            </label>
            {form.frequencyKind === 'custom' ? (
              <label className="field">
                <span>كل كم يوم؟ *</span>
                <input
                  type="number"
                  inputMode="numeric"
                  min="1"
                  step="1"
                  value={form.intervalDays}
                  disabled={busy}
                  onChange={(event) =>
                    setForm((current) => ({
                      ...current,
                      intervalDays: event.target.value,
                    }))
                  }
                />
              </label>
            ) : null}
            <label className="field">
              <span>الاستحقاق التالي *</span>
              <input
                type="datetime-local"
                value={form.nextDueAt}
                disabled={busy}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    nextDueAt: event.target.value,
                  }))
                }
              />
            </label>
          </div>
          <label className="field">
            <span>قائمة الفحص (اختياري)</span>
            <textarea
              rows={3}
              value={form.checklist}
              disabled={busy}
              maxLength={2000}
              placeholder="مثال: تنظيف الفلاتر، قياس ضغط الغاز، فحص التصريف"
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  checklist: event.target.value,
                }))
              }
            />
          </label>
          <label className="field">
            <span>ملاحظات (اختياري)</span>
            <textarea
              rows={2}
              value={form.notes}
              disabled={busy}
              maxLength={2000}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  notes: event.target.value,
                }))
              }
            />
          </label>
          <label className="check-field">
            <input
              type="checkbox"
              checked={form.isActive}
              disabled={busy}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  isActive: event.target.checked,
                }))
              }
            />
            الخطة نشطة
          </label>
          {formError ? <p className="field-error">{formError}</p> : null}
          <div className="modal-actions">
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => setFormOpen(false)}
            >
              تراجع
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy}
              onClick={() => void submitForm()}
            >
              {busy ? <Loader2 className="spin" size={17} /> : null}
              {editing ? 'حفظ التعديل' : 'إنشاء الخطة'}
            </button>
          </div>
        </Modal>
      ) : null}

      {skipping ? (
        <ReasonModal
          title="تخطي الاستحقاق الحالي"
          description={`سيُتخطى استحقاق خطة «${skipping.title}» الحالي دون توليد بلاغ، وتنتقل الخطة إلى موعدها التالي. يبقى التخطي مسجلًا في سجل الاستحقاقات.`}
          submitLabel="تخطي مع السبب"
          busy={busy}
          onCancel={() => setSkipping(null)}
          onSubmit={(reason) => void submitSkip(reason)}
        />
      ) : null}

      {postponing ? (
        <Modal title="تأجيل خطة صيانة دورية" onClose={() => setPostponing(null)}>
          <p className="modal-desc">
            تأجيل استحقاق خطة «{postponing.title}» (الحالي:{' '}
            {formatDateTime(postponing.next_due_at)}) إلى موعد جديد، مع تسجيل
            السبب في سجل الاستحقاقات.
          </p>
          <label className="field">
            <span>موعد الاستحقاق الجديد *</span>
            <input
              type="datetime-local"
              value={postponeDate}
              disabled={busy}
              onChange={(event) => setPostponeDate(event.target.value)}
            />
          </label>
          <label className="field">
            <span>سبب التأجيل *</span>
            <textarea
              rows={3}
              value={postponeReason}
              disabled={busy}
              maxLength={1000}
              placeholder="مثال: العميل مسافر هذا الأسبوع"
              onChange={(event) => setPostponeReason(event.target.value)}
            />
          </label>
          {postponeError ? <p className="field-error">{postponeError}</p> : null}
          <div className="modal-actions">
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => setPostponing(null)}
            >
              تراجع
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy}
              onClick={() => void submitPostpone()}
            >
              {busy ? <Loader2 className="spin" size={17} /> : null}
              تأجيل الخطة
            </button>
          </div>
        </Modal>
      ) : null}

      {deleting ? (
        <ConfirmModal
          title="حذف خطة صيانة دورية"
          description={`هل تؤكد حذف خطة «${deleting.title}»؟ لن تُولّد بلاغات جديدة منها بعد الحذف.`}
          submitLabel="نعم، حذف الخطة"
          danger
          busy={busy}
          onCancel={() => setDeleting(null)}
          onConfirm={() => void confirmDelete()}
        />
      ) : null}
    </>
  );
}
