import type { ReactNode } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { Spinner } from './components/ui';
import { homePathForRole, useAuth } from './lib/auth';
import type { Role } from './lib/types';
import { AdminAssignmentsPage } from './pages/AdminAssignments';
import { AdminBuildingsPage } from './pages/AdminBuildings';
import { AdminMlReviewPage } from './pages/AdminMlReview';
import { AdminPreventivePage } from './pages/AdminPreventive';
import { AdminReportsPage } from './pages/AdminReports';
import { TechnicianSchedulePage } from './pages/TechnicianSchedule';
import { AdminAuditLogPage } from './pages/AdminAuditLog';
import { AiAssistantPage } from './pages/AiAssistant';
import { AdminUsersPage } from './pages/AdminUsers';
import { DashboardPage } from './pages/Dashboard';
import { LoginPage } from './pages/Login';
import { NewTicketPage } from './pages/NewTicket';
import { NotificationsPage } from './pages/Notifications';
import { TicketDetailPage } from './pages/TicketDetail';
import { TicketsPage } from './pages/Tickets';

function RequireRole({ role, children }: { role: Role; children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <Spinner label="جارٍ التحقق من جلسة الدخول…" />;
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== role) {
    return <Navigate to={homePathForRole(user.role)} replace />;
  }
  return <>{children}</>;
}

function RootRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <Spinner label="جارٍ التحقق من جلسة الدخول…" />;
  return (
    <Navigate to={user ? homePathForRole(user.role) : '/login'} replace />
  );
}

function roleRoutes(role: Role, path: string) {
  return (
    <Route
      path={path}
      element={
        <RequireRole role={role}>
          <Layout />
        </RequireRole>
      }
    >
      <Route index element={<DashboardPage />} />
      <Route path="tickets" element={<TicketsPage />} />
      {role === 'customer' ? (
        <>
          <Route path="tickets/new" element={<NewTicketPage />} />
          <Route path="assistant" element={<AiAssistantPage />} />
        </>
      ) : null}
      <Route path="tickets/:id" element={<TicketDetailPage />} />
      <Route path="notifications" element={<NotificationsPage />} />
      {role === 'admin' ? (
        <>
          <Route path="users" element={<AdminUsersPage />} />
          <Route path="buildings" element={<AdminBuildingsPage />} />
          <Route path="reports" element={<AdminReportsPage />} />
          <Route path="preventive" element={<AdminPreventivePage />} />
          <Route path="ml-review" element={<AdminMlReviewPage />} />
          <Route path="assignments" element={<AdminAssignmentsPage />} />
          <Route path="audit" element={<AdminAuditLogPage />} />
        </>
      ) : null}
      {role === 'technician' ? (
        <Route path="schedule" element={<TechnicianSchedulePage />} />
      ) : null}
      <Route path="*" element={<Navigate to={path} replace />} />
    </Route>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      {roleRoutes('customer', '/customer')}
      {roleRoutes('technician', '/technician')}
      {roleRoutes('admin', '/admin')}
      <Route path="*" element={<RootRedirect />} />
    </Routes>
  );
}
