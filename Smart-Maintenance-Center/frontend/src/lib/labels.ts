import type {
  AttachmentCategory,
  Availability,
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
  classification_updated: 'تعديل التصنيف من الإدارة',
  sla_escalated: 'تصعيد SLA',
  comment_added: 'تعليق جديد',
  attachment_added: 'رفع مرفق',
  attachment_deleted: 'حذف مرفق',
  rated: 'تقييم العميل',
  reopened: 'إعادة فتح البلاغ',
  reschedule_requested: 'طلب تغيير موعد الزيارة',
};

export const attachmentCategoryLabels: Record<AttachmentCategory, string> = {
  before: 'قبل الإصلاح',
  after: 'بعد الإصلاح',
  other: 'أخرى',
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
  sla_escalated: 'تصعيد SLA',
  classification_updated: 'تحديث التصنيف',
  ticket_comment: 'تعليق على بلاغ',
  ticket_attachment: 'مرفق جديد',
  ticket_rated: 'تقييم عميل',
  ticket_reopened: 'إعادة فتح بلاغ',
  preventive_visit: 'زيارة صيانة دورية',
  reschedule_request: 'طلب تغيير موعد زيارة',
  human_handoff: 'طلب التحدث مع موظف',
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


export const severities: Severity[] = ['low', 'medium', 'high', 'critical'];
export const priorities: Priority[] = ['low', 'normal', 'high', 'urgent'];

// Closed taxonomy approved for the platform (mirrors the backend).
export const maintenanceTypes: string[] = [
  'السباكة',
  'الكهرباء',
  'التكييف',
  'النجارة',
  'الدهانات',
  'المصاعد',
  'الأعمال المدنية والإنشائية',
  'أخرى',
];

export const slaStateLabels: Record<string, string> = {
  on_track: 'ضمن المهلة',
  response_overdue: 'تجاوز مهلة الاستجابة',
  resolution_overdue: 'تجاوز مهلة الإصلاح',
  met: 'أُنجز ضمن المهلة',
  breached: 'أُنجز بعد المهلة',
  cancelled: 'ملغى',
};

export const auditActionLabels: Record<string, string> = {
  'ticket.classification_updated': 'تعديل تصنيف بلاغ',
  'ticket.bulk_priority_updated': 'تغيير أولوية جماعي',
  'ticket.assigned': 'إسناد بلاغ',
  'ticket.reassigned': 'إعادة إسناد بلاغ',
  'ticket.cancelled': 'إلغاء بلاغ',
  'ticket.sla_escalated': 'تصعيد SLA',
  'user.created': 'إنشاء مستخدم',
  'user.activated': 'تفعيل مستخدم',
  'user.deactivated': 'تعطيل مستخدم',
  'user.password_reset': 'إعادة تعيين كلمة مرور',
  'ticket.comment_added': 'تعليق على بلاغ',
  'ticket.internal_note_added': 'ملاحظة داخلية',
  'ticket.attachment_added': 'رفع مرفق',
  'ticket.attachment_deleted': 'حذف مرفق',
  'ticket.rated': 'تقييم عميل',
  'ticket.rating_updated': 'تعديل تقييم',
  'ticket.reopened': 'إعادة فتح بلاغ',
  'ticket.assigned_manual': 'إسناد يدوي لفني بعينه',
  'technician.profile_updated': 'تحديث ملف فني',
  'technician.availability_changed': 'تغيير توفر فني',
};

export const availabilityLabels: Record<Availability, string> = {
  available: 'متاح',
  busy: 'مشغول',
  on_leave: 'إجازة',
};

export const workDayLabels: string[] = [
  'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد',
];

// ---- Phase 4 labels & money helpers ----

export const frequencyLabels: Record<string, string> = {
  weekly: 'أسبوعية',
  monthly: 'شهرية',
  quarterly: 'ربع سنوية',
  custom: 'مخصصة (بالأيام)',
};

export const dueStateLabels: Record<string, string> = {
  scheduled: 'مجدولة',
  due: 'مستحقة الآن',
  overdue: 'متأخرة',
  paused: 'موقوفة مؤقتًا',
};

export const occurrenceStatusLabels: Record<string, string> = {
  scheduled: 'مجدولة',
  generated: 'وُلّد بلاغها',
  completed: 'اكتملت',
  skipped: 'تُخطّيت',
  postponed: 'أُجّلت',
};

export const costKindLabels: Record<string, string> = {
  part: 'قطعة غيار',
  labor: 'أجور عمل',
  other: 'أخرى',
};

export const costStatusLabels: Record<string, string> = {
  draft: 'مسودة',
  approved: 'معتمدة',
};

/** Money is stored/sent as integer halalas; display in SAR (ريال). */
export function formatHalalas(halalas: number | null | undefined): string {
  if (halalas === null || halalas === undefined) return '—';
  return new Intl.NumberFormat('ar-SA-u-ca-gregory', {
    style: 'currency',
    currency: 'SAR',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(halalas / 100);
}

/** Parse a SAR decimal typed by the user into integer halalas (never float). */
export function sarToHalalas(value: string): number | null {
  const cleaned = value.trim().replace(/,/g, '.');
  if (!cleaned) return null;
  const amount = Number(cleaned);
  if (!Number.isFinite(amount) || amount < 0) return null;
  return Math.round(amount * 100);
}

export function halalasToSarInput(halalas: number): string {
  return (halalas / 100).toFixed(2);
}

export function formatPercent(rate: number | null | undefined): string {
  if (rate === null || rate === undefined) return '—';
  const pct = rate <= 1 ? rate * 100 : rate;
  return `${pct.toFixed(1)}٪`;
}

/** Value for <input type="datetime-local"> in the user's local time. */
export function toLocalInputValue(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/** Short HH:MM clock label for «آخر تحديث» indicators. */
export function formatClock(date: Date): string {
  return new Intl.DateTimeFormat('ar-SA-u-ca-gregory', {
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}
