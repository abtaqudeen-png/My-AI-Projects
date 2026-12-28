import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import {
  Bell,
  Bot,
  BrainCircuit,
  CalendarClock,
  CheckCircle2,
  ChevronLeft,
  ClipboardList,
  Clock3,
  PlusCircle,
  RefreshCw,
  ShieldCheck,
  Siren,
  Star,
  UserRound,
  Users,
  Wrench,
  XCircle,
} from 'lucide-react';
import { PageHead } from '../components/Layout';
import { TicketCard } from '../components/TicketCard';
import { EmptyState, ErrorBanner, SkeletonCards } from '../components/ui';
import { api, errorMessage } from '../lib/api';
import { homePathForRole, useAuth } from '../lib/auth';
import {
  assignmentStatusLabels,
  dueStateLabels,
  frequencyLabels,
  assignmentStatuses,
  formatClock,
  formatDateTime,
  notificationTypeLabels,
  ticketStatusLabels,
  ticketStatuses,
} from '../lib/labels';
import type {
  AdminAlerts,
  AdminStats,
  AppNotification,
  CustomerPreventiveVisit,
  PreventivePlan,
  Ticket,
  TicketStatus,
} from '../lib/types';

function StatCard({
  icon,
  label,
  value,
  tone = '',
  to,
}: {
  icon: ReactNode;
  label: string;
  value: number | string;
  tone?: string;
  to?: string;
}) {
  const content = (
    <>
      <span className={`stat-icon ${tone}`}>{icon}</span>
      <span className="stat-text">
        <strong>{value}</strong>
        <small>{label}</small>
      </span>
    </>
  );
  return to ? (
    <Link to={to} className="stat-card">
      {content}
    </Link>
  ) : (
    <div className="stat-card">{content}</div>
  );
}

function countByStatus(tickets: Ticket[], status: TicketStatus): number {
  return tickets.filter((ticket) => ticket.status === status).length;
}

export function DashboardPage() {
  const { user } = useAuth();
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [alerts, setAlerts] = useState<AdminAlerts | null>(null);
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [upcoming, setUpcoming] = useState<PreventivePlan[]>([]);
  const [visits, setVisits] = useState<CustomerPreventiveVisit[]>([]);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [preventiveDue, setPreventiveDue] = useState<number | null>(null);
  const [mlQueue, setMlQueue] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async (silent = false) => {
    if (!user) return;
    if (!silent) setLoading(true);
    if (!silent) setError('');
    try {
      const [
        ticketData,
        notificationData,
        statsData,
        alertsData,
        upcomingData,
        visitsData,
        preventiveData,
        mlData,
      ] = await Promise.all([
        api.listTickets(),
        api.listNotifications(false, 5).catch(() => [] as AppNotification[]),
        user.role === 'admin' ? api.adminStats() : Promise.resolve(null),
        user.role === 'admin'
          ? api.adminAlerts(10).catch(() => null)
          : Promise.resolve(null),
        user.role === 'technician'
          ? api
              .preventiveUpcoming()
              .then((result) => result.plans)
              .catch(() => [] as PreventivePlan[])
          : Promise.resolve([] as PreventivePlan[]),
        user.role === 'customer'
          ? api
              .customerPreventiveVisits()
              .then((result) => result.visits)
              .catch(() => [] as CustomerPreventiveVisit[])
          : Promise.resolve([] as CustomerPreventiveVisit[]),
        user.role === 'admin'
          ? api.adminPreventivePlans().catch(() => null)
          : Promise.resolve(null),
        user.role === 'admin'
          ? api.adminMlReviewMetrics().catch(() => null)
          : Promise.resolve(null),
      ]);
      setTickets(ticketData);
      setNotifications(notificationData);
      setStats(statsData);
      setAlerts(alertsData);
      setUpcoming(upcomingData);
      setVisits(visitsData);
      setLastUpdated(new Date());
      setPreventiveDue(
        preventiveData
          ? preventiveData.due_count + preventiveData.overdue_count
          : null,
      );
      setMlQueue(mlData ? mlData.queue_count : null);
    } catch (err) {
      if (!silent) setError(errorMessage(err));
    } finally {
      if (!silent) setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    void load();
  }, [load]);

  // Gentle auto-refresh for the customer dashboard (visible tab only).
  useEffect(() => {
    if (user?.role !== 'customer') return;
    const timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') void load(true);
    }, 30000);
    return () => window.clearInterval(timer);
  }, [load, user?.role]);

  if (!user) return null;
  const home = homePathForRole(user.role);
  const recent = tickets.slice(0, 6);
  const active = tickets.filter((ticket) =>
    ['new', 'assigned', 'accepted', 'in_progress'].includes(ticket.status),
  );

  const greeting =
    user.role === 'admin'
      ? 'نظرة شاملة على بلاغات الصيانة والمستخدمين والفنيين.'
      : user.role === 'technician'
        ? 'بلاغاتك المسندة وما يحتاج إلى ردّك أو تنفيذك الآن.'
        : 'تابع بلاغات الصيانة الخاصة بك وأنشئ بلاغًا جديدًا عند الحاجة.';

  return (
    <>
      <PageHead
        title={`مرحبًا، ${user.full_name}`}
        subtitle={greeting}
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

      {user.role === 'customer' && lastUpdated ? (
        <p className="last-updated">آخر تحديث {formatClock(lastUpdated)}</p>
      ) : null}

      {loading ? (
        <SkeletonCards />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : (
        <>
          {user.role === 'customer' ? (
            <div className="stats-grid">
              <StatCard icon={<ClipboardList size={22} />} label="كل بلاغاتي" value={tickets.length} to={`${home}/tickets`} />
              <StatCard icon={<Clock3 size={22} />} label="بلاغات جارية" value={active.length} tone="tone-amber" />
              <StatCard icon={<Wrench size={22} />} label="قيد التنفيذ" value={countByStatus(tickets, 'in_progress')} tone="tone-blue" />
              <StatCard icon={<CheckCircle2 size={22} />} label="مكتملة" value={countByStatus(tickets, 'completed')} tone="tone-green" />
            </div>
          ) : null}

          {user.role === 'customer' ? (
            <Link to={`${home}/assistant`} className="assistant-card card">
              <span className="stat-icon tone-violet">
                <Bot size={22} />
              </span>
              <span className="assistant-card-text">
                <strong>المساعد الذكي</strong>
                <small>
                  أنشئ بلاغك بالمحادثة الموجهة خطوة بخطوة، وراجع ملخص
                  تصنيف النظام قبل الإرسال. أو استخدم «بلاغ جديد» للإرسال
                  المباشر.
                </small>
              </span>
              <ChevronLeft size={20} className="assistant-card-arrow" />
            </Link>
          ) : null}

          {user.role === 'customer' ? (
            <Link to={`${home}/preventive`} className="assistant-card card preventive-link-card">
              <span className="stat-icon tone-blue">
                <CalendarClock size={22} />
              </span>
              <span className="assistant-card-text">
                <strong>زياراتي الدورية</strong>
                <small>
                  {visits.length === 0
                    ? 'لا زيارات دورية مجدولة لوحدتك حاليًا. اضغط للاطلاع.'
                    : `لديك ${visits.length} زيارة دورية؛ القادمة: ${formatDateTime(visits[0].next_due_at)}. أكّد حضورك أو اطلب تغيير الموعد.`}
                </small>
              </span>
              <ChevronLeft size={20} className="assistant-card-arrow" />
            </Link>
          ) : null}

          {user.role === 'technician' ? (
            <div className="stats-grid">
              <StatCard icon={<Clock3 size={22} />} label="بانتظار قبولك" value={countByStatus(tickets, 'assigned')} tone="tone-amber" to={`${home}/tickets`} />
              <StatCard icon={<UserRound size={22} />} label="مقبولة لم تبدأ" value={countByStatus(tickets, 'accepted')} tone="tone-blue" />
              <StatCard icon={<Wrench size={22} />} label="قيد التنفيذ" value={countByStatus(tickets, 'in_progress')} tone="tone-violet" />
              <StatCard icon={<CheckCircle2 size={22} />} label="أنهيتها" value={countByStatus(tickets, 'completed')} tone="tone-green" />
            </div>
          ) : null}

          {user.role === 'admin' && stats ? (
            <>
              <div className="stats-grid">
                <StatCard icon={<ClipboardList size={22} />} label="كل البلاغات" value={stats.total_tickets} to={`${home}/tickets`} />
                <StatCard icon={<Clock3 size={22} />} label="بانتظار الإسناد" value={stats.waiting_assignment} tone="tone-amber" />
                <StatCard icon={<Wrench size={22} />} label="بلاغات مفتوحة" value={stats.open_tickets} tone="tone-blue" />
                <StatCard icon={<CheckCircle2 size={22} />} label="مكتملة" value={stats.completed_tickets} tone="tone-green" />
                <StatCard icon={<XCircle size={22} />} label="ملغاة" value={stats.cancelled_tickets} tone="tone-red" />
                <StatCard icon={<Users size={22} />} label="كل المستخدمين" value={stats.total_users} tone="tone-violet" to={`${home}/users`} />
                <StatCard icon={<UserRound size={22} />} label="العملاء" value={stats.customers} />
                <StatCard icon={<ShieldCheck size={22} />} label="الفنيون النشطون" value={stats.active_technicians} tone="tone-green" />
                <StatCard
                  icon={<Star size={22} />}
                  label={`متوسط تقييم العملاء (${stats.ratings_count} تقييم)`}
                  value={stats.ratings_average ?? '—'}
                  tone="tone-amber"
                />
              </div>

              {preventiveDue !== null || mlQueue !== null ? (
                <div className="stats-grid">
                  {preventiveDue !== null ? (
                    <StatCard
                      icon={<CalendarClock size={22} />}
                      label="خطط صيانة دورية مستحقة/متأخرة"
                      value={preventiveDue}
                      tone="tone-amber"
                      to={`${home}/preventive`}
                    />
                  ) : null}
                  {mlQueue !== null ? (
                    <StatCard
                      icon={<BrainCircuit size={22} />}
                      label="بلاغات بانتظار مراجعة ML"
                      value={mlQueue}
                      tone="tone-violet"
                      to={`${home}/ml-review`}
                    />
                  ) : null}
                </div>
              ) : null}

              {alerts ? (
                <section className="card alerts-panel">
                  <h2 className="section-title">
                    <Siren size={19} /> تنبيهات SLA والحرجة
                  </h2>
                  <div className="alerts-counts">
                    <span className="badge badge-alert">
                      حرجة مفتوحة: {alerts.critical_open}
                    </span>
                    <span className="badge badge-alert">
                      متأخرة: {alerts.overdue}
                    </span>
                    <span className="badge badge-warn">
                      تجاوز الاستجابة: {alerts.response_overdue}
                    </span>
                    <span className="badge badge-alert">
                      تجاوز الإصلاح: {alerts.resolution_overdue}
                    </span>
                    <span className="badge badge-plain">
                      بانتظار الإسناد: {alerts.waiting_assignment}
                    </span>
                  </div>
                  {alerts.queue.length === 0 ? (
                    <p className="muted-note">
                      لا بلاغات حرجة أو متأخرة الآن.
                    </p>
                  ) : (
                    <ul className="alerts-queue">
                      {alerts.queue.map((ticket) => (
                        <li key={ticket.id}>
                          <Link
                            to={`${home}/tickets/${ticket.id}`}
                            className="text-link"
                          >
                            #{ticket.id} — {ticket.title}
                          </Link>
                          <span className="muted-note">
                            {ticket.severity === 'critical'
                              ? 'حرجة'
                              : 'متأخرة'}{' '}
                            · مهلة الإصلاح:{' '}
                            {formatDateTime(ticket.resolution_due_at)}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              ) : null}

              <div className="two-columns">
                <section className="card">
                  <h2 className="section-title">البلاغات حسب الحالة</h2>
                  <ul className="bar-list">
                    {ticketStatuses.map((status) => {
                      const value = stats.tickets_by_status[status] ?? 0;
                      const pct =
                        stats.total_tickets > 0
                          ? Math.round((value / stats.total_tickets) * 100)
                          : 0;
                      return (
                        <li key={status}>
                          <span>{ticketStatusLabels[status]}</span>
                          <span className="bar-track" aria-hidden="true">
                            <span className={`bar-fill status-bg-${status}`} style={{ width: `${pct}%` }} />
                          </span>
                          <strong>{value}</strong>
                        </li>
                      );
                    })}
                  </ul>
                  <h2 className="section-title section-title-spaced">
                    الإسنادات حسب الحالة (المجموع {stats.total_assignments})
                  </h2>
                  <ul className="bar-list">
                    {assignmentStatuses.map((status) => {
                      const value = stats.assignments_by_status[status] ?? 0;
                      const pct =
                        stats.total_assignments > 0
                          ? Math.round((value / stats.total_assignments) * 100)
                          : 0;
                      return (
                        <li key={status}>
                          <span>{assignmentStatusLabels[status]}</span>
                          <span className="bar-track" aria-hidden="true">
                            <span className="bar-fill bar-fill-teal" style={{ width: `${pct}%` }} />
                          </span>
                          <strong>{value}</strong>
                        </li>
                      );
                    })}
                  </ul>
                </section>

                <section className="card">
                  <h2 className="section-title">أعباء الفنيين</h2>
                  {stats.technician_workloads.length === 0 ? (
                    <EmptyState title="لا يوجد فنيون بعد" hint="أنشئ حسابات فنيين من إدارة المستخدمين." />
                  ) : (
                    <div className="table-wrap">
                      <table className="table">
                        <thead>
                          <tr>
                            <th>الفني</th>
                            <th>مفتوحة</th>
                            <th>مكتملة</th>
                            <th>رفض</th>
                            <th>اعتذار</th>
                            <th>الحالة</th>
                          </tr>
                        </thead>
                        <tbody>
                          {stats.technician_workloads.map((row) => (
                            <tr key={row.technician_id}>
                              <td data-label="الفني">
                                <strong>{row.full_name}</strong>
                                <small className="cell-sub">
                                  اسم المستخدم: {row.username} · #{row.technician_id}
                                </small>
                              </td>
                              <td data-label="مفتوحة">{row.open_tickets}</td>
                              <td data-label="مكتملة">{row.completed_tickets}</td>
                              <td data-label="رفض">{row.rejected_assignments}</td>
                              <td data-label="اعتذار">{row.withdrawn_assignments}</td>
                              <td data-label="الحالة">
                                <span className={`badge ${row.is_active ? 'badge-active' : 'badge-inactive'}`}>
                                  {row.is_active ? 'نشط' : 'معطّل'}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                  <p className="muted-note">
                    المديرون: {stats.admins} · الفنيون: {stats.technicians} ·
                    المستخدمون النشطون: {stats.active_users} من {stats.total_users}
                  </p>
                </section>
              </div>
            </>
          ) : null}

          {user.role !== 'admin' && upcoming.length > 0 ? (
            <section className="card phase4-section">
              <h2 className="section-title">
                <CalendarClock size={19} /> زيارات الصيانة الدورية القادمة
              </h2>
              <ul className="commitment-list">
                {upcoming.map((plan) => (
                  <li key={plan.id}>
                    <span>
                      <strong>{plan.title}</strong>
                      <small className="cell-sub">
                        {plan.maintenance_type} ·{' '}
                        {plan.frequency_kind === 'custom' && plan.interval_days
                          ? `كل ${plan.interval_days} يوم`
                          : (frequencyLabels[plan.frequency_kind] ??
                            plan.frequency_kind)}
                        {' · مبنى '}
                        {plan.building_number}
                        {plan.apartment_number
                          ? ` شقة ${plan.apartment_number}`
                          : ''}
                      </small>
                    </span>
                    <span>
                      <span
                        className={`badge ${
                          plan.due_state === 'overdue'
                            ? 'badge-alert'
                            : plan.due_state === 'due'
                              ? 'badge-warn'
                              : 'badge-plain'
                        }`}
                      >
                        {dueStateLabels[plan.due_state] ?? plan.due_state}
                      </span>
                      <small className="cell-sub">
                        {formatDateTime(plan.next_due_at)}
                      </small>
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}

          <div className="two-columns two-columns-wide">
            <section>
              <div className="section-head">
                <h2 className="section-title">
                  {user.role === 'technician'
                    ? 'أحدث بلاغاتك'
                    : user.role === 'admin'
                      ? 'أحدث البلاغات'
                      : 'أحدث بلاغاتي'}
                </h2>
                <Link to={`${home}/tickets`} className="text-link">
                  عرض الكل
                </Link>
              </div>
              {recent.length === 0 ? (
                <EmptyState
                  title="لا توجد بلاغات بعد"
                  hint={
                    user.role === 'customer'
                      ? 'أنشئ أول بلاغ صيانة من زر «بلاغ جديد».'
                      : 'ستظهر البلاغات هنا فور توفرها.'
                  }
                />
              ) : (
                <div className="ticket-grid ticket-grid-single">
                  {recent.map((ticket) => (
                    <TicketCard
                      key={ticket.id}
                      ticket={ticket}
                      basePath={home}
                      showCustomer={user.role !== 'customer'}
                      plain={user.role === 'customer'}
                    />
                  ))}
                </div>
              )}
            </section>

            <section className="card">
              <div className="section-head">
                <h2 className="section-title">
                  <Bell size={18} /> آخر الإشعارات
                </h2>
                <Link to={`${home}/notifications`} className="text-link">
                  عرض الكل
                </Link>
              </div>
              {notifications.length === 0 ? (
                <EmptyState title="لا توجد إشعارات" />
              ) : (
                <ul className="mini-notifications">
                  {notifications.map((item) => (
                    <li key={item.id} className={item.is_read ? '' : 'unread'}>
                      <strong>{item.title}</strong>
                      <small>
                        {notificationTypeLabels[item.type] ?? item.type} ·{' '}
                        {formatDateTime(item.created_at)}
                      </small>
                      <p>{item.message}</p>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </>
      )}
    </>
  );
}
