import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react';
import { AlertCircle, CheckCircle2, Loader2, X } from 'lucide-react';
import {
  assignmentStatusLabels,
  priorityLabels,
  severityLabels,
  ticketStatusLabels,
} from '../lib/labels';
import type {
  AssignmentStatus,
  Priority,
  Severity,
  TicketStatus,
} from '../lib/types';

/* ---------------- Toasts ---------------- */

interface Toast {
  id: number;
  kind: 'success' | 'error';
  text: string;
}

const ToastContext = createContext<(kind: Toast['kind'], text: string) => void>(
  () => undefined,
);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const push = useCallback((kind: Toast['kind'], text: string) => {
    const id = Date.now() + Math.random();
    setToasts((current) => [...current.slice(-3), { id, kind, text }]);
    window.setTimeout(
      () => setToasts((current) => current.filter((t) => t.id !== id)),
      5200,
    );
  }, []);
  return (
    <ToastContext.Provider value={push}>
      {children}
      <div className="toasts" aria-live="polite">
        {toasts.map((toast) => (
          <div key={toast.id} className={`toast toast-${toast.kind}`} role="status">
            {toast.kind === 'success' ? (
              <CheckCircle2 size={19} />
            ) : (
              <AlertCircle size={19} />
            )}
            <span>{toast.text}</span>
            <button
              type="button"
              className="toast-close"
              aria-label="إغلاق التنبيه"
              onClick={() =>
                setToasts((current) => current.filter((t) => t.id !== toast.id))
              }
            >
              <X size={16} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): (kind: Toast['kind'], text: string) => void {
  return useContext(ToastContext);
}

/* ---------------- Small building blocks ---------------- */

export function Spinner({ label = 'جارٍ التحميل…' }: { label?: string }) {
  return (
    <div className="spinner-wrap" role="status">
      <Loader2 className="spin" size={30} />
      <span>{label}</span>
    </div>
  );
}

export function EmptyState({
  title,
  hint,
  action,
}: {
  title: string;
  hint?: string;
  action?: ReactNode;
}) {
  return (
    <div className="empty-state">
      <p className="empty-title">{title}</p>
      {hint ? <p className="empty-hint">{hint}</p> : null}
      {action ? <div className="empty-action">{action}</div> : null}
    </div>
  );
}

/* ---------------- Skeleton loading ---------------- */

export function SkeletonCards({ count = 4 }: { count?: number }) {
  return (
    <div className="skeleton-wrap" role="status" aria-label="جارٍ التحميل">
      <div className="stats-grid skeleton-stats">
        {Array.from({ length: count }, (_, index) => (
          <div key={index} className="skeleton skeleton-stat" />
        ))}
      </div>
      <div className="skeleton skeleton-block" />
      <div className="skeleton skeleton-block skeleton-block-short" />
    </div>
  );
}

export function SkeletonList({ count = 3 }: { count?: number }) {
  return (
    <div className="skeleton-wrap" role="status" aria-label="جارٍ التحميل">
      {Array.from({ length: count }, (_, index) => (
        <div key={index} className="skeleton skeleton-row" />
      ))}
    </div>
  );
}

export function SkeletonDetail() {
  return (
    <div className="skeleton-wrap" role="status" aria-label="جارٍ التحميل">
      <div className="skeleton skeleton-title" />
      <div className="skeleton skeleton-block" />
      <div className="skeleton skeleton-block skeleton-block-short" />
    </div>
  );
}

export function ErrorBanner({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="error-banner" role="alert">
      <AlertCircle size={19} />
      <span>{message}</span>
      {onRetry ? (
        <button type="button" className="btn btn-ghost btn-sm" onClick={onRetry}>
          إعادة المحاولة
        </button>
      ) : null}
    </div>
  );
}

export function TicketStatusBadge({ status }: { status: TicketStatus }) {
  return (
    <span className={`badge status-${status}`}>{ticketStatusLabels[status]}</span>
  );
}

export function AssignmentStatusBadge({ status }: { status: AssignmentStatus }) {
  return (
    <span className={`badge assignment-${status}`}>
      {assignmentStatusLabels[status]}
    </span>
  );
}

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span className={`badge severity-${severity}`}>
      الخطورة: {severityLabels[severity]}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: Priority }) {
  return (
    <span className={`badge priority-${priority}`}>
      الأولوية: {priorityLabels[priority]}
    </span>
  );
}

/* ---------------- Modal ---------------- */

export function Modal({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  return (
    <div className="modal-backdrop" onClick={onClose} role="presentation">
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onClick={(event) => event.stopPropagation()}
      >
        <div className="modal-head">
          <h2>{title}</h2>
          <button
            type="button"
            className="icon-btn"
            aria-label="إغلاق"
            onClick={onClose}
          >
            <X size={19} />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

/* ---------------- Reason / confirm dialogs ---------------- */

export function ReasonModal({
  title,
  description,
  submitLabel,
  danger = false,
  optional = false,
  busy,
  onCancel,
  onSubmit,
}: {
  title: string;
  description: string;
  submitLabel: string;
  danger?: boolean;
  optional?: boolean;
  busy: boolean;
  onCancel: () => void;
  onSubmit: (reason: string) => void;
}) {
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');

  const submit = () => {
    const trimmed = reason.trim();
    if (!optional && trimmed.length < 3) {
      setError('يرجى كتابة السبب (3 أحرف على الأقل).');
      return;
    }
    if (trimmed.length > 1000) {
      setError('السبب طويل جدًا (1000 حرف كحد أقصى).');
      return;
    }
    onSubmit(trimmed);
  };

  return (
    <Modal title={title} onClose={onCancel}>
      <p className="modal-desc">{description}</p>
      <label className="field">
        <span>السبب{optional ? ' (اختياري)' : ' *'}</span>
        <textarea
          rows={4}
          value={reason}
          maxLength={1000}
          placeholder="اكتب السبب بوضوح…"
          onChange={(event) => {
            setReason(event.target.value);
            setError('');
          }}
          autoFocus
        />
      </label>
      {error ? <p className="field-error">{error}</p> : null}
      <div className="modal-actions">
        <button
          type="button"
          className="btn btn-ghost"
          onClick={onCancel}
          disabled={busy}
        >
          تراجع
        </button>
        <button
          type="button"
          className={`btn ${danger ? 'btn-danger' : 'btn-primary'}`}
          onClick={submit}
          disabled={busy}
        >
          {busy ? <Loader2 className="spin" size={17} /> : null}
          {submitLabel}
        </button>
      </div>
    </Modal>
  );
}

export function ConfirmModal({
  title,
  description,
  submitLabel,
  danger = false,
  busy,
  onCancel,
  onConfirm,
}: {
  title: string;
  description: string;
  submitLabel: string;
  danger?: boolean;
  busy: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  return (
    <Modal title={title} onClose={onCancel}>
      <p className="modal-desc">{description}</p>
      <div className="modal-actions">
        <button
          type="button"
          className="btn btn-ghost"
          onClick={onCancel}
          disabled={busy}
        >
          تراجع
        </button>
        <button
          type="button"
          className={`btn ${danger ? 'btn-danger' : 'btn-primary'}`}
          onClick={onConfirm}
          disabled={busy}
        >
          {busy ? <Loader2 className="spin" size={17} /> : null}
          {submitLabel}
        </button>
      </div>
    </Modal>
  );
}
