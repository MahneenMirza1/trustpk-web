import type { Metadata } from "next";
import { RequireAuth } from "@/components/auth/RequireAuth";
import { UserDashboard } from "@/components/auth/UserDashboard";

export const metadata: Metadata = { title: "Dashboard" };

export default function Page() {
  return (
    <RequireAuth role="user">
      <UserDashboard />
    </RequireAuth>
  );
}
