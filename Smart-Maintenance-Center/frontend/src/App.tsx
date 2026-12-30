import { lazy, Suspense, type ComponentType, type ReactNode } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { SkeletonDetail, Spinner } from './components/ui';
import { homePathForRole, useAuth } from './lib/auth';
import type { Role } from './lib/types';
import { LoginPage } from './pages/Login';

// Route-level code splitting: each page loads on demand, so customers
// never download the admin screens (and vice versa).
function lazyPage(
  load: () => Promise<Record<string, ComponentType>>,
  name: string,
) {
  return lazy(async () => ({ default: (await load())[name] }));
}

const DashboardPage = lazyPage(() => import('./pages/Dashboard'), 'DashboardPage');
const TicketsPage = lazyPage(() => import('./pages/Tickets'), 'TicketsPage');
const TicketDetailPage = lazyPage(
  () => import('./pages/TicketDetail'),
  'TicketDetailPage',
);
const NewTicketPage = lazyPage(() => import('./pages/NewTicket'), 'NewTicketPage');
const AiAssistantPage = lazyPage(
  () => import('./pages/AiAssistant'),
  'AiAssistantPage',
);
const NotificationsPage = lazyPage(
  () => import('./pages/Notifications'),
  'NotificationsPage',
);
const AccountPage = lazyPage(() => import('./pages/Account'), 'AccountPage');
const CustomerPreventivePage = lazyPage(
  () => import('./pages/CustomerPreventive'),
  'CustomerPreventivePage',
);
const AdminUsersPage = lazyPage(
  () => import('./pages/AdminUsers'),
  'AdminUsersPage',
);
const AdminBuildingsPage = lazyPage(
  () => import('./pages/AdminBuildings'),
  'AdminBuildingsPage',
);
const AdminReportsPage = lazyPage(
  () => import('./pages/AdminReports'),
  'AdminReportsPage',
);
const AdminPreventivePage = lazyPage(
  () => import('./pages/AdminPreventive'),
  'AdminPreventivePage',
);
const AdminMlReviewPage = lazyPage(
  () => import('./pages/AdminMlReview'),
  'AdminMlReviewPage',
);
const AdminAssignmentsPage = lazyPage(
  () => import('./pages/AdminAssignments'),
  'AdminAssignmentsPage',
);
const AdminAuditLogPage = lazyPage(
  () => import('./pages/AdminAuditLog'),
  'AdminAuditLogPage',
);
const TechnicianSchedulePage = lazyPage(
  () => import('./pages/TechnicianSchedule'),
  'TechnicianSchedulePage',
);

function Page({ children }: { children: ReactNode }) {
  return <Suspense fallback={<SkeletonDetail />}>{children}</Suspense>;
}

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
      <Route
        index
        element={
          <Page>
            <DashboardPage />
          </Page>
        }
      />
      <Route
        path="tickets"
        element={
          <Page>
            <TicketsPage />
          </Page>
        }
      />
      {role === 'customer' ? (
        <>
          <Route
            path="tickets/new"
            element={
              <Page>
                <NewTicketPage />
              </Page>
            }
          />
          <Route
            path="assistant"
            element={
              <Page>
                <AiAssistantPage />
              </Page>
            }
          />
          <Route
            path="preventive"
            element={
              <Page>
                <CustomerPreventivePage />
              </Page>
            }
          />
        </>
      ) : null}
      <Route
        path="tickets/:id"
        element={
          <Page>
            <TicketDetailPage />
          </Page>
        }
      />
      <Route
        path="notifications"
        element={
          <Page>
            <NotificationsPage />
          </Page>
        }
      />
      <Route
        path="account"
        element={
          <Page>
            <AccountPage />
          </Page>
        }
      />
      {role === 'admin' ? (
        <>
          <Route
            path="users"
            element={
              <Page>
                <AdminUsersPage />
              </Page>
            }
          />
          <Route
            path="buildings"
            element={
              <Page>
                <AdminBuildingsPage />
              </Page>
            }
          />
          <Route
            path="reports"
            element={
              <Page>
                <AdminReportsPage />
              </Page>
            }
          />
          <Route
            path="preventive"
            element={
              <Page>
                <AdminPreventivePage />
              </Page>
            }
          />
          <Route
            path="ml-review"
            element={
              <Page>
                <AdminMlReviewPage />
              </Page>
            }
          />
          <Route
            path="assignments"
            element={
              <Page>
                <AdminAssignmentsPage />
              </Page>
            }
          />
          <Route
            path="completed"
            element={
              <Page>
                <TicketsPage />
              </Page>
            }
          />
          <Route
            path="audit"
            element={
              <Page>
                <AdminAuditLogPage />
              </Page>
            }
          />
        </>
      ) : null}
      {role === 'technician' ? (
        <Route
          path="schedule"
          element={
            <Page>
              <TechnicianSchedulePage />
            </Page>
          }
        />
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
