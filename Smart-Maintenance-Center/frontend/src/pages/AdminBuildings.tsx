import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Building2, RefreshCw, Search } from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  EmptyState,
  ErrorBanner,
  SeverityBadge,
  Spinner,
  TicketStatusBadge,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import { formatDateTime } from '../lib/labels';
import type { BuildingBoardEntry } from '../lib/types';

export function AdminBuildingsPage() {
  const [buildings, setBuildings] = useState<BuildingBoardEntry[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setBuildings(await api.adminBuildings(search.trim() || undefined));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 250);
    return () => window.clearTimeout(timer);
  }, [load]);

  return (
    <>
      <PageHead
        title="لوحة المباني والوحدات"
        subtitle="كل مبنى ووحداته: البلاغات المفتوحة والحرجة والمتأخرة والمكتملة، وسكان الوحدة، وآخر بلاغ. اضغط الوحدة لعرض بلاغاتها مفلترة."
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
            placeholder="ابحث برقم المبنى أو الشقة أو اسم العميل…"
            onChange={(event) => setSearch(event.target.value)}
            aria-label="بحث في المباني"
          />
        </label>
      </div>
      {loading ? (
        <Spinner label="جارٍ تحميل لوحة المباني…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : buildings.length === 0 ? (
        <EmptyState
          title="لا مباني مطابقة"
          hint="تظهر المباني من حسابات العملاء وبلاغاتهم؛ لا بيانات مخترعة هنا."
        />
      ) : (
        buildings.map((building) => (
          <section key={building.building_number} className="card building-card">
            <div className="building-head">
              <h2>
                <Building2 size={19} /> مبنى {building.building_number}
              </h2>
              <div className="stat-chips">
                <span className="badge">مفتوح: {building.open_tickets}</span>
                {building.critical_open > 0 ? (
                  <span className="badge badge-critical">
                    حرج مفتوح: {building.critical_open}
                  </span>
                ) : null}
                {building.overdue > 0 ? (
                  <span className="badge badge-overdue">
                    متأخر: {building.overdue}
                  </span>
                ) : null}
                <span className="badge">
                  مكتمل: {building.completed_tickets}
                </span>
                <span className="badge">الإجمالي: {building.total_tickets}</span>
              </div>
            </div>
            <div className="unit-grid">
              {building.units.map((unit) => (
                <article
                  key={`${unit.building_number}-${unit.apartment_number}`}
                  className="unit-card"
                >
                  <div className="unit-head">
                    <strong>شقة {unit.apartment_number}</strong>
                    <Link
                      className="btn btn-ghost btn-sm"
                      to={`/admin/tickets?building=${encodeURIComponent(
                        unit.building_number,
                      )}&apartment=${encodeURIComponent(unit.apartment_number)}`}
                    >
                      بلاغات الوحدة
                    </Link>
                  </div>
                  <small className="cell-sub">
                    {unit.customers.length
                      ? unit.customers
                          .map(
                            (customer) =>
                              `${customer.full_name} (${customer.username})${
                                customer.is_active ? '' : ' — معطّل'
                              }`,
                          )
                          .join('، ')
                      : 'لا عميل مسجل لهذه الوحدة'}
                  </small>
                  <div className="stat-chips">
                    <span className="badge">مفتوح: {unit.open_tickets}</span>
                    {unit.critical_open > 0 ? (
                      <span className="badge badge-critical">
                        حرج: {unit.critical_open}
                      </span>
                    ) : null}
                    {unit.overdue > 0 ? (
                      <span className="badge badge-overdue">
                        متأخر: {unit.overdue}
                      </span>
                    ) : null}
                    <span className="badge">
                      مكتمل: {unit.completed_tickets}
                    </span>
                  </div>
                  {unit.latest_ticket ? (
                    <p className="unit-latest">
                      آخر بلاغ:{' '}
                      <Link to={`/admin/tickets/${unit.latest_ticket.id}`}>
                        #{unit.latest_ticket.id} {unit.latest_ticket.title}
                      </Link>{' '}
                      <TicketStatusBadge status={unit.latest_ticket.status} />{' '}
                      <SeverityBadge severity={unit.latest_ticket.severity} />
                      <small className="cell-sub">
                        {unit.latest_ticket.maintenance_type} ·{' '}
                        {formatDateTime(unit.latest_ticket.created_at)}
                      </small>
                    </p>
                  ) : (
                    <p className="unit-latest">لا بلاغات بعد لهذه الوحدة.</p>
                  )}
                </article>
              ))}
            </div>
          </section>
        ))
      )}
    </>
  );
}
