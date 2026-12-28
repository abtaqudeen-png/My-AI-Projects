import { useCallback, useEffect, useState } from 'react';
import {
  BadgeCheck,
  Eye,
  EyeOff,
  Loader2,
  Pencil,
  Plus,
  Trash2,
  Wallet,
} from 'lucide-react';
import { api, errorMessage } from '../lib/api';
import {
  costKindLabels,
  costStatusLabels,
  formatDateTime,
  formatHalalas,
  halalasToSarInput,
  sarToHalalas,
} from '../lib/labels';
import type {
  CostEntry,
  CostKind,
  Part,
  Ticket,
  TicketCosts as TicketCostsData,
  User,
} from '../lib/types';
import { ConfirmModal, EmptyState, Modal, useToast } from './ui';

interface FormState {
  kind: CostKind;
  partId: string;
  description: string;
  quantity: string;
  unitPriceSar: string;
}

const emptyForm: FormState = {
  kind: 'part',
  partId: '',
  description: '',
  quantity: '1',
  unitPriceSar: '',
};

export function TicketCosts({
  ticket,
  user,
  onTicketChanged,
}: {
  ticket: Ticket;
  user: User;
  onTicketChanged?: (ticket: Ticket) => void;
}) {
  const toast = useToast();
  const [data, setData] = useState<TicketCostsData | null>(null);
  const [parts, setParts] = useState<Part[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [busy, setBusy] = useState(false);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<CostEntry | null>(null);
  const [form, setForm] = useState<FormState>(emptyForm);
  const [formError, setFormError] = useState('');
  const [deleting, setDeleting] = useState<CostEntry | null>(null);

  const isAdmin = user.role === 'admin';
  const isTechnician = user.role === 'technician';
  const isCustomer = user.role === 'customer';
  const canManage = isAdmin || isTechnician;

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError('');
    try {
      const costs = await api.ticketCosts(ticket.id);
      setData(costs);
    } catch (err) {
      setLoadError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [ticket.id]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!canManage) return;
    api
      .listParts()
      .then((list) => setParts(list.filter((part) => part.is_active)))
      .catch(() => setParts([]));
  }, [canManage]);

  const canEditEntry = (entry: CostEntry): boolean =>
    isAdmin ||
    (isTechnician &&
      entry.status === 'draft' &&
      entry.created_by === user.id);

  const openAdd = () => {
    setEditing(null);
    setForm(emptyForm);
    setFormError('');
    setFormOpen(true);
  };

  const openEdit = (entry: CostEntry) => {
    setEditing(entry);
    setForm({
      kind: entry.kind,
      partId: entry.part_id ? String(entry.part_id) : '',
      description: entry.description,
      quantity: String(entry.quantity),
      unitPriceSar: halalasToSarInput(entry.unit_price_halalas),
    });
    setFormError('');
    setFormOpen(true);
  };

  const onPartChange = (partId: string) => {
    const part = parts.find((item) => item.id === Number(partId));
    setForm((current) => ({
      ...current,
      partId,
      kind: part ? 'part' : current.kind,
      description:
        part && !current.description.trim()
          ? part.name
          : current.description,
      unitPriceSar: part
        ? halalasToSarInput(part.default_price_halalas)
        : current.unitPriceSar,
    }));
  };

  const submitForm = async () => {
    const quantity = Number(form.quantity);
    const unitPriceHalalas = sarToHalalas(form.unitPriceSar);
    if (!form.description.trim()) {
      setFormError('يرجى كتابة وصف بند التكلفة.');
      return;
    }
    if (!Number.isFinite(quantity) || quantity <= 0) {
      setFormError('الكمية يجب أن تكون أكبر من صفر.');
      return;
    }
    if (unitPriceHalalas === null) {
      setFormError('يرجى إدخال سعر وحدة صحيح بالريال (مثال: 150.50).');
      return;
    }
    const input = {
      kind: form.kind,
      part_id:
        form.kind === 'part' && form.partId ? Number(form.partId) : null,
      description: form.description.trim(),
      quantity,
      unit_price_halalas: unitPriceHalalas,
    };
    setBusy(true);
    try {
      if (editing) {
        await api.updateTicketCost(ticket.id, editing.id, input);
        toast('success', 'تم تحديث بند التكلفة.');
      } else {
        await api.addTicketCost(ticket.id, input);
        toast(
          'success',
          isAdmin
            ? 'أُضيف بند التكلفة.'
            : 'أُضيف بند التكلفة كمسودة بانتظار اعتماد الإدارة.',
        );
      }
      setFormOpen(false);
      await load();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const approve = async (entry: CostEntry) => {
    setBusy(true);
    try {
      await api.approveTicketCost(ticket.id, entry.id);
      toast('success', 'تم اعتماد بند التكلفة.');
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleting) return;
    setBusy(true);
    try {
      await api.deleteTicketCost(ticket.id, deleting.id);
      toast('success', 'تم حذف بند التكلفة.');
      setDeleting(null);
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const toggleVisibility = async () => {
    const visible = !(data?.cost_visible_to_customer ?? ticket.cost_visible_to_customer);
    setBusy(true);
    try {
      const updated = await api.adminSetCostVisibility(ticket.id, visible);
      onTicketChanged?.(updated);
      toast(
        'success',
        visible
          ? 'أصبح إجمالي التكلفة المعتمدة ظاهرًا للعميل.'
          : 'أُخفي إجمالي التكلفة عن العميل.',
      );
      await load();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return (
      <section className="card phase4-section">
        <h2 className="section-title">
          <Wallet size={19} /> تكاليف البلاغ
        </h2>
        <p className="muted-note">جارٍ تحميل التكاليف…</p>
      </section>
    );
  }

  if (loadError || !data) {
    // Costs are supplementary: a failure here must not break the ticket page.
    if (isCustomer) return null;
    return (
      <section className="card phase4-section">
        <h2 className="section-title">
          <Wallet size={19} /> تكاليف البلاغ
        </h2>
        <p className="muted-note">
          تعذّر تحميل التكاليف: {loadError || 'خطأ غير متوقع.'}
        </p>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => void load()}
        >
          إعادة المحاولة
        </button>
      </section>
    );
  }

  // Customer: only the approved total, and only when the admin made it visible.
  if (isCustomer) {
    if (
      !data.cost_visible_to_customer ||
      data.customer_visible_total_halalas === null
    ) {
      return null;
    }
    return (
      <section className="card phase4-section">
        <h2 className="section-title">
          <Wallet size={19} /> تكلفة الصيانة
        </h2>
        <p className="cost-customer-total">
          إجمالي التكلفة المعتمدة:{' '}
          <strong>{formatHalalas(data.customer_visible_total_halalas)}</strong>
        </p>
        <p className="muted-note">
          هذا هو الإجمالي المعتمد من الإدارة؛ تفاصيل البنود الداخلية لا تظهر
          للعميل.
        </p>
      </section>
    );
  }

  return (
    <section className="card phase4-section">
      <div className="section-head">
        <h2 className="section-title">
          <Wallet size={19} /> تكاليف البلاغ
        </h2>
        <div className="row-actions">
          {isAdmin ? (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              disabled={busy}
              onClick={() => void toggleVisibility()}
            >
              {data.cost_visible_to_customer ? (
                <EyeOff size={16} />
              ) : (
                <Eye size={16} />
              )}
              {data.cost_visible_to_customer
                ? 'إخفاء الإجمالي عن العميل'
                : 'إظهار الإجمالي للعميل'}
            </button>
          ) : null}
          {canManage ? (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              disabled={busy}
              onClick={openAdd}
            >
              <Plus size={16} /> إضافة بند تكلفة
            </button>
          ) : null}
        </div>
      </div>

      <div className="stat-chips">
        <span className="badge badge-warn">
          مسودات: {formatHalalas(data.totals.draft_halalas)}
        </span>
        <span className="badge badge-active">
          معتمدة: {formatHalalas(data.totals.approved_halalas)}
        </span>
        <span className="badge badge-plain">
          الإجمالي: {formatHalalas(data.totals.total_halalas)}
        </span>
        <span className="badge badge-plain">
          {data.cost_visible_to_customer
            ? 'الإجمالي المعتمد ظاهر للعميل'
            : 'التكلفة مخفية عن العميل'}
        </span>
      </div>

      {data.entries.length === 0 ? (
        <EmptyState
          title="لا بنود تكلفة بعد"
          hint={
            isTechnician
              ? 'أضف قطع الغيار أو أجور العمل كمسودات، وستعتمدها الإدارة.'
              : 'أضف أول بند تكلفة لهذا البلاغ.'
          }
        />
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>البند</th>
                <th>الكمية × السعر</th>
                <th>الإجمالي</th>
                <th>الحالة</th>
                <th>إجراءات</th>
              </tr>
            </thead>
            <tbody>
              {data.entries.map((entry) => (
                <tr key={entry.id}>
                  <td data-label="البند">
                    <strong>{entry.description}</strong>
                    <small className="cell-sub">
                      {costKindLabels[entry.kind] ?? entry.kind}
                      {entry.part_name ? ` · ${entry.part_name}` : ''}
                      {entry.created_by_name
                        ? ` · أضافه ${entry.created_by_name}`
                        : ''}
                      {` · ${formatDateTime(entry.created_at)}`}
                    </small>
                  </td>
                  <td data-label="الكمية × السعر">
                    {entry.quantity} ×{' '}
                    {formatHalalas(entry.unit_price_halalas)}
                  </td>
                  <td data-label="الإجمالي">
                    <strong>{formatHalalas(entry.total_halalas)}</strong>
                  </td>
                  <td data-label="الحالة">
                    <span
                      className={`badge ${
                        entry.status === 'approved'
                          ? 'badge-active'
                          : 'badge-warn'
                      }`}
                    >
                      {costStatusLabels[entry.status] ?? entry.status}
                    </span>
                    {entry.approved_at ? (
                      <small className="cell-sub">
                        اعتُمد {formatDateTime(entry.approved_at)}
                      </small>
                    ) : null}
                  </td>
                  <td data-label="إجراءات">
                    <div className="row-actions">
                      {isAdmin && entry.status === 'draft' ? (
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={busy}
                          onClick={() => void approve(entry)}
                        >
                          <BadgeCheck size={15} /> اعتماد
                        </button>
                      ) : null}
                      {canEditEntry(entry) ? (
                        <>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            disabled={busy}
                            onClick={() => openEdit(entry)}
                          >
                            <Pencil size={15} /> تعديل
                          </button>
                          <button
                            type="button"
                            className="btn btn-danger-outline btn-sm"
                            disabled={busy}
                            onClick={() => setDeleting(entry)}
                          >
                            <Trash2 size={15} /> حذف
                          </button>
                        </>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {formOpen ? (
        <Modal
          title={editing ? 'تعديل بند تكلفة' : 'إضافة بند تكلفة'}
          onClose={() => setFormOpen(false)}
        >
          <label className="field">
            <span>النوع *</span>
            <select
              value={form.kind}
              disabled={busy}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  kind: event.target.value as CostKind,
                }))
              }
            >
              <option value="part">قطعة غيار</option>
              <option value="labor">أجور عمل</option>
              <option value="other">أخرى</option>
            </select>
          </label>
          <label className="field">
            <span>من كتالوج القطع (اختياري — يملأ السعر الافتراضي)</span>
            <select
              value={form.partId}
              disabled={busy}
              onChange={(event) => onPartChange(event.target.value)}
            >
              <option value="">بدون قطعة من الكتالوج</option>
              {parts.map((part) => (
                <option key={part.id} value={part.id}>
                  {part.name} — {formatHalalas(part.default_price_halalas)}
                  {part.low_stock ? ' · مخزون منخفض' : ''}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>الوصف *</span>
            <input
              value={form.description}
              disabled={busy}
              maxLength={300}
              placeholder="مثال: استبدال محبس رئيسي"
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  description: event.target.value,
                }))
              }
            />
          </label>
          <div className="form-grid">
            <label className="field">
              <span>الكمية *</span>
              <input
                type="number"
                inputMode="decimal"
                min="0"
                step="any"
                value={form.quantity}
                disabled={busy}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    quantity: event.target.value,
                  }))
                }
              />
            </label>
            <label className="field">
              <span>سعر الوحدة بالريال *</span>
              <input
                type="number"
                inputMode="decimal"
                min="0"
                step="0.01"
                value={form.unitPriceSar}
                disabled={busy}
                placeholder="مثال: 150.50"
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    unitPriceSar: event.target.value,
                  }))
                }
              />
            </label>
          </div>
          <p className="muted-note">
            تُحفظ المبالغ بالهللات (أعداد صحيحة) لتفادي أخطاء الكسور؛ الإجمالي
            التقريبي:{' '}
            {(() => {
              const qty = Number(form.quantity);
              const halalas = sarToHalalas(form.unitPriceSar);
              return Number.isFinite(qty) && qty > 0 && halalas !== null
                ? formatHalalas(Math.round(qty * halalas))
                : '—';
            })()}
          </p>
          {formError ? <p className="field-error">{formError}</p> : null}
          <div className="modal-actions">
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => setFormOpen(false)}
            >
              تراجع
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy}
              onClick={() => void submitForm()}
            >
              {busy ? <Loader2 className="spin" size={17} /> : null}
              {editing ? 'حفظ التعديل' : 'إضافة البند'}
            </button>
          </div>
        </Modal>
      ) : null}

      {deleting ? (
        <ConfirmModal
          title="حذف بند تكلفة"
          description={`هل تؤكد حذف بند «${deleting.description}» بقيمة ${formatHalalas(deleting.total_halalas)}؟`}
          submitLabel="نعم، حذف البند"
          danger
          busy={busy}
          onCancel={() => setDeleting(null)}
          onConfirm={() => void confirmDelete()}
        />
      ) : null}
    </section>
  );
}
