import type { Metadata } from "next";
import { VerifyWorkspace } from "@/components/verify/VerifyWorkspace";

export const metadata: Metadata = {
  title: "Verify",
  description: "Check a news claim, a website address, or a government scheme against official Government of Pakistan pages.",
};

export default function VerifyPage() {
  return <VerifyWorkspace />;
}
