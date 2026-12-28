import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BrainCircuit,
  Check,
  Download,
  Loader2,
  RefreshCw,
  ShieldExclamationPoint,
} from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  EmptyState,
  ErrorBanner,
  Spinner,
  useToast,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import {
  formatDateTime,
  formatPercent,
  maintenanceTypes,
} from '../lib/labels';
import type {
  MlReviewChoice,
  MlReviewItem,
  MlReviewMetrics,
} from '../lib/types';

const PAGE_SIZE = 20;

function confidenceText(item: MlReviewItem): string {
  if (item.ml_confidence === null) return '—';
  return formatPercent(item.ml_confidence);
}

export function AdminMlReviewPage() {
  const toast = useToast();
  const [metrics, setMetrics] = useState<MlReviewMetrics | null>(null);
  const [items, setItems] = useState<MlReviewItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState<number | null>(null);
  const [exporting, setExporting] = useState('');
  const [otherCategory, setOtherCategory] = useState<Record<number, string>>(
    {},
  );
  const [notes, setNotes] = useState<Record<number, string>>({});

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [metricsData, queue] = await Promise.all([
        api.adminMlReviewMetrics(),
        api.adminMlReviewQueue(PAGE_SIZE, 0),
      ]);
      setMetrics(metricsData);
      setItems(queue.items);
      setTotal(queue.total);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const loadMore = async () => {
    setLoadingMore(true);
    try {
      const queue = await api.adminMlReviewQueue(PAGE_SIZE, items.length);
      setItems((current) => [...current, ...queue.items]);
      setTotal(queue.total);
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setLoadingMore(false);
    }
  };

  const submit = async (item: MlReviewItem, choice: MlReviewChoice) => {
    const category = otherCategory[item.ticket_id] ?? '';
    if (choice === 'other' && !category) {
      toast('error', 'اختر التصنيف الصحيح أولًا قبل اعتماد «تصنيف آخر».');
      return;
    }
    setBusyId(item.ticket_id);
    try {
      await api.adminMlReviewSubmit(item.ticket_id, {
        choice,
        ...(choice === 'other' ? { category } : {}),
        ...(notes[item.ticket_id]?.trim()
          ? { note: notes[item.ticket_id].trim() }
          : {}),
      });
      toast(
        'success',
        `سُجّلت مراجعة بلاغ #${item.ticket_id} كتصنيف نهائي معتمد من الإدارة.`,
      );
      setItems((current) =>
        current.filter((entry) => entry.ticket_id !== item.ticket_id),
      );
      setTotal((current) => Math.max(0, current - 1));
      api
        .adminMlReviewMetrics()
        .then(setMetrics)
        .catch(() => undefined);
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const exportData = async (format: 'jsonl' | 'csv') => {
    setExporting(format);
    try {
      await api.adminExportMlReview(format);
      toast(
        'success',
        `تم تصدير بيانات المراجعة بصيغة ${format.toUpperCase()}.`,
      );
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setExporting('');
    }
  };

  const gate = metrics?.retrain_gate;
  const missingEntries = gate ? Object.entries(gate.missing) : [];
  const reviewedEntries = metrics
    ? Object.entries(metrics.reviewed_by_category)
    : [];

  return (
    <>
      <PageHead
        title="مراجعة تصنيف ML"
        subtitle="مراجعة بشرية لاقتراحات نموذج ML التجريبي مقابل قواعد النظام. قرارك هنا يسجّل التصنيف النهائي المعتمد (final label) لقياس الدقة لاحقًا؛ لا يغيّر تصنيف البلاغ الحالي ولا خطورته ولا أولويته، فالقواعد وحدها تحسمها."
        actions={
          <>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => void load()}
            >
              <RefreshCw size={16} /> تحديث
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              disabled={exporting !== ''}
              onClick={() => void exportData('jsonl')}
            >
              <Download size={16} /> تصدير JSONL
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={exporting !== ''}
              onClick={() => void exportData('csv')}
            >
              <Download size={16} /> تصدير CSV
            </button>
          </>
        }
      />

      <p className="demo-warning">
        <ShieldExclamationPoint size={17} /> خصوصية: قد يحتوي وصف البلاغ على معلومات
        شخصية كتبها العميل. التصدير للاستخدام الداخلي في التقييم فقط، ولا
        تُشارك الملفات خارج الإدارة ولا تُستخدم لتدريب أي نموذج خارجي.
      </p>

      {loading ? (
        <Spinner label="جارٍ تحميل مؤشرات وقائمة مراجعة ML…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : (
        <>
          {metrics ? (
            <>
              <section className="kpi-grid">
                <article className="card kpi-card">
                  <small>بلاغات فيها اقتراح ML</small>
                  <strong>{metrics.total_with_suggestion}</strong>
                </article>
                <article className="card kpi-card">
                  <small>رُوجعت بشريًا</small>
                  <strong>{metrics.reviewed}</strong>
                </article>
                <article className="card kpi-card">
                  <small>بانتظار المراجعة</small>
                  <strong>{metrics.queue_count}</strong>
                </article>
                <article className="card kpi-card">
                  <small>اتفاق ML مع القواعد</small>
                  <strong>
                    {formatPercent(metrics.ml_rules_agreement_rate)}
                  </strong>
                </article>
                <article className="card kpi-card">
                  <small>اتفاق ML مع التصنيف النهائي</small>
                  <strong>
                    {formatPercent(metrics.ml_final_agreement_rate)}
                  </strong>
                </article>
                <article className="card kpi-card">
                  <small>اتفاق القواعد مع التصنيف النهائي</small>
                  <strong>
                    {formatPercent(metrics.rules_final_agreement_rate)}
                  </strong>
                </article>
                <article className="card kpi-card">
                  <small>اقتراحات منخفضة الثقة</small>
                  <strong>{formatPercent(metrics.low_confidence_rate)}</strong>
                </article>
              </section>

              <div className="two-columns">
                <section className="card">
                  <h2 className="section-title">المراجعات حسب التصنيف النهائي</h2>
                  {reviewedEntries.length === 0 ? (
                    <p className="muted-note">
                      لا مراجعات مسجلة بعد؛ ابدأ من القائمة بالأسفل.
                    </p>
                  ) : (
                    <div className="stat-chips">
                      {reviewedEntries.map(([category, count]) => (
                        <span key={category} className="badge badge-plain">
                          {category}: {count}
                        </span>
                      ))}
                    </div>
                  )}
                </section>

                <section className="card">
                  <h2 className="section-title">
                    <BrainCircuit size={19} /> بوابة إعادة التدريب
                  </h2>
                  {gate ? (
                    <>
                      <p>
                        <span
                          className={`badge ${
                            gate.ready ? 'badge-active' : 'badge-warn'
                          }`}
                        >
                          {gate.ready
                            ? 'اكتمل الحد الأدنى من البيانات المراجعة'
                            : 'غير جاهزة بعد'}
                        </span>
                      </p>
                      <p className="muted-note">
                        بصدق: لا توجد إعادة تدريب تلقائية في الإنتاج. حتى عند
                        اكتمال الحد الأدنى ({gate.min_per_category} مراجعة
                        حقيقية لكل تصنيف) يلزم تقييم على بيانات محتجزة لم
                        يرها النموذج (held-out evaluation) واعتماد بشري صريح
                        قبل أي نشر لنموذج جديد.
                      </p>
                      {missingEntries.length > 0 ? (
                        <div className="stat-chips">
                          {missingEntries.map(([category, missing]) => (
                            <span key={category} className="badge badge-warn">
                              {category}: ينقص {missing}
                            </span>
                          ))}
                        </div>
                      ) : null}
                    </>
                  ) : (
                    <p className="muted-note">لا بيانات عن بوابة إعادة التدريب.</p>
                  )}
                </section>
              </div>
            </>
          ) : null}

          <section className="phase4-section">
            <div className="section-head">
              <h2 className="section-title">
                قائمة المراجعة ({total} بانتظار القرار)
              </h2>
            </div>
            {items.length === 0 ? (
              <EmptyState
                title="لا بلاغات بانتظار مراجعة ML"
                hint="ستظهر هنا البلاغات التي فيها اقتراح ML ولم تُراجع بشريًا بعد، خاصة منخفضة الثقة أو المخالفة للقواعد."
              />
            ) : (
              <div className="plan-grid">
                {items.map((item) => {
                  const busy = busyId === item.ticket_id;
                  const agree =
                    item.rules_category &&
                    (item.ml_category_ar === item.rules_category ||
                      item.ml_category === item.rules_category);
                  return (
                    <article key={item.ticket_id} className="card plan-card">
                      <div className="plan-head">
                        <strong>
                          <Link
                            to={`/admin/tickets/${item.ticket_id}`}
                            className="text-link"
                          >
                            بلاغ #{item.ticket_id}
                          </Link>{' '}
                          — {item.title}
                        </strong>
                        {item.ml_low_confidence ? (
                          <span className="badge badge-warn">ثقة منخفضة</span>
                        ) : agree ? (
                          <span className="badge badge-active">
                            ML يوافق القواعد
                          </span>
                        ) : (
                          <span className="badge badge-alert">
                            ML يخالف القواعد
                          </span>
                        )}
                      </div>
                      <p className="plan-text">{item.description}</p>
                      <dl className="plan-meta">
                        <div>
                          <dt>تصنيف القواعد (الحاسم)</dt>
                          <dd>{item.rules_category ?? item.maintenance_type}</dd>
                        </div>
                        <div>
                          <dt>اقتراح ML التجريبي</dt>
                          <dd>
                            {item.ml_category_ar ?? item.ml_category ?? '—'}
                            {` · الثقة ${confidenceText(item)}`}
                            {item.ml_model_version
                              ? ` · ${item.ml_model_version}`
                              : ''}
                          </dd>
                        </div>
                        <div>
                          <dt>المبنى / الإنشاء</dt>
                          <dd>
                            {item.building_number} ·{' '}
                            {formatDateTime(item.created_at)}
                          </dd>
                        </div>
                        {item.final_label ? (
                          <div>
                            <dt>التصنيف النهائي المسجل</dt>
                            <dd>
                              {item.final_label}
                              {item.reviewed_by_name
                                ? ` · بواسطة ${item.reviewed_by_name}`
                                : ''}
                            </dd>
                          </div>
                        ) : null}
                      </dl>

                      <div className="form-grid">
                        <label className="field">
                          <span>تصنيف آخر صحيح</span>
                          <select
                            value={otherCategory[item.ticket_id] ?? ''}
                            disabled={busy}
                            onChange={(event) =>
                              setOtherCategory((current) => ({
                                ...current,
                                [item.ticket_id]: event.target.value,
                              }))
                            }
                          >
                            <option value="">اختر تصنيفًا…</option>
                            {maintenanceTypes.map((type) => (
                              <option key={type} value={type}>
                                {type}
                              </option>
                            ))}
                          </select>
                        </label>
                        <label className="field">
                          <span>ملاحظة المراجعة (اختياري)</span>
                          <input
                            value={notes[item.ticket_id] ?? ''}
                            disabled={busy}
                            maxLength={500}
                            placeholder="مثال: الوصف يذكر تسربًا ومحبسًا"
                            onChange={(event) =>
                              setNotes((current) => ({
                                ...current,
                                [item.ticket_id]: event.target.value,
                              }))
                            }
                          />
                        </label>
                      </div>

                      <div className="row-actions plan-actions">
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={busy}
                          onClick={() => void submit(item, 'accept_rules')}
                        >
                          {busy ? (
                            <Loader2 className="spin" size={15} />
                          ) : (
                            <Check size={15} />
                          )}
                          اعتماد القواعد
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={busy || !item.ml_category}
                          onClick={() => void submit(item, 'accept_ml')}
                        >
                          <Check size={15} /> اعتماد اقتراح ML
                        </button>
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          disabled={busy || !otherCategory[item.ticket_id]}
                          onClick={() => void submit(item, 'other')}
                        >
                          <Check size={15} /> اعتماد التصنيف الآخر
                        </button>
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
            {items.length < total ? (
              <p className="load-more-row">
                <button
                  type="button"
                  className="btn btn-ghost"
                  disabled={loadingMore}
                  onClick={() => void loadMore()}
                >
                  {loadingMore ? <Loader2 className="spin" size={16} /> : null}
                  تحميل المزيد ({items.length} من {total})
                </button>
              </p>
            ) : null}
          </section>
        </>
      )}
    </>
  );
}
