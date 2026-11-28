import type { Metadata } from "next";
import { Suspense } from "react";
import { LoginForm } from "@/components/auth/LoginForm";

export const metadata: Metadata = { title: "Administrator login" };

export default function Page() {
  return (
    <Suspense>
      <LoginForm portal="admin" />
    </Suspense>
  );
}
