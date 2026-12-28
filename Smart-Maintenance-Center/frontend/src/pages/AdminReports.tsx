import { useCallback, useEffect, useState } from 'react';
import {
  Download,
  Loader2,
  Package,
  Pencil,
  Plus,
  RefreshCw,
  Trash2,
  Wallet,
} from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  ConfirmModal,
  EmptyState,
  ErrorBanner,
  Modal,
  Spinner,
  useToast,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import {
  formatHalalas,
  halalasToSarInput,
  sarToHalalas,
} from '../lib/labels';
import type {
  CostReport,
  CostReportGroup,
  GroupReportRow,
  Part,
  PerformanceReport,
} from '../lib/types';

function num(value: number | null, suffix = ''): string {
  return value === null || value === undefined ? '—' : `${value}${suffix}`;
}

function Bar({ value, max }: { value: number; max: number }) {
  const width = max > 0 ? Math.max(2, Math.round((100 * value) / max)) : 0;
  return (
    <span className="css-bar" aria-hidden="true">
      <span style={{ width: `${width}%` }} />
    </span>
  );
}

function GroupTable({
  title,
  rows,
}: {
  title: string;
  rows: GroupReportRow[];
}) {
  const max = Math.max(0, ...rows.map((row) => row.total));
  return (
    <section className="card">
      <h2>{title}</h2>
      {rows.length === 0 ? (
        <p>لا بيانات في الفترة المحددة.</p>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>الاسم</th>
                <th>الإجمالي</th>
                <th>مفتوح</th>
                <th>مكتمل</th>
                <th>حرج</th>
                <th>متأخر</th>
                <th>متوسط الإصلاح</th>
                <th>متوسط الاستجابة</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.name}>
                  <td data-label="الاسم">
                    <strong>{row.name}</strong>
                    <Bar value={row.total} max={max} />
                  </td>
                  <td data-label="الإجمالي">{row.total}</td>
                  <td data-label="مفتوح">{row.open}</td>
                  <td data-label="مكتمل">{row.completed}</td>
                  <td data-label="حرج">{row.critical}</td>
                  <td data-label="متأخر">
                    {row.overdue}
                    {row.overdue_rate !== null
                      ? ` (${row.overdue_rate}٪)`
                      : ''}
                  </td>
                  <td data-label="متوسط الإصلاح">
                    {num(row.avg_repair_hours, ' ساعة')}
                  </td>
                  <td data-label="متوسط الاستجابة">
                    {num(row.avg_response_hours, ' ساعة')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export function AdminReportsPage() {
  const toast = useToast();
  const [report, setReport] = useState<PerformanceReport | null>(null);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [exporting, setExporting] = useState(false);

  const params = useCallback(
    () => ({
      date_from: dateFrom ? new Date(dateFrom).toISOString() : undefined,
      date_to: dateTo
        ? new Date(`${dateTo}T23:59:59`).toISOString()
        : undefined,
    }),
    [dateFrom, dateTo],
  );

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setReport(await api.adminPerformanceReport(params()));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [params]);

  useEffect(() => {
    void load();
  }, [load]);

  const exportCsv = async () => {
    setExporting(true);
    try {
      await api.adminExportPerformanceCsv(params());
      toast('success', 'تم تصدير التقرير CSV يفتح في Excel.');
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setExporting(false);
    }
  };

  const kpis = report?.kpis;
  return (
    <>
      <PageHead
        title="تقارير الأداء وزمن الإصلاح"
        subtitle="زمن الاستجابة من الإنشاء أو إعادة الفتح حتى القبول أو إسناد الإدارة، وزمن الإصلاح من الإنشاء حتى الإنهاء، وزمن العمل من البدء حتى الإنهاء. تجاوز SLA يعني الإنهاء بعد مهلة الإصلاح أو بقاء البلاغ مفتوحًا بعدها."
        actions={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => void load()}>
              <RefreshCw size={16} /> تحديث
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => void exportCsv()}
              disabled={exporting || !report}
            >
              <Download size={16} /> تصدير CSV لExcel
            </button>
          </>
        }
      />
      <div className="filter-bar card">
        <label className="field field-inline">
          <span>من تاريخ</span>
          <input
            type="date"
            value={dateFrom}
            onChange={(event) => setDateFrom(event.target.value)}
          />
        </label>
        <label className="field field-inline">
          <span>إلى تاريخ</span>
          <input
            type="date"
            value={dateTo}
            onChange={(event) => setDateTo(event.target.value)}
          />
        </label>
      </div>
      {loading ? (
        <Spinner label="جارٍ حساب التقرير…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : !report || !kpis ? (
        <EmptyState title="لا تقرير" hint="حدد فترة فيها بلاغات." />
      ) : (
        <>
          <section className="kpi-grid">
            {[
              ['إجمالي البلاغات', kpis.total_tickets],
              ['مفتوحة', kpis.open_tickets],
              ['مكتملة', kpis.completed_tickets],
              ['حرجة', kpis.critical_tickets],
              ['بانتظار الإسناد', kpis.waiting_assignment],
              ['أُعيد فتحها', kpis.reopened_tickets],
              ['متوسط الاستجابة', num(kpis.avg_response_hours, ' ساعة')],
              ['متوسط الإصلاح', num(kpis.avg_repair_hours, ' ساعة')],
              [
                'تجاوزات SLA',
                `${kpis.sla_breaches}${
                  kpis.sla_breach_rate !== null
                    ? ` (${kpis.sla_breach_rate}٪)`
                    : ''
                }`,
              ],
              [
                'متوسط التقييم',
                kpis.rating_average === null
                  ? '—'
                  : `${kpis.rating_average} من 5 (${kpis.rating_count})`,
              ],
            ].map(([label, value]) => (
              <article key={label} className="card kpi-card">
                <small>{label}</small>
                <strong>{value}</strong>
              </article>
            ))}
          </section>

          <section className="card">
            <h2>أداء الفنيين</h2>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>الفني</th>
                    <th>مسند/مقبول/مرفوض/معتذر</th>
                    <th>مكتمل/مفتوح</th>
                    <th>نسبة القبول</th>
                    <th>الاستجابة</th>
                    <th>الإصلاح/العمل</th>
                    <th>SLA</th>
                    <th>التقييم</th>
                  </tr>
                </thead>
                <tbody>
                  {report.technicians.map((row) => (
                    <tr key={row.technician_id}>
                      <td data-label="الفني">
                        <strong>{row.full_name}</strong>
                        <small className="cell-sub">
                          {row.username}
                          {row.is_active ? '' : ' · معطّل'}
                        </small>
                      </td>
                      <td data-label="مسند/مقبول/مرفوض/معتذر">
                        {row.assigned}/{row.accepted}/{row.rejected}/
                        {row.withdrawn}
                      </td>
                      <td data-label="مكتمل/مفتوح">
                        {row.completed}/{row.open_now}
                      </td>
                      <td data-label="نسبة القبول">
                        {num(row.acceptance_rate, '٪')}
                      </td>
                      <td data-label="الاستجابة">
                        {num(row.avg_response_hours, ' ساعة')}
                      </td>
                      <td data-label="الإصلاح/العمل">
                        {num(row.avg_repair_hours, ' س')} /{' '}
                        {num(row.avg_work_hours, ' س')}
                      </td>
                      <td data-label="SLA">
                        {row.sla_breaches}
                        {row.sla_breach_rate !== null
                          ? ` (${row.sla_breach_rate}٪)`
                          : ''}
                      </td>
                      <td data-label="التقييم">
                        {row.rating_average === null
                          ? '—'
                          : `${row.rating_average} (${row.rating_count})`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <GroupTable title="حسب نوع الصيانة" rows={report.by_type} />
          <GroupTable title="حسب المبنى" rows={report.by_building} />
        </>
      )}

      <CostReportSection params={params()} />
      <PartsSection />
    </>
  );
}

/* ---- Phase 4: cost report (same date filters as performance report) ---- */

function CostGroupTable({
  title,
  rows,
}: {
  title: string;
  rows: CostReportGroup[];
}) {
  return (
    <section className="card">
      <h2>{title}</h2>
      {rows.length === 0 ? (
        <p>لا تكاليف معتمدة في الفترة المحددة.</p>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>الاسم</th>
                <th>الإجمالي المعتمد</th>
                <th>عدد البنود</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.key}>
                  <td data-label="الاسم">
                    <strong>{row.key}</strong>
                  </td>
                  <td data-label="الإجمالي المعتمد">
                    {formatHalalas(row.total_halalas)}
                  </td>
                  <td data-label="عدد البنود">{row.count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function CostReportSection({
  params,
}: {
  params: { date_from?: string; date_to?: string };
}) {
  const toast = useToast();
  const [report, setReport] = useState<CostReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [exporting, setExporting] = useState(false);
  const dateFrom = params.date_from;
  const dateTo = params.date_to;

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setReport(
        await api.adminCostReport({ date_from: dateFrom, date_to: dateTo }),
      );
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [dateFrom, dateTo]);

  useEffect(() => {
    void load();
  }, [load]);

  const exportCsv = async () => {
    setExporting(true);
    try {
      await api.adminExportCostsCsv({
        date_from: dateFrom,
        date_to: dateTo,
      });
      toast('success', 'تم تصدير تقرير التكاليف CSV يفتح في Excel.');
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setExporting(false);
    }
  };

  return (
    <section className="phase4-section">
      <div className="section-head">
        <h2 className="section-title">
          <Wallet size={19} /> تقرير التكاليف (نفس فترة التقرير أعلاه)
        </h2>
        <div className="row-actions">
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => void load()}
          >
            <RefreshCw size={15} /> تحديث
          </button>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            disabled={exporting || !report}
            onClick={() => void exportCsv()}
          >
            <Download size={15} /> تصدير التكاليف CSV
          </button>
        </div>
      </div>
      {loading ? (
        <p className="muted-note">جارٍ حساب تقرير التكاليف…</p>
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : report ? (
        <>
          <section className="kpi-grid">
            <article className="card kpi-card">
              <small>إجمالي التكاليف المعتمدة</small>
              <strong>{formatHalalas(report.total_approved_halalas)}</strong>
            </article>
            <article className="card kpi-card">
              <small>مسودات بانتظار الاعتماد</small>
              <strong>{formatHalalas(report.total_draft_halalas)}</strong>
            </article>
          </section>
          <CostGroupTable title="التكاليف حسب المبنى" rows={report.by_building} />
          <CostGroupTable title="التكاليف حسب نوع الصيانة" rows={report.by_type} />
          <CostGroupTable
            title="التكاليف حسب الفني"
            rows={report.by_technician}
          />
        </>
      ) : null}
    </section>
  );
}

/* ---- Phase 4: parts catalog management ---- */

interface PartForm {
  name: string;
  priceSar: string;
  stockQty: string;
  lowStockThreshold: string;
  isActive: boolean;
}

const emptyPartForm: PartForm = {
  name: '',
  priceSar: '',
  stockQty: '',
  lowStockThreshold: '',
  isActive: true,
};

function PartsSection() {
  const toast = useToast();
  const [parts, setParts] = useState<Part[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Part | null>(null);
  const [form, setForm] = useState<PartForm>(emptyPartForm);
  const [formError, setFormError] = useState('');
  const [deleting, setDeleting] = useState<Part | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setParts(await api.listParts());
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const submitForm = async () => {
    const priceHalalas = sarToHalalas(form.priceSar);
    if (!form.name.trim()) {
      setFormError('يرجى كتابة اسم القطعة.');
      return;
    }
    if (priceHalalas === null) {
      setFormError('يرجى إدخال السعر الافتراضي بالريال (مثال: 75.25).');
      return;
    }
    const stockQty =
      form.stockQty.trim() === '' ? null : Number(form.stockQty);
    const threshold =
      form.lowStockThreshold.trim() === ''
        ? null
        : Number(form.lowStockThreshold);
    if (
      (stockQty !== null && (!Number.isInteger(stockQty) || stockQty < 0)) ||
      (threshold !== null && (!Number.isInteger(threshold) || threshold < 0))
    ) {
      setFormError('المخزون وحد التنبيه يجب أن يكونا أعدادًا صحيحة غير سالبة، أو فارغين.');
      return;
    }
    const input = {
      name: form.name.trim(),
      default_price_halalas: priceHalalas,
      stock_qty: stockQty,
      low_stock_threshold: threshold,
      is_active: form.isActive,
    };
    setBusy(true);
    try {
      if (editing) {
        await api.adminUpdatePart(editing.id, input);
        toast('success', 'تم تحديث القطعة في الكتالوج.');
      } else {
        await api.adminCreatePart(input);
        toast('success', 'أُضيفت القطعة إلى الكتالوج.');
      }
      setFormOpen(false);
      await load();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleting) return;
    setBusy(true);
    try {
      await api.adminDeletePart(deleting.id);
      toast('success', `حُذفت قطعة «${deleting.name}» من الكتالوج.`);
      setDeleting(null);
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card phase4-section">
      <div className="section-head">
        <h2 className="section-title">
          <Package size={19} /> كتالوج قطع الغيار
        </h2>
        <button
          type="button"
          className="btn btn-primary btn-sm"
          onClick={() => {
            setEditing(null);
            setForm(emptyPartForm);
            setFormError('');
            setFormOpen(true);
          }}
        >
          <Plus size={15} /> قطعة جديدة
        </button>
      </div>
      <p className="muted-note">
        يختار الفني أو المدير القطعة عند إضافة بند تكلفة فيُملأ سعرها
        الافتراضي تلقائيًا (قابل للتعديل في البند). المخزون اختياري؛ عند
        بلوغه حد التنبيه تظهر شارة «مخزون منخفض».
      </p>
      {loading ? (
        <p className="muted-note">جارٍ تحميل كتالوج القطع…</p>
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : parts.length === 0 ? (
        <EmptyState
          title="لا قطع في الكتالوج بعد"
          hint="أضف القطع الشائعة وأسعارها الافتراضية لتسريع إدخال التكاليف."
        />
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>القطعة</th>
                <th>السعر الافتراضي</th>
                <th>المخزون</th>
                <th>الحالة</th>
                <th>إجراءات</th>
              </tr>
            </thead>
            <tbody>
              {parts.map((part) => (
                <tr key={part.id}>
                  <td data-label="القطعة">
                    <strong>{part.name}</strong>
                    {part.low_stock ? (
                      <span className="badge badge-alert part-low-badge">
                        مخزون منخفض
                      </span>
                    ) : null}
                  </td>
                  <td data-label="السعر الافتراضي">
                    {formatHalalas(part.default_price_halalas)}
                  </td>
                  <td data-label="المخزون">
                    {part.stock_qty === null ? 'غير مُتتبَّع' : part.stock_qty}
                    {part.low_stock_threshold !== null
                      ? ` (تنبيه عند ${part.low_stock_threshold})`
                      : ''}
                  </td>
                  <td data-label="الحالة">
                    <span
                      className={`badge ${
                        part.is_active ? 'badge-active' : 'badge-inactive'
                      }`}
                    >
                      {part.is_active ? 'نشطة' : 'معطّلة'}
                    </span>
                  </td>
                  <td data-label="إجراءات">
                    <div className="row-actions">
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        disabled={busy}
                        onClick={() => {
                          setEditing(part);
                          setForm({
                            name: part.name,
                            priceSar: halalasToSarInput(
                              part.default_price_halalas,
                            ),
                            stockQty:
                              part.stock_qty === null
                                ? ''
                                : String(part.stock_qty),
                            lowStockThreshold:
                              part.low_stock_threshold === null
                                ? ''
                                : String(part.low_stock_threshold),
                            isActive: part.is_active,
                          });
                          setFormError('');
                          setFormOpen(true);
                        }}
                      >
                        <Pencil size={15} /> تعديل
                      </button>
                      <button
                        type="button"
                        className="btn btn-danger-outline btn-sm"
                        disabled={busy}
                        onClick={() => setDeleting(part)}
                      >
                        <Trash2 size={15} /> حذف
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {formOpen ? (
        <Modal
          title={editing ? 'تعديل قطعة' : 'قطعة جديدة في الكتالوج'}
          onClose={() => setFormOpen(false)}
        >
          <label className="field">
            <span>اسم القطعة *</span>
            <input
              value={form.name}
              disabled={busy}
              maxLength={200}
              placeholder="مثال: محبس رئيسي 3/4 بوصة"
              onChange={(event) =>
                setForm((current) => ({ ...current, name: event.target.value }))
              }
            />
          </label>
          <div className="form-grid">
            <label className="field">
              <span>السعر الافتراضي بالريال *</span>
              <input
                type="number"
                inputMode="decimal"
                min="0"
                step="0.01"
                value={form.priceSar}
                disabled={busy}
                placeholder="مثال: 75.25"
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    priceSar: event.target.value,
                  }))
                }
              />
            </label>
            <label className="field">
              <span>كمية المخزون (اختياري)</span>
              <input
                type="number"
                inputMode="numeric"
                min="0"
                step="1"
                value={form.stockQty}
                disabled={busy}
                placeholder="فارغ = غير مُتتبَّع"
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    stockQty: event.target.value,
                  }))
                }
              />
            </label>
            <label className="field">
              <span>حد تنبيه المخزون المنخفض (اختياري)</span>
              <input
                type="number"
                inputMode="numeric"
                min="0"
                step="1"
                value={form.lowStockThreshold}
                disabled={busy}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    lowStockThreshold: event.target.value,
                  }))
                }
              />
            </label>
          </div>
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
            القطعة نشطة وتظهر عند إضافة التكاليف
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
              {editing ? 'حفظ التعديل' : 'إضافة القطعة'}
            </button>
          </div>
        </Modal>
      ) : null}

      {deleting ? (
        <ConfirmModal
          title="حذف قطعة من الكتالوج"
          description={`هل تؤكد حذف قطعة «${deleting.name}»؟ بنود التكلفة السابقة التي استخدمتها تبقى كما هي.`}
          submitLabel="نعم، حذف القطعة"
          danger
          busy={busy}
          onCancel={() => setDeleting(null)}
          onConfirm={() => void confirmDelete()}
        />
      ) : null}
    </section>
  );
}
