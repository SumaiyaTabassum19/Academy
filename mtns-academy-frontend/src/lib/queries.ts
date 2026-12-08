import axios from 'axios';
import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from './api';
import type {
  Announcement,
  AnnouncementScope,
  AnnouncementStatus,
  ApiResponse,
  ApplyToSlotRequest,
  BookingStatus,
  Course,
  // CourseAssignmentUser,
  ReplaceCourseAssignmentsRequest,
  CourseAssignmentCandidatesResponse,
  CourseAssignmentsResponse,
  // ReplaceCourseAssignmentsRequest,
  CourseCategory,
  CounselingBooking,
  CounselingBookingMessage,
  CounselingBookingMessageCreate,
  CounselingPackage,
  CounselingSlot,
  CreateCounselingPackageRequest,
  UpdateCounselingPackageRequest,
  CreateAnnouncementRequest,
  CreateCourseCategoryRequest,
  CreateCourseRequest,
  CreatePermissionRequest,
  CreateRoleRequest,
  CreateSlotRequest,
  CourseEnrollment,
  EnrollmentPickerOptions,
  EnrollStudentRequest,
  UpdateEnrollmentRequest,
  CoursePrice,
  CoursePriceHistory,
  LoginResponse,
  MessageResponse,
  PaginatedResponse,
  Payment,
  PaymentStatus,
  ReconcileResult,
  RefundResult,
  SetCoursePriceRequest,
  Permission,
  Role,
  RolePermissionsResponse,
  SlotStatus,
  TokenPair,
  UpdateAnnouncementRequest,
  UpdateCourseRequest,
  UpdateRoleRequest,
  UpdateSlotRequest,
  RevokeOtherSessionsResponse,
  SetTwoFactorResponse,
  User,
  UserSession,
  UserStatus,
  CurrentUserRolesResponse,
  CurrentUserPermissionsResponse,
  InitiatePaymentResponse,
  InstructorProfile,
  InstructorCandidate,
  CreateInstructorProfileRequest,
  CreateMyInstructorProfileRequest,
  UpdateInstructorProfileRequest,
  AdminUpdateInstructorProfileRequest,
  AdminScholarship,
  ScholarshipPayload,
  AdminScholarshipApplication,
  ScholarshipApplicationReviewPayload,
} from '@/types/api';

export const profileQueryOptions = queryOptions({
  queryKey: ['auth', 'profile'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<User>>('/auth/profile');
    return res.data.data;
  },
  staleTime: 1000 * 60 * 5,
});

export function useUpdateProfileMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: {
      first_name: string | null;
      last_name: string | null;
      phone_number: string;
    }) => {
      const res = await api.patch<ApiResponse<User>>('/auth/profile', data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['auth', 'profile'] });
    },
  });
}


export const currentUserRolesQueryOptions = queryOptions({
  queryKey: ['auth', 'roles'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<CurrentUserRolesResponse>>(
      '/auth/me/roles',
    );
    return res.data.data;
  },
  staleTime: 1000 * 60 * 5,
});
export const currentUserPermissionsQueryOptions = queryOptions({
  queryKey: ['auth', 'permissions'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<CurrentUserPermissionsResponse>>(
      '/auth/me/permissions',
    );
    return res.data.data;
  },
  staleTime: 1000 * 60,
});

export const courseCategoriesQueryOptions = (limit = 100) =>
  queryOptions({
    queryKey: ['course-categories', { limit }],
    queryFn: async () => {
      const res = await api.get<ApiResponse<PaginatedResponse<CourseCategory>>>(
        `/course-categories?limit=${limit}`,
      );
      return res.data.data;
    },
    staleTime: 1000 * 60 * 2,
  });

export const courseCategoryQueryOptions = (uuid: string) =>
  queryOptions({
    queryKey: ['course-categories', uuid],
    queryFn: async () => {
      const res = await api.get<ApiResponse<CourseCategory>>(`/course-categories/${uuid}`);
      return res.data.data;
    },
    staleTime: 1000 * 60 * 2,
  });

export const coursesQueryOptions = (params?: {
  category_id?: number;
  status?: string;
  offset?: number;
  limit?: number;
}) =>
  queryOptions({
    queryKey: ['courses', params],
    queryFn: async () => {
      const search = new URLSearchParams();
      if (params?.category_id != null)
        search.set('category_id', String(params.category_id));
      if (params?.status) search.set('status', params.status);
      if (params?.offset != null) search.set('offset', String(params.offset));
      if (params?.limit != null) search.set('limit', String(params.limit));
      const res = await api.get<ApiResponse<PaginatedResponse<Course>>>(
        `/courses${search.toString() ? `?${search}` : ''}`,
      );
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export const courseQueryOptions = (uuid: string) =>
  queryOptions({
    queryKey: ['courses', uuid],
    queryFn: async () => {
      const res = await api.get<ApiResponse<Course>>(`/courses/${uuid}`);
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export const courseAssignmentCandidatesQueryOptions = queryOptions({
  queryKey: ['courses', 'assignment-candidates'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<CourseAssignmentCandidatesResponse>>(
      '/courses/assignment-candidates',
    );
    return res.data.data;
  },
  staleTime: 1000 * 60 * 2,
});

export const courseAssignmentsQueryOptions = (uuid: string) =>
  queryOptions({
    queryKey: ['courses', uuid, 'assignments'],
    queryFn: async () => {
      const res = await api.get<ApiResponse<CourseAssignmentsResponse>>(
        `/courses/${uuid}/assignments`,
      );
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export function useCreateCategoryMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: CreateCourseCategoryRequest) => {
      const res = await api.post<ApiResponse<CourseCategory>>('/course-categories', data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['course-categories'] });
    },
  });
}

export function useUpdateCategoryMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ uuid, data }: { uuid: string; data: { name?: string; description?: string } }) => {
      const res = await api.patch<ApiResponse<CourseCategory>>(`/course-categories/${uuid}`, data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['course-categories'] });
    },
  });
}

export function useDeleteCategoryMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.delete<ApiResponse<CourseCategory>>(`/course-categories/${uuid}`);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['course-categories'] });
    },
  });
}

export function useCreateCourseMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: CreateCourseRequest) => {
      const res = await api.post<ApiResponse<Course>>('/courses', data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['courses'] });
    },
  });
}

export function useUpdateCourseMutation(uuid: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: UpdateCourseRequest) => {
      const res = await api.patch<ApiResponse<Course>>(`/courses/${uuid}`, data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['courses'] });
    },
  });
}

export function useReplaceCourseAssignmentsMutation(uuid: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: ReplaceCourseAssignmentsRequest) => {
      const res = await api.put<ApiResponse<CourseAssignmentsResponse>>(
        `/courses/${uuid}/assignments`,
        data,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ['courses', uuid, 'assignments'],
      });
      queryClient.invalidateQueries({
        queryKey: ['courses'],
      });
    },
  });
}

export function useDeleteCourseMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.delete<ApiResponse<Course>>(`/courses/${uuid}`);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['courses'] });
    },
  });
}

export const announcementsQueryOptions = (params?: {
  scope?: AnnouncementScope;
  status?: AnnouncementStatus;
  course_id?: number;
  offset?: number;
  limit?: number;
}) =>
  queryOptions({
    queryKey: ['announcements', params],
    queryFn: async () => {
      const search = new URLSearchParams();
      if (params?.scope) search.set('scope', params.scope);
      if (params?.status) search.set('status', params.status);
      if (params?.course_id != null) search.set('course_id', String(params.course_id));
      if (params?.offset != null) search.set('offset', String(params.offset));
      if (params?.limit != null) search.set('limit', String(params.limit));
      const res = await api.get<ApiResponse<PaginatedResponse<Announcement>>>(
        `/announcements${search.toString() ? `?${search}` : ''}`,
      );
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export const announcementQueryOptions = (uuid: string) =>
  queryOptions({
    queryKey: ['announcements', uuid],
    queryFn: async () => {
      const res = await api.get<ApiResponse<Announcement>>(`/announcements/${uuid}`);
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export function useCreateAnnouncementMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: CreateAnnouncementRequest) => {
      const res = await api.post<ApiResponse<Announcement>>('/announcements', data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['announcements'] });
    },
  });
}

export function useUpdateAnnouncementMutation(uuid: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: UpdateAnnouncementRequest) => {
      const res = await api.patch<ApiResponse<Announcement>>(`/announcements/${uuid}`, data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['announcements'] });
    },
  });
}

export function usePublishAnnouncementMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.post<ApiResponse<Announcement>>(`/announcements/${uuid}/publish`, {});
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['announcements'] });
    },
  });
}

export function useDeleteAnnouncementMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.delete<ApiResponse<Announcement>>(`/announcements/${uuid}`);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['announcements'] });
    },
  });
}

export const usersForPickerQueryOptions = () =>
  queryOptions({
    queryKey: ['rbac', 'users-picker'],
    queryFn: async () => {
      const res = await api.get<ApiResponse<PaginatedResponse<User>>>('/users?limit=100');
      return res.data.data;
    },
    staleTime: 1000 * 60 * 2,
  });

export const permissionsQueryOptions = (limit = 100) =>
  queryOptions({
    queryKey: ['rbac', 'permissions', { limit }],
    queryFn: async () => {
      const res = await api.get<ApiResponse<PaginatedResponse<Permission>>>(
        `/rbac/permissions?limit=${limit}`,
      );
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export function useCreatePermissionMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: CreatePermissionRequest) => {
      const res = await api.post<ApiResponse<Permission>>('/rbac/permissions', data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rbac', 'permissions'] });
    },
  });
}

export const rolesQueryOptions = (limit = 100) =>
  queryOptions({
    queryKey: ['rbac', 'roles', { limit }],
    queryFn: async () => {
      const res = await api.get<ApiResponse<PaginatedResponse<Role>>>(`/rbac/roles?limit=${limit}`);
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export const roleQueryOptions = (uuid: string) =>
  queryOptions({
    queryKey: ['rbac', 'roles', uuid],
    queryFn: async () => {
      const res = await api.get<ApiResponse<Role>>(`/rbac/roles/${uuid}`);
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export function useCreateRoleMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: CreateRoleRequest) => {
      const res = await api.post<ApiResponse<Role>>('/rbac/roles', data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rbac', 'roles'] });
    },
  });
}

export function useUpdateRoleMutation(uuid: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: UpdateRoleRequest) => {
      const res = await api.patch<ApiResponse<Role>>(`/rbac/roles/${uuid}`, data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rbac', 'roles'] });
    },
  });
}

export const rolePermissionsQueryOptions = (roleUuid: string) =>
  queryOptions({
    queryKey: ['rbac', 'roles', roleUuid, 'permissions'],
    queryFn: async () => {
      const res = await api.get<ApiResponse<RolePermissionsResponse>>(
        `/rbac/roles/${roleUuid}/permissions`,
      );
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export function useAssignPermissionToRoleMutation(roleUuid: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (permissionUuid: string) => {
      const res = await api.post<ApiResponse<{ message: string }>>(
        `/rbac/roles/${roleUuid}/permissions`,
        { permission_uuid: permissionUuid },
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rbac', 'roles', roleUuid, 'permissions'] });
      queryClient.invalidateQueries({ queryKey: ['rbac', 'roles', roleUuid] });
    },
  });
}

export function useRevokePermissionFromRoleMutation(roleUuid: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (permissionUuid: string) => {
      const res = await api.delete<ApiResponse<{ message: string }>>(
        `/rbac/roles/${roleUuid}/permissions`,
        { data: { permission_uuid: permissionUuid } },
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rbac', 'roles', roleUuid, 'permissions'] });
      queryClient.invalidateQueries({ queryKey: ['rbac', 'roles', roleUuid] });
    },
  });
}

export function useAssignRoleToUserMutation(roleUuid: string) {
  return useMutation({
    mutationFn: async (userUuid: string) => {
      const res = await api.post<ApiResponse<{ message: string }>>(
        `/rbac/roles/${roleUuid}/users`,
        { user_uuid: userUuid },
      );
      return res.data.data;
    },
  });
}

export function useRevokeRoleFromUserMutation(roleUuid: string) {
  return useMutation({
    mutationFn: async (userUuid: string) => {
      const res = await api.delete<ApiResponse<{ message: string }>>(
        `/rbac/roles/${roleUuid}/users`,
        { data: { user_uuid: userUuid } },
      );
      return res.data.data;
    },
  });
}

export const counselingPackagesQueryOptions = () =>
  queryOptions({
    queryKey: ['counseling', 'packages'],
    queryFn: async () => {
      const res = await api.get<ApiResponse<CounselingPackage[]>>(
        '/counseling/packages',
      );
      return res.data.data;
    },
    staleTime: 1000 * 60,
  });

export const adminCounselingPackagesQueryOptions = () =>
  queryOptions({
    queryKey: ['counseling', 'packages', 'manage'],
    queryFn: async () => {
      const res = await api.get<ApiResponse<CounselingPackage[]>>(
        '/counseling/packages/manage',
      );
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export function useCreateCounselingPackageMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: CreateCounselingPackageRequest) => {
      const res = await api.post<ApiResponse<CounselingPackage>>(
        '/counseling/packages',
        data,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'packages'] });
    },
  });
}

export function useUpdateCounselingPackageMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      id,
      data,
    }: {
      id: number;
      data: UpdateCounselingPackageRequest;
    }) => {
      const res = await api.patch<ApiResponse<CounselingPackage>>(
        `/counseling/packages/${id}`,
        data,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'packages'] });
    },
  });
}


export function useArchiveCounselingPackageMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      const res = await api.delete<ApiResponse<CounselingPackage>>(
        `/counseling/packages/${id}`,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'packages'] });
    },
  });
}

export const slotsQueryOptions = (params?: {
  instructor_id?: number;
  status?: SlotStatus;
  offset?: number;
  limit?: number;
}) =>
  queryOptions({
    queryKey: ['counseling', 'slots', params],
    queryFn: async () => {
      const search = new URLSearchParams();
      if (params?.instructor_id != null) search.set('instructor_id', String(params.instructor_id));
      if (params?.status) search.set('status', params.status);
      if (params?.offset != null) search.set('offset', String(params.offset));
      if (params?.limit != null) search.set('limit', String(params.limit));
      const res = await api.get<ApiResponse<PaginatedResponse<CounselingSlot>>>(
        `/counseling/slots${search.toString() ? `?${search}` : ''}`,
      );
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export const slotQueryOptions = (uuid: string) =>
  queryOptions({
    queryKey: ['counseling', 'slots', uuid],
    queryFn: async () => {
      const res = await api.get<ApiResponse<CounselingSlot>>(`/counseling/slots/${uuid}`);
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export function useCreateSlotMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: CreateSlotRequest) => {
      const res = await api.post<ApiResponse<CounselingSlot>>('/counseling/slots', data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'slots'] });
    },
  });
}

export function useCancelSlotMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.post<ApiResponse<CounselingSlot>>(`/counseling/slots/${uuid}/cancel`, {});
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'slots'] });
    },
  });
}

export function useUpdateSlotMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ uuid, data }: { uuid: string; data: UpdateSlotRequest }) => {
      const res = await api.patch<ApiResponse<CounselingSlot>>(
        `/counseling/slots/${uuid}`,
        data,
      );
      return res.data.data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'slots'] });
      queryClient.invalidateQueries({
        queryKey: ['counseling', 'slots', variables.uuid],
      });
    },
  });
}

export function useDeleteSlotMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.delete<ApiResponse<CounselingSlot>>(
        `/counseling/slots/${uuid}`,
      );
      return res.data.data;
    },
    onSuccess: (_, uuid) => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'slots'] });
      queryClient.invalidateQueries({
        queryKey: ['counseling', 'slots', uuid],
      });
    },
  });
}

export const myBookingsQueryOptions = (params?: {
  status?: BookingStatus;
  offset?: number;
  limit?: number;
}) =>
  queryOptions({
    queryKey: ['counseling', 'bookings', 'me', params],
    queryFn: async () => {
      const search = new URLSearchParams();
      if (params?.status) search.set('status', params.status);
      if (params?.offset != null) search.set('offset', String(params.offset));
      if (params?.limit != null) search.set('limit', String(params.limit));
      const res = await api.get<ApiResponse<PaginatedResponse<CounselingBooking>>>(
        `/counseling/bookings/me${search.toString() ? `?${search}` : ''}`,
      );
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export const bookingsQueryOptions = (params?: {
  slot_id?: number;
  student_id?: number;
  status?: BookingStatus;
  offset?: number;
  limit?: number;
}) =>
  queryOptions({
    queryKey: ['counseling', 'bookings', params],
    queryFn: async () => {
      const search = new URLSearchParams();
      if (params?.slot_id != null) search.set('slot_id', String(params.slot_id));
      if (params?.student_id != null) search.set('student_id', String(params.student_id));
      if (params?.status) search.set('status', params.status);
      if (params?.offset != null) search.set('offset', String(params.offset));
      if (params?.limit != null) search.set('limit', String(params.limit));
      const res = await api.get<ApiResponse<PaginatedResponse<CounselingBooking>>>(
        `/counseling/bookings${search.toString() ? `?${search}` : ''}`,
      );
      return res.data.data;
    },
    staleTime: 1000 * 30,
  });

export const counselingBookingMessagesQueryOptions = (bookingUuid: string) =>
  queryOptions({
    queryKey: ['counseling', 'booking-messages', bookingUuid],
    queryFn: async () => {
      const res = await api.get<ApiResponse<CounselingBookingMessage[]>>(
        `/counseling/bookings/${bookingUuid}/messages`,
      );
      return res.data.data;
    },
    staleTime: 1000 * 10,
  });

export function useSendCounselingBookingMessageMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (variables: {
      bookingUuid: string;
      data: CounselingBookingMessageCreate;
    }) => {
      const res = await api.post<ApiResponse<CounselingBookingMessage>>(
        `/counseling/bookings/${variables.bookingUuid}/messages`,
        variables.data,
      );
      return res.data.data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({
        queryKey: ['counseling', 'booking-messages', variables.bookingUuid],
      });
    },
  });
}

export function useApplyToSlotMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: ApplyToSlotRequest) => {
      const res = await api.post<ApiResponse<CounselingBooking>>('/counseling/bookings', data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'bookings'] });
      queryClient.invalidateQueries({ queryKey: ['counseling', 'slots'] });
    },
  });
}

export function useApproveBookingMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.post<ApiResponse<CounselingBooking>>(`/counseling/bookings/${uuid}/approve`, {});
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'bookings'] });
      queryClient.invalidateQueries({ queryKey: ['counseling', 'slots'] });
    },
  });
}

export function useRejectBookingMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.post<ApiResponse<CounselingBooking>>(`/counseling/bookings/${uuid}/reject`, {});
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'bookings'] });
      queryClient.invalidateQueries({ queryKey: ['counseling', 'slots'] });
    },
  });
}

export function useCancelBookingMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.post<ApiResponse<CounselingBooking>>(`/counseling/bookings/${uuid}/cancel`, {});
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['counseling', 'bookings'] });
      queryClient.invalidateQueries({ queryKey: ['counseling', 'slots'] });
    },
  });
}

// ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ Sessions / devices ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬
// Keyed under ['auth', ...] so the existing removeQueries({ queryKey: ['auth'] })
// on sign-out purges them without extra bookkeeping.

export const mySessionsQueryOptions = queryOptions({
  queryKey: ['auth', 'sessions'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<PaginatedResponse<UserSession>>>('/sessions/me');
    return res.data.data;
  },
  staleTime: 1000 * 30,
});

export function useRevokeSessionMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.delete<ApiResponse<MessageResponse>>(`/sessions/me/${uuid}`);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['auth', 'sessions'] });
    },
  });
}

export function useRevokeOtherSessionsMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      const res = await api.post<ApiResponse<RevokeOtherSessionsResponse>>(
        '/sessions/me/revoke-others',
        {},
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['auth', 'sessions'] });
    },
  });
}

export function useSetTwoFactorMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (enabled: boolean) => {
      const res = await api.put<ApiResponse<SetTwoFactorResponse>>('/auth/2fa', { enabled });
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['auth', 'profile'] });
    },
  });
}

// ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ Sign-in ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬
// These run before a token exists, so they are plain calls rather than
// mutations bound to the query cache.

export async function loginWithPassword(email: string, password: string) {
  const res = await api.post<ApiResponse<LoginResponse>>('/auth/login', { email, password });
  return res.data.data;
}

export async function requestLoginOtp(email: string) {
  const res = await api.post<ApiResponse<MessageResponse>>('/auth/login/otp/request', { email });
  return res.data.data;
}

export async function verifyLoginOtp(email: string, code: string) {
  const res = await api.post<ApiResponse<TokenPair>>('/auth/login/otp/verify', { email, code });
  return res.data.data;
}

export async function verifyTwoFactor(email: string, code: string) {
  const res = await api.post<ApiResponse<TokenPair>>('/auth/2fa/verify', { email, code });
  return res.data.data;
}

// ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ Users (admin) ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬

export const usersQueryOptions = (status?: string, limit = 50) =>
  queryOptions({
    queryKey: ['users', { status, limit }],
    queryFn: async () => {
      const params = new URLSearchParams({ limit: String(limit) });
      if (status) params.set('status', status);
      const res = await api.get<ApiResponse<PaginatedResponse<User>>>(`/users?${params}`);
      return res.data.data;
    },
  });

export function useUpdateUserStatusMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ uuid, status }: { uuid: string; status: UserStatus }) => {
      const res = await api.patch<ApiResponse<User>>(`/users/${uuid}/status`, { status });
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
    },
  });
}

export function useDeleteUserMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.delete<ApiResponse<User>>(`/users/${uuid}`);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
    },
  });
}

export function useRestoreUserMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.patch<ApiResponse<User>>(`/users/by-uuid/${uuid}/restore`, {});
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
    },
  });
}

// ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ Course pricing ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬

export const coursePriceQueryOptions = (courseUuid: string) =>
  queryOptions({
    queryKey: ['courses', courseUuid, 'price'],
    queryFn: async () => {
      try {
        const res = await api.get<ApiResponse<CoursePrice>>(`/courses/${courseUuid}/price`);
        return res.data.data;
      } catch (error) {
        // A course with no price yet is a normal state, not a failure.
        if (axios.isAxiosError(error) && error.response?.status === 404) return null;
        throw error;
      }
    },
  });

export const coursePriceHistoryQueryOptions = (courseUuid: string) =>
  queryOptions({
    queryKey: ['courses', courseUuid, 'price', 'history'],
    queryFn: async () => {
      const res = await api.get<ApiResponse<CoursePriceHistory>>(`/courses/${courseUuid}/price/history`);
      return res.data.data.items;
    },
  });

export function useSetCoursePriceMutation(courseUuid: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: SetCoursePriceRequest) => {
      const res = await api.put<ApiResponse<CoursePrice>>(`/courses/${courseUuid}/price`, data);
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['courses', courseUuid, 'price'] });
    },
  });
}

// ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ Payments ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬

export const paymentsQueryOptions = (status?: PaymentStatus, limit = 50) =>
  queryOptions({
    queryKey: ['payments', { status, limit }],
    queryFn: async () => {
      const params = new URLSearchParams({ limit: String(limit) });
      if (status) params.set('status', status);
      const res = await api.get<ApiResponse<PaginatedResponse<Payment>>>(`/payments?${params}`);
      return res.data.data;
    },
  });

export const myPaymentsQueryOptions = (limit = 100) =>
  queryOptions({
    queryKey: ['payments', 'me', { limit }],
    queryFn: async () => {
      const res = await api.get<
        ApiResponse<PaginatedResponse<Payment>>
      >(`/payments/me?limit=${limit}`);
      return res.data.data;
    },
  });
export const paymentQueryOptions = (uuid: string) =>
  queryOptions({
    queryKey: ['payments', uuid],
    queryFn: async () => {
      const res = await api.get<ApiResponse<Payment>>(`/payments/${uuid}`);
      return res.data.data;
    },
  });

export function useRefundPaymentMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ uuid, amount, reason }: { uuid: string; amount: string; reason: string }) => {
      const res = await api.post<ApiResponse<RefundResult>>(`/payments/${uuid}/refunds`, { amount, reason });
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['payments'] });
      queryClient.invalidateQueries({ queryKey: ['enrollments'] });
    },
  });
}

export function useReconcilePaymentsMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      const res = await api.post<ApiResponse<ReconcileResult>>('/payments/reconcile', {});
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['payments'] });
    },
  });
}

// ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ Enrollments ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬


// ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ Enrollments ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬ÃƒÂ¢Ã¢â‚¬ÂÃ¢â€šÂ¬

export const enrollmentsQueryOptions = (courseId?: number, limit = 50) =>
  queryOptions({
    queryKey: ['enrollments', { courseId, limit }],
    queryFn: async () => {
      const params = new URLSearchParams({ limit: String(limit) });

      if (courseId != null) {
        params.set('course_id', String(courseId));
      }

      const res = await api.get<ApiResponse<PaginatedResponse<CourseEnrollment>>>(
        `/enrollments?${params}`,
      );

      return res.data.data;
    },
  });

// Get courses and students for the Create Enrollment form
export const enrollmentPickerQueryOptions = () =>
  queryOptions({
    queryKey: ['enrollments', 'picker-options'],
    queryFn: async () => {
      const res = await api.get<ApiResponse<EnrollmentPickerOptions>>(
        '/enrollments/picker-options',
      );

      return res.data.data;
    },
    staleTime: 1000 * 60,
  });

// Create a new enrollment (Admin / Superadmin)
export function useCreateEnrollmentMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: EnrollStudentRequest) => {
      const res = await api.post<ApiResponse<CourseEnrollment>>(
        '/enrollments',
        data,
      );

      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['enrollments'] });
    },
  });
}

// Update enrollment status and payment status
export function useUpdateEnrollmentMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      uuid,
      data,
    }: {
      uuid: string;
      data: UpdateEnrollmentRequest;
    }) => {
      const res = await api.patch<ApiResponse<CourseEnrollment>>(
        `/enrollments/${uuid}`,
        data,
      );

      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['enrollments'] });
    },
  });
}

// Cancel an enrollment
export function useCancelEnrollmentMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (uuid: string) => {
      const res = await api.post<ApiResponse<CourseEnrollment>>(
        `/enrollments/${uuid}/cancel`,
        {},
      );

      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['enrollments'] });
    },
  });
}

// Student self-enrollment
export const myEnrollmentsQueryOptions = (limit = 50) =>
  queryOptions({
    queryKey: ['my-enrollments', { limit }],
    queryFn: async () => {
      const res = await api.get<
        ApiResponse<PaginatedResponse<CourseEnrollment>>
      >(`/enrollments/self?limit=${limit}`);

      return res.data.data;
    },
  });

export function useSelfEnrollMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (courseUuid: string) => {
      const res = await api.post<ApiResponse<CourseEnrollment>>(
        '/enrollments/self',
        { course_uuid: courseUuid },
      );

      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['my-enrollments'] });
    },
  });
}
export function useInitiatePaymentMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: {
      enrollment_uuid?: string;
      counseling_booking_uuid?: string;
      consultancy_request_uuid?: string;
      idempotency_key: string;
    }) => {
      const hasEnrollment = Boolean(data.enrollment_uuid);
      const hasCounselingBooking = Boolean(data.counseling_booking_uuid);
      const hasConsultancyRequest = Boolean(data.consultancy_request_uuid);

      const targetCount = [
        hasEnrollment,
        hasCounselingBooking,
        hasConsultancyRequest,
      ].filter(Boolean).length;

      if (targetCount !== 1) {
        throw new Error(
          'Provide exactly one payment target: enrollment, counselling booking, or consultancy request.',
        );
      }

      const target = hasEnrollment
        ? { enrollment_uuid: data.enrollment_uuid }
        : hasCounselingBooking
          ? { counseling_booking_uuid: data.counseling_booking_uuid }
          : { consultancy_request_uuid: data.consultancy_request_uuid };

      const res = await api.post<ApiResponse<InitiatePaymentResponse>>(
        '/payments',
        {
          ...target,
          provider: 'sslcommerz',
          idempotency_key: data.idempotency_key,
        },
      );

      return res.data.data;
    },

    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['my-enrollments'] });
      queryClient.invalidateQueries({ queryKey: ['payments'] });
      queryClient.invalidateQueries({ queryKey: ['counseling'] });
      queryClient.invalidateQueries({
        queryKey: ['consultancy', 'requests'],
      });
    },
  });
}

// Consultancy profile management
export const consultancyProfilesQueryOptions = (limit = 100, offset = 0) =>
  queryOptions({
    queryKey: ['consultancy', 'profiles', { limit, offset }],
    queryFn: async () => {
      const res = await api.get<
        ApiResponse<PaginatedResponse<InstructorProfile>>
      >(`/consultancy/profiles?offset=${offset}&limit=${limit}`);

      return res.data.data;
    },
  });

export const myConsultancyProfileQueryOptions = queryOptions({
  queryKey: ['consultancy', 'profiles', 'me'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<InstructorProfile>>(
      '/consultancy/profiles/me',
    );
    return res.data.data;
  },
});

export const consultancyInstructorsQueryOptions = queryOptions({
  queryKey: ['consultancy', 'instructors'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<InstructorCandidate[]>>(
      '/consultancy/instructors',
    );
    return res.data.data;
  },
});

export function useCreateInstructorProfileMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: CreateInstructorProfileRequest) => {
      const res = await api.post<ApiResponse<InstructorProfile>>(
        '/consultancy/profiles',
        data,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy'] });
    },
  });
}

export function useCreateMyConsultancyProfileMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: CreateMyInstructorProfileRequest) => {
      const res = await api.post<ApiResponse<InstructorProfile>>(
        '/consultancy/profiles/me',
        data,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy'] });
    },
  });
}
export function useUpdateInstructorProfileMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      profileId,
      data,
    }: {
      profileId: number;
      data: AdminUpdateInstructorProfileRequest;
    }) => {
      const res = await api.patch<ApiResponse<InstructorProfile>>(
        `/consultancy/profiles/${profileId}`,
        data,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy'] });
    },
  });
}

export function useUpdateMyConsultancyProfileMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: UpdateInstructorProfileRequest) => {
      const res = await api.put<ApiResponse<InstructorProfile>>(
        '/consultancy/profiles/me',
        data,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy'] });
    },
  });
}

export function useDeleteMyConsultancyProfileMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      await api.delete('/consultancy/profiles/me');
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy'] });
    },
  });
}

export function useDeleteInstructorProfileMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (profileId: number) => {
      await api.delete(`/consultancy/profiles/${profileId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy'] });
    },
  });
}

export function useUploadConsultancyPhotoMutation() {
  return useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append('file', file);

      const response = await api.post<ApiResponse<{ photo_url: string }>>(
        '/consultancy/profiles/photo',
        formData,
        { headers: { 'Content-Type': 'multipart/form-data' } },
      );

      return response.data.data.photo_url;
    },
  });
}


export function useUploadCourseImageMutation() {
  return useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append('file', file);

      const response = await api.post<ApiResponse<{ image_url: string }>>(
        '/courses/image',
        formData,
        { headers: { 'Content-Type': 'multipart/form-data' } },
      );

      return response.data.data.image_url;
    },
  });
}

export const adminScholarshipsQueryOptions = (search = '') =>
  queryOptions({
    queryKey: ['scholarships', 'admin', search],
    queryFn: async () => {
      const res = await api.get<ApiResponse<PaginatedResponse<AdminScholarship>>>(
        '/scholarships',
        { params: { search: search || undefined, offset: 0, limit: 100 } },
      );
      return res.data.data;
    },
  });

export function useCreateScholarshipMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: ScholarshipPayload) => {
      const res = await api.post<ApiResponse<AdminScholarship>>('/scholarships', data);
      return res.data.data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['scholarships'] }),
  });
}

export function useUpdateScholarshipMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ uuid, data }: { uuid: string; data: ScholarshipPayload }) => {
      const res = await api.patch<ApiResponse<AdminScholarship>>(`/scholarships/${uuid}`, data);
      return res.data.data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['scholarships'] }),
  });
}

export function useDeleteScholarshipMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (uuid: string) => {
      await api.delete(`/scholarships/${uuid}`);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['scholarships'] }),
  });
}

export function useScholarshipPublishMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ uuid, publish }: { uuid: string; publish: boolean }) => {
      const action = publish ? 'publish' : 'unpublish';
      const res = await api.post<ApiResponse<AdminScholarship>>(
        `/scholarships/${uuid}/${action}`,
      );
      return res.data.data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['scholarships'] }),
  });
}

export const adminScholarshipApplicationsQueryOptions = queryOptions({
  queryKey: ['scholarship-applications', 'admin'],
  queryFn: async () => {
    const res = await api.get<AdminScholarshipApplication[]>('/scholarship-applications');
    return res.data;
  },
});

export function useReviewScholarshipApplicationMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      uuid,
      data,
    }: {
      uuid: string;
      data: ScholarshipApplicationReviewPayload;
    }) => {
      const res = await api.patch<AdminScholarshipApplication>(
        `/scholarship-applications/${uuid}`,
        data,
      );
      return res.data;
    },
    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ['scholarship-applications', 'admin'],
      }),
  });
}


// Consultancy Service Catalog and multi-instructor assignment management
export interface ConsultancyService {
  id: number;
  uuid: string;
  name: string;
  slug: string;
  category: string;
  description: string | null;
  default_fee: string | number;
  currency: string;
  application_questions?: {
    key: string;
    label: string;
    type: 'text' | 'textarea' | 'dropdown' | 'radio' | 'checkbox' | 'date' | 'file';
    required: boolean;
    options?: string[];
  }[];
  is_active: boolean;
  sort_order: number;
  assigned_instructors?: {
    profile_id: number;
    name: string;
    professional_title: string | null;
  }[];
}

export interface ConsultancyServiceAssignment {
  service_id: number;
  instructor_profile_id: number;
  assigned_by_user_id?: number | null;
  assigned_at?: string | null;
}

export const consultancyServicesManageQueryOptions = queryOptions({
  queryKey: ['consultancy', 'services', 'manage'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<ConsultancyService[]>>(
      '/consultancy/services/manage',
    );
    return res.data.data;
  },
});

export const consultancyServiceAssignmentsQueryOptions = (serviceId: number) =>
  queryOptions({
    queryKey: ['consultancy', 'services', serviceId, 'assignments'],
    queryFn: async () => {
      const res = await api.get<ApiResponse<ConsultancyServiceAssignment[]>>(
        `/consultancy/services/${serviceId}/assignments`,
      );
      return res.data.data;
    },
  });

export function useCreateConsultancyServiceMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: {
      name: string; slug: string; category: string;
      description: string | null; default_fee: number; currency: string;
      sort_order: number; is_active: boolean;
      application_questions?: ConsultancyService['application_questions'];
    }) => {
      const res = await api.post<ApiResponse<ConsultancyService>>(
        '/consultancy/services', data,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy', 'services'] });
    },
  });
}

export function useUpdateConsultancyServiceMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ serviceId, data }: {
      serviceId: number;
      data: Partial<ConsultancyService>;
    }) => {
      const res = await api.patch<ApiResponse<ConsultancyService>>(
        `/consultancy/services/${serviceId}`, data,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy', 'services'] });
    },
  });
}

export function useDeleteConsultancyServiceMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (serviceId: number) => {
      await api.delete(`/consultancy/services/${serviceId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy', 'services'] });
    },
  });
}

export function useAssignConsultancyServiceMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ serviceId, instructorProfileId }: {
      serviceId: number; instructorProfileId: number;
    }) => {
      const res = await api.post<ApiResponse<{ assigned: boolean }>>(
        `/consultancy/services/${serviceId}/assignments`,
        { instructor_profile_id: instructorProfileId },
      );
      return res.data.data;
    },
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({
        queryKey: ['consultancy', 'services', variables.serviceId, 'assignments'],
      });
      queryClient.invalidateQueries({ queryKey: ['consultancy', 'services', 'manage'] });
    },
  });
}

export function useUnassignConsultancyServiceMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ serviceId, instructorProfileId }: {
      serviceId: number; instructorProfileId: number;
    }) => {
      await api.delete(
        `/consultancy/services/${serviceId}/assignments/${instructorProfileId}`,
      );
    },
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({
        queryKey: ['consultancy', 'services', variables.serviceId, 'assignments'],
      });
      queryClient.invalidateQueries({ queryKey: ['consultancy', 'services', 'manage'] });
    },
  });
}


// Active Consultancy services for the read-only catalog UI.
export const consultancyServicesQueryOptions = queryOptions({
  queryKey: ['consultancy', 'services', 'catalog'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<ConsultancyService[]>>(
      '/consultancy/services',
    );
    return res.data.data;
  },
});


// Consultancy student requests and case-management workflow.
export interface ConsultancyRequest {
  id: number;
  uuid: string;
  student_id: number;
  service_id: number;
  assigned_consultant_profile_id: number | null;
  service_name: string | null;
  assigned_consultant_name: string | null;
  payment_type: string;
  approved_amount: number | string | null;
  currency: string;
  payment_status: string;
  attachments?: Record<string, unknown>[];

  subject: string;
  details: string;
  target_country: string | null;
  target_university: string | null;
  preferred_timeline: string | null;
  status: string;
  status_changed_at: string | null;
  history: {
    status?: string;
    actor_user_id?: number;
    consultant_profile_id?: number;
    at?: string;
  }[];
  created_at: string | null;
  updated_at: string | null;
}

export interface CreateConsultancyRequest {
  service_id: number;
  subject: string;
  details: string;
  target_country?: string | null;
  target_university?: string | null;
  preferred_timeline?: string | null;
}

export const consultancyMyRequestsQueryOptions = queryOptions({
  queryKey: ['consultancy', 'requests', 'me'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<ConsultancyRequest[]>>(
      '/consultancy/requests/me',
    );
    return res.data.data;
  },
});

export const consultancyAdminRequestsQueryOptions = queryOptions({
  queryKey: ['consultancy', 'requests', 'admin'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<ConsultancyRequest[]>>(
      '/consultancy/requests/admin',
    );
    return res.data.data;
  },
});

export const consultancyAssignedRequestsQueryOptions = queryOptions({
  queryKey: ['consultancy', 'requests', 'assigned'],
  queryFn: async () => {
    const res = await api.get<ApiResponse<ConsultancyRequest[]>>(
      '/consultancy/requests/assigned',
    );
    return res.data.data;
  },
});

export function useCreateConsultancyRequestMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: CreateConsultancyRequest) => {
      const res = await api.post<ApiResponse<ConsultancyRequest>>(
        '/consultancy/requests',
        data,
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy', 'requests'] });
    },
  });
}

export function useAssignConsultancyRequestMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ requestUuid, consultantProfileId }: {
      requestUuid: string;
      consultantProfileId: number;
    }) => {
      const res = await api.patch<ApiResponse<ConsultancyRequest>>(
        `/consultancy/requests/${requestUuid}/assign`,
        { consultant_profile_id: consultantProfileId },
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy', 'requests'] });
    },
  });
}

export function useUpdateAssignedConsultancyRequestStatusMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ requestUuid, status }: {
      requestUuid: string;
      status: string;
    }) => {
      const res = await api.patch<ApiResponse<ConsultancyRequest>>(
        `/consultancy/requests/assigned/${requestUuid}/status`,
        { status },
      );
      return res.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['consultancy', 'requests'] });
    },
  });
}


export interface ConsultancyRequestMessage {
  id: number;
  request_uuid: string;
  sender_user_id: number;
  sender_role: "student" | "staff";
  body: string;
  created_at: string;
}

export type ConsultancyMessageScope = "me" | "admin" | "assigned";

function consultancyMessagesPath(scope: ConsultancyMessageScope, requestUuid: string) {
  if (scope === "me") return `/consultancy/requests/me/${requestUuid}/messages`;
  if (scope === "admin") return `/consultancy/requests/admin/${requestUuid}/messages`;
  return `/consultancy/requests/assigned/${requestUuid}/messages`;
}

export const consultancyRequestMessagesQueryOptions = (
  requestUuid: string,
  scope: ConsultancyMessageScope,
) => queryOptions({
  queryKey: ["consultancy", "requests", requestUuid, "messages", scope],
  queryFn: async () => {
    const res = await api.get<ApiResponse<ConsultancyRequestMessage[]>>(
      consultancyMessagesPath(scope, requestUuid),
    );
    return res.data.data;
  },
});

export function useSendConsultancyRequestMessageMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      requestUuid,
      scope,
      body,
    }: {
      requestUuid: string;
      scope: ConsultancyMessageScope;
      body: string;
    }) => {
      const res = await api.post<ApiResponse<ConsultancyRequestMessage>>(
        consultancyMessagesPath(scope, requestUuid),
        { body },
      );
      return res.data.data;
    },
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({
        queryKey: [
          "consultancy", "requests", variables.requestUuid, "messages",
          variables.scope,
        ],
      });
    },
  });
}

export async function verifyAccountActivation(email: string, code: string) {
  const res = await api.post<ApiResponse<LoginResponse>>(
    "/auth/activate/verify",
    { email, code },
  );
  return res.data.data;
}

