import { Link } from 'react-router-dom';
import { Building2, CalendarClock, UserRound, Wrench } from 'lucide-react';
import { formatDateTime } from '../lib/labels';
import type { Ticket } from '../lib/types';
import { PriorityBadge, SeverityBadge, TicketStatusBadge } from './ui';

export function TicketCard({
  ticket,
  basePath,
  showCustomer = false,
  plain = false,
}: {
  ticket: Ticket;
  basePath: string;
  showCustomer?: boolean;
  /** Customer wording: no SLA jargon. */
  plain?: boolean;
}) {
  return (
    <Link to={`${basePath}/tickets/${ticket.id}`} className="ticket-card">
      <div className="ticket-card-head">
        <span className="ticket-id">بلاغ #{ticket.id}</span>
        <TicketStatusBadge status={ticket.status} />
      </div>
      <h3>{ticket.title}</h3>
      <p className="ticket-desc">{ticket.description}</p>
      <div className="ticket-meta">
        <span>
          <Wrench size={15} /> {ticket.maintenance_type}
        </span>
        <span>
          <Building2 size={15} /> مبنى {ticket.building_number} · شقة{' '}
          {ticket.apartment_number}
        </span>
        {showCustomer && ticket.customer_name ? (
          <span>
            <UserRound size={15} /> العميل: {ticket.customer_name}
          </span>
        ) : null}
        <span>
          <UserRound size={15} /> الفني:{' '}
          {ticket.technician_name ?? 'لم يُسند بعد'}
        </span>
        <span>
          <CalendarClock size={15} /> {formatDateTime(ticket.created_at)}
        </span>
      </div>
      <div className="ticket-badges">
        <SeverityBadge severity={ticket.severity} />
        <PriorityBadge priority={ticket.priority} />
        {ticket.is_overdue ? (
          <span className="badge badge-alert">
            {plain
              ? 'تأخر عن الموعد المتوقع'
              : `متأخر SLA (مستوى ${ticket.escalation_level})`}
          </span>
        ) : null}
        {ticket.arrival_at ? (
          <span className="badge badge-plain">
            الوصول: {formatDateTime(ticket.arrival_at)}
          </span>
        ) : null}
      </div>
    </Link>
  );
}
