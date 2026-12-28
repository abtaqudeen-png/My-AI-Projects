// Types mirror the FastAPI schemas in backend/app/schemas exactly.
export type Role = 'admin' | 'technician' | 'customer';

export type Availability = 'available' | 'busy' | 'on_leave';

export interface TechnicianProfileInput {
  specialties: string[];
  zones: string[];
  work_days: number[];
  work_start: string | null;
  work_end: string | null;
  availability: Availability;
  max_open_tickets: number | null;
}

export interface User {
  id: number;
  username: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  building_number: string | null;
  apartment_number: string | null;
  specialties: string[];
  zones: string[];
  work_days: number[];
  work_start: string | null;
  work_end: string | null;
  availability: Availability;
  max_open_tickets: number | null;
  created_at: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export type TicketStatus =
  | 'new'
  | 'assigned'
  | 'accepted'
  | 'in_progress'
  | 'completed'
  | 'cancelled';

export type Severity = 'low' | 'medium' | 'high' | 'critical';
export type Priority = 'low' | 'normal' | 'high' | 'urgent';

export interface Ticket {
  id: number;
  title: string;
  description: string;
  maintenance_type: string;
  building_number: string;
  apartment_number: string;
  severity: Severity;
  priority: Priority;
  fault_location: string | null;
  started_since: string | null;
  status: TicketStatus;
  customer_id: number;
  customer_name: string | null;
  technician_id: number | null;
  technician_name: string | null;
  arrival_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  cancellation_reason: string | null;
  waiting_reason: string | null;
  cancelled_at: string | null;
  reopen_count: number;
  reopened_at: string | null;
  last_reopen_reason: string | null;
  completion_count: number;
  severity_floor: Severity;
  classification_source: string;
  response_due_at: string | null;
  resolution_due_at: string | null;
  responded_at: string | null;
  sla_escalation_level: number;
  sla_state: string;
  is_overdue: boolean;
  escalation_level: number;
  created_at: string;
  updated_at: string;
}

export interface TicketCreateInput {
  description: string;
  confirmed: boolean;
}

export interface TicketAnalysis {
  description: string;
  maintenance_type: string;
  severity: Severity;
  priority: Priority;
  fault_location: string | null;
  started_since: string | null;
  building_number: string | null;
  apartment_number: string | null;
  is_emergency: boolean;
  safety_instructions: string[];
  emergency_id: number | null;
  clarifying_question: string | null;
  engine: string;
  ml_category: string | null;
  ml_category_ar: string | null;
  ml_confidence: number | null;
  ml_low_confidence: boolean | null;
  ml_model_version: string | null;
}

export interface ConversationResponse {
  reply: string;
  ready_to_confirm: boolean;
  summary: TicketAnalysis;
}

export type AssignmentStatus =
  | 'pending'
  | 'accepted'
  | 'rejected'
  | 'withdrawn'
  | 'completed'
  | 'cancelled';

export interface Assignment {
  id: number;
  ticket_id: number;
  ticket_title: string | null;
  technician_id: number;
  technician_name: string | null;
  status: AssignmentStatus;
  response_reason: string | null;
  assigned_at: string;
  responded_at: string | null;
  closed_at: string | null;
}

export type TicketEventType =
  | 'created'
  | 'assigned'
  | 'waiting_assignment'
  | 'accepted'
  | 'rejected'
  | 'withdrawn'
  | 'arrival_scheduled'
  | 'started'
  | 'completed'
  | 'cancelled'
  | 'reassigned'
  | 'classification_updated'
  | 'sla_escalated'
  | 'comment_added'
  | 'attachment_added'
  | 'attachment_deleted'
  | 'rated'
  | 'reopened';

export interface TicketHistoryEntry {
  id: number;
  ticket_id: number;
  actor_id: number | null;
  actor_name: string | null;
  event_type: TicketEventType;
  from_status: TicketStatus | null;
  to_status: TicketStatus | null;
  details: string | null;
  created_at: string;
}

export interface AppNotification {
  id: number;
  user_id: number;
  ticket_id: number | null;
  type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
  read_at: string | null;
}

export interface TechnicianWorkload {
  technician_id: number;
  username: string;
  full_name: string;
  is_active: boolean;
  open_tickets: number;
  completed_tickets: number;
  rejected_assignments: number;
  withdrawn_assignments: number;
  rating_count: number;
  rating_average: number | null;
}

export interface AiStatus {
  enabled: boolean;
  feature: string;
  message: string;
}

export interface AiChatResponse {
  conversation_id: number;
  reply: string;
}

export interface AdminStats {
  total_users: number;
  active_users: number;
  admins: number;
  technicians: number;
  active_technicians: number;
  customers: number;
  total_tickets: number;
  tickets_by_status: Record<string, number>;
  waiting_assignment: number;
  open_tickets: number;
  completed_tickets: number;
  cancelled_tickets: number;
  ratings_count: number;
  ratings_average: number | null;
  total_assignments: number;
  assignments_by_status: Record<string, number>;
  technician_workloads: TechnicianWorkload[];
}


export interface AdminAlerts {
  critical_open: number;
  overdue: number;
  response_overdue: number;
  resolution_overdue: number;
  waiting_assignment: number;
  escalated_now: number;
  queue: Ticket[];
}

export interface AuditLogEntry {
  id: number;
  actor_id: number | null;
  actor_name: string | null;
  action: string;
  entity_type: string;
  entity_id: number | null;
  before: string | null;
  after: string | null;
  reason: string | null;
  created_at: string;
}

export interface BulkResult {
  results: {
    ticket_id: number;
    ok: boolean;
    technician_id: number | null;
    error: string | null;
  }[];
  succeeded: number;
  failed: number;
}

export interface TicketFilters {
  status?: TicketStatus;
  severity?: Severity;
  priority?: Priority;
  maintenance_type?: string;
  technician_id?: number;
  building_number?: string;
  apartment_number?: string;
  date_from?: string;
  date_to?: string;
  critical_only?: boolean;
  overdue_only?: boolean;
  search?: string;
  sort?: 'newest' | 'urgency';
  limit?: number;
}


// ---- Phase 2: comments, attachments, rating ----

export type CommentVisibility = 'shared' | 'internal';

export interface TicketComment {
  id: number;
  ticket_id: number;
  author_id: number;
  author_name: string | null;
  author_role: Role | null;
  visibility: CommentVisibility;
  body: string;
  created_at: string;
}

export type AttachmentCategory = 'before' | 'after' | 'other';

export interface TicketAttachment {
  id: number;
  ticket_id: number;
  uploader_id: number;
  uploader_name: string | null;
  uploader_role: Role | null;
  category: AttachmentCategory;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  is_image: boolean;
  created_at: string;
}

export interface AttachmentList {
  attachments: TicketAttachment[];
  demo_mode: boolean;
  max_file_bytes: number;
  max_per_ticket: number;
}

export interface TicketRating {
  id: number;
  ticket_id: number;
  customer_id: number;
  technician_id: number | null;
  technician_name: string | null;
  completion_number: number;
  stars: number;
  comment: string | null;
  is_pre_reopen: boolean;
  created_at: string;
  updated_at: string;
}


// ---- Phase 3: buildings board, reports, technician schedule ----

export interface BuildingUnit {
  building_number: string;
  apartment_number: string;
  customers: {
    id: number;
    full_name: string;
    username: string;
    is_active: boolean;
  }[];
  open_tickets: number;
  critical_open: number;
  overdue: number;
  completed_tickets: number;
  total_tickets: number;
  latest_ticket: {
    id: number;
    title: string;
    status: TicketStatus;
    severity: Severity;
    maintenance_type: string;
    created_at: string;
  } | null;
}

export interface BuildingBoardEntry {
  building_number: string;
  units: BuildingUnit[];
  open_tickets: number;
  critical_open: number;
  overdue: number;
  completed_tickets: number;
  total_tickets: number;
}

export interface TechnicianReportRow {
  technician_id: number;
  full_name: string;
  username: string;
  is_active: boolean;
  assigned: number;
  accepted: number;
  rejected: number;
  withdrawn: number;
  completed: number;
  open_now: number;
  acceptance_rate: number | null;
  avg_response_hours: number | null;
  avg_repair_hours: number | null;
  avg_work_hours: number | null;
  sla_breaches: number;
  sla_breach_rate: number | null;
  rating_count: number;
  rating_average: number | null;
}

export interface GroupReportRow {
  name: string;
  total: number;
  open: number;
  completed: number;
  cancelled: number;
  critical: number;
  overdue: number;
  overdue_rate: number | null;
  avg_repair_hours: number | null;
  avg_response_hours: number | null;
}

export interface PerformanceReport {
  date_from: string | null;
  date_to: string | null;
  kpis: {
    total_tickets: number;
    open_tickets: number;
    completed_tickets: number;
    cancelled_tickets: number;
    critical_tickets: number;
    waiting_assignment: number;
    reopened_tickets: number;
    avg_response_hours: number | null;
    avg_repair_hours: number | null;
    sla_breaches: number;
    sla_breach_rate: number | null;
    rating_count: number;
    rating_average: number | null;
  };
  technicians: TechnicianReportRow[];
  by_type: GroupReportRow[];
  by_building: GroupReportRow[];
}

export interface TechnicianSchedule {
  availability: Availability;
  commitments: Ticket[];
}
