import Link from "next/link";
import { ArrowUpRight, Bot, Briefcase, GraduationCap, Landmark, ShieldCheck, University, type LucideIcon } from "lucide-react";
import type { HomeData } from "@/hooks/useHomeData";
import { HomeSectionHeader, formatCount } from "./parts";

type Card = {
  href: string;
  title: string;
  description: string;
  Icon: LucideIcon;
  /** Live figure line; undefined while loading, null when the module has no data/API. */
  live?: string | null;
  soon?: boolean;
};

export function ModuleGrid({ data, loading }: { data: HomeData; loading: boolean }) {
  const { jobs, scholarships, schemes, universities } = data;
  const line = (ok: boolean, text: string) => (loading ? undefined : ok ? text : null);

  const cards: Card[] = [
    {
      href: "/scholarships",
      title: "Scholarships",
      description: "National and international awards, matched to your field and grades.",
      Icon: GraduationCap,
      live: line(Boolean(scholarships.data), `${formatCount(scholarships.data?.open_now)} open now · ${formatCount(scholarships.data?.fully_funded)} fully funded`),
    },
    {
      href: "/jobs",
      title: "Government Jobs",
      description: "Federal and provincial vacancies from official recruitment portals.",
      Icon: Briefcase,
      live: line(Boolean(jobs.data), `${formatCount(jobs.data?.total)} open · ${formatCount(jobs.data?.closingSoon)} closing soon`),
    },
    {
      href: "/schemes",
      title: "Government Schemes",
      description: "Federal and provincial programmes, with an eligibility check for your situation.",
      Icon: Landmark,
      live: line(Boolean(schemes.data), `${formatCount(schemes.data?.total)} programmes · ${formatCount(schemes.data?.open)} accepting applications`),
    },
    {
      href: "/universities",
      title: "Universities",
      description: "HEC recognition, programmes, admissions and merit calculation.",
      Icon: University,
      live: line(Boolean(universities.data), `${formatCount(universities.data?.total)} institutions · ${formatCount(universities.data?.hecFlagged)} HEC alerts`),
    },
    {
      href: "/verify",
      title: "Verify",
      description: "Check a news claim, a website address, or a scheme before you share details or pay.",
      Icon: ShieldCheck,
      live: "News, websites and schemes",
    },
    {
      href: "/ai",
      title: "AI Assistant",
      description: "Ask questions about jobs, scholarships, schemes and admissions in plain language.",
      Icon: Bot,
      soon: true,
    },
  ];

  return (
    <section aria-labelledby="modules-heading" className="container-page pt-8 sm:pt-10">
      <HomeSectionHeader id="modules-heading" title="Explore services" description="Each figure comes live from that module." />
      <ul className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {cards.map(({ href, title, description, Icon, live, soon }) => (
          <li key={href}>
            <Link
              href={href}
              className="group flex h-full gap-3.5 rounded-2xl border border-surface-border bg-white p-4 shadow-soft transition duration-200 hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-card focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-400"
            >
              <span
                className={`inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ring-1 transition group-hover:scale-105 ${
                  soon ? "bg-page text-ink-muted ring-surface-border" : "bg-brand-50 text-brand-700 ring-brand-100"
                }`}
              >
                <Icon className="h-5 w-5" aria-hidden />
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex items-center gap-2">
                  <span className="font-semibold text-navy">{title}</span>
                  {soon ? (
                    <span className="rounded-full border border-surface-border bg-page px-1.5 py-px text-[10px] font-semibold uppercase tracking-wide text-ink-muted">
                      Coming soon
                    </span>
                  ) : null}
                  <ArrowUpRight
                    className="ml-auto h-4 w-4 shrink-0 text-ink-subtle transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-brand-600"
                    aria-hidden
                  />
                </span>
                <span className="mt-0.5 block text-sm leading-snug text-ink-muted">{description}</span>
                {!soon ? (
                  <span className="mt-2 block text-xs font-semibold text-brand-700">
                    {live === undefined ? (
                      <span className="inline-block h-3 w-36 animate-pulse rounded bg-page align-middle" aria-label="Loading" />
                    ) : live === null ? (
                      <span className="font-medium text-ink-subtle">Live figures unavailable</span>
                    ) : (
                      live
                    )}
                  </span>
                ) : null}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
