import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { RefreshCw } from 'lucide-react';
import { PageHead } from '../components/Layout';
import { EmptyState, ErrorBanner, Spinner } from '../components/ui';
import { api, errorMessage } from '../lib/api';
import { auditActionLabels, formatDateTime } from '../lib/labels';
import type { AuditLogEntry } from '../lib/types';

function snapshotText(raw: string | null): string {
  if (!raw) return '—';
  try {
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    return Object.entries(parsed)
      .map(([key, value]) => `${key}: ${String(value)}`)
      .join('، ');
  } catch {
    return raw;
  }
}

export function AdminAuditLogPage() {
  const [items, setItems] = useState<AuditLogEntry[]>([]);
  const [action, setAction] = useState('');
  const [entityType, setEntityType] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setItems(
        await api.adminAuditLog({
          action: action || undefined,
          entity_type: entityType || undefined,
          date_from: dateFrom ? new Date(dateFrom).toISOString() : undefined,
          date_to: dateTo ? new Date(dateTo).toISOString() : undefined,
          limit: 200,
        }),
      );
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [action, entityType, dateFrom, dateTo]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <>
      <PageHead
        title="سجل التدقيق"
        subtitle="من غيّر ماذا ومتى: تعديلات التصنيف، الإسناد والإلغاء، الإجراءات الجماعية، تصعيد SLA، وعمليات المستخدمين. لا تُسجَّل كلمات المرور أبدًا."
        actions={
          <button type="button" className="btn btn-ghost" onClick={() => void load()}>
            <RefreshCw size={16} /> تحديث
          </button>
        }
      />

      <div className="filter-bar card">
        <label className="field field-inline">
          <span>الإجراء</span>
          <select value={action} onChange={(e) => setAction(e.target.value)}>
            <option value="">كل الإجراءات</option>
            {Object.entries(auditActionLabels).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="field field-inline">
          <span>الكيان</span>
          <select
            value={entityType}
            onChange={(e) => setEntityType(e.target.value)}
          >
            <option value="">الكل</option>
            <option value="ticket">بلاغ</option>
            <option value="user">مستخدم</option>
          </select>
        </label>
        <label className="field field-inline">
          <span>من تاريخ</span>
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
          />
        </label>
        <label className="field field-inline">
          <span>إلى تاريخ</span>
          <input
            type="date"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
          />
        </label>
      </div>

      {loading ? (
        <Spinner label="جارٍ تحميل سجل التدقيق…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : items.length === 0 ? (
        <EmptyState
          title="لا توجد سجلات مطابقة"
          hint="ستظهر هنا عمليات الإدارة وتصعيدات SLA عند حدوثها."
        />
      ) : (
        <section className="card">
          <p className="result-count">عدد السجلات المعروضة: {items.length}</p>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>الوقت</th>
                  <th>الفاعل</th>
                  <th>الإجراء</th>
                  <th>الكيان</th>
                  <th>قبل</th>
                  <th>بعد</th>
                  <th>السبب</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id}>
                    <td data-label="الوقت">{formatDateTime(item.created_at)}</td>
                    <td data-label="الفاعل">
                      {item.actor_name ??
                        (item.actor_id ? `مستخدم #${item.actor_id}` : 'النظام')}
                    </td>
                    <td data-label="الإجراء">
                      {auditActionLabels[item.action] ?? item.action}
                    </td>
                    <td data-label="الكيان">
                      {item.entity_type === 'ticket' && item.entity_id ? (
                        <Link
                          to={`/admin/tickets/${item.entity_id}`}
                          className="text-link"
                        >
                          بلاغ #{item.entity_id}
                        </Link>
                      ) : (
                        `${item.entity_type === 'user' ? 'مستخدم' : item.entity_type} #${item.entity_id ?? '—'}`
                      )}
                    </td>
                    <td data-label="قبل">{snapshotText(item.before)}</td>
                    <td data-label="بعد">{snapshotText(item.after)}</td>
                    <td data-label="السبب">{item.reason ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  );
}
