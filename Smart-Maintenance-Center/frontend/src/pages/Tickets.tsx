import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { PlusCircle, RefreshCw, Search } from 'lucide-react';
import { PageHead } from '../components/Layout';
import { TicketCard } from '../components/TicketCard';
import { EmptyState, ErrorBanner, Spinner } from '../components/ui';
import { api, errorMessage } from '../lib/api';
import { homePathForRole, useAuth } from '../lib/auth';
import { ticketStatusLabels, ticketStatuses } from '../lib/labels';
import type { Ticket, TicketStatus } from '../lib/types';

export function TicketsPage() {
  const { user } = useAuth();
  const location = useLocation();
  const initialStatus = (location.state as { status?: TicketStatus } | null)
    ?.status;
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [status, setStatus] = useState<TicketStatus | ''>(initialStatus ?? '');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setTickets(await api.listTickets(status || undefined));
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
    if (!term) return tickets;
    return tickets.filter((ticket) =>
      [
        String(ticket.id),
        ticket.title,
        ticket.description,
        ticket.maintenance_type,
        ticket.building_number,
        ticket.apartment_number,
        ticket.customer_name ?? '',
        ticket.technician_name ?? '',
      ]
        .join(' ')
        .toLowerCase()
        .includes(term),
    );
  }, [tickets, search]);

  if (!user) return null;
  const home = homePathForRole(user.role);
  const title =
    user.role === 'admin'
      ? 'كل البلاغات'
      : user.role === 'technician'
        ? 'بلاغاتي المسندة'
        : 'بلاغاتي';
  const subtitle =
    user.role === 'admin'
      ? 'متابعة جميع بلاغات الصيانة وإدارتها.'
      : user.role === 'technician'
        ? 'البلاغات المسندة إليك حاليًا وسجل بلاغاتك السابقة.'
        : 'بلاغات الصيانة الخاصة بك وحالتها الحالية.';

  return (
    <>
      <PageHead
        title={title}
        subtitle={subtitle}
        actions={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => void load()}>
              <RefreshCw size={16} /> تحديث
            </button>
            {user.role === 'customer' ? (
              <Link to={`${home}/tickets/new`} className="btn btn-primary">
                <PlusCircle size={17} /> بلاغ جديد
              </Link>
            ) : null}
          </>
        }
      />

      <div className="filter-bar card">
        <label className="search-box">
          <Search size={17} />
          <input
            type="search"
            value={search}
            placeholder="ابحث برقم البلاغ أو العنوان أو المبنى أو الاسم…"
            onChange={(event) => setSearch(event.target.value)}
            aria-label="بحث في البلاغات"
          />
        </label>
        <label className="field field-inline">
          <span>الحالة</span>
          <select
            value={status}
            onChange={(event) =>
              setStatus(event.target.value as TicketStatus | '')
            }
          >
            <option value="">كل الحالات</option>
            {ticketStatuses.map((value) => (
              <option key={value} value={value}>
                {ticketStatusLabels[value]}
              </option>
            ))}
          </select>
        </label>
      </div>

      {loading ? (
        <Spinner label="جارٍ تحميل البلاغات…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : visible.length === 0 ? (
        <EmptyState
          title="لا توجد بلاغات مطابقة"
          hint={
            user.role === 'customer'
              ? 'أنشئ بلاغ صيانة جديدًا وسيظهر هنا فور إنشائه.'
              : 'ستظهر البلاغات هنا عند توفرها أو عند تغيير عوامل التصفية.'
          }
        />
      ) : (
        <>
          <p className="result-count">عدد البلاغات المعروضة: {visible.length}</p>
          <div className="ticket-grid">
            {visible.map((ticket) => (
              <TicketCard
                key={ticket.id}
                ticket={ticket}
                basePath={home}
                showCustomer={user.role !== 'customer'}
              />
            ))}
          </div>
        </>
      )}
    </>
  );
}
