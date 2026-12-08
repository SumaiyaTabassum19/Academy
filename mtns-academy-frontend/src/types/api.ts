export interface ApiResponse<T> {
  success: boolean;
  status: string;
  statusCode: number;
  data: T;
}

export interface ApiError {
  code: string;
  field: string | null;
  message: string;
}

export interface ApiErrorResponse {
  success: false;
  status: string;
  statusCode: number;
  errors: ApiError[];
}

export type UserStatus =
  | 'pending_verification'
  | 'active'
  | 'inactive'
  | 'suspended';

export interface User {
  id: number;
  uuid: string;
  two_factor_enabled?: boolean;
  whatsapp_opt_in?: boolean;
  phone_number_verified?: boolean | null;
  email: string;
  username: string;
  phone_number: string;
  first_name: string | null;
  last_name: string | null;
  status: UserStatus;
  created_at: string;
  updated_at: string;
  deleted_at: string | null;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  password2: string;
  username: string;
  phone_number: string;
  first_name: string;
  last_name: string;
  whatsapp_opt_in?: boolean;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  offset: number;
  limit: number;
}

export interface CurriculumTopic {
  id: string
  title: string
  order: number
}

export interface CurriculumClass {
  id: string
  title: string
  order: number
  /** Released only to entitled learners, via a short-lived signed URL. */
  video_url?: string | null
  topics: CurriculumTopic[]
}

export interface CurriculumModule {
  id: string
  title: string
  order: number
  classes: CurriculumClass[]
}

export interface CourseCategory {
  id: number | null;
  uuid: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export type CourseStatus = 'draft' | 'published' | 'archived';

export interface Course {
  uuid: string;
  name: string;
  slug: string;
  description: string | null;
  category_ids: number[];
  category_names: string[];
  instructor: number | null;
  created_by: number | null;
  teaching_assistant: number | null;
  curriculum: CurriculumModule[] | null;
  duration: number | null;
  demo_video_url: string | null;
  published_at: string | null;
  is_published: boolean;
  status: CourseStatus;
  meta: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface CreateCourseCategoryRequest {
  name: string;
  description?: string;
}

export interface CreateCourseRequest {
  name: string;
  category_ids: number[];
  description?: string;
  instructor?: number;
  created_by?: number;
  teaching_assistant?: number;
  curriculum?: CurriculumModule[];
  duration?: number;
  demo_video_url?: string;
  is_published?: boolean;
  meta?: Record<string, unknown>;
}

export interface UpdateCourseRequest {
  name?: string;
  category_ids?: number[];
  description?: string;
  instructor?: number;
  created_by?: number;
  teaching_assistant?: number;
  curriculum?: CurriculumModule[];
  duration?: number;
  demo_video_url?: string;
  is_published?: boolean;
  status?: CourseStatus;
  meta?: Record<string, unknown>;
}

export type AnnouncementScope = 'global' | 'course_only' | 'student_dashboard' | 'admin_dashboard';
export type AnnouncementStatus = 'draft' | 'scheduled' | 'published';

export interface Announcement {
  uuid: string;
  title: string;
  body: string;
  scope: AnnouncementScope;
  course_id: number | null;
  announcer_id: number | null;
  status: AnnouncementStatus;
  published_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface CreateAnnouncementRequest {
  title: string;
  body: string;
  scope: AnnouncementScope;
  course_id?: number | null;
  publish_at?: string | null;
}

export interface UpdateAnnouncementRequest {
  title?: string;
  body?: string;
  scope?: AnnouncementScope;
  course_id?: number | null;
  publish_at?: string | null;
}

export interface Permission {
  uuid: string;
  name: string;
  description: string | null;
  resource: string;
  action: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface CreatePermissionRequest {
  name: string;
  description?: string;
  resource: string;
  action: string;
}

export interface Role {
  uuid: string;
  name: string;
  description: string | null;
  permissions: Permission[];
  created_at: string | null;
  updated_at: string | null;
}

export interface CreateRoleRequest {
  name: string;
  description?: string;
}

export interface UpdateRoleRequest {
  name?: string;
  description?: string;
}

export interface RolePermissionAssignment {
  permission: Permission;
  assigned_by: number | null;
  assigned_at: string | null;
}

export interface RolePermissionsResponse {
  role_uuid: string;
  permissions: RolePermissionAssignment[];
}

export interface UserRoleAssignment {
  role_name: string;
  assigned_by: number | null;
  assigned_at: string | null;
}

export interface UserRolesResponse {
  user_uuid: string;
  roles: UserRoleAssignment[];
}

export interface CurrentUserRolesResponse {
  roles: string[];
}
export interface CurrentUserPermissionsResponse {
  permissions: string[];
  is_superuser: boolean;
}

export interface CourseAssignmentUser {
  uuid: string;
  first_name: string | null;
  last_name: string | null;
  username: string;
  email: string;
  status: UserStatus;
}

export interface CourseAssignmentCandidatesResponse {
  instructors: CourseAssignmentUser[];
  teaching_assistants: CourseAssignmentUser[];
}

export interface CourseAssignmentsResponse {
  course_uuid: string;
  instructors: CourseAssignmentUser[];
  teaching_assistants: CourseAssignmentUser[];
}

export interface ReplaceCourseAssignmentsRequest {
  instructor_uuids: string[];
  teaching_assistant_uuids: string[];
}

export interface UserPermissionsResponse {
  user_uuid: string;
  permissions: string[];
}

export type SlotStatus = 'open' | 'pending' | 'booked' | 'cancelled';

export type CounselingSessionMode = 'online' | 'offline';

export interface CounselingPackage {
  id: number;
  uuid: string;
  name: string;
  description: string | null;
  duration_minutes: number;
  price: string | number;
  currency: string;
  is_active: boolean;
  created_by?: number | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface CreateCounselingPackageRequest {
  name: string;
  description?: string;
  duration_minutes: number;
  price: string | number;
  currency?: string;
}

export interface UpdateCounselingPackageRequest {
  name?: string;
  description?: string | null;
  duration_minutes?: number;
  price?: string | number;
  currency?: string;
  is_active?: boolean;
}

export type CounselingPaymentFlow = 'approval_first' | 'payment_first';
export type CounselingPaymentStatus =
  | 'unpaid'
  | 'paid'
  | 'not_required'
  | 'refunded'
  | 'refund_pending'
  | 'refund_failed';



export interface CounselingSlot {
  uuid: string;
  instructor_id: number;
  start_time: string;
  end_time: string;
  status: SlotStatus;
  package_id?: number | null;
  package_name?: string | null;
  duration_minutes?: number | null;
  price?: string | number | null;
  currency?: string | null;
  payment_flow: CounselingPaymentFlow;
  session_mode?: CounselingSessionMode;
  meeting_url?: string | null;
  venue_address?: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface CreateSlotRequest {
  package_id: number;
  start_time: string;
  end_time: string;
  session_mode: CounselingSessionMode;
  payment_flow: CounselingPaymentFlow;
  meeting_url?: string;
  venue_address?: string;
}
export interface UpdateSlotRequest {
  package_id?: number;
  start_time?: string;
  end_time?: string;
  session_mode?: CounselingSessionMode;
  payment_flow?: CounselingPaymentFlow;
  meeting_url?: string;
  venue_address?: string;
}

export type BookingStatus = 'pending' | 'approved' | 'rejected' | 'cancelled';

export interface CounselingBooking {
  uuid: string;
  slot_id: number;
  student_id: number;
  student_name?: string | null;
  package_name?: string | null;
  instructor_name?: string | null;
  instructor_profile_slug?: string | null;
  start_time?: string | null;
  end_time?: string | null;
  duration_minutes?: number | null;
  session_mode?: string | null;
  price?: number | string | null;
  currency?: string | null;
  status: BookingStatus;
  payment_flow: CounselingPaymentFlow;
  payment_status: CounselingPaymentStatus;
  created_at: string | null;
  updated_at: string | null;
}

export interface CounselingBookingMessage {
  uuid: string;
  booking_uuid: string;
  sender_user_id: number;
  sender_role: 'student' | 'staff';
  body: string;
  created_at: string;
}

export interface CounselingBookingMessageCreate {
  body: string;
}
export interface ApplyToSlotRequest {
  slot_uuid: string;
}

// â”€â”€ Sessions â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

export interface UserSession {
  uuid: string;
  device_label: string | null;
  user_agent: string | null;
  ip_address: string | null;
  last_active_at: string | null;
  created_at: string | null;
  expires_at: string | null;
  revoked_at: string | null;
  revoked_reason: string | null;
  /** Computed server-side from the caller's token, so the client never decodes a JWT. */
  is_current: boolean;
}

export interface RevokeOtherSessionsResponse {
  revoked_count: number;
}

// â”€â”€ Authentication â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

/**
 * Password sign-in. When the account has two-factor enabled no tokens are
 * returned; a code has been emailed and must go to /auth/2fa/verify.
 */
export interface LoginResponse {
  two_factor_required: boolean;
  /** Absent (not null) when two_factor_required is true â€” CleanRoute strips nulls. */
  access_token?: string;
  refresh_token?: string;
  token_type?: string;
}

export interface MessageResponse {
  message: string;
}

export interface SetTwoFactorResponse {
  two_factor_enabled: boolean;
}

// â”€â”€ Pricing â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

export type Currency = 'BDT' | 'USD';

/** What a learner pays right now, itemised. Amounts are decimal strings â€” never
 *  parse them into a float for arithmetic. */
export interface PriceBreakdown {
  currency: string;
  unit_price: string;
  discount_amount: string;
  vat_amount: string;
  tax_amount: string;
  service_charge_amount: string;
  total_amount: string;
}

export interface CoursePrice {
  uuid: string;
  currency: string;
  actual_price: string;
  discount_price?: string;
  vat_percent: string;
  tax_percent: string;
  service_charge: string;
  is_active: boolean;
  effective_from?: string;
  effective_to?: string;
  breakdown: PriceBreakdown;
}

export interface SetCoursePriceRequest {
  actual_price: string;
  currency?: Currency;
  discount_price?: string | null;
  vat_percent?: string;
  tax_percent?: string;
  service_charge?: string;
}

export interface CoursePriceHistory {
  items: CoursePrice[];
}

// â”€â”€ Payments â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

export type PaymentProvider = 'sslcommerz' | 'bkash' | 'nagad' | 'rocket' | 'manual' | 'fake';

export type PaymentStatus =
  | 'initiated'
  | 'pending'
  | 'succeeded'
  | 'failed'
  | 'cancelled'
  | 'expired'
  | 'refunded'
  | 'partially_refunded';

export interface Payment {
  uuid: string;
  provider: string;
  currency: string;
  amount: string;
  status: PaymentStatus;
  merchant_ref: string;
  /** Absent rather than null when unset â€” CleanRoute strips nulls. */
  gateway_transaction_id?: string;
  gateway_status?: string;
  paid_at?: string;
  failure_code?: string;
  failure_reason?: string;
  created_at?: string;
  payment_target?: 'course' | 'counseling' | 'it_service' | 'rd_service' | 'consultancy';
  it_service_payment_stage?: 'advance' | 'final';
  it_service_request_uuid?: string;
  it_service_customer_name?: string;
  it_service_customer_email?: string;
  it_service_project_title?: string;
  it_service_service_slug?: string;

  rd_service_payment_stage?: 'advance' | 'final';
  rd_service_request_uuid?: string;
  rd_service_customer_name?: string;
  rd_service_customer_email?: string;
  rd_service_project_title?: string;
  rd_service_service_slug?: string;

  consultancy_request_uuid?: string;
  consultancy_subject?: string;
  consultancy_student_name?: string;
  consultancy_student_email?: string;
  consultancy_payment_type?: string;
  consultancy_approved_amount?: string;
  consultancy_payment_status?: string;
  consultancy_request_status?: string;

  course_enrollment_uuid?: string;
  course_name?: string;
  course_slug?: string;
  course_student_name?: string;
  course_student_email?: string;
  course_enrollment_status?: string;
  course_payment_status?: string;

  counseling_booking_uuid?: string;
  counseling_student_name?: string;
  counseling_student_email?: string;
  counseling_package_name?: string;
  counseling_slot_start?: string;
  counseling_slot_end?: string;
  counseling_duration_minutes?: number;
  counseling_session_mode?: string;
  counseling_booking_status?: string;
  counseling_booking_payment_status?: string;
  counseling_payment_flow?: string;
}

export interface RefundResult {
  uuid: string;
  amount: string;
  status: string;
  gateway_refund_id: string | null;
  payment_status: PaymentStatus;
}

export interface ReconcileResult {
  examined: number;
  settled: number;
  still_unsettled: number;
}

export interface InitiatePaymentResponse {
  payment_uuid: string;
  redirect_url: string;
  reused: boolean;
}

// â”€â”€ Enrollments â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

export type EnrollmentStatus = 'pending' | 'active' | 'completed' | 'cancelled';
export type EnrollmentPaymentStatus = 'pending' | 'paid' | 'failed' | 'refunded';
export type PaymentType = 'free' | 'paid' | 'partial';

export interface CourseEnrollment {
  uuid: string;
  course_id: number;
  course_name?: string;
  course_slug?: string;
  student_id: number;
  enrollment_status: EnrollmentStatus;
  payment_status: EnrollmentPaymentStatus;
  payment_type: PaymentType;
  /** CleanRoute strips nulls from responses, so absent fields are undefined
   *  rather than null. Optional here to match what the API actually sends. */
  promo_used?: string;
  currency?: string;
  total_amount?: string;
  expires_at?: string;
  created_at?: string;
}


export interface EnrollmentPickerCourseOption {
  id: number;
  uuid: string;
  name: string;
  status: string;
}

export interface EnrollmentPickerStudentOption {
  id: number;
  uuid: string;
  display_name: string;
  email: string;
}

export interface EnrollmentPickerOptions {
  courses: EnrollmentPickerCourseOption[];
  students: EnrollmentPickerStudentOption[];
}

export interface EnrollStudentRequest {
  course_id: number;
  student_id: number;
  payment_type: PaymentType;
  promo_used?: string;
}

export interface UpdateEnrollmentRequest {
  enrollment_status?: EnrollmentStatus;
  payment_status?: EnrollmentPaymentStatus;
  payment_type?: PaymentType;
  promo_used?: string;
}


// Consultancy profile types
export interface InstructorProfile {
  id: number;
  user_id: number;
  uuid: string | null;
  slug: string;
  display_name: string;
  professional_title: string;
  bio: string | null;
  photo_url: string | null;
  years_experience: number;
  current_position: string | null;
  organization: string | null;
  specializations: string[];
  countries: string[];
  universities: string[];
  languages: string[];
  is_featured: boolean;
  is_published: boolean;
  created_at: string | null;
  updated_at: string | null;
}

export interface InstructorCandidate {
  uuid: string;
  username: string;
  first_name: string | null;
  last_name: string | null;
  display_name: string;
}

export interface CreateInstructorProfileRequest {
  user_uuid: string;
  slug: string;
  professional_title: string;
  bio?: string | null;
  photo_url?: string | null;
  years_experience?: number;
  current_position?: string | null;
  organization?: string | null;
  specializations?: string[];
  countries?: string[];
  universities?: string[];
  languages?: string[];
}

export interface CreateMyInstructorProfileRequest {
  slug: string;
  professional_title: string;
  bio?: string | null;
  photo_url?: string | null;
  years_experience?: number;
  current_position?: string | null;
  organization?: string | null;
  specializations?: string[];
  countries?: string[];
  universities?: string[];
  languages?: string[];
}

export interface UpdateInstructorProfileRequest {
  professional_title?: string | null;
  bio?: string | null;
  photo_url?: string | null;
  years_experience?: number | null;
  current_position?: string | null;
  organization?: string | null;
  specializations?: string[] | null;
  countries?: string[] | null;
  universities?: string[] | null;
  languages?: string[] | null;
}

export interface AdminUpdateInstructorProfileRequest
  extends UpdateInstructorProfileRequest {
  slug?: string | null;
  is_featured?: boolean | null;
  is_published?: boolean | null;
}

export interface AdminScholarship {
  id: number;
  uuid: string;
  slug: string;
  title: string;
  provider: string;
  country: string;
  summary: string;
  description: string | null;
  funding_type: string;
  opportunity_type: string;
  degree_levels: string[];
  eligible_nationalities: string[];
  fields_of_study: string[];
  deadline: string | null;
  start_date: string | null;
  benefits: string[];
  eligibility: string[];
  required_documents: string[];
  application_steps: string[];
  faqs: { question: string; answer: string }[];
  application_url: string | null;
  official_url: string | null;
  is_featured: boolean;
  is_published: boolean;
  created_at: string;
  updated_at: string;
}

export interface ScholarshipPayload {
  title: string;
  slug?: string;
  provider: string;
  country: string;
  summary: string;
  description: string | null;
  funding_type: string;
  opportunity_type: string;
  degree_levels: string[];
  eligible_nationalities: string[];
  fields_of_study: string[];
  deadline: string | null;
  start_date: string | null;
  benefits: string[];
  eligibility: string[];
  required_documents: string[];
  application_steps: string[];
  faqs: { question: string; answer: string }[];
  application_url: string | null;
  official_url: string | null;
  is_featured: boolean;
  is_published: boolean;
}

export type ScholarshipApplicationStatus =
  | 'submitted'
  | 'under_review'
  | 'shortlisted'
  | 'accepted'
  | 'rejected';

export interface AdminScholarshipApplication {
  uuid: string;
  scholarship_uuid: string;
  scholarship_title: string;
  student_id: number;
  full_name: string;
  email: string;
  phone_number: string;
  education_level: string;
  institution: string;
  field_of_study: string;
  graduation_year: number;
  motivation_statement: string;
  status: ScholarshipApplicationStatus;
  admin_notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ScholarshipApplicationReviewPayload {
  status: ScholarshipApplicationStatus;
  admin_notes: string | null;
}


