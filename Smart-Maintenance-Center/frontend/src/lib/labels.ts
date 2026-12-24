import type {
  AssignmentStatus,
  Priority,
  Role,
  Severity,
  TicketEventType,
  TicketStatus,
} from './types';

// Arabic display labels only — API values are never changed.
export const roleLabels: Record<Role, string> = {
  admin: 'مدير',
  technician: 'فني',
  customer: 'عميل',
};

export const ticketStatusLabels: Record<TicketStatus, string> = {
  new: 'بانتظار الإسناد',
  assigned: 'مُسند — بانتظار قبول الفني',
  accepted: 'مقبول من الفني',
  in_progress: 'قيد التنفيذ',
  completed: 'مكتمل',
  cancelled: 'ملغى',
};

export const assignmentStatusLabels: Record<AssignmentStatus, string> = {
  pending: 'بانتظار رد الفني',
  accepted: 'مقبول',
  rejected: 'مرفوض',
  withdrawn: 'اعتذار الفني',
  completed: 'مكتمل',
  cancelled: 'ملغى',
};

export const severityLabels: Record<Severity, string> = {
  low: 'منخفضة',
  medium: 'متوسطة',
  high: 'عالية',
  critical: 'حرجة',
};

export const priorityLabels: Record<Priority, string> = {
  low: 'منخفضة',
  normal: 'عادية',
  high: 'عالية',
  urgent: 'عاجلة',
};

export const eventLabels: Record<TicketEventType, string> = {
  created: 'إنشاء البلاغ',
  assigned: 'إسناد إلى فني',
  waiting_assignment: 'بانتظار الإسناد',
  accepted: 'قبول الفني',
  rejected: 'رفض الفني',
  withdrawn: 'اعتذار الفني',
  arrival_scheduled: 'تحديد موعد الوصول',
  started: 'بدء العمل',
  completed: 'إنهاء البلاغ',
  cancelled: 'إلغاء البلاغ',
  reassigned: 'إعادة إسناد من الإدارة',
};

export const notificationTypeLabels: Record<string, string> = {
  ticket_created: 'بلاغ جديد',
  ticket_assigned: 'إسناد بلاغ',
  ticket_waiting: 'بلاغ بانتظار الإسناد',
  ticket_accepted: 'قبول بلاغ',
  ticket_rejected: 'رفض بلاغ',
  ticket_withdrawn: 'اعتذار فني',
  arrival_scheduled: 'موعد وصول',
  ticket_started: 'بدء العمل',
  ticket_completed: 'إنهاء بلاغ',
  ticket_cancelled: 'إلغاء بلاغ',
  ticket_reassigned: 'إعادة إسناد',
  emergency_escalated: 'تصعيد طارئ',
};

export const ticketStatuses: TicketStatus[] = [
  'new',
  'assigned',
  'accepted',
  'in_progress',
  'completed',
  'cancelled',
];

export const assignmentStatuses: AssignmentStatus[] = [
  'pending',
  'accepted',
  'rejected',
  'withdrawn',
  'completed',
  'cancelled',
];

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat('ar-SA-u-ca-gregory', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat('ar-SA-u-ca-gregory', {
    dateStyle: 'medium',
  }).format(date);
}
