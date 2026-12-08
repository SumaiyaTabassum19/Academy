import { createFileRoute, Outlet, redirect } from '@tanstack/react-router';
import { Sidebar } from '@/components/sidebar';
import {
  currentUserPermissionsQueryOptions,
  currentUserRolesQueryOptions,
} from '@/lib/queries';

const STAFF_ROLES = [
  'admin',
  'superadmin',
  'instructor',
  'moderator',
  'teaching_assistant',
];

const ADMIN_ROLES = ['admin', 'superadmin'];

const ROUTE_PERMISSIONS: Array<[string, string[]]> = [
  ['/email', ['email:manage']],
  ['/it-service-catalog', ['it_service_catalog:list']],
  ['/rd-service-catalog', ['rd_service_catalog:list']],
  ['/it-service-requests', ['it_service_request:list']],
  ['/rd-service-requests', ['rd_service_request:list']],
  ['/counseling/packages', ['counseling_package:list', 'counseling_package:manage']],
  ['/consultancy', [
    'consultancy_profile:manage',
    'consultancy_profile:manage_own',
    'consultancy_service:manage',
    'consultancy_service:manage_own',
    'consultancy_request:list',
    'consultancy_request:list_assigned',
  ]],
  ['/counseling/new', ['counseling:slot:create']],
  ['/counseling', [
    'counseling:slot:list',
    'counseling:booking:list',
  ]],
  ['/courses/new', ['course:create']],
  ['/courses', ['course:list']],
  ['/course-categories', ['course_category:list']],
  ['/course-enrolment', ['course_enrollment:list']],
  ['/enrollments', ['course_enrollment:list']],
  ['/payments', ['payment:list', 'payment:read', 'payment:create']],
  ['/announcements/new', ['announcement:create']],
  ['/announcements', ['announcement:list']],
  ['/users', ['user:list']],
  ['/roles', ['rbac:role:list']],
  ['/permissions', ['rbac:permission:list']],
  ['/sessions', ['session:list']],
];

function getRequiredPermissions(pathname: string): string[] | null {
  if (pathname === '/profile') return [];

  // Student-only pages must never open inside the staff dashboard.
  if (pathname === '/my-enrollments' || pathname.startsWith('/my-enrollments/')) {
    return null;
  }

  // More specific course actions take precedence over the course list.
  if (pathname === '/courses/new') return ['course:create'];
  if (/^\/courses\/[^/]+\/edit$/.test(pathname)) return ['course:update'];
  if (/^\/courses\/[^/]+$/.test(pathname)) return ['course:read'];

  // More specific announcement actions take precedence over the list.
  if (pathname === '/announcements/new') return ['announcement:create'];
  if (/^\/announcements\/[^/]+\/edit$/.test(pathname)) return ['announcement:update'];

  const matched = ROUTE_PERMISSIONS
    .filter(([prefix]) => pathname === prefix || pathname.startsWith(`${prefix}/`))
    .sort((a, b) => b[0].length - a[0].length)[0];

  // null means this route has no staff permission mapping: Admin only.
  return matched ? matched[1] : null;
}

export const Route = createFileRoute('/_authenticated')({
  beforeLoad: async ({ context, location }) => {
    if (!context.auth.isAuthenticated) {
      throw redirect({
        to: '/login',
        search: {
          redirect: location.href,
          verify: undefined,
          email: undefined,
          access: undefined,
        },
      });
    }

    const [roleData, access] = await Promise.all([
      context.queryClient.ensureQueryData(currentUserRolesQueryOptions),
      context.queryClient.ensureQueryData(currentUserPermissionsQueryOptions),
    ]);

    const roles = roleData.roles ?? [];
    const isAdmin =
      access.is_superuser || roles.some(role => ADMIN_ROLES.includes(role));
    const isStaff = roles.some(role => STAFF_ROLES.includes(role));

    if (!isStaff) {
      throw redirect({
        to: '/login',
        search: {
          redirect: undefined,
          verify: undefined,
          email: undefined,
          access: 'staff-only',
        },
      });
    }

    if (isAdmin) return;

    const pathname = location.pathname.replace(/\/+$/, '') || '/';
    const requiredPermissions = getRequiredPermissions(pathname);

    if (
      requiredPermissions === null ||
      (requiredPermissions.length > 0 &&
        !requiredPermissions.some(permission =>
          access.permissions.includes(permission),
        ))
    ) {
      throw redirect({
        to: '/login',
        search: {
          redirect: undefined,
          verify: undefined,
          email: undefined,
          access: 'staff-only',
        },
      });
    }
  },
  component: AuthenticatedLayout,
});

function AuthenticatedLayout() {
  const { auth } = Route.useRouteContext();

  return (
    <div className="admin-shell flex min-h-dvh flex-col overflow-hidden bg-background md:h-screen md:flex-row">
      <Sidebar auth={auth} />
      <main className="admin-main min-w-0 flex-1 overflow-x-hidden overflow-y-auto">
        <Outlet />
      </main>
    </div>
  );
}