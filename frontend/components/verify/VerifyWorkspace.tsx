"use client";

import { FormEvent, useState } from "react";
import { Button } from "@/components/common/Button";
import { Input } from "@/components/common/Input";
import { verifySubmission, type Verdict, type VerifyResult } from "@/services/verifyApi";

const KINDS = [
  { id: "news", label: "News" },
  { id: "website", label: "Website" },
  { id: "scheme", label: "Scheme" },
] as const;

const EXAMPLES: { kind: (typeof KINDS)[number]["id"]; label: string; text: string; url: string }[] = [
  {
    kind: "news",
    label: "Payment message",
    text: "You are selected for the PM Youth Laptop Scheme. Send Rs 2000 on JazzCash and your CNIC photo on WhatsApp today. Limited seats.",
    url: "",
  },
  { kind: "website", label: "HEC official site", text: "", url: "https://www.hec.gov.pk" },
  { kind: "scheme", label: "Ehsaas scholarship", text: "Ehsaas Undergraduate Scholarship", url: "" },
];

const VERDICT_STYLE: Record<Verdict, { label: string; box: string; bar: string }> = {
  verified: { label: "Verified", box: "bg-success-soft text-success", bar: "bg-success" },
  suspicious: { label: "Suspicious", box: "bg-warning-soft text-amber-800", bar: "bg-warning" },
  fake: { label: "Fake", box: "bg-danger-soft text-danger", bar: "bg-danger" },
  unable_to_verify: { label: "Unable to Verify", box: "bg-page text-ink", bar: "bg-ink-subtle" },
};

export function VerifyWorkspace() {
  const [kind, setKind] = useState<(typeof KINDS)[number]["id"]>("news");
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<VerifyResult | null>(null);

  async function runCheck(next?: { kind: (typeof KINDS)[number]["id"]; text: string; url: string }) {
    const payload = next ?? { kind, text, url };
    const checkingWebsite = payload.kind === "website";
    if (checkingWebsite && !payload.url.trim()) {
      setError("Enter the website address.");
      return;
    }
    if (!checkingWebsite && !payload.text.trim()) {
      setError("Paste the news or the scheme.");
      return;
    }
    const body = checkingWebsite
      ? { kind: payload.kind, text: "", url: payload.url.trim() }
      : { kind: payload.kind, text: payload.text.trim(), url: "" };
    setError("");
    setSubmitting(true);
    try {
      const verdict = await verifySubmission(body);
      setResult(verdict);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "The check could not be completed.");
    } finally {
      setSubmitting(false);
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void runCheck();
  }

  const style = result ? VERDICT_STYLE[result.verdict] : null;

  return (
    <div className="container-page py-10 sm:py-14">
      <div className="max-w-3xl">
        <p className="text-sm font-semibold text-brand-700">Verification</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-navy sm:text-4xl">
          Check news or a website
        </h1>
        <p className="mt-3 text-base leading-relaxed text-ink-muted">
          News and schemes use the text box only. A website check uses the address only. TrustPK reads
          official Government of Pakistan pages. For a university address, it opens the HEC recognised
          list first, then the official website named there.
        </p>
      </div>

      <form onSubmit={onSubmit} className="mt-8 max-w-3xl rounded-2xl border border-surface-border bg-white p-5 shadow-soft sm:p-6">
        <div className="flex flex-wrap gap-2" role="tablist" aria-label="What to check">
          {KINDS.map((item) => (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={kind === item.id}
              onClick={() => {
                setKind(item.id);
                setError("");
              }}
              className={`rounded-full px-3.5 py-1.5 text-sm font-semibold transition ${
                kind === item.id ? "bg-navy text-white" : "bg-page text-ink-muted hover:text-navy"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        <div className="mt-5">
          {kind === "website" ? (
            <Input
              label="Website address"
              name="url"
              type="text"
              inputMode="url"
              placeholder="https://www.hec.gov.pk"
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              required
            />
          ) : (
            <div>
              <label htmlFor="verify-text" className="mb-1.5 block text-sm font-medium text-ink">
                {kind === "scheme" ? "Scheme text" : "News text"}
              </label>
              <textarea
                id="verify-text"
                value={text}
                onChange={(event) => setText(event.target.value)}
                rows={5}
                required
                placeholder={
                  kind === "scheme"
                    ? "Paste the scheme name or the message you received"
                    : "Paste the news claim or message"
                }
                className="w-full rounded-md border border-surface-border bg-white px-3.5 py-3 text-sm text-ink shadow-soft outline-none transition placeholder:text-ink-subtle focus:border-brand-400 focus:ring-2 focus:ring-brand-100"
              />
            </div>
          )}
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {EXAMPLES.map((example) => (
            <button
              key={example.label}
              type="button"
              className="rounded-full border border-surface-border bg-page px-3 py-1 text-xs font-semibold text-ink-muted transition hover:border-brand-200 hover:text-brand-700"
              onClick={() => {
                setKind(example.kind);
                setText(example.kind === "website" ? "" : example.text);
                setUrl(example.kind === "website" ? example.url : "");
                void runCheck(example);
              }}
            >
              Try: {example.label}
            </button>
          ))}
        </div>

        {error ? (
          <p className="mt-4 text-sm text-danger" role="alert">
            {error}
          </p>
        ) : null}

        <Button type="submit" className="mt-5" loading={submitting} disabled={submitting}>
          Check
        </Button>
      </form>

      {result && style ? (
        <section className="mt-6 max-w-3xl space-y-4" aria-live="polite">
          <div className="rounded-2xl border border-surface-border bg-white p-5 shadow-soft sm:p-6">
            <div className="flex flex-wrap items-center gap-3">
              <span className={`rounded-full px-3 py-1 text-sm font-semibold ${style.box}`}>{style.label}</span>
              <span className="text-sm text-ink-muted">Confidence {Math.round(result.confidence * 100)}%</span>
            </div>
            <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-page">
              <div className={`h-full rounded-full ${style.bar}`} style={{ width: `${Math.round(result.confidence * 100)}%` }} />
            </div>
            <p className="mt-4 text-base leading-relaxed text-ink">{result.summary}</p>
            {result.domain.signals.length > 0 ? (
              <ul className="mt-4 space-y-1.5 text-sm text-ink-muted">
                {result.domain.signals.map((signal) => (
                  <li key={signal}>{signal}</li>
                ))}
              </ul>
            ) : null}
          </div>

          {result.official_links.length > 0 ? (
            <div className="rounded-2xl border border-surface-border bg-white p-5 shadow-soft">
              <h2 className="text-sm font-semibold text-navy">Official source links</h2>
              <ul className="mt-3 space-y-2">
                {result.official_links.map((link) => (
                  <li key={link.url}>
                    <a href={link.url} target="_blank" rel="noreferrer" className="text-sm font-medium text-brand-700 hover:text-brand-800">
                      {link.name}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {result.evidence.length > 0 ? (
            <div className="rounded-2xl border border-surface-border bg-white p-5 shadow-soft">
              <h2 className="text-sm font-semibold text-navy">Supporting evidence</h2>
              <ul className="mt-3 space-y-4">
                {result.evidence.map((item) => (
                  <li key={`${item.origin}-${item.url}`} className="border-t border-surface-border pt-3 first:border-t-0 first:pt-0">
                    <a href={item.url} target="_blank" rel="noreferrer" className="text-sm font-semibold text-navy hover:text-brand-700">
                      {item.title}
                    </a>
                    <p className="mt-1 text-sm leading-relaxed text-ink-muted">{item.snippet}</p>
                    <p className="mt-1 text-xs text-ink-subtle">
                      {item.source_name || "Official Government of Pakistan website"} · match {Math.round(item.score * 100)}%
                    </p>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          <div className="rounded-2xl border border-surface-border bg-white p-5 shadow-soft">
            <h2 className="text-sm font-semibold text-navy">How this was checked</h2>
            <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-ink-muted">
              {result.steps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ul>
            <p className="mt-4 text-xs leading-relaxed text-ink-subtle">
              Confirm anything important on the official website before you pay money or share a CNIC. A high
              confidence score is not a guarantee.
            </p>
          </div>
        </section>
      ) : null}
    </div>
  );
}
