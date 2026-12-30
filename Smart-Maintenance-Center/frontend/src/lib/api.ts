import type {
  AdminAlerts,
  AttachmentCategory,
  AttachmentList,
  CommentVisibility,
  TicketAttachment,
  TicketComment,
  TicketRating,
  AdminStats,
  AuditLogEntry,
  BulkResult,
  Priority,
  Severity,
  TicketFilters,
  AiChatResponse,
  AiStatus,
  AppNotification,
  Assignment,
  Availability,
  BuildingBoardEntry,
  PerformanceReport,
  TechnicianProfileInput,
  TechnicianSchedule,
  LoginResponse,
  Role,
  Ticket,
  ConversationResponse,
  TicketAnalysis,
  TicketCreateInput,
  TicketHistoryEntry,
  TicketStatus,
  AssignmentStatus,
  User,
  CostEntry,
  CostEntryInput,
  CostReport,
  GenerateResult,
  MlReviewChoice,
  MlReviewItem,
  MlReviewMetrics,
  Part,
  PartInput,
  PreventiveOccurrence,
  PreventivePlan,
  PreventivePlanInput,
  PreventivePlanList,
  TicketCosts,
  CustomerPreventiveVisit,
  DuplicateTicket,
  HumanHandoff,
  SystemStatus,
} from './types';

export const TOKEN_KEY = 'smc_access_token';
export const USER_KEY = 'smc_user';
export const SESSION_MESSAGE_KEY = 'smc_session_message';

// VITE_API_BASE_URL is the backend origin (e.g. https://api.example.com).
// Empty means same-origin relative /api calls (Vite dev proxy locally).
function apiBase(): string {
  const raw = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim();
  if (!raw) return '/api';
  const trimmed = raw.replace(/\/+$/, '');
  return trimmed.endsWith('/api') ? trimmed : `${trimmed}/api`;
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): User | null {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as User) : null;
  } catch {
    return null;
  }
}

export function storeSession(token: string, user: User): void {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearSession(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

// Set by the auth provider so a 401 anywhere returns the user to login.
let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler;
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  /** Multipart upload: sent as-is, no JSON content type. */
  formData?: FormData;
  /** Login must not trigger the global 401 redirect. */
  skipAuthRedirect?: boolean;
  /** Login must not send the previous account's token. */
  skipAuthHeader?: boolean;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const token = options.skipAuthHeader ? null : getToken();
  let response: Response;
  try {
    response = await fetch(`${apiBase()}${path}`, {
      method: options.method ?? 'GET',
      // API data is per-user and changes under us; a cached list once
      // made a fresh ticket seem to vanish. Never serve GETs from cache.
      cache: (options.method ?? 'GET') === 'GET' ? 'no-store' : undefined,
      headers: {
        ...(options.formData
          ? {}
          : { 'Content-Type': 'application/json' }),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body:
        options.formData ??
        (options.body !== undefined
          ? JSON.stringify(options.body)
          : undefined),
    });
  } catch {
    throw new ApiError(
      0,
      'تعذّر الاتصال بالخادم. تحقق من اتصالك بالشبكة ثم حاول مرة أخرى.',
    );
  }

  const data: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const detail =
      data && typeof data === 'object' && 'detail' in data
        ? (data as { detail: unknown }).detail
        : null;
    const message =
      typeof detail === 'string' && detail.trim()
        ? detail
        : 'حدث خطأ غير متوقع. حاول مرة أخرى بعد قليل.';
    // Only the session that actually sent this request may be cleared.
    // If the account was switched (another tab, or a fresh login) while
    // this request was in flight, its late 401 must not wipe the new
    // session -- that race showed up as a spurious "session expired"
    // right after switching between demo accounts.
    if (
      response.status === 401 &&
      !options.skipAuthRedirect &&
      token !== null &&
      getToken() === token
    ) {
      clearSession();
      sessionStorage.setItem(
        SESSION_MESSAGE_KEY,
        'انتهت جلسة الدخول أو لم تعد صالحة. يرجى تسجيل الدخول مجددًا.',
      );
      onUnauthorized?.();
    }
    throw new ApiError(response.status, message);
  }
  return data as T;
}

function query(params: Record<string, string | number | boolean | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== '') search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `?${text}` : '';
}

async function fetchBlob(path: string): Promise<Blob> {
  const token = getToken();
  let response: Response;
  try {
    response = await fetch(`${apiBase()}${path}`, {
      cache: 'no-store',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  } catch {
    throw new ApiError(
      0,
      'تعذّر الاتصال بالخادم. تحقق من اتصالك بالشبكة ثم حاول مرة أخرى.',
    );
  }
  if (!response.ok) {
    const data: unknown = await response.json().catch(() => null);
    const detail =
      data && typeof data === 'object' && 'detail' in data
        ? (data as { detail: unknown }).detail
        : null;
    throw new ApiError(
      response.status,
      typeof detail === 'string' && detail.trim()
        ? detail
        : 'تعذّر تحميل المرفق. حاول مرة أخرى بعد قليل.',
    );
  }
  return response.blob();
}

/** Authenticated file download (CSV/JSONL exports), same pattern as CSV helpers. */
async function downloadFile(path: string, filename: string): Promise<void> {
  const token = getToken();
  let response: Response;
  try {
    response = await fetch(`${apiBase()}${path}`, {
      cache: 'no-store',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  } catch {
    throw new ApiError(
      0,
      'تعذّر الاتصال بالخادم. تحقق من اتصالك بالشبكة ثم حاول مرة أخرى.',
    );
  }
  if (!response.ok) {
    throw new ApiError(response.status, 'تعذّر تصدير الملف. حاول مرة أخرى.');
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export const api = {
  login(username: string, password: string, role: Role): Promise<LoginResponse> {
    return request<LoginResponse>('/auth/login', {
      method: 'POST',
      body: { username, password, role },
      skipAuthRedirect: true,
      skipAuthHeader: true,
    });
  },
  me(): Promise<User> {
    return request<User>('/auth/me');
  },
  updateProfile(input: {
    full_name?: string;
    phone?: string | null;
  }): Promise<User> {
    return request<User>('/auth/me/profile', { method: 'PATCH', body: input });
  },
  changePassword(
    currentPassword: string,
    newPassword: string,
  ): Promise<{ message: string }> {
    return request<{ message: string }>('/auth/me/password', {
      method: 'POST',
      body: { current_password: currentPassword, new_password: newPassword },
    });
  },
  updateNotificationPreferences(input: {
    notify_ticket_updates?: boolean;
    notify_comments?: boolean;
    notify_preventive?: boolean;
  }): Promise<User> {
    return request<User>('/auth/me/notification-preferences', {
      method: 'PATCH',
      body: input,
    });
  },
  demoAccounts(): Promise<{
    enabled: boolean;
    accounts: {
      username: string;
      full_name: string;
      role: Role;
      password: string;
    }[];
  }> {
    return request('/auth/demo-accounts', { skipAuthHeader: true });
  },
  systemStatus(): Promise<SystemStatus> {
    return request<SystemStatus>('/system/status');
  },

  listTickets(status?: TicketStatus, limit = 200): Promise<Ticket[]> {
    return request<Ticket[]>(`/tickets${query({ status, limit })}`);
  },
  listTicketsFiltered(filters: TicketFilters): Promise<Ticket[]> {
    return request<Ticket[]>(
      `/tickets${query({
        ...filters,
        critical_only: filters.critical_only || undefined,
        overdue_only: filters.overdue_only || undefined,
        limit: filters.limit ?? 200,
      })}`,
    );
  },
  getTicket(id: number): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}`);
  },
  analyzeTicket(description: string): Promise<TicketAnalysis> {
    return request<TicketAnalysis>('/tickets/analyze', {
      method: 'POST',
      body: { description },
    });
  },
  converseTicket(messages: string[]): Promise<ConversationResponse> {
    return request<ConversationResponse>('/tickets/conversation', {
      method: 'POST',
      body: { messages },
    });
  },
  createTicket(input: TicketCreateInput): Promise<Ticket> {
    return request<Ticket>('/tickets', { method: 'POST', body: input });
  },
  duplicateCheck(
    description: string,
    maintenanceType?: string,
  ): Promise<{ duplicates: DuplicateTicket[] }> {
    return request<{ duplicates: DuplicateTicket[] }>(
      '/tickets/duplicate-check',
      {
        method: 'POST',
        body: {
          description,
          ...(maintenanceType ? { maintenance_type: maintenanceType } : {}),
        },
      },
    );
  },
  rescheduleTicket(
    id: number,
    preferredVisitAtIso: string,
    note: string,
  ): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/reschedule-request`, {
      method: 'POST',
      body: {
        preferred_visit_at: preferredVisitAtIso,
        note: note.trim() || null,
      },
    });
  },
  ticketHistory(id: number): Promise<TicketHistoryEntry[]> {
    return request<TicketHistoryEntry[]>(`/tickets/${id}/history`);
  },
  ticketAssignments(id: number): Promise<Assignment[]> {
    return request<Assignment[]>(`/tickets/${id}/assignments`);
  },
  acceptTicket(id: number): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/accept`, { method: 'POST' });
  },
  rejectTicket(id: number, reason: string): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/reject`, {
      method: 'POST',
      body: { reason },
    });
  },
  withdrawTicket(id: number, reason: string): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/withdraw`, {
      method: 'POST',
      body: { reason },
    });
  },
  setArrival(id: number, arrivalAtIso: string): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/arrival`, {
      method: 'POST',
      body: { arrival_at: arrivalAtIso },
    });
  },
  startTicket(id: number): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/start`, { method: 'POST' });
  },
  completeTicket(id: number): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/complete`, { method: 'POST' });
  },
  cancelTicket(id: number, reason: string): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/cancel`, {
      method: 'POST',
      body: { reason },
    });
  },
  assignTicket(id: number): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/assign`, { method: 'POST' });
  },
  reassignTicket(id: number, reason: string): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/reassign`, {
      method: 'POST',
      body: { reason },
    });
  },

  listComments(id: number): Promise<TicketComment[]> {
    return request<TicketComment[]>(`/tickets/${id}/comments`);
  },
  addComment(
    id: number,
    body: string,
    visibility: CommentVisibility,
  ): Promise<TicketComment> {
    return request<TicketComment>(`/tickets/${id}/comments`, {
      method: 'POST',
      body: { body, visibility },
    });
  },
  listAttachments(id: number): Promise<AttachmentList> {
    return request<AttachmentList>(`/tickets/${id}/attachments`);
  },
  uploadAttachment(
    id: number,
    file: File,
    category: AttachmentCategory,
  ): Promise<TicketAttachment> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', category);
    return request<TicketAttachment>(`/tickets/${id}/attachments`, {
      method: 'POST',
      formData,
    });
  },
  attachmentBlob(
    ticketId: number,
    attachmentId: number,
    inline = false,
  ): Promise<Blob> {
    return fetchBlob(
      `/tickets/${ticketId}/attachments/${attachmentId}/download${
        inline ? '?inline=true' : ''
      }`,
    );
  },
  deleteAttachment(ticketId: number, attachmentId: number): Promise<unknown> {
    return request<unknown>(
      `/tickets/${ticketId}/attachments/${attachmentId}`,
      { method: 'DELETE' },
    );
  },
  listRatings(id: number): Promise<TicketRating[]> {
    return request<TicketRating[]>(`/tickets/${id}/ratings`);
  },
  rateTicket(
    id: number,
    stars: number,
    comment: string,
  ): Promise<TicketRating> {
    return request<TicketRating>(`/tickets/${id}/rating`, {
      method: 'POST',
      body: { stars, comment: comment.trim() || null },
    });
  },
  reopenTicket(id: number, reason: string): Promise<Ticket> {
    return request<Ticket>(`/tickets/${id}/reopen`, {
      method: 'POST',
      body: { reason },
    });
  },

  listNotifications(unreadOnly = false, limit = 100): Promise<AppNotification[]> {
    return request<AppNotification[]>(
      `/notifications${query({ unread_only: unreadOnly || undefined, limit })}`,
    );
  },
  unreadCount(): Promise<{ unread_count: number }> {
    return request<{ unread_count: number }>('/notifications/unread-count');
  },
  markNotificationRead(id: number): Promise<AppNotification> {
    return request<AppNotification>(`/notifications/${id}/read`, {
      method: 'PATCH',
    });
  },
  markAllNotificationsRead(): Promise<{ marked_read: number }> {
    return request<{ marked_read: number }>('/notifications/read-all', {
      method: 'POST',
    });
  },

  adminStats(): Promise<AdminStats> {
    return request<AdminStats>('/admin/stats');
  },
  adminListUsers(role?: Role): Promise<User[]> {
    return request<User[]>(`/admin/users${query({ role })}`);
  },
  adminCreateUser(
    role: Role,
    input: {
      username: string;
      full_name: string;
      password: string;
      building_number?: string;
      apartment_number?: string;
      profile?: TechnicianProfileInput;
    },
  ): Promise<User> {
    const segment =
      role === 'customer'
        ? 'customers'
        : role === 'technician'
          ? 'technicians'
          : 'admins';
    return request<User>(`/admin/users/${segment}`, {
      method: 'POST',
      body: input,
    });
  },
  adminSetUserStatus(id: number, isActive: boolean): Promise<User> {
    return request<User>(`/admin/users/${id}/status`, {
      method: 'PATCH',
      body: { is_active: isActive },
    });
  },
  adminResetPassword(id: number, newPassword: string): Promise<User> {
    return request<User>(`/admin/users/${id}/password`, {
      method: 'PATCH',
      body: { new_password: newPassword },
    });
  },
  adminAssignments(status?: AssignmentStatus, limit = 200): Promise<Assignment[]> {
    return request<Assignment[]>(`/admin/assignments${query({ status, limit })}`);
  },
  adminAlerts(limit = 20): Promise<AdminAlerts> {
    return request<AdminAlerts>(`/admin/alerts${query({ limit })}`);
  },
  adminUpdateClassification(
    id: number,
    input: {
      maintenance_type?: string;
      severity?: Severity;
      priority?: Priority;
      reason: string;
    },
  ): Promise<Ticket> {
    return request<Ticket>(`/admin/tickets/${id}/classification`, {
      method: 'PATCH',
      body: input,
    });
  },
  adminBulkAssign(ticketIds: number[]): Promise<BulkResult> {
    return request<BulkResult>('/admin/tickets/bulk-assign', {
      method: 'POST',
      body: { ticket_ids: ticketIds },
    });
  },
  adminBulkPriority(
    ticketIds: number[],
    priority: Priority,
    reason: string,
  ): Promise<BulkResult> {
    return request<BulkResult>('/admin/tickets/bulk-priority', {
      method: 'POST',
      body: { ticket_ids: ticketIds, priority, reason },
    });
  },
  adminAuditLog(params: {
    actor_id?: number;
    action?: string;
    entity_type?: string;
    entity_id?: number;
    date_from?: string;
    date_to?: string;
    limit?: number;
  }): Promise<AuditLogEntry[]> {
    return request<AuditLogEntry[]>(
      `/admin/audit-log${query({ ...params, limit: params.limit ?? 100 })}`,
    );
  },
  async adminExportTicketsCsv(filters: TicketFilters): Promise<void> {
    const token = getToken();
    const response = await fetch(
      `${apiBase()}/admin/tickets/export.csv${query({
        ...filters,
        critical_only: filters.critical_only || undefined,
        overdue_only: filters.overdue_only || undefined,
        limit: undefined,
      })}`,
      { cache: 'no-store', headers: token ? { Authorization: `Bearer ${token}` } : {} },
    );
    if (!response.ok) {
      throw new ApiError(response.status, 'تعذّر تصدير البلاغات.');
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'tickets-export.csv';
    link.click();
    URL.revokeObjectURL(url);
  },

  adminUpdateTechnicianProfile(
    id: number,
    profile: TechnicianProfileInput,
  ): Promise<User> {
    return request<User>(`/admin/users/${id}/technician-profile`, {
      method: 'PATCH',
      body: profile,
    });
  },
  adminSetAvailability(id: number, availability: Availability): Promise<User> {
    return request<User>(`/admin/users/${id}/availability`, {
      method: 'PATCH',
      body: { availability },
    });
  },
  adminAssignTechnician(
    ticketId: number,
    input: {
      technician_id: number;
      reason: string;
      confirm_mismatch: boolean;
    },
  ): Promise<Ticket> {
    return request<Ticket>(`/admin/tickets/${ticketId}/assign-technician`, {
      method: 'POST',
      body: input,
    });
  },
  adminBuildings(search?: string): Promise<BuildingBoardEntry[]> {
    return request<BuildingBoardEntry[]>(
      `/admin/buildings${query({ search: search || undefined })}`,
    );
  },
  adminPerformanceReport(params: {
    date_from?: string;
    date_to?: string;
  }): Promise<PerformanceReport> {
    return request<PerformanceReport>(
      `/admin/reports/performance${query({ ...params })}`,
    );
  },
  async adminExportPerformanceCsv(params: {
    date_from?: string;
    date_to?: string;
  }): Promise<void> {
    const token = getToken();
    const response = await fetch(
      `${apiBase()}/admin/reports/performance.csv${query({ ...params })}`,
      { cache: 'no-store', headers: token ? { Authorization: `Bearer ${token}` } : {} },
    );
    if (!response.ok) {
      throw new ApiError(response.status, 'تعذّر تصدير التقرير.');
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'performance-report.csv';
    link.click();
    URL.revokeObjectURL(url);
  },
  technicianProfile(): Promise<User> {
    return request<User>('/technician/profile');
  },
  technicianSetAvailability(availability: Availability): Promise<User> {
    return request<User>('/technician/availability', {
      method: 'PATCH',
      body: { availability },
    });
  },
  technicianSchedule(): Promise<TechnicianSchedule> {
    return request<TechnicianSchedule>('/technician/schedule');
  },

  // ---- Phase 4: preventive maintenance ----
  adminPreventivePlans(): Promise<PreventivePlanList> {
    return request<PreventivePlanList>('/admin/preventive-plans');
  },
  adminCreatePreventivePlan(
    input: PreventivePlanInput,
  ): Promise<PreventivePlan> {
    return request<PreventivePlan>('/admin/preventive-plans', {
      method: 'POST',
      body: input,
    });
  },
  adminUpdatePreventivePlan(
    id: number,
    input: PreventivePlanInput,
  ): Promise<PreventivePlan> {
    return request<PreventivePlan>(`/admin/preventive-plans/${id}`, {
      method: 'PATCH',
      body: input,
    });
  },
  adminGeneratePreventivePlan(id: number): Promise<GenerateResult> {
    return request<GenerateResult>(`/admin/preventive-plans/${id}/generate`, {
      method: 'POST',
    });
  },
  adminSkipPreventivePlan(id: number, reason: string): Promise<PreventivePlan> {
    return request<PreventivePlan>(`/admin/preventive-plans/${id}/skip`, {
      method: 'POST',
      body: { reason },
    });
  },
  adminPostponePreventivePlan(
    id: number,
    nextDueAtIso: string,
    reason: string,
  ): Promise<PreventivePlan> {
    return request<PreventivePlan>(`/admin/preventive-plans/${id}/postpone`, {
      method: 'POST',
      body: { next_due_at: nextDueAtIso, reason },
    });
  },
  adminPausePreventivePlan(id: number): Promise<PreventivePlan> {
    return request<PreventivePlan>(`/admin/preventive-plans/${id}/pause`, {
      method: 'POST',
    });
  },
  adminResumePreventivePlan(id: number): Promise<PreventivePlan> {
    return request<PreventivePlan>(`/admin/preventive-plans/${id}/resume`, {
      method: 'POST',
    });
  },
  adminDeletePreventivePlan(id: number): Promise<unknown> {
    return request<unknown>(`/admin/preventive-plans/${id}`, {
      method: 'DELETE',
    });
  },
  adminPreventiveOccurrences(
    id: number,
  ): Promise<PreventiveOccurrence[]> {
    return request<PreventiveOccurrence[]>(
      `/admin/preventive-plans/${id}/occurrences`,
    );
  },
  adminPreventiveCheck(): Promise<{ generated: number }> {
    return request<{ generated: number }>('/admin/preventive/check', {
      method: 'POST',
    });
  },
  preventiveUpcoming(): Promise<{ plans: PreventivePlan[] }> {
    return request<{ plans: PreventivePlan[] }>('/preventive/upcoming');
  },
  customerPreventiveVisits(): Promise<{ visits: CustomerPreventiveVisit[] }> {
    return request<{ visits: CustomerPreventiveVisit[] }>(
      '/customer/preventive-visits',
    );
  },
  confirmPreventiveVisit(
    planId: number,
  ): Promise<CustomerPreventiveVisit> {
    return request<CustomerPreventiveVisit>(
      `/customer/preventive-visits/${planId}/confirm`,
      { method: 'POST' },
    );
  },
  reschedulePreventiveVisit(
    planId: number,
    preferredAtIso: string,
    note: string,
  ): Promise<CustomerPreventiveVisit> {
    return request<CustomerPreventiveVisit>(
      `/customer/preventive-visits/${planId}/reschedule-request`,
      {
        method: 'POST',
        body: { preferred_at: preferredAtIso, note: note.trim() || null },
      },
    );
  },
  downloadPreventiveVisitIcs(planId: number): Promise<void> {
    return downloadFile(
      `/customer/preventive-visits/${planId}/calendar.ics`,
      `preventive-visit-${planId}.ics`,
    );
  },

  // ---- Phase 4: ticket costs & parts ----
  ticketCosts(ticketId: number): Promise<TicketCosts> {
    return request<TicketCosts>(`/tickets/${ticketId}/costs`);
  },
  addTicketCost(
    ticketId: number,
    input: CostEntryInput,
  ): Promise<CostEntry> {
    return request<CostEntry>(`/tickets/${ticketId}/costs`, {
      method: 'POST',
      body: input,
    });
  },
  updateTicketCost(
    ticketId: number,
    entryId: number,
    input: Partial<CostEntryInput>,
  ): Promise<CostEntry> {
    return request<CostEntry>(`/tickets/${ticketId}/costs/${entryId}`, {
      method: 'PATCH',
      body: input,
    });
  },
  deleteTicketCost(ticketId: number, entryId: number): Promise<unknown> {
    return request<unknown>(`/tickets/${ticketId}/costs/${entryId}`, {
      method: 'DELETE',
    });
  },
  approveTicketCost(
    ticketId: number,
    entryId: number,
  ): Promise<CostEntry> {
    return request<CostEntry>(
      `/tickets/${ticketId}/costs/${entryId}/approve`,
      { method: 'POST' },
    );
  },
  adminSetCostVisibility(
    ticketId: number,
    visible: boolean,
  ): Promise<Ticket> {
    return request<Ticket>(`/admin/tickets/${ticketId}/cost-visibility`, {
      method: 'PATCH',
      body: { visible },
    });
  },
  listParts(): Promise<Part[]> {
    return request<Part[]>('/parts');
  },
  adminCreatePart(input: PartInput): Promise<Part> {
    return request<Part>('/admin/parts', { method: 'POST', body: input });
  },
  adminUpdatePart(id: number, input: PartInput): Promise<Part> {
    return request<Part>(`/admin/parts/${id}`, {
      method: 'PATCH',
      body: input,
    });
  },
  adminDeletePart(id: number): Promise<unknown> {
    return request<unknown>(`/admin/parts/${id}`, { method: 'DELETE' });
  },
  adminCostReport(params: {
    date_from?: string;
    date_to?: string;
  }): Promise<CostReport> {
    return request<CostReport>(`/admin/reports/costs${query({ ...params })}`);
  },
  adminExportCostsCsv(params: {
    date_from?: string;
    date_to?: string;
  }): Promise<void> {
    return downloadFile(
      `/admin/reports/costs.csv${query({ ...params })}`,
      'costs-report.csv',
    );
  },

  // ---- Phase 4: ML review (admin) ----
  adminMlReviewQueue(
    limit = 20,
    offset = 0,
  ): Promise<{ items: MlReviewItem[]; total: number }> {
    return request<{ items: MlReviewItem[]; total: number }>(
      `/admin/ml-review/queue${query({ limit, offset })}`,
    );
  },
  adminMlReviewSubmit(
    ticketId: number,
    input: { choice: MlReviewChoice; category?: string; note?: string },
  ): Promise<MlReviewItem> {
    return request<MlReviewItem>(`/admin/ml-review/${ticketId}`, {
      method: 'POST',
      body: input,
    });
  },
  adminMlReviewMetrics(): Promise<MlReviewMetrics> {
    return request<MlReviewMetrics>('/admin/ml-review/metrics');
  },
  adminExportMlReview(format: 'jsonl' | 'csv'): Promise<void> {
    return downloadFile(
      `/admin/ml-review/export${query({ format })}`,
      `ml-review-export.${format}`,
    );
  },

  // AI assistant integration point. The backend reports enabled=true
  // from /ai/status only when the optional LLM provider is fully
  // configured; the UI must not call aiChat while disabled.
  aiStatus(): Promise<AiStatus> {
    return request<AiStatus>('/ai/status');
  },
  aiHandoff(message?: string, ticketId?: number): Promise<HumanHandoff> {
    return request<HumanHandoff>('/ai/handoff', {
      method: 'POST',
      body: {
        ...(message?.trim() ? { message: message.trim() } : {}),
        ...(ticketId !== undefined ? { ticket_id: ticketId } : {}),
      },
    });
  },
  aiChat(
    message: string,
    conversationId?: number,
    ticketId?: number,
  ): Promise<AiChatResponse> {
    return request<AiChatResponse>('/ai/chat', {
      method: 'POST',
      body: {
        message,
        ...(conversationId !== undefined
          ? { conversation_id: conversationId }
          : {}),
        ...(ticketId !== undefined ? { ticket_id: ticketId } : {}),
      },
    });
  },
};

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return 'حدث خطأ غير متوقع. حاول مرة أخرى بعد قليل.';
}
