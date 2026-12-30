import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router-dom';
import { Download, PlusCircle, Printer, RefreshCw, Search } from 'lucide-react';
import { PageHead } from '../components/Layout';
import { TicketCard } from '../components/TicketCard';
import {
  EmptyState,
  ErrorBanner,
  ConfirmModal,
  ReasonModal,
  SkeletonList,
  useToast,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import { homePathForRole, useAuth } from '../lib/auth';
import {
  maintenanceTypes,
  priorities,
  priorityLabels,
  severities,
  severityLabels,
  ticketStatusLabels,
  ticketStatuses,
} from '../lib/labels';
import type {
  Priority,
  Severity,
  Ticket,
  TicketFilters,
  TicketStatus,
  User,
} from '../lib/types';

export function TicketsPage() {
  const { user } = useAuth();
  const toast = useToast();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const queryStatus = searchParams.get('status');
  const isCompletedView = location.pathname.endsWith('/completed');
  const initialStatus =
    (location.state as { status?: TicketStatus } | null)?.status ??
    (queryStatus &&
    (ticketStatuses as readonly string[]).includes(queryStatus)
      ? (queryStatus as TicketStatus)
      : isCompletedView
        ? 'completed'
        : undefined);
  const isAdmin = user?.role === 'admin';
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [technicians, setTechnicians] = useState<User[]>([]);
  const [status, setStatus] = useState<TicketStatus | ''>(initialStatus ?? '');
  const [severity, setSeverity] = useState<Severity | ''>('');
  const [priority, setPriority] = useState<Priority | ''>('');
  const [maintenanceType, setMaintenanceType] = useState('');
  const [technicianId, setTechnicianId] = useState('');
  const [building, setBuilding] = useState(searchParams.get('building') ?? '');
  const [apartment, setApartment] = useState(searchParams.get('apartment') ?? '');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [criticalOnly, setCriticalOnly] = useState(false);
  const [overdueOnly, setOverdueOnly] = useState(false);
  const [sort, setSort] = useState<'newest' | 'priority' | 'urgency'>('newest');
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [bulkPriority, setBulkPriority] = useState<Priority>('high');
  const [bulkDialog, setBulkDialog] = useState<'assign' | 'priority' | null>(
    null,
  );
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const filters = useCallback((): TicketFilters => {
    return {
      status: status || undefined,
      severity: severity || undefined,
      priority: priority || undefined,
      maintenance_type: maintenanceType || undefined,
      technician_id: technicianId ? Number(technicianId) : undefined,
      building_number: building.trim() || undefined,
      apartment_number: apartment.trim() || undefined,
      date_from: dateFrom
        ? new Date(`${dateFrom}T00:00:00`).toISOString()
        : undefined,
      // End of the chosen day, so tickets created that day are included.
      date_to: dateTo
        ? new Date(`${dateTo}T23:59:59.999`).toISOString()
        : undefined,
      critical_only: criticalOnly || undefined,
      overdue_only: overdueOnly || undefined,
      search: search.trim() || undefined,
      sort,
      limit: 200,
    };
  }, [
    status, severity, priority, maintenanceType, technicianId, building,
    apartment, dateFrom, dateTo, criticalOnly, overdueOnly, search, sort,
  ]);

  // Guards against out-of-order responses: only the latest request
  // may replace the list (a slow silent refresh must not undo a
  // newer filter change).
  const loadSeq = useRef(0);
  const load = useCallback(
    async (silent = false) => {
      const seq = ++loadSeq.current;
      if (!silent) {
        setLoading(true);
        setError('');
      }
      try {
        const result = await api.listTicketsFiltered(filters());
        if (seq !== loadSeq.current) return;
        setTickets(result);
        if (!silent) setSelected(new Set());
      } catch (err) {
        if (seq !== loadSeq.current) return;
        // A failed silent refresh keeps the list already on screen.
        if (!silent) setError(errorMessage(err));
      } finally {
        if (!silent && seq === loadSeq.current) setLoading(false);
      }
    },
    [filters],
  );

  useEffect(() => {
    void load();
  }, [load]);

  // Silent refresh every 30s for every role, only while the tab is
  // visible, plus one refresh when it becomes visible again -- so a
  // ticket created/assigned/completed elsewhere appears without a
  // manual reload and without flashing the skeleton.
  useEffect(() => {
    const refresh = () => {
      if (document.visibilityState === 'visible') void load(true);
    };
    const timer = window.setInterval(refresh, 30000);
    document.addEventListener('visibilitychange', refresh);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', refresh);
    };
  }, [load]);

  useEffect(() => {
    if (isAdmin) {
      api.adminListUsers('technician').then(setTechnicians).catch(() => []);
    }
  }, [isAdmin]);

  if (!user) return null;
  const home = homePathForRole(user.role);
  const title = isCompletedView
    ? 'سجل الإنجازات'
    : user.role === 'admin'
      ? 'كل البلاغات'
      : user.role === 'technician'
        ? 'بلاغاتي المسندة'
        : 'بلاغاتي';
  const subtitle = isCompletedView
    ? 'البلاغات المنجزة ووقت إنجازها، وتُحدَّث تلقائيًا كل 30 ثانية.'
    : user.role === 'admin'
      ? 'متابعة جميع بلاغات الصيانة وإدارتها، مع فلاتر وتصدير وإجراءات جماعية.'
      : user.role === 'technician'
        ? 'البلاغات المسندة إليك حاليًا وحالتها، وتُحدَّث تلقائيًا كل 30 ثانية.'
        : 'بلاغات الصيانة الخاصة بك وحالتها الحالية، وتُحدَّث تلقائيًا كل 30 ثانية.';

  const toggleSelected = (id: number) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const runBulk = async (kind: 'assign' | 'priority', reason?: string) => {
    setBusy(true);
    try {
      const ids = [...selected];
      const result =
        kind === 'assign'
          ? await api.adminBulkAssign(ids)
          : await api.adminBulkPriority(ids, bulkPriority, reason ?? '');
      const failures = result.results.filter((r) => !r.ok);
      toast(
        failures.length === 0 ? 'success' : 'error',
        `اكتمل الإجراء الجماعي: نجح ${result.succeeded} وفشل ${result.failed}` +
          (failures.length
            ? ` — أول فشل: بلاغ #${failures[0].ticket_id}: ${failures[0].error}`
            : ''),
      );
      setBulkDialog(null);
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const exportCsv = async () => {
    try {
      await api.adminExportTicketsCsv(filters());
      toast('success', 'تم تنزيل ملف CSV متوافق مع Excel.');
    } catch (err) {
      toast('error', errorMessage(err));
    }
  };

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
            {isAdmin ? (
              <>
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={() => void exportCsv()}
                >
                  <Download size={16} /> تصدير CSV (Excel)
                </button>
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={() => window.print()}
                >
                  <Printer size={16} /> طباعة
                </button>
              </>
            ) : null}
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
        <label className="field field-inline">
          <span>النوع</span>
          <select
            value={maintenanceType}
            onChange={(e) => setMaintenanceType(e.target.value)}
          >
            <option value="">كل الأنواع</option>
            {maintenanceTypes.map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
        <label className="field field-inline">
          <span>الترتيب</span>
          <select
            value={sort}
            onChange={(e) =>
              setSort(e.target.value as 'newest' | 'priority' | 'urgency')
            }
          >
            <option value="newest">الأحدث</option>
            <option value="priority">الأولوية</option>
            <option value="urgency">الأكثر إلحاحًا</option>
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
        {isAdmin ? (
          <>
            <label className="field field-inline">
              <span>الخطورة</span>
              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value as Severity | '')}
              >
                <option value="">الكل</option>
                {severities.map((value) => (
                  <option key={value} value={value}>
                    {severityLabels[value]}
                  </option>
                ))}
              </select>
            </label>
            <label className="field field-inline">
              <span>الأولوية</span>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value as Priority | '')}
              >
                <option value="">الكل</option>
                {priorities.map((value) => (
                  <option key={value} value={value}>
                    {priorityLabels[value]}
                  </option>
                ))}
              </select>
            </label>
            <label className="field field-inline">
              <span>الفني</span>
              <select
                value={technicianId}
                onChange={(e) => setTechnicianId(e.target.value)}
              >
                <option value="">كل الفنيين</option>
                {technicians.map((tech) => (
                  <option key={tech.id} value={tech.id}>
                    {tech.full_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="field field-inline">
              <span>المبنى</span>
              <input
                value={building}
                onChange={(e) => setBuilding(e.target.value)}
                inputMode="numeric"
              />
            </label>
            <label className="field field-inline">
              <span>الشقة</span>
              <input
                value={apartment}
                onChange={(e) => setApartment(e.target.value)}
                inputMode="numeric"
              />
            </label>
            <label className="check-field">
              <input
                type="checkbox"
                checked={criticalOnly}
                onChange={(e) => setCriticalOnly(e.target.checked)}
              />
              الحرجة فقط
            </label>
            <label className="check-field">
              <input
                type="checkbox"
                checked={overdueOnly}
                onChange={(e) => setOverdueOnly(e.target.checked)}
              />
              المتأخرة SLA فقط
            </label>
          </>
        ) : null}
      </div>

      {isAdmin && selected.size > 0 ? (
        <div className="bulk-bar card">
          <strong>المحدد: {selected.size} بلاغ</strong>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={busy}
            onClick={() => setBulkDialog('assign')}
          >
            إسناد جماعي للمنتظرة
          </button>
          <label className="field field-inline">
            <span>أولوية جديدة</span>
            <select
              value={bulkPriority}
              onChange={(e) => setBulkPriority(e.target.value as Priority)}
            >
              {priorities.map((value) => (
                <option key={value} value={value}>
                  {priorityLabels[value]}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={busy}
            onClick={() => setBulkDialog('priority')}
          >
            تغيير الأولوية جماعيًا
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => setSelected(new Set())}
          >
            إلغاء التحديد
          </button>
        </div>
      ) : null}

      {loading ? (
        <SkeletonList />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : tickets.length === 0 ? (
        <EmptyState
          title="لا توجد بلاغات مطابقة"
          hint={
            user.role === 'customer'
              ? 'أنشئ بلاغ صيانة جديدًا وسيظهر هنا فور إنشائه، أو غيّر عوامل التصفية.'
              : 'ستظهر البلاغات هنا عند توفرها أو عند تغيير عوامل التصفية.'
          }
          action={
            user.role === 'customer' ? (
              <Link to={`${home}/tickets/new`} className="btn btn-primary">
                بلاغ جديد
              </Link>
            ) : undefined
          }
        />
      ) : (
        <>
          <p className="result-count">عدد البلاغات المعروضة: {tickets.length}</p>
          <div className="ticket-grid">
            {tickets.map((ticket) =>
              isAdmin ? (
                <div key={ticket.id} className="ticket-select-wrap">
                  <label className="ticket-select">
                    <input
                      type="checkbox"
                      checked={selected.has(ticket.id)}
                      onChange={() => toggleSelected(ticket.id)}
                      aria-label={`تحديد البلاغ ${ticket.id}`}
                    />
                    تحديد
                  </label>
                  <TicketCard
                    ticket={ticket}
                    basePath={home}
                    showCustomer
                  />
                </div>
              ) : (
                <TicketCard
                  key={ticket.id}
                  ticket={ticket}
                  basePath={home}
                  showCustomer={user.role !== 'customer'}
                  plain={user.role === 'customer'}
                />
              ),
            )}
          </div>
        </>
      )}

      {bulkDialog === 'assign' ? (
        <ConfirmModal
          title="إسناد جماعي"
          description={`سيُسند كل بلاغ منتظر من المحدد (${selected.size}) إلى الفني الأقل حملًا، وتُعرض نتيجة كل بلاغ على حدة وتُسجَّل في التدقيق.`}
          submitLabel="تنفيذ الإسناد الجماعي"
          busy={busy}
          onCancel={() => setBulkDialog(null)}
          onConfirm={() => void runBulk('assign')}
        />
      ) : null}
      {bulkDialog === 'priority' ? (
        <ReasonModal
          title="تغيير أولوية جماعي"
          description={`ستتغير أولوية البلاغات المحددة (${selected.size}) إلى «${priorityLabels[bulkPriority]}» مع احترام حد السلامة لكل بلاغ، ويُسجَّل السبب في التدقيق.`}
          submitLabel="تنفيذ التغيير"
          busy={busy}
          onCancel={() => setBulkDialog(null)}
          onSubmit={(reason) => void runBulk('priority', reason)}
        />
      ) : null}
    </>
  );
}
