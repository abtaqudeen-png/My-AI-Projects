import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { RefreshCw, Search } from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  AssignmentStatusBadge,
  EmptyState,
  ErrorBanner,
  Spinner,
  TicketStatusBadge,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import {
  assignmentStatusLabels,
  assignmentStatuses,
  formatDateTime,
} from '../lib/labels';
import type { Assignment, AssignmentStatus } from '../lib/types';

export function AdminAssignmentsPage() {
  const [items, setItems] = useState<Assignment[]>([]);
  const [status, setStatus] = useState<AssignmentStatus | ''>('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setItems(await api.adminAssignments(status || undefined));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [status]);

  useEffect(() => {
    void load();
  }, [load]);

  const visible = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return items;
    return items.filter((item) =>
      [
        String(item.id),
        String(item.ticket_id),
        item.ticket_title ?? '',
        item.customer_name ?? '',
        item.technician_name ?? '',
        item.response_reason ?? '',
      ]
        .join(' ')
        .toLowerCase()
        .includes(term),
    );
  }, [items, search]);

  return (
    <>
      <PageHead
        title="سجل الإسنادات"
        subtitle="كل محاولات إسناد البلاغات إلى الفنيين، بما فيها الرفض والاعتذار وأسبابهما."
        actions={
          <button type="button" className="btn btn-ghost" onClick={() => void load()}>
            <RefreshCw size={16} /> تحديث
          </button>
        }
      />

      <div className="filter-bar card">
        <label className="search-box">
          <Search size={17} />
          <input
            type="search"
            value={search}
            placeholder="ابحث برقم البلاغ أو عنوانه أو العميل أو الفني أو السبب…"
            onChange={(event) => setSearch(event.target.value)}
            aria-label="بحث في الإسنادات"
          />
        </label>
        <label className="field field-inline">
          <span>حالة الإسناد</span>
          <select
            value={status}
            onChange={(event) =>
              setStatus(event.target.value as AssignmentStatus | '')
            }
          >
            <option value="">كل الحالات</option>
            {assignmentStatuses.map((value) => (
              <option key={value} value={value}>
                {assignmentStatusLabels[value]}
              </option>
            ))}
          </select>
        </label>
      </div>

      {loading ? (
        <Spinner label="جارٍ تحميل سجل الإسنادات…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : visible.length === 0 ? (
        <EmptyState
          title="لا توجد إسنادات مطابقة"
          hint="ستظهر هنا محاولات الإسناد عند إنشاء البلاغات وإسنادها."
        />
      ) : (
        <section className="card">
          <p className="result-count">عدد الإسنادات المعروضة: {visible.length}</p>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>البلاغ</th>
                  <th>العميل</th>
                  <th>الفني</th>
                  <th>حالة الإسناد</th>
                  <th>حالة البلاغ</th>
                  <th>وقت الإسناد</th>
                  <th>الوقت المفضل</th>
                  <th>وقت الرد</th>
                  <th>وقت الإغلاق</th>
                  <th>وقت الإنجاز</th>
                  <th>السبب</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((item) => (
                  <tr key={item.id}>
                    <td data-label="البلاغ">
                      <Link to={`/admin/tickets/${item.ticket_id}`} className="text-link">
                        #{item.ticket_id}
                        {item.ticket_title ? ` — ${item.ticket_title}` : ''}
                      </Link>
                    </td>
                    <td data-label="العميل">{item.customer_name ?? '—'}</td>
                    <td data-label="الفني">{item.technician_name ?? `فني #${item.technician_id}`}</td>
                    <td data-label="حالة الإسناد">
                      <AssignmentStatusBadge status={item.status} />
                    </td>
                    <td data-label="حالة البلاغ">
                      {item.ticket_status ? (
                        <TicketStatusBadge status={item.ticket_status} />
                      ) : (
                        '—'
                      )}
                    </td>
                    <td data-label="وقت الإسناد">{formatDateTime(item.assigned_at)}</td>
                    <td data-label="الوقت المفضل">
                      {formatDateTime(item.preferred_visit_at)}
                    </td>
                    <td data-label="وقت الرد">
                      {formatDateTime(item.responded_at)}
                    </td>
                    <td data-label="وقت الإغلاق">
                      {formatDateTime(item.closed_at)}
                    </td>
                    <td data-label="وقت الإنجاز">
                      {formatDateTime(item.completed_at)}
                    </td>
                    <td data-label="السبب">{item.response_reason ?? '—'}</td>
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
