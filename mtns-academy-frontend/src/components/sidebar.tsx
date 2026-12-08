
import { useEffect, useState } from 'react';
import { Link, useRouter, useRouterState } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import {
  RiBankCardLine,
  RiBookLine,
  RiCalendarScheduleLine,
  RiComputerLine,
  RiKey2Line,
  RiLogoutBoxLine,
  RiMailLine,
  RiMegaphoneLine,
  RiMenuFoldLine,
  RiMenuUnfoldLine,
  RiPriceTag3Line,
  RiQuestionAnswerLine,
  RiGraduationCapLine,
  RiGroupLine,
  RiShieldCheckLine,
  RiUserLine,
} from '@remixicon/react';
import { toast } from 'sonner';

import type { AuthContext } from '@/lib/auth';
import { api, getApiErrorMessage } from '@/lib/api';
import { queryClient } from '@/lib/query-client';
import { currentUserPermissionsQueryOptions, currentUserRolesQueryOptions } from '@/lib/queries';
import type { ApiResponse } from '@/types/api';
import { cn } from '@/lib/utils';
import { ThemeToggle } from '@/components/theme-toggle';

interface SidebarProps {
  auth: AuthContext;
}

const NAV = [
  { to: '/courses' as const, label: 'Courses', icon: RiBookLine },
  { to: '/course-categories' as const, label: 'Categories', icon: RiPriceTag3Line },
  { to: '/enrollments' as const, label: 'Enrolments', icon: RiGraduationCapLine },
  { to: '/payments' as const, label: 'Payments', icon: RiBankCardLine },
  { to: '/announcements' as const, label: 'Announcements', icon: RiMegaphoneLine },
  { to: '/course-questions' as const, label: 'Course Questions', icon: RiQuestionAnswerLine },
  { to: '/counseling' as const, label: 'Counseling', icon: RiCalendarScheduleLine },
  { to: '/counseling/packages' as const, label: 'Counselling Packages', icon: RiCalendarScheduleLine },
  { to: '/consultancy' as const, label: 'Consultancy', icon: RiGroupLine },
  { to: '/scholarships' as const, label: 'Scholarships', icon: RiGraduationCapLine },
  { to: '/career-jobs' as const, label: 'Career Jobs', icon: RiGroupLine },
  { to: '/career-applications' as const, label: 'Career Applications', icon: RiUserLine },
  { to: '/it-service-catalog' as const, label: 'IT Services Catalog', icon: RiComputerLine },
  { to: '/rd-service-catalog' as const, label: 'R&D Services Catalog', icon: RiComputerLine },
  { to: '/it-service-requests' as const, label: 'IT Service Requests', icon: RiComputerLine },
  { to: '/rd-service-requests' as const, label: 'R&D Service Requests', icon: RiComputerLine },
  { to: '/users' as const, label: 'Users', icon: RiGroupLine },
  { to: '/roles' as const, label: 'Roles', icon: RiShieldCheckLine },
  { to: '/permissions' as const, label: 'Permissions', icon: RiKey2Line },
  { to: '/email' as const, label: 'Email Providers', icon: RiMailLine },
  { to: '/profile' as const, label: 'Profile', icon: RiUserLine },
  { to: '/sessions' as const, label: 'Devices', icon: RiComputerLine },
];

export function Sidebar({ auth }: SidebarProps) {
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  const { data: currentUserRoles } = useQuery(
    currentUserRolesQueryOptions,
  );

  const { data: currentUserPermissions } = useQuery(
    currentUserPermissionsQueryOptions,
  );

  const roles = currentUserRoles?.roles ?? [];
  const isAdmin =
    currentUserPermissions?.is_superuser === true ||
    roles.includes('admin') ||
    roles.includes('superadmin');

  const permissions = currentUserPermissions?.permissions ?? [];

  const NAV_ACCESS: Record<string, string[]> = {
    '/courses': ['course:list'],
    '/course-categories': ['course_category:list'],
    '/enrollments': ['course_enrollment:list'],
    '/payments': ['payment:list', 'payment:read', 'payment:create'],
    '/announcements': ['announcement:list'],
    '/course-questions': [],
    '/counseling': ['counseling:slot:list', 'counseling:booking:list'],
    '/counseling/packages': ['counseling_package:list', 'counseling_package:manage'],
    '/consultancy': [
      'consultancy_profile:manage',
      'consultancy_profile:manage_own',
      'consultancy_service:manage',
      'consultancy_service:manage_own',
      'consultancy_request:list',
      'consultancy_request:list_assigned',
    ],
    '/scholarships': [],
    '/career-jobs': [],
    '/career-applications': [],
    '/it-service-catalog': ['it_service_catalog:list'],
    '/rd-service-catalog': ['rd_service_catalog:list'],
    '/it-service-requests': ['it_service_request:list'],
    '/rd-service-requests': ['rd_service_request:list'],
    '/users': ['user:list'],
    '/roles': ['rbac:role:list'],
    '/permissions': ['rbac:permission:list'],
    '/email': ['email:manage'],
    '/profile': [],
    '/sessions': ['session:list'],
  };

  const visibleNav = isAdmin
    ? NAV
    : NAV.filter(item => {
        if (item.to === '/profile') return true;
        const required = NAV_ACCESS[item.to] ?? [];
        return required.length > 0 &&
          required.some(permission => permissions.includes(permission));
      });

  const [collapsed, setCollapsed] = useState(() => {
    try {
      return localStorage.getItem('sidebar-collapsed') === 'true';
    } catch {
      return false;
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem('sidebar-collapsed', String(collapsed));
    } catch {
      // ignore
    }
  }, [collapsed]);

  const pathname = useRouterState({
    select: s => s.location.pathname,
  });

  
  useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);
function isActive(to: string) {
    return pathname === to || pathname.startsWith(to + '/');
  }

  async function handleLogout() {
    try {
      const { tokens } = await import('@/lib/tokens');
      const refreshToken = tokens.getRefresh();

      if (refreshToken) {
        await api.post<ApiResponse<{ message: string }>>(
          '/auth/logout',
          { refresh_token: refreshToken },
        );
      }
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    } finally {
      queryClient.removeQueries({ queryKey: ['auth'] });
      auth.logout();
      toast.success('Signed out successfully');
      await router.navigate({ to: '/login', search: { redirect: undefined, verify: undefined, email: undefined, access: undefined } });
    }
  }

  return (
    <>
      <div className="sticky top-0 z-40 flex h-14 shrink-0 items-center gap-3 border-b border-sidebar-border bg-sidebar px-4 text-sidebar-foreground md:hidden">
        <button
          type="button"
          onClick={() => setMobileOpen(true)}
          aria-label="Open navigation menu"
          aria-expanded={mobileOpen}
          className="inline-flex h-10 w-10 items-center justify-center rounded-md hover:bg-sidebar-accent"
        >
          <RiMenuUnfoldLine className="h-6 w-6" />
        </button>
        <span className="font-semibold">MTNS Academy</span>
      </div>

      {mobileOpen && (
        <button
          type="button"
          aria-label="Close navigation menu"
          onClick={() => setMobileOpen(false)}
          className="fixed inset-0 z-40 bg-black/50 md:hidden"
        />
      )}

      <aside
        className={cn(
          'admin-sidebar fixed inset-y-0 left-0 z-50 flex h-dvh w-[280px] shrink-0 flex-col overflow-hidden border-r border-sidebar-border bg-sidebar text-sidebar-foreground shadow-xl transition-transform duration-200 ease-in-out md:static md:z-auto md:h-screen md:shadow-none md:transition-[width,transform] md:translate-x-0',
          mobileOpen ? 'translate-x-0' : '-translate-x-full',
          collapsed ? 'md:w-[64px]' : 'md:w-[240px]',
        )}
      >
      {/* Brand */}
      <div
        className={cn(
          'admin-brand flex items-center h-16 border-b border-sidebar-border shrink-0 px-4 gap-3',
          collapsed && 'justify-center px-0',
        )}
      >
        <div className="admin-brand-mark h-9 w-9 rounded-xl bg-primary flex items-center justify-center shrink-0">
          <span className="text-sm font-bold text-primary-foreground select-none">
            M
          </span>
        </div>

        {!collapsed && (
          <span className="font-semibold text-base text-sidebar-foreground truncate">
            Mtns Academy
          </span>
        )}
        <ThemeToggle />
      </div>

      {/* Navigation */}
      <nav className="admin-nav flex-1 py-4 space-y-1 px-3 overflow-y-auto">
        {visibleNav.map(({ to, label, icon: Icon }) => (
          <Link
            key={to}
            to={to}
            title={collapsed ? label : undefined}
            className={cn(
              'admin-nav-link flex items-center gap-3 rounded-xl py-3 text-sm font-medium transition-colors',
              collapsed
                ? 'w-10 mx-auto justify-center px-0'
                : 'px-3',
              isActive(to)
                ? 'bg-primary text-primary-foreground shadow-sm'
                : 'text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground',
            )}
          >
            <Icon className="h-5 w-5 shrink-0" />
            {!collapsed && <span>{label}</span>}
          </Link>
        ))}
      </nav>

      {/* Footer */}
      <div
        className={cn(
          'admin-sidebar-footer py-3 border-t border-sidebar-border shrink-0 px-3 flex flex-col gap-1',
          collapsed && 'items-center px-0',
        )}
      >
        <button
          type="button"
          onClick={handleLogout}
          title={collapsed ? 'Sign out' : undefined}
          className={cn(
            'flex items-center gap-3 rounded-md py-2.5 text-base font-medium text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground transition-colors',
            collapsed
              ? 'w-10 justify-center px-0'
              : 'w-full px-3',
          )}
        >
          <RiLogoutBoxLine className="h-5 w-5 shrink-0" />
          {!collapsed && <span>Sign out</span>}
        </button>

        <button
          type="button"
          onClick={() => setCollapsed(v => !v)}
          title={collapsed ? 'Expand' : 'Collapse'}
          className={cn(
            'flex items-center gap-3 rounded-md py-2.5 text-base font-medium text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground transition-colors',
            collapsed
              ? 'w-10 justify-center px-0'
              : 'w-full px-3',
          )}
        >
          {collapsed ? (
            <RiMenuUnfoldLine className="h-5 w-5 shrink-0" />
          ) : (
            <>
              <RiMenuFoldLine className="h-5 w-5 shrink-0" />
              <span>Collapse</span>
            </>
          )}
        </button>
      </div>
      </aside>
    </>
  );
}

















