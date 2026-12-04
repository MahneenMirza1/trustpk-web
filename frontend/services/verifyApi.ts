import { getApiBaseUrl } from "./api";

export type Verdict = "verified" | "suspicious" | "fake" | "unable_to_verify";

export type VerifyResult = {
  verdict: Verdict;
  confidence: number;
  summary: string;
  evidence: {
    title: string;
    url: string;
    snippet: string;
    score: number;
    origin: string;
    source_name: string;
  }[];
  official_links: { name: string; url: string }[];
  domain: {
    host: string;
    registered_domain: string;
    trusted: boolean;
    trusted_name: string;
    lookalike_of: string;
    spoof_of: string;
    risk: number;
    signals: string[];
  };
  steps: string[];
  methods: Record<string, string>;
};

async function readError(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: unknown };
    if (typeof data.detail === "string") return data.detail;
  } catch {
    // The response was not JSON.
  }
  return "The check could not be completed. Please try again.";
}

export async function fetchVerifyStats(): Promise<{ sources: number; passages: number }> {
  const response = await fetch(`${getApiBaseUrl()}/api/verify/stats`, { cache: "no-store" });
  if (!response.ok) throw new Error(await readError(response));
  return response.json();
}

export async function verifySubmission(input: {
  kind: "news" | "website" | "scheme";
  text: string;
  url?: string;
}): Promise<VerifyResult> {
  const response = await fetch(`${getApiBaseUrl()}/api/verify`, {
    method: "POST",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify({ kind: input.kind, text: input.text, url: input.url ?? "" }),
    cache: "no-store",
  });
  if (!response.ok) throw new Error(await readError(response));
  return response.json();
}
