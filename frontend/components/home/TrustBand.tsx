import { BadgeCheck, CalendarCheck2, Link2, Lock } from "lucide-react";

const POINTS = [
  { Icon: Link2, title: "Official sources only", text: "Each listing links to a government, university or provider website." },
  { Icon: CalendarCheck2, title: "No guessed dates", text: "If a deadline can't be confirmed, it's marked unverified." },
  { Icon: BadgeCheck, title: "Checked regularly", text: "Links and deadlines are re-checked; uncertain changes go to admin review." },
  { Icon: Lock, title: "Private by default", text: "Your profile and saved items stay in your browser." },
];

/** How TrustPK keeps information reliable. Anchor target for footer "How It Works". */
export function TrustBand() {
  return (
    <section id="how-it-works" aria-labelledby="trust-heading" className="container-page scroll-mt-24 py-8 sm:py-10">
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-navy via-navy-800 to-brand-800 p-5 text-white shadow-elevated sm:p-6">
        <div className="pointer-events-none absolute inset-0 opacity-20 grid-bg" aria-hidden />
        <div className="relative">
          <h2 id="trust-heading" className="text-lg font-semibold tracking-tight sm:text-xl">
            How TrustPK keeps information reliable
          </h2>
          <ul className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {POINTS.map(({ Icon, title, text }) => (
              <li key={title} className="rounded-xl border border-white/10 bg-white/[0.06] p-3.5 backdrop-blur-sm transition hover:bg-white/10">
                <Icon className="h-4 w-4 text-brand-200" aria-hidden />
                <p className="mt-2 text-sm font-semibold">{title}</p>
                <p className="mt-0.5 text-xs leading-relaxed text-white/70">{text}</p>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
