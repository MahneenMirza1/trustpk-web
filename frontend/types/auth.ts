export type Role = "user" | "admin";

export type AuthUser = {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_verified: boolean;
  created_at: string;
  last_login_at: string | null;
};

export type MessageResponse = { message: string };

export type SessionInfo = {
  id: number;
  created_at: string;
  last_seen_at: string;
  expires_at: string;
  ip_address: string | null;
  user_agent: string | null;
  current: boolean;
};

export type AdminUser = AuthUser & {
  is_active: boolean;
  failed_login_count: number;
  locked_until: string | null;
  active_sessions: number;
};

export type AuthEvent = {
  id: number;
  user_id: number | null;
  event: string;
  success: boolean;
  email: string | null;
  ip_address: string | null;
  detail: string | null;
  created_at: string;
};

export type OtpPurpose = "verify_email" | "reset_password";
