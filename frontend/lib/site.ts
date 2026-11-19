export const siteConfig = {
  name: "TrustPK",
  tagline: "Your Trusted Digital Assistant for Pakistan",
  description:
    "Discover trusted information about Pakistani universities, government jobs, scholarships, schemes, and digital verification with TrustPK.",
};

export type NavLink = {
  href: string;
  label: string;
};

export const primaryNav: NavLink[] = [
  { href: "/", label: "Home" },
  { href: "/universities", label: "Universities" },
  { href: "/jobs", label: "Jobs" },
  { href: "/scholarships", label: "Scholarships" },
  { href: "/schemes", label: "Schemes" },
  { href: "/verify", label: "Verify" },
];

export const aiNav: NavLink = { href: "/ai", label: "AI Assistant" };

export const footerGroups = [
  {
    title: "Explore",
    links: [
      { href: "/scholarships", label: "Scholarships" },
      { href: "/jobs", label: "Government Jobs" },
      { href: "/schemes", label: "Government Schemes" },
      { href: "/universities", label: "Universities" },
    ],
  },
  {
    title: "Tools",
    links: [
      { href: "/verify", label: "Website Verification" },
      { href: "/ai", label: "AI Assistant" },
    ],
  },
  {
    title: "TrustPK",
    links: [
      { href: "/about", label: "About" },
      { href: "/#how-it-works", label: "How It Works" },
      { href: "/contact", label: "Contact & Help" },
    ],
  },
  {
    title: "Legal",
    links: [
      { href: "/privacy", label: "Privacy" },
      { href: "/terms", label: "Terms" },
    ],
  },
] as const;
