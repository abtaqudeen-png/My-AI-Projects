import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Loader2, SendHorizonal } from 'lucide-react';
import { PageHead } from '../components/Layout';
import { useToast } from '../components/ui';
import { api, errorMessage } from '../lib/api';
import { priorityLabels, severityLabels } from '../lib/labels';
import type { Priority, Severity } from '../lib/types';

const maintenanceSuggestions = [
  'سباكة',
  'كهرباء',
  'تكييف',
  'نجارة',
  'دهانات',
  'مصاعد',
  'أعمال مدنية',
  'أخرى',
];

export function NewTicketPage() {
  const navigate = useNavigate();
  const toast = useToast();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [maintenanceType, setMaintenanceType] = useState('');
  const [building, setBuilding] = useState('');
  const [apartment, setApartment] = useState('');
  const [severity, setSeverity] = useState<Severity>('medium');
  const [priority, setPriority] = useState<Priority>('normal');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError('');
    if (title.trim().length < 3 || title.trim().length > 150) {
      setError('عنوان البلاغ يجب أن يكون بين 3 و150 حرفًا.');
      return;
    }
    if (description.trim().length < 5 || description.trim().length > 5000) {
      setError('وصف المشكلة يجب أن يكون 5 أحرف على الأقل.');
      return;
    }
    if (maintenanceType.trim().length < 2 || maintenanceType.trim().length > 50) {
      setError('يرجى تحديد نوع الصيانة (حرفان على الأقل).');
      return;
    }
    if (!building.trim() || !apartment.trim()) {
      setError('يرجى إدخال رقم المبنى ورقم الشقة.');
      return;
    }
    setBusy(true);
    try {
      const ticket = await api.createTicket({
        title: title.trim(),
        description: description.trim(),
        maintenance_type: maintenanceType.trim(),
        building_number: building.trim(),
        apartment_number: apartment.trim(),
        severity,
        priority,
      });
      toast(
        'success',
        ticket.technician_name
          ? `تم إنشاء البلاغ رقم ${ticket.id} وإسناده إلى الفني ${ticket.technician_name}.`
          : `تم إنشاء البلاغ رقم ${ticket.id} وهو بانتظار إسناد فني متاح.`,
      );
      navigate(`/customer/tickets/${ticket.id}`, { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHead
        title="إنشاء بلاغ صيانة جديد"
        subtitle="صف المشكلة بدقة وسيُسند البلاغ تلقائيًا إلى فني متاح."
        actions={
          <Link to="/customer/tickets" className="btn btn-ghost">
            <ArrowRight size={16} /> العودة إلى بلاغاتي
          </Link>
        }
      />
      <form className="card form-card" onSubmit={submit} noValidate>
        <label className="field">
          <span>عنوان البلاغ *</span>
          <input
            type="text"
            value={title}
            maxLength={150}
            placeholder="مثال: تسرّب مياه في المطبخ"
            onChange={(event) => setTitle(event.target.value)}
            disabled={busy}
          />
        </label>

        <label className="field">
          <span>وصف المشكلة *</span>
          <textarea
            rows={5}
            value={description}
            maxLength={5000}
            placeholder="اشرح المشكلة ومكانها ومتى بدأت وأي تفاصيل تساعد الفني…"
            onChange={(event) => setDescription(event.target.value)}
            disabled={busy}
          />
        </label>

        <div className="form-grid">
          <label className="field">
            <span>نوع الصيانة *</span>
            <input
              type="text"
              list="maintenance-types"
              value={maintenanceType}
              maxLength={50}
              placeholder="اختر أو اكتب نوع الصيانة"
              onChange={(event) => setMaintenanceType(event.target.value)}
              disabled={busy}
            />
            <datalist id="maintenance-types">
              {maintenanceSuggestions.map((item) => (
                <option key={item} value={item} />
              ))}
            </datalist>
          </label>
          <label className="field">
            <span>رقم المبنى *</span>
            <input
              type="text"
              value={building}
              maxLength={50}
              placeholder="مثال: 12"
              onChange={(event) => setBuilding(event.target.value)}
              disabled={busy}
            />
          </label>
          <label className="field">
            <span>رقم الشقة *</span>
            <input
              type="text"
              value={apartment}
              maxLength={50}
              placeholder="مثال: 304"
              onChange={(event) => setApartment(event.target.value)}
              disabled={busy}
            />
          </label>
          <label className="field">
            <span>درجة الخطورة</span>
            <select
              value={severity}
              onChange={(event) => setSeverity(event.target.value as Severity)}
              disabled={busy}
            >
              {(Object.keys(severityLabels) as Severity[]).map((value) => (
                <option key={value} value={value}>
                  {severityLabels[value]}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>الأولوية</span>
            <select
              value={priority}
              onChange={(event) => setPriority(event.target.value as Priority)}
              disabled={busy}
            >
              {(Object.keys(priorityLabels) as Priority[]).map((value) => (
                <option key={value} value={value}>
                  {priorityLabels[value]}
                </option>
              ))}
            </select>
          </label>
        </div>

        {error ? (
          <div className="error-banner" role="alert">
            {error}
          </div>
        ) : null}

        <div className="form-actions">
          <Link to="/customer/tickets" className="btn btn-ghost">
            إلغاء
          </Link>
          <button type="submit" className="btn btn-primary" disabled={busy}>
            {busy ? (
              <Loader2 className="spin" size={17} />
            ) : (
              <SendHorizonal size={17} />
            )}
            {busy ? 'جارٍ إرسال البلاغ…' : 'إرسال البلاغ'}
          </button>
        </div>
      </form>
    </>
  );
}
