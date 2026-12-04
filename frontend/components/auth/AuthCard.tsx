import Link from "next/link";
import type { ReactNode } from "react";
import { Card } from "@/components/common/Card";

export function AuthCard({
  title,
  description,
  children,
  footer,
}: {
  title: string;
  description: string;
  children: ReactNode;
  footer: ReactNode;
}) {
  return (
    <div className="container-page flex justify-center py-12 sm:py-16">
      <Card className="w-full max-w-md">
        <Link href="/" className="text-sm font-semibold text-brand-700">
          TrustPK
        </Link>
        <h1 className="mt-4 text-3xl font-semibold tracking-tight text-ink">{title}</h1>
        <p className="mt-2 text-sm leading-6 text-ink-muted">{description}</p>
        <div className="mt-6">{children}</div>
        <p className="mt-6 text-sm text-ink-muted">{footer}</p>
      </Card>
    </div>
  );
}
