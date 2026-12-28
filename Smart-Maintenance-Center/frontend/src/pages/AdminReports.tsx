import { useCallback, useEffect, useState } from 'react';
import { Download, RefreshCw } from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  EmptyState,
  ErrorBanner,
  Spinner,
  useToast,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import type { GroupReportRow, PerformanceReport } from '../lib/types';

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
    </>
  );
}
