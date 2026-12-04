export const TOKEN_STORAGE_KEY = "trustpk_token";

export const PASSWORD_HINT =
  "Use at least 8 characters, with an uppercase letter, a lowercase letter, a number, and a symbol.";

const PROTECTED_PREFIXES = [
  "/universities",
  "/jobs",
  "/scholarships",
  "/schemes",
  "/verify",
  "/ai",
  "/chat",
  "/dashboard",
  "/profile",
  "/admin",
];

export type AuthUser = {
  id: number;
  full_name: string;
  email: string;
  province: string | null;
  created_at: string;
};

export function isProtectedPath(pathname: string): boolean {
  return PROTECTED_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`),
  );
}

export function safeNextPath(value: string | null): string {
  if (!value || !value.startsWith("/") || value.startsWith("//")) return "/";
  if (value.startsWith("/login") || value.startsWith("/signup")) return "/";
  return value;
}

export function passwordError(password: string): string | null {
  if (password.length < 8) return "Password must be at least 8 characters.";
  if (password.length > 128) return "Password must be at most 128 characters.";
  if (!/[a-z]/.test(password)) return "Password must include a lowercase letter.";
  if (!/[A-Z]/.test(password)) return "Password must include an uppercase letter.";
  if (!/\d/.test(password)) return "Password must include a number.";
  if (!/[^A-Za-z0-9]/.test(password)) return "Password must include a symbol such as ! or @.";
  return null;
}
