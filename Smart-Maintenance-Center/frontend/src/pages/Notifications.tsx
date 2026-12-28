import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bell, CheckCheck, Loader2, PlusCircle, RefreshCw } from 'lucide-react';
import { PageHead } from '../components/Layout';
import { EmptyState, ErrorBanner, Spinner, useToast } from '../components/ui';
import { api, errorMessage } from '../lib/api';
import { homePathForRole, useAuth } from '../lib/auth';
import { formatDateTime, notificationTypeLabels } from '../lib/labels';
import type { AppNotification } from '../lib/types';

export function NotificationsPage() {
  const { user } = useAuth();
  const toast = useToast();
  const [items, setItems] = useState<AppNotification[]>([]);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState<number | 'all' | null>(null);
  const [serverUnread, setServerUnread] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [list, count] = await Promise.all([
        api.listNotifications(unreadOnly),
        api.unreadCount().catch(() => null),
      ]);
      setItems(list);
      if (count) setServerUnread(count.unread_count);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [unreadOnly]);

  useEffect(() => {
    void load();
  }, [load]);

  if (!user) return null;
  const home = homePathForRole(user.role);
  const unreadCount = items.filter((item) => !item.is_read).length;
  const hasUnread = (serverUnread ?? unreadCount) > 0;

  const markRead = async (item: AppNotification) => {
    if (item.is_read) return;
    setBusyId(item.id);
    try {
      const updated = await api.markNotificationRead(item.id);
      setItems((current) =>
        unreadOnly
          ? current.filter((entry) => entry.id !== item.id)
          : current.map((entry) => (entry.id === item.id ? updated : entry)),
      );
      setServerUnread((current) =>
        current === null ? current : Math.max(0, current - 1),
      );
      window.dispatchEvent(new Event('smc:notifications-changed'));
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const markAll = async () => {
    setBusyId('all');
    try {
      const result = await api.markAllNotificationsRead();
      toast(
        'success',
        result.marked_read > 0
          ? `تم تحديد ${result.marked_read} إشعار كمقروء.`
          : 'لا توجد إشعارات غير مقروءة.',
      );
      setServerUnread(0);
      window.dispatchEvent(new Event('smc:notifications-changed'));
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <>
      <PageHead
        title="الإشعارات"
        subtitle="تنبيهات البلاغات والإسنادات وتغيّر الحالات."
        actions={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => void load()}>
              <RefreshCw size={16} /> تحديث
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => void markAll()}
              disabled={busyId !== null || loading || items.length === 0 || !hasUnread}
            >
              {busyId === 'all' ? (
                <Loader2 className="spin" size={16} />
              ) : (
                <CheckCheck size={16} />
              )}
              تحديد الكل كمقروء
            </button>
          </>
        }
      />

      <div className="filter-bar card">
        <div className="segmented" role="group" aria-label="تصفية الإشعارات">
          <button
            type="button"
            className={!unreadOnly ? 'active' : ''}
            onClick={() => setUnreadOnly(false)}
          >
            كل الإشعارات
          </button>
          <button
            type="button"
            className={unreadOnly ? 'active' : ''}
            onClick={() => setUnreadOnly(true)}
          >
            غير المقروءة فقط
          </button>
        </div>
        {!loading && !error ? (
          <span className="result-count">
            المعروض: {items.length}
            {!unreadOnly ? ` · غير مقروء: ${unreadCount}` : ''}
          </span>
        ) : null}
      </div>

      {loading ? (
        <Spinner label="جارٍ تحميل الإشعارات…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : items.length === 0 ? (
        <EmptyState
          title={unreadOnly ? 'لا توجد إشعارات غير مقروءة' : 'لا توجد إشعارات بعد'}
          hint="ستصلك هنا تنبيهات إنشاء البلاغات وإسنادها وتغيّر حالاتها."
          action={
            user.role === 'customer' ? (
              <Link to={`${home}/tickets/new`} className="btn btn-primary">
                <PlusCircle size={16} /> بلاغ جديد
              </Link>
            ) : undefined
          }
        />
      ) : (
        <ul className="notification-list">
          {items.map((item) => (
            <li key={item.id} className={`card notification-item${item.is_read ? '' : ' unread'}`}>
              <span className="notification-icon">
                <Bell size={19} />
              </span>
              <div className="notification-body">
                <div className="notification-head">
                  <strong>{item.title}</strong>
                  {!item.is_read ? <span className="unread-dot" aria-label="غير مقروء" /> : null}
                </div>
                <small>
                  {notificationTypeLabels[item.type] ?? item.type} ·{' '}
                  {formatDateTime(item.created_at)}
                </small>
                <p>{item.message}</p>
                <div className="notification-actions">
                  {item.ticket_id ? (
                    <Link
                      to={`${home}/tickets/${item.ticket_id}`}
                      className="text-link"
                      onClick={() => void markRead(item)}
                    >
                      عرض البلاغ #{item.ticket_id}
                    </Link>
                  ) : null}
                  {!item.is_read ? (
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      disabled={busyId !== null}
                      onClick={() => void markRead(item)}
                    >
                      {busyId === item.id ? (
                        <Loader2 className="spin" size={15} />
                      ) : null}
                      تحديد كمقروء
                    </button>
                  ) : (
                    <span className="muted-note">مقروء</span>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
