import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarClock, RefreshCw } from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  EmptyState,
  ErrorBanner,
  SeverityBadge,
  Spinner,
  TicketStatusBadge,
  useToast,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import {
  availabilityLabels,
  formatDateTime,
  priorityLabels,
  workDayLabels,
} from '../lib/labels';
import type { Availability, TechnicianSchedule, User } from '../lib/types';

export function TechnicianSchedulePage() {
  const toast = useToast();
  const [profile, setProfile] = useState<User | null>(null);
  const [schedule, setSchedule] = useState<TechnicianSchedule | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [profileData, scheduleData] = await Promise.all([
        api.technicianProfile(),
        api.technicianSchedule(),
      ]);
      setProfile(profileData);
      setSchedule(scheduleData);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const changeAvailability = async (availability: Availability) => {
    setBusy(true);
    try {
      const updated = await api.technicianSetAvailability(availability);
      setProfile(updated);
      toast(
        'success',
        `صارت حالة توفرك: ${availabilityLabels[availability]}.`,
      );
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHead
        title="جدولي وتوفري"
        subtitle="ملفك كما ضبطته الإدارة، وحالة توفرك التي تغيّرها بنفسك، والتزاماتك القادمة مرتبة بموعد الوصول."
        actions={
          <button type="button" className="btn btn-ghost" onClick={() => void load()}>
            <RefreshCw size={16} /> تحديث
          </button>
        }
      />
      {loading ? (
        <Spinner label="جارٍ تحميل جدولك…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : profile && schedule ? (
        <>
          <section className="card">
            <h2>
              <CalendarClock size={19} /> ملفي ودوامي
            </h2>
            <dl className="detail-grid">
              <div>
                <dt>التخصصات</dt>
                <dd>
                  {profile.specialties.length
                    ? profile.specialties.join('، ')
                    : 'فني عام (كل الأنواع)'}
                </dd>
              </div>
              <div>
                <dt>المناطق / المباني</dt>
                <dd>
                  {profile.zones.length
                    ? profile.zones.join('، ')
                    : 'كل المباني'}
                </dd>
              </div>
              <div>
                <dt>أيام العمل</dt>
                <dd>
                  {profile.work_days.length
                    ? profile.work_days
                        .map((day) => workDayLabels[day])
                        .join('، ')
                    : 'بلا قيد أيام'}
                </dd>
              </div>
              <div>
                <dt>ساعات الدوام (توقيت الرياض)</dt>
                <dd>
                  {profile.work_start && profile.work_end
                    ? `${profile.work_start} – ${profile.work_end}`
                    : 'بلا قيد ساعات'}
                </dd>
              </div>
              <div>
                <dt>الحد الأقصى للبلاغات المفتوحة</dt>
                <dd>{profile.max_open_tickets ?? 'بلا حد'}</dd>
              </div>
            </dl>
            <span className="field-label">حالة التوفر</span>
            <div className="segmented" role="group" aria-label="حالة التوفر">
              {(Object.keys(availabilityLabels) as Availability[]).map(
                (key) => (
                  <button
                    key={key}
                    type="button"
                    className={profile.availability === key ? 'active' : ''}
                    disabled={busy}
                    onClick={() => void changeAvailability(key)}
                  >
                    {availabilityLabels[key]}
                  </button>
                ),
              )}
            </div>
            <p className="field-hint">
              «إجازة» توقف الإسناد التلقائي إليك وتُنبّه الإدارة إن كان
              لديك بلاغات مفتوحة. «مشغول» تبقيك مؤهلًا لكن بعد
              المتاحين في الترتيب.
            </p>
          </section>

          <section className="card">
            <h2>التزاماتي القادمة ({schedule.commitments.length})</h2>
            {schedule.commitments.length === 0 ? (
              <EmptyState
                title="لا التزامات مفتوحة"
                hint="البلاغات المسندة إليك والمقبولة وقيد التنفيذ تظهر هنا مرتبة بموعد الوصول."
              />
            ) : (
              <ul className="commitment-list">
                {schedule.commitments.map((ticket) => (
                  <li key={ticket.id}>
                    <div>
                      <Link to={`/technician/tickets/${ticket.id}`}>
                        <strong>
                          #{ticket.id} {ticket.title}
                        </strong>
                      </Link>
                      <small className="cell-sub">
                        {ticket.maintenance_type} · مبنى{' '}
                        {ticket.building_number} شقة{' '}
                        {ticket.apartment_number} · أولوية{' '}
                        {priorityLabels[ticket.priority]}
                      </small>
                      <small className="cell-sub">
                        موعد الوصول:{' '}
                        {ticket.arrival_at
                          ? formatDateTime(ticket.arrival_at)
                          : 'لم يُحدد بعد'}
                      </small>
                    </div>
                    <div className="stat-chips">
                      <TicketStatusBadge status={ticket.status} />
                      <SeverityBadge severity={ticket.severity} />
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      ) : null}
    </>
  );
}
